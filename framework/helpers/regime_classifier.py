"""
helpers/regime_classifier.py
============================
Classificador de regime de mercado.
Determina se o mercado está em Tendência, Consolidação (Trading Range),
ou Transição — informação usada por TODAS as famílias de estratégias.

O regime é a base para decidir QUAIS instâncias podem operar em cada momento:
- Tendência (Broad Channel): SM1.1/1.2, SM6, SM7, SM10, SM11, SM12
- Consolidação (Trading Range): SM1.3/1.4, SM2, SM4, SM8, SM9
- Transição: Nenhuma instância opera (aguardar definição)

[FONTE]: CI_SM1_A_CLASSICA.md (regime_tendencia, regime_consolidacao)
[FONTE]: Blueprint V4, Capítulo 7 (classificador is_trading_range)
[FONTE]: Manual de Implementação, Capítulo 2.3 (regime_classifier)

Design: Funções puras, sem estado, sem side effects.
"""

import sys
from typing import List, Optional
from dataclasses import dataclass
from enum import Enum

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from core.models import Bar, Indicators
from helpers.pattern_detection import is_trading_range, is_broad_channel


# ============================================================
# ENUMS E DATACLASSES
# ============================================================

class MarketRegime(Enum):
    """Regimes de mercado possíveis."""
    TREND_BULL = "TREND_BULL"       # Tendência de alta (broad channel up)
    TREND_BEAR = "TREND_BEAR"       # Tendência de baixa (broad channel down)
    CONSOLIDATION = "CONSOLIDATION" # Trading Range (lateral)
    TRANSITION = "TRANSITION"       # Indefinido (entre regimes)
    INVALID = "INVALID"             # Regime inválido (spike violento / micro consolidação)


@dataclass
class RegimeResult:
    """Resultado da classificação de regime com metadados."""
    regime: MarketRegime
    confidence: float           # 0.0 a 1.0 (quão forte é a classificação)
    trend_direction: int        # +1 (bull), -1 (bear), 0 (lateral/indefinido)
    amplitude_atr: float        # Amplitude total / ATR (medida de volatilidade)
    ema_slope: float            # Inclinação da EMA20 (positiva = alta, negativa = baixa)
    bars_in_regime: int         # Quantas barras o regime atual persiste


# ============================================================
# CLASSIFICADOR PRINCIPAL
# ============================================================

