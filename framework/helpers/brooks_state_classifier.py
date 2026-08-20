"""
helpers/brooks_state_classifier.py
===================================
Classificador de Estados de Mercado baseado no Al Brooks (V4).

Implementa os 7 estados do ciclo de mercado conforme os Contratos de Interface
(SM6 a SM12) e validado visualmente em dias reais.

PRINCÍPIO FUNDAMENTAL DO AL BROOKS:
A EMA20 é o eixo central. O estado do mercado é definido pela RELAÇÃO DO PREÇO
COM A EMA20.

ESTADOS (7):
1. SPIKE: 1-5 barras de tendência forte consecutivas, corpo >= 65% do range
2. TIGHT_CHANNEL: Preço de UM LADO da EMA20 por 10+ barras, EMA inclinada
3. BROAD_CHANNEL: Cruza EMA20 frequentemente, pullbacks profundos, com direção
4. TTR: EMA20 flat + overlap quase total + barras pequenas (arame farpado)
5. BROAD_TR: Range > 2.5x ATR + swings claros + EMA20 flat
6. PULLBACK: Contexto de tendência + retração local contra tendência
7. EXAUSTAO: Barra gigante tardia (após tendência longa)

FALLBACK: TRANSICAO (momento genuíno de incerteza)

[FONTE]: CI_SM6_PULLBACK_TREND.md, CI_SM7_MOMENTUM_BREAKOUT.md,
         CI_SM8_RANGE_FADER.md, CI_SM9_BREAKOUT_MODE.md,
         CI_SM10_MTR.md, CI_SM12_SPIKE_CHANNEL.md

Design: Funções puras, sem estado, sem side effects.
Validado: Etapa 9, Classificador V4, 18 meses de dados (Jul/2023 a Dez/2024).
"""

import numpy as np
from typing import List
from enum import Enum

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from core.models import Bar, Indicators, Asset


# ============================================================
# ENUMS
# ============================================================

class BrooksState(Enum):
    """Estados de mercado segundo Al Brooks."""
    SPIKE = "SPIKE"
    TIGHT_CHANNEL = "TIGHT_CHANNEL"
    PULLBACK = "PULLBACK"
    BROAD_CHANNEL = "BROAD_CHANNEL"
    BROAD_TR = "BROAD_TR"
    TTR = "TTR"
    EXAUSTAO = "EXAUSTAO"
    TRANSICAO = "TRANSICAO"


# ============================================================
# CLASSIFICADOR PRINCIPAL
# ============================================================