def classify_regime(
    bars: List[Bar],
    indicators: Indicators,
    # Parâmetros calibráveis
    tr_min_bars: int = 10,
    tr_max_amplitude_atr: float = 2.0,
    tr_min_overlap_pct: float = 0.60,
    bc_min_bars: int = 20,
    bc_max_distance_atr: float = 3.0,
    ema_slope_threshold: float = 0.001,
) -> RegimeResult:
    """
    Classifica o regime de mercado atual.
    
    Lógica de prioridade:
    1. Se is_trading_range() → CONSOLIDATION
    2. Se is_broad_channel() → TREND_BULL ou TREND_BEAR (baseado na EMA slope)
    3. Caso contrário → TRANSITION
    
    [FONTE]: CI_SM1_A_CLASSICA.md, linhas 41-42
    
    A prioridade do Trading Range sobre o Broad Channel é intencional:
    se o mercado está lateral (amplitude < 2×ATR com overlap alto),
    NÃO é tendência, mesmo que a EMA esteja levemente inclinada.
    
    Args:
        bars: Últimas N barras (mínimo 20 para broad channel)
        indicators: Indicadores calculados pelo Data Engine
        tr_min_bars: Barras mínimas para confirmar TR
        tr_max_amplitude_atr: Multiplicador ATR para TR
        tr_min_overlap_pct: Overlap mínimo para TR
        bc_min_bars: Barras mínimas para confirmar BC
        bc_max_distance_atr: Distância máxima em ATRs para BC
        ema_slope_threshold: Inclinação mínima da EMA para confirmar direção
    
    Returns:
        RegimeResult com regime, confiança e metadados
    """
    atr = indicators.atr_14
    ema20 = indicators.ema_20
    
    # Proteção contra dados insuficientes
    if len(bars) < tr_min_bars or atr <= 0 or ema20 <= 0:
        return RegimeResult(
            regime=MarketRegime.TRANSITION,
            confidence=0.0,
            trend_direction=0,
            amplitude_atr=0.0,
            ema_slope=0.0,
            bars_in_regime=0,
        )
    
    # Calcular amplitude em ATRs (precisa estar antes do regime_invalido)
    window = bars[-max(tr_min_bars, bc_min_bars):]
    max_high = max(b.high for b in window)
    min_low = min(b.low for b in window)
    amplitude_atr = (max_high - min_low) / atr if atr > 0 else 0
    
    # ---- PRIORIDADE 0: Regime Inválido (VETO TOTAL) ----
    # [FONTE]: CI_SM1_A_CLASSICA.md, linhas 41-51
    # regime_invalido = is_continuous_violent_spike() OR is_micro_consolidation()
    # IF regime_invalido: status = DESLIGADO (nenhuma instância opera)
    if _is_regime_invalid(bars, atr):
        return RegimeResult(
            regime=MarketRegime.INVALID,
            confidence=0.95,
            trend_direction=0,
            amplitude_atr=amplitude_atr,
            ema_slope=0.0,
            bars_in_regime=0,
        )
    
    # Calcular slope da EMA20 (variação percentual nas últimas 5 barras)
    ema_slope = _calculate_ema_slope(bars, ema20)
    
    # ---- PRIORIDADE 1: Trading Range ----
    is_tr = is_trading_range(
        bars, atr,
        min_bars=tr_min_bars,
        max_amplitude_atr=tr_max_amplitude_atr,
        min_overlap_pct=tr_min_overlap_pct,
    )
    
    if is_tr:
        # Calcular confiança baseada na QUALIDADE do range:
        # - Quanto MENOR a amplitude relativa ao máximo permitido, mais apertado = mais confiante
        # - Se amplitude = 0.5 ATR (muito apertado), conf = 0.75
        # - Se amplitude = 1.0 ATR (médio), conf = 0.50
        # - Se amplitude = 1.8 ATR (quase no limite), conf = 0.10
        # Fórmula corrigida: confiança ALTA quando is_trading_range() confirma
        # Base mínima de 0.4 (já passou nos 3 critérios rigorosos do TR)
        # Bonus por amplitude baixa
        ratio = amplitude_atr / tr_max_amplitude_atr  # 0.0 a 1.0
        confidence = 0.4 + 0.5 * (1.0 - ratio)  # Range: 0.4 a 0.9
        confidence = max(0.0, min(1.0, confidence))
        
        return RegimeResult(
            regime=MarketRegime.CONSOLIDATION,
            confidence=confidence,
            trend_direction=0,
            amplitude_atr=amplitude_atr,
            ema_slope=ema_slope,
            bars_in_regime=_count_regime_persistence(bars, atr, 'consolidation'),
        )
    
    # ---- PRIORIDADE 2: Broad Channel ----
    is_bc = is_broad_channel(
        bars, ema20, atr,
        min_bars=bc_min_bars,
        max_distance_atr=bc_max_distance_atr,
    )
    
    if is_bc:
        # Determinar direção pela slope da EMA
        if ema_slope > ema_slope_threshold:
            regime = MarketRegime.TREND_BULL
            direction = 1
        elif ema_slope < -ema_slope_threshold:
            regime = MarketRegime.TREND_BEAR
            direction = -1
        else:
            # EMA flat mas amplitude grande — pode ser transição
            regime = MarketRegime.TRANSITION
            direction = 0
            return RegimeResult(
                regime=regime,
                confidence=0.3,
                trend_direction=direction,
                amplitude_atr=amplitude_atr,
                ema_slope=ema_slope,
                bars_in_regime=0,
            )
        
        # Confiança: quão forte é a slope + quão consistente é a direção
        slope_strength = min(1.0, abs(ema_slope) / (ema_slope_threshold * 5))
        confidence = slope_strength * 0.7 + 0.3  # Mínimo 0.3 se é BC
        
        return RegimeResult(
            regime=regime,
            confidence=confidence,
            trend_direction=direction,
            amplitude_atr=amplitude_atr,
            ema_slope=ema_slope,
            bars_in_regime=_count_regime_persistence(bars, atr, 'trend'),
        )
    
    # ---- PRIORIDADE 3: Classificação Soft (não passou nos testes rígidos) ----
    # Se não é TR nem BC pelos critérios rígidos, usar heurísticas:
    # - Se EMA slope forte + amplitude > 2 ATR → provavelmente TREND (conf baixa)
    # - Se EMA slope fraca + amplitude < 2.5 ATR → provavelmente CONSOLIDATION (conf baixa)
    # - Caso contrário → TRANSITION real
    
    abs_slope = abs(ema_slope)
    
    # Heurística 1: Slope forte sugere tendência mesmo sem BC formal
    if abs_slope > ema_slope_threshold * 2 and amplitude_atr > 2.0:
        direction = 1 if ema_slope > 0 else -1
        regime = MarketRegime.TREND_BULL if direction == 1 else MarketRegime.TREND_BEAR
        # Confiança reduzida (não passou no teste formal)
        soft_confidence = min(0.5, abs_slope / (ema_slope_threshold * 10)) * 0.6 + 0.1
        return RegimeResult(
            regime=regime,
            confidence=soft_confidence,
            trend_direction=direction,
            amplitude_atr=amplitude_atr,
            ema_slope=ema_slope,
            bars_in_regime=0,
        )
    
    # Heurística 2: Slope fraca + amplitude baixa sugere consolidação
    if abs_slope <= ema_slope_threshold * 2 and amplitude_atr < 2.5:
        soft_confidence = 0.3 + 0.1 * (1.0 - amplitude_atr / 2.5)  # 0.3 a 0.4
        return RegimeResult(
            regime=MarketRegime.CONSOLIDATION,
            confidence=soft_confidence,
            trend_direction=0,
            amplitude_atr=amplitude_atr,
            ema_slope=ema_slope,
            bars_in_regime=0,
        )
    
    # Caso genuinamente indefinido (slope moderada + amplitude moderada)
    return RegimeResult(
        regime=MarketRegime.TRANSITION,
        confidence=0.3,
        trend_direction=0,
        amplitude_atr=amplitude_atr,
        ema_slope=ema_slope,
        bars_in_regime=0,
    )


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def _calculate_ema_slope(bars: List[Bar], current_ema: float) -> float:
    """
    Calcula a inclinação da EMA20 como variação percentual nas últimas 5 barras.
    
    Usa o close das barras como proxy para a EMA histórica (simplificação
    aceitável porque a EMA20 segue o preço de perto).
    
    Retorna: valor positivo = tendência de alta, negativo = baixa, ~0 = flat
    """
    if len(bars) < 5 or current_ema <= 0:
        return 0.0
    
    # Proxy: média dos closes das barras [-10:-5] vs [-5:]
    # Isso dá uma estimativa de onde a EMA estava 5 barras atrás
    if len(bars) >= 10:
        old_avg = sum(b.close for b in bars[-10:-5]) / 5
        new_avg = sum(b.close for b in bars[-5:]) / 5
    else:
        old_avg = bars[0].close
        new_avg = bars[-1].close
    
    if old_avg <= 0:
        return 0.0
    
    # Variação percentual normalizada
    slope = (new_avg - old_avg) / old_avg
    return slope


def _count_regime_persistence(bars: List[Bar], atr: float, regime_type: str) -> int:
    """
    Conta quantas barras o regime atual persiste (olhando para trás).
    
    Simplificação: conta barras consecutivas onde o close está dentro
    do range esperado para o regime.
    """
    if len(bars) < 2 or atr <= 0:
        return 0
    
    count = 0
    
    if regime_type == 'consolidation':
        # Para TR: contar barras onde o close fica dentro de 1.5×ATR do centro
        center = (bars[-1].high + bars[-1].low) / 2
        threshold = 1.5 * atr
        
        for b in reversed(bars):
            if abs(b.close - center) <= threshold:
                count += 1
            else:
                break
    
    elif regime_type == 'trend':
        # Para tendência: contar barras onde o close mantém a direção
        # (cada barra fecha acima/abaixo da anterior)
        direction = 1 if bars[-1].close > bars[-2].close else -1
        
        for i in range(len(bars) - 1, 0, -1):
            if direction == 1 and bars[i].close >= bars[i-1].close - atr * 0.5:
                count += 1
            elif direction == -1 and bars[i].close <= bars[i-1].close + atr * 0.5:
                count += 1
            else:
                break
    
    return count


# ============================================================
# FUNÇÕES DE CONVENIÊNCIA
# ============================================================