def classify_brooks_state(bars: List[Bar], indicators: Indicators, asset: Asset) -> BrooksState:
    """
    Classifica o estado de mercado atual segundo Al Brooks.
    
    Usa as últimas N barras do buffer e os indicadores calculados pelo DataEngine.
    
    Args:
        bars: Buffer de barras (mínimo 25 barras para classificação confiável)
        indicators: Indicadores da barra atual (ATR14, EMA20)
        asset: Asset.WIN ou Asset.WDO (thresholds diferentes)
    
    Returns:
        BrooksState indicando o estado atual do mercado.
    """
    if len(bars) < 25:
        return BrooksState.TRANSICAO
    
    # Extrair arrays numpy para cálculos eficientes
    n = len(bars)
    highs = np.array([b.high for b in bars])
    lows = np.array([b.low for b in bars])
    opens = np.array([b.open for b in bars])
    closes = np.array([b.close for b in bars])
    
    # EMA20 calculada sobre o buffer
    ema20 = _compute_ema(closes, period=20)
    
    # ATR14 do indicador atual
    current_atr = indicators.atr_14
    if current_atr <= 0:
        return BrooksState.TRANSICAO
    
    idx = n - 1  # Última barra
    
    # Parâmetros por ativo
    if asset == Asset.WIN:
        spike_body_pct = 0.65
        ema_side_min_bars = 10
    else:  # WDO
        spike_body_pct = 0.60
        ema_side_min_bars = 10
    
    # ============================================================
    # MÉTRICAS BASEADAS NA EMA20 (O EIXO CENTRAL DO BROOKS)
    # ============================================================
    
    current_ema = ema20[idx]
    current_close = closes[idx]
    
    # --- Barras consecutivas de um lado da EMA20 ---
    bars_same_side_ema = 0
    current_side = 'above' if current_close > current_ema else 'below'
    for j in range(idx, -1, -1):
        if current_side == 'above' and closes[j] > ema20[j]:
            bars_same_side_ema += 1
        elif current_side == 'below' and closes[j] < ema20[j]:
            bars_same_side_ema += 1
        else:
            break
    
    # --- Cruzamentos da EMA20 nas últimas 20 barras ---
    ema_crossings_20 = 0
    start_20 = max(1, idx - 19)
    for j in range(start_20, idx + 1):
        prev_above = closes[j-1] > ema20[j-1]
        curr_above = closes[j] > ema20[j]
        if prev_above != curr_above:
            ema_crossings_20 += 1
    
    # --- Slope da EMA20 (normalizado pelo ATR) ---
    ema_slope = (ema20[idx] - ema20[max(0, idx - 10)]) / current_atr
    abs_ema_slope = abs(ema_slope)
    
    # --- Barras de tendência consecutivas no final (últimas 5 barras) ---
    consecutive_trend = 0
    last_dir = 0
    for j in range(idx, max(idx - 5, -1), -1):
        r = highs[j] - lows[j]
        if r <= 0:
            break
        body = abs(closes[j] - opens[j])
        if body / r >= spike_body_pct:
            d = 1 if closes[j] > opens[j] else -1
            if last_dir == 0:
                last_dir = d
                consecutive_trend = 1
            elif d == last_dir:
                consecutive_trend += 1
            else:
                break
        else:
            break
    
    # --- Soma dos corpos das últimas 5 barras (para SPIKE) ---
    spike_window = min(5, idx)
    spike_highs = highs[idx - spike_window:idx + 1]
    spike_lows = lows[idx - spike_window:idx + 1]
    spike_opens = opens[idx - spike_window:idx + 1]
    spike_closes = closes[idx - spike_window:idx + 1]
    spike_total_range = spike_highs.max() - spike_lows.min()
    spike_sum_bodies = np.sum(np.abs(spike_closes - spike_opens))
    
    # --- Overlap nas últimas 10 barras ---
    overlap_count_10 = 0
    window_10 = min(10, idx)
    for j in range(idx - window_10 + 1, idx + 1):
        if j < 1:
            continue
        ov_high = min(highs[j-1], highs[j])
        ov_low = max(lows[j-1], lows[j])
        overlap = max(0, ov_high - ov_low)
        r1 = highs[j-1] - lows[j-1]
        r2 = highs[j] - lows[j]
        min_r = min(r1, r2)
        if min_r > 0 and overlap / min_r >= 0.50:
            overlap_count_10 += 1
    overlap_pct_10 = overlap_count_10 / max(1, window_10 - 1)
    
    # --- Range total das últimas 20 barras ---
    window_20_start = max(0, idx - 19)
    range_20 = highs[window_20_start:idx+1].max() - lows[window_20_start:idx+1].min()
    range_20_atr = range_20 / current_atr
    
    # --- Contexto (slope das últimas 25 barras) ---
    ctx_start = max(0, idx - 24)
    ctx_closes = closes[ctx_start:idx+1]
    ctx_highs = highs[ctx_start:idx+1]
    ctx_lows = lows[ctx_start:idx+1]
    
    context_slope = 0.0
    if len(ctx_closes) >= 10:
        third = max(2, len(ctx_closes) // 3)
        ctx_avg_start = ctx_closes[:third].mean()
        ctx_avg_end = ctx_closes[-third:].mean()
        context_slope = (ctx_avg_end - ctx_avg_start) / current_atr
    
    # --- Pullback depth ---
    pullback_depth = 0.0
    if abs(context_slope) > 0.3:
        if context_slope > 0:
            swing_high = ctx_highs.max()
            total_range = swing_high - ctx_lows.min()
            pullback_depth = (swing_high - closes[idx]) / max(1, total_range)
        else:
            swing_low = ctx_lows.min()
            total_range = ctx_highs.max() - swing_low
            pullback_depth = (closes[idx] - swing_low) / max(1, total_range)
    
    # --- TTR: Overlap estrito nas últimas 5 barras ---
    overlap_count_5_strict = 0
    for j in range(max(1, idx - 4), idx + 1):
        ov_high = min(highs[j-1], highs[j])
        ov_low = max(lows[j-1], lows[j])
        overlap_val = max(0, ov_high - ov_low)
        r1 = highs[j-1] - lows[j-1]
        r2 = highs[j] - lows[j]
        min_r = min(r1, r2)
        if min_r > 0 and overlap_val / min_r >= 0.75:
            overlap_count_5_strict += 1
    overlap_pct_5_strict = overlap_count_5_strict / max(1, min(4, idx))
    
    # --- TTR: Range das últimas 5 barras ---
    w5_start = max(0, idx - 4)
    range_5_atr = (highs[w5_start:idx+1].max() - lows[w5_start:idx+1].min()) / current_atr
    
    # --- TTR: Corpo médio das últimas 5 barras ---
    bodies_5 = np.abs(closes[w5_start:idx+1] - opens[w5_start:idx+1])
    ranges_5 = highs[w5_start:idx+1] - lows[w5_start:idx+1]
    valid_mask_5 = ranges_5 > 0
    avg_body_ratio_5 = (bodies_5[valid_mask_5] / ranges_5[valid_mask_5]).mean() if valid_mask_5.sum() > 0 else 0.5
    
    # ============================================================
    # CLASSIFICAÇÃO HIERÁRQUICA (PRIORIDADE DO BROOKS)
    # ============================================================
    
    # === 1. SPIKE ===
    # Brooks: 1-5 barras de tendência forte, soma dos corpos >= 65% do range
    if (consecutive_trend >= 2 and 
        spike_total_range > 0 and
        spike_sum_bodies / spike_total_range >= 0.65 and
        bars_same_side_ema >= consecutive_trend):
        return BrooksState.SPIKE
    
    # === 2. TTR (Arame Farpado) ===
    # EMA flat + overlap quase total em 5 barras + corpos pequenos + range curto
    if (abs_ema_slope < 0.5 and
        overlap_pct_5_strict >= 0.60 and
        range_5_atr < 1.8 and
        avg_body_ratio_5 < 0.50):
        return BrooksState.TTR
    
    # === 3. TIGHT CHANNEL ===
    # 10+ barras de um lado da EMA20 + EMA inclinada + não é overlap total
    if (bars_same_side_ema >= ema_side_min_bars and
        abs_ema_slope >= 0.2 and
        overlap_pct_10 < 0.95):
        return BrooksState.TIGHT_CHANNEL
    
    # === 4. PULLBACK ===
    # Contexto de tendência + retração local
    if (abs(context_slope) >= 0.8 and
        pullback_depth >= 0.25 and
        pullback_depth <= 0.70 and
        ema_crossings_20 <= 3):
        return BrooksState.PULLBACK
    
    # === 5. BROAD CHANNEL ===
    # Cruza EMA20 frequentemente, pullbacks profundos, com direção
    if (ema_crossings_20 >= 2 and
        ema_crossings_20 <= 5 and
        abs_ema_slope >= 0.2 and
        abs(context_slope) >= 0.5):
        return BrooksState.BROAD_CHANNEL
    
    # === 6. BROAD TR ===
    # Range grande + swings claros + EMA20 flat + sem direção
    if (abs_ema_slope < 0.3 and
        range_20_atr >= 2.5 and
        ema_crossings_20 >= 3):
        return BrooksState.BROAD_TR
    
    # === 7. EXAUSTÃO ===
    # Barra gigante tardia (após tendência longa de 20+ barras)
    if (bars_same_side_ema >= 20 and consecutive_trend >= 1):
        last_bar_range = highs[idx] - lows[idx]
        max_range_20 = (highs[window_20_start:idx] - lows[window_20_start:idx]).max() if idx > window_20_start else 0
        if max_range_20 > 0 and last_bar_range > max_range_20 * 0.9:
            return BrooksState.EXAUSTAO
    
    # === FALLBACK: TRANSIÇÃO ===
    return BrooksState.TRANSICAO


# ============================================================
# MATRIZ DE PERMISSÃO
# ============================================================

# Dicionário: instance_id -> set de estados PERMITIDOS
# Baseado na análise de 2.610 trades em 18 meses (Jul/2023 a Dez/2024)
# Critério: PnL > 0 com amostra >= 5 trades naquele estado

PERMISSION_MATRIX = {
    # SM1 — A Clássica
    'SM1_1_CLASSICA_TREND_WIN': {BrooksState.SPIKE, BrooksState.PULLBACK},
    'SM1_2_CLASSICA_TREND_WDO': {BrooksState.SPIKE, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.BROAD_TR, BrooksState.TRANSICAO},
    
    # SM2 — Trade da Bunda
    'SM2_1_TDB_TREND_WIN': {BrooksState.BROAD_TR},
    'SM2_2_TDB_TREND_WDO': {BrooksState.BROAD_TR},
    
    # SM3 — Momentum
    'SM3_2_MOMENTUM_VOLTADINHA_WDO': {BrooksState.SPIKE},
    
    # SM5 — Segunda Barra (robusta em todos os contextos)
    'SM5_1_SEGUNDA_BARRA_WIN': {BrooksState.SPIKE, BrooksState.TTR, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.BROAD_CHANNEL, BrooksState.BROAD_TR, BrooksState.TRANSICAO},
    'SM5_2_SEGUNDA_BARRA_WDO': {BrooksState.SPIKE, BrooksState.TTR, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.BROAD_CHANNEL, BrooksState.BROAD_TR, BrooksState.TRANSICAO},
    
    # SM6 — Pullback Trend
    'SM6_1_PULLBACK_TREND_WIN': {BrooksState.SPIKE},
    
    # SM7 — Momentum Breakout
    'SM7_1_MOMENTUM_BREAKOUT_WIN': {BrooksState.SPIKE, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.TRANSICAO},
    
    # SM8 — Range Fader
    'SM8_1_RANGE_FADER_WDO': {BrooksState.TTR, BrooksState.BROAD_CHANNEL, BrooksState.BROAD_TR, BrooksState.TRANSICAO},
    
    # SM9 — Breakout Mode
    'SM9_1_BREAKOUT_MODE_WIN': {BrooksState.SPIKE, BrooksState.PULLBACK},
    'SM9_2_BREAKOUT_MODE_WDO': {BrooksState.SPIKE, BrooksState.PULLBACK},
    
    # SM10 — MTR
    'SM10_1_MTR_WIN': {BrooksState.SPIKE, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.BROAD_TR},
    
    # SM11 — Wedge
    'SM11_1_WEDGE_WIN': {BrooksState.SPIKE, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.BROAD_TR, BrooksState.TRANSICAO},
    
    # SM12 — Spike & Channel (múltiplas instâncias)
    'SM12_1_TFO_WIN': {BrooksState.SPIKE, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK},
    'SM12_1_TFO_WDO': {BrooksState.SPIKE, BrooksState.TTR, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.BROAD_CHANNEL, BrooksState.BROAD_TR, BrooksState.TRANSICAO},
    'SM12_2_MC_WIN': {BrooksState.SPIKE, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.TRANSICAO},
    'SM12_3_SC_WIN': {BrooksState.SPIKE, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.TRANSICAO},
    'SM12_3_SC_WDO': {BrooksState.SPIKE, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.BROAD_TR, BrooksState.TRANSICAO},
    'SM12_4_DL_WDO': {BrooksState.SPIKE, BrooksState.TIGHT_CHANNEL},
    'SM12_6_RO_WIN': {BrooksState.SPIKE, BrooksState.TIGHT_CHANNEL, BrooksState.PULLBACK, BrooksState.TRANSICAO},
}


def is_permitted(instance_id: str, state: BrooksState) -> bool:
    """
    Verifica se uma instância tem permissão para operar no estado atual.
    
    Se a instância não está na matriz, PERMITE por padrão (fail-open).
    Isso garante que novas instâncias não sejam bloqueadas acidentalmente.
    
    Args:
        instance_id: ID da instância (ex: 'SM5_1_SEGUNDA_BARRA_WIN')
        state: Estado atual do mercado segundo o classificador Brooks V4
    
    Returns:
        True se a instância pode operar neste estado, False se deve ser vetada.
    """
    permitted_states = PERMISSION_MATRIX.get(instance_id)
    
    if permitted_states is None:
        # Instância não mapeada — permite por segurança (fail-open)
        return True
    
    return state in permitted_states


# ============================================================
# AUXILIARES
# ============================================================

def _compute_ema(closes: np.ndarray, period: int = 20) -> np.ndarray:
    """Calcula EMA com numpy (rápido)."""
    ema = np.zeros_like(closes, dtype=float)
    k = 2.0 / (period + 1)
    ema[0] = closes[0]
    for i in range(1, len(closes)):
        ema[i] = closes[i] * k + ema[i-1] * (1 - k)
    return ema