def is_trend(regime_result: RegimeResult) -> bool:
    """Retorna True se o regime é tendência (bull ou bear)."""
    return regime_result.regime in (MarketRegime.TREND_BULL, MarketRegime.TREND_BEAR)


def is_consolidation(regime_result: RegimeResult) -> bool:
    """Retorna True se o regime é consolidação."""
    return regime_result.regime == MarketRegime.CONSOLIDATION


def is_transition(regime_result: RegimeResult) -> bool:
    """Retorna True se o regime é transição (indefinido)."""
    return regime_result.regime == MarketRegime.TRANSITION


def can_trade_trend_strategy(regime_result: RegimeResult, min_confidence: float = 0.5) -> bool:
    """
    Verifica se uma estratégia de tendência pode operar.
    
    [FONTE]: CI_SM1_A_CLASSICA.md — SM1.1/1.2 só operam em regime de tendência
    """
    return is_trend(regime_result) and regime_result.confidence >= min_confidence


def can_trade_range_strategy(regime_result: RegimeResult, min_confidence: float = 0.5) -> bool:
    """
    Verifica se uma estratégia de consolidação pode operar.
    
    [FONTE]: CI_SM1_A_CLASSICA.md — SM1.3/1.4 só operam em regime de consolidação
    """
    return is_consolidation(regime_result) and regime_result.confidence >= min_confidence


def is_invalid(regime_result: RegimeResult) -> bool:
    """Retorna True se o regime é inválido (VETO TOTAL — nenhuma instância opera)."""
    return regime_result.regime == MarketRegime.INVALID


# ============================================================
# DETECÇÃO DE REGIME INVÁLIDO
# ============================================================

def _is_regime_invalid(bars: List[Bar], atr: float) -> bool:
    """
    Detecta regime inválido: spike violento contínuo OU micro consolidação.
    
    [FONTE]: CI_SM1_A_CLASSICA.md — "regime_invalido = is_continuous_violent_spike()
    OR is_micro_consolidation()"
    
    Spike violento contínuo:
    - 3+ barras consecutivas com range > 3×ATR (mercado em pânico/euforia)
    - Indica payroll, circuit breaker, flash crash
    - Nenhuma estratégia funciona nesse ambiente
    
    Micro consolidação:
    - 10+ barras consecutivas com range < 0.3×ATR (mercado morto)
    - Indica pré-feriado, horário morto, sem liquidez
    - Custos operacionais superam qualquer edge
    
    Args:
        bars: Últimas N barras
        atr: ATR atual
    
    Returns:
        True se o regime é inválido (VETO TOTAL)
    """
    if len(bars) < 3 or atr <= 0:
        return False
    
    # --- Spike Violento Contínuo ---
    # 3+ barras consecutivas com range > 3×ATR
    spike_count = 0
    for b in reversed(bars[-10:]):  # Olhar últimas 10 barras
        if b.range_size > 3.0 * atr:
            spike_count += 1
        else:
            break  # Interrompe na primeira barra normal
    
    if spike_count >= 3:
        return True
    
    # --- Micro Consolidação ---
    # 10+ barras consecutivas com range < 0.3×ATR
    micro_count = 0
    for b in reversed(bars[-15:]):  # Olhar últimas 15 barras
        if b.range_size < 0.3 * atr:
            micro_count += 1
        else:
            break  # Interrompe na primeira barra com range normal
    
    if micro_count >= 10:
        return True
    
    return False
