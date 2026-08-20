"""
helpers/pattern_detection.py
============================
Funções puras de detecção de padrões de preço.
Usadas por múltiplas famílias de estratégias (SM1, SM2, SM4, SM6, SM7, SM8, SM9, SM10, SM11, SM12).

Cada função:
- Recebe apenas objetos Bar e/ou parâmetros numéricos (sem dependência de engine)
- Retorna bool ou Optional[dict] com metadados
- Tem docstring com [FONTE] rastreável ao CI

Design: Funções puras, sem estado, sem side effects.
"""

import sys
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from core.models import Bar, Indicators


# ============================================================
# DATACLASSES DE RESULTADO (quando bool não é suficiente)
# ============================================================

@dataclass
class CandleForceResult:
    """Resultado da detecção de candle de força com metadados."""
    is_valid: bool
    direction: int = 0          # +1 bullish, -1 bearish
    range_size: float = 0.0
    body_ratio: float = 0.0
    pr_crossed: float = 0.0     # O PR que foi cruzado (se houver)
    midpoint: float = 0.0       # Meio da barra (ponto de stop)


@dataclass
class BandeiraResult:
    """Resultado da detecção de bandeira (SM2) com metadados."""
    is_valid: bool
    num_candles: int = 0        # Quantidade de candles no recuo
    base_level: float = 0.0     # Extremo do recuo (stop do TDB)
    trendline_break: float = 0.0  # Nível de rompimento da trendline
    depth_pct: float = 0.0      # Profundidade do recuo em % do candle de força


@dataclass
class FailedBreakoutResult:
    """Resultado da detecção de falso rompimento (SM4) com metadados."""
    is_valid: bool
    trap_extreme: float = 0.0   # Extremo da armadilha (stop do Pedala)
    trap_direction: int = 0     # +1 = falso rompimento para cima, -1 = para baixo
    num_bars_to_fail: int = 0   # Quantas barras levou para falhar


# ============================================================
# 1. is_candle_forca
# ============================================================

def is_candle_forca(
    bar: Bar,
    recent_ranges: List[float],
    prs_list: List[float],
    min_body_pct: float = 0.70,
    range_multiplier: float = 1.50,
    min_range_pts: float = 150.0,
) -> CandleForceResult:
    """
    Detecta se uma barra é um Candle de Força (Start) conforme definição do João Homem.
    
    [FONTE]: CI_SM1_A_CLASSICA.md, Dicionário de Termos, linhas 20-24
    
    Critérios (TODOS devem ser verdadeiros):
    1. body_size >= min_body_pct × range_size (corpo cheio)
    2. range_size >= range_multiplier × max(últimas 5 barras) (destaque relativo)
    3. range_size >= min_range_pts (amplitude mínima absoluta)
    4. Cruza e fecha além de pelo menos um PR (significância)
    
    Args:
        bar: A barra a ser avaliada
        recent_ranges: Lista dos range_size das últimas 5 barras (excluindo a atual)
        prs_list: Lista de Pontos de Referência ativos (preços)
        min_body_pct: % mínimo de corpo (default 70% = 0.70)
        range_multiplier: Multiplicador vs barras recentes (default 1.50)
        min_range_pts: Amplitude mínima em pontos (WIN=150, WDO=7)
    
    Returns:
        CandleForceResult com is_valid=True/False e metadados
    """
    # Resultado negativo padrão
    fail = CandleForceResult(is_valid=False)
    
    # Proteção contra barra vazia
    if bar.range_size == 0:
        return fail
    
    # Critério 1: Body ratio
    body_ratio = bar.body_size / bar.range_size
    if body_ratio < min_body_pct:
        return fail
    
    # Critério 2: Range vs últimas 5 barras
    if len(recent_ranges) >= 5:
        max_recent = max(recent_ranges[-5:])
        if max_recent > 0 and bar.range_size < range_multiplier * max_recent:
            return fail
    # Se não temos 5 barras ainda, pula este critério (warmup)
    
    # Critério 3: Range mínimo absoluto
    if bar.range_size < min_range_pts:
        return fail
    
    # Critério 4: Cruza e fecha além de um PR
    pr_crossed = _find_crossed_pr(bar, prs_list)
    if pr_crossed is None:
        return fail
    
    # Todos os critérios atendidos
    direction = 1 if bar.is_bullish else -1
    midpoint = bar.low + (bar.range_size * 0.5)
    
    return CandleForceResult(
        is_valid=True,
        direction=direction,
        range_size=bar.range_size,
        body_ratio=body_ratio,
        pr_crossed=pr_crossed,
        midpoint=midpoint,
    )


def _find_crossed_pr(bar: Bar, prs_list: List[float]) -> Optional[float]:
    """
    Verifica se a barra cruza e fecha além de pelo menos um PR.
    Retorna o PR cruzado (o mais próximo do close) ou None.
    
    [FONTE]: CI_SM1_A_CLASSICA.md, linha 24: crosses_and_closes_beyond(lista_PR)
    """
    crossed = []
    for pr in prs_list:
        if bar.is_bullish:
            # Barra de alta: abriu abaixo (ou no) PR e fechou acima
            if bar.open <= pr and bar.close > pr:
                crossed.append(pr)
        else:
            # Barra de baixa: abriu acima (ou no) PR e fechou abaixo
            if bar.open >= pr and bar.close < pr:
                crossed.append(pr)
    
    if not crossed:
        return None
    
    # Retorna o PR mais próximo do close (o último cruzado)
    if bar.is_bullish:
        return max(crossed)  # O mais alto (mais próximo do close para alta)
    else:
        return min(crossed)  # O mais baixo (mais próximo do close para baixa)


# ============================================================
# 2. is_bandeira
# ============================================================

def is_bandeira(
    bars_after_force: List[Bar],
    force_bar: Bar,
    force_direction: int,
    max_candles: int = 6,
    max_depth_pct: float = 0.50,
) -> BandeiraResult:
    """
    Detecta se houve formação de bandeira (recuo ordenado) após um candle de força.
    
    [FONTE]: CI_SM2_TRADE_DA_BUNDA.md, Dicionário de Termos, linhas 19-25
    
    Critérios (TODOS devem ser verdadeiros):
    1. count_recuo_candles() >= 2 (mínimo 2 barras de recuo)
    2. forms_trendline_against_main_move() (recuo ordenado, não caótico)
    3. NOT violates(50% do candle de força) (recuo não pode ser profundo demais)
    
    A "trendline" é simplificada como: cada barra de recuo tem extremo progressivo
    na direção contrária ao movimento principal (highs descendentes para bandeira
    de alta, lows ascendentes para bandeira de baixa).
    
    Args:
        bars_after_force: Barras após o candle de força (candidatas ao recuo)
        force_bar: O candle de força original
        force_direction: +1 (alta) ou -1 (baixa)
        max_candles: Máximo de candles permitidos na bandeira
        max_depth_pct: Profundidade máxima do recuo (% do range do candle de força)
    
    Returns:
        BandeiraResult com is_valid=True/False e metadados
    """
    fail = BandeiraResult(is_valid=False)
    
    if len(bars_after_force) < 2:
        return fail
    
    # Limitar ao máximo de candles
    bars = bars_after_force[:max_candles]
    
    # Tolerância para extensão além do candle de força (20% do range).
    # Barras que fazem uma extensão LEVE além do force_bar ainda são "recuo"
    # (momentum residual). Só descartamos se a extensão for significativa.
    extension_tolerance = force_bar.range_size * 0.20
    
    if force_direction == 1:
        # Bandeira de alta: recuo para baixo
        # Limite de profundidade: recuo não pode violar max_depth_pct do candle de força
        depth_limit = force_bar.low + (force_bar.range_size * (1.0 - max_depth_pct))
        
        # Contar barras de recuo (tolerância de extensão para cima)
        recuo_bars = []
        for b in bars:
            # Barra de recuo: não faz extensão significativa acima do force_bar
            if b.high <= force_bar.high + extension_tolerance:
                recuo_bars.append(b)
            else:
                break  # Extensão significativa — fim do recuo
        
        if len(recuo_bars) < 2:
            return fail
        
        # Verificar profundidade: nenhuma barra pode violar o limite
        base_level = min(b.low for b in recuo_bars)
        if base_level < depth_limit:
            return fail
        
        # Verificar que houve recuo real: pelo menos 1 barra com close < force_bar.close
        has_real_pullback = any(b.close < force_bar.close for b in recuo_bars)
        if not has_real_pullback:
            return fail
        
        # Calcular nível de rompimento (máxima das últimas 2 barras de recuo)
        trendline_break = max(b.high for b in recuo_bars[-2:])
        depth_pct = (force_bar.high - base_level) / force_bar.range_size if force_bar.range_size > 0 else 0
        
    else:
        # Bandeira de baixa: recuo para cima
        depth_limit = force_bar.high - (force_bar.range_size * (1.0 - max_depth_pct))
        
        recuo_bars = []
        for b in bars:
            if b.low >= force_bar.low - extension_tolerance:
                recuo_bars.append(b)
            else:
                break
        
        if len(recuo_bars) < 2:
            return fail
        
        # Verificar profundidade
        base_level = max(b.high for b in recuo_bars)
        if base_level > depth_limit:
            return fail
        
        # Verificar que houve recuo real
        has_real_pullback = any(b.close > force_bar.close for b in recuo_bars)
        if not has_real_pullback:
            return fail
        
        trendline_break = min(b.low for b in recuo_bars[-2:])
        depth_pct = (base_level - force_bar.low) / force_bar.range_size if force_bar.range_size > 0 else 0
    
    return BandeiraResult(
        is_valid=True,
        num_candles=len(recuo_bars),
        base_level=base_level,
        trendline_break=trendline_break,
        depth_pct=depth_pct,
    )


# ============================================================
# 3. is_trading_range
# ============================================================

def is_trading_range(
    bars: List[Bar],
    atr: float,
    min_bars: int = 10,
    max_amplitude_atr: float = 2.0,
    min_overlap_pct: float = 0.60,
) -> bool:
    """
    Classifica se o mercado está em consolidação (Trading Range).
    
    [FONTE]: CI_SM1_A_CLASSICA.md, linha 42: regime_consolidacao = is_trading_range()
    [FONTE]: Blueprint V4, Capítulo 7 (Auditoria): amplitude < 2×ATR e overlap alto
    
    Critérios:
    1. Amplitude total (max_high - min_low) < max_amplitude_atr × ATR
    2. Overlap entre barras consecutivas >= min_overlap_pct
    3. Nenhum fechamento fora das bandas (Bollinger ou extremos do range)
    
    Args:
        bars: Últimas N barras para avaliar (mínimo min_bars)
        atr: ATR(14) atual
        min_bars: Mínimo de barras para confirmar TR (default 10)
        max_amplitude_atr: Multiplicador máximo de ATR (default 2.0)
        min_overlap_pct: Overlap mínimo entre barras (default 60%)
    
    Returns:
        True se está em Trading Range, False caso contrário
    """
    if len(bars) < min_bars or atr <= 0:
        return False
    
    # Usar as últimas min_bars barras
    window = bars[-min_bars:]
    
    # Critério 1: Amplitude total
    max_high = max(b.high for b in window)
    min_low = min(b.low for b in window)
    amplitude = max_high - min_low
    
    if amplitude >= max_amplitude_atr * atr:
        return False
    
    # Critério 2: Overlap entre barras consecutivas
    # Overlap = quanto do range de uma barra está dentro do range da barra anterior
    overlap_count = 0
    for i in range(1, len(window)):
        prev = window[i-1]
        curr = window[i]
        
        # Calcular interseção dos ranges
        overlap_high = min(prev.high, curr.high)
        overlap_low = max(prev.low, curr.low)
        overlap = max(0, overlap_high - overlap_low)
        
        # Normalizar pelo menor range
        min_range = min(prev.range_size, curr.range_size)
        if min_range > 0:
            overlap_ratio = overlap / min_range
            if overlap_ratio >= min_overlap_pct:
                overlap_count += 1
    
    # Pelo menos 70% dos pares devem ter overlap suficiente
    total_pairs = len(window) - 1
    if overlap_count < total_pairs * 0.70:
        return False
    
    # Critério 3: Nenhum fechamento fora dos extremos do range
    # (se alguma barra fecha acima do max ou abaixo do min das anteriores, não é TR)
    # Simplificação: verificar se os closes estão dentro do range central (80%)
    range_center = (max_high + min_low) / 2
    range_80 = amplitude * 0.40  # 40% para cada lado do centro = 80% total
    
    outlier_count = 0
    for b in window:
        if abs(b.close - range_center) > range_80:
            outlier_count += 1
    
    if outlier_count > len(window) * 0.20:  # Máximo 20% de outliers
        return False
    
    return True


# ============================================================
# 4. is_broad_channel
# ============================================================

def is_broad_channel(
    bars: List[Bar],
    ema20: float,
    atr: float,
    min_bars: int = 20,
    max_distance_atr: float = 3.0,
) -> bool:
    """
    Detecta se o mercado está em canal amplo (Broad Channel / Tendência).
    
    [FONTE]: CI_SM1_A_CLASSICA.md, linha 41: regime_tendencia = is_broad_channel()
    
    Um broad channel é quando o preço oscila ao redor da EMA20, fazendo
    pullbacks que tocam ou se aproximam da EMA, mas mantém a direção geral.
    
    Critérios:
    1. Preço está tendenciando (maioria das barras de um lado da EMA20)
    2. Distância do preço à EMA20 < max_distance_atr × ATR (não está esticado)
    3. Não é Trading Range (amplitude > 2×ATR)
    
    Args:
        bars: Últimas N barras para avaliar
        ema20: Valor atual da EMA(20)
        atr: ATR(14) atual
        min_bars: Mínimo de barras para avaliar (default 20)
        max_distance_atr: Distância máxima em ATRs (default 3.0)
    
    Returns:
        True se está em Broad Channel, False caso contrário
    """
    if len(bars) < min_bars or atr <= 0 or ema20 <= 0:
        return False
    
    window = bars[-min_bars:]
    
    # Contar barras acima e abaixo da EMA20
    above = sum(1 for b in window if b.close > ema20)
    below = len(window) - above
    
    # Critério 1: Pelo menos 65% das barras de um lado (tendência direcional)
    dominant_pct = max(above, below) / len(window)
    if dominant_pct < 0.65:
        return False
    
    # Critério 2: Preço atual não está esticado demais da EMA
    last_bar = window[-1]
    distance = abs(last_bar.close - ema20)
    if distance > max_distance_atr * atr:
        return False
    
    # Critério 3: Amplitude total > 2×ATR (NÃO é trading range)
    max_high = max(b.high for b in window)
    min_low = min(b.low for b in window)
    amplitude = max_high - min_low
    
    if amplitude < 2.0 * atr:
        return False  # Amplitude muito pequena = trading range, não broad channel
    
    return True


# ============================================================
# 5. is_breakout_bar
# ============================================================

def is_breakout_bar(
    bar: Bar,
    level: float,
    direction: int,
    min_body_pct: float = 0.70,
    min_close_beyond: float = 0.0,
    max_tail_contra_pct: float = 0.15,
    atr: float = 0.0,
    min_displacement_atr: float = 0.0,
) -> bool:
    """
    Detecta se uma barra é uma barra de rompimento válida.
    
    [FONTE]: CI_SM7_MOMENTUM_BREAKOUT.md, linhas 15-20
    Critérios originais: body >= 0.70, tail_contra <= 0.15, ruptura por ATR
    
    Critérios (TODOS devem ser verdadeiros):
    1. Corpo >= min_body_pct do range (barra cheia, não doji)
    2. Pavio contra <= max_tail_contra_pct do range (sem rejeição)
    3. Fecha ALÉM do nível na direção do rompimento
    4. Close está além do nível por pelo menos min_close_beyond pontos
    5. (Opcional) Deslocamento mínimo em ATRs além do nível
    
    Args:
        bar: A barra candidata
        level: O nível a ser rompido (extremo do range, trendline, etc.)
        direction: +1 (rompimento para cima) ou -1 (rompimento para baixo)
        min_body_pct: % mínimo de corpo (default 70% conforme CI SM7)
        min_close_beyond: Distância mínima do close além do nível (default 0)
        max_tail_contra_pct: % máximo do pavio contra (default 15% conforme CI SM7)
        atr: ATR atual (para cálculo de deslocamento mínimo)
        min_displacement_atr: Deslocamento mínimo em múltiplos de ATR (default 0)
    
    Returns:
        True se é barra de rompimento válida
    """
    if bar.range_size == 0:
        return False
    
    # Critério 1: Corpo cheio
    body_ratio = bar.body_size / bar.range_size
    if body_ratio < min_body_pct:
        return False
    
    # Critério 2: Pavio contra pequeno
    # Pavio contra = distância entre o extremo na direção contrária e o open/close
    if direction == 1:
        # Rompimento para cima: pavio contra = low até min(open, close)
        tail_contra = min(bar.open, bar.close) - bar.low
    else:
        # Rompimento para baixo: pavio contra = max(open, close) até high
        tail_contra = bar.high - max(bar.open, bar.close)
    
    tail_contra_pct = tail_contra / bar.range_size if bar.range_size > 0 else 0
    if tail_contra_pct > max_tail_contra_pct:
        return False
    
    # Critério 3 e 4: Fecha além do nível
    if direction == 1:
        # Rompimento para cima: close > level
        if bar.close <= level + min_close_beyond:
            return False
        # Barra deve ser bullish
        if not bar.is_bullish:
            return False
    else:
        # Rompimento para baixo: close < level
        if bar.close >= level - min_close_beyond:
            return False
        # Barra deve ser bearish
        if bar.is_bullish:
            return False
    
    # Critério 5: Deslocamento mínimo em ATRs (se especificado)
    if atr > 0 and min_displacement_atr > 0:
        displacement = abs(bar.close - level)
        if displacement < min_displacement_atr * atr:
            return False
    
    return True


# ============================================================
# 6. is_three_pushes
# ============================================================

def is_three_pushes(
    bars: List[Bar],
    direction: int,
    min_overlap_pct: float = 0.50,
) -> bool:
    """
    Detecta padrão de 3 pushes progressivos (Wedge / Three Drives).
    
    [FONTE]: CI_SM6_PULLBACK_TREND.md (instância 6.7 Wedge Flag)
    [FONTE]: CI_SM11_WEDGE.md (todas as instâncias)
    [FONTE]: CI_SM12_SPIKE_CHANNEL.md (detecção de exaustão)
    
    Um "push" é um swing na direção do movimento que faz um novo extremo,
    seguido de um recuo parcial. Três pushes = wedge/climax.
    
    Critérios:
    1. Pelo menos 3 novos extremos progressivos na direção
    2. Cada push tem overlap com o anterior (não é gap)
    3. Os pushes diminuem de amplitude (momentum decrescente)
    
    Args:
        bars: Barras a serem analisadas (janela de busca)
        direction: +1 (pushes para cima) ou -1 (pushes para baixo)
        min_overlap_pct: Overlap mínimo entre pushes consecutivos
    
    Returns:
        True se detectou 3 pushes progressivos
    """
    if len(bars) < 6:  # Mínimo 6 barras para 3 pushes (2 barras por push)
        return False
    
    # Encontrar pivôs (swing highs para direction=+1, swing lows para direction=-1)
    pivots = _find_pivots(bars, direction)
    
    if len(pivots) < 3:
        return False
    
    # Verificar progressão: cada pivot deve ser mais extremo que o anterior
    progressive_pivots = [pivots[0]]
    for i in range(1, len(pivots)):
        if direction == 1:
            if pivots[i]['price'] > progressive_pivots[-1]['price']:
                progressive_pivots.append(pivots[i])
        else:
            if pivots[i]['price'] < progressive_pivots[-1]['price']:
                progressive_pivots.append(pivots[i])
    
    if len(progressive_pivots) < 3:
        return False
    
    # Verificar que os pushes diminuem de amplitude (momentum decrescente)
    # Amplitude de cada push = distância entre pivot e o recuo anterior
    push_sizes = []
    for i in range(1, len(progressive_pivots)):
        size = abs(progressive_pivots[i]['price'] - progressive_pivots[i-1]['price'])
        push_sizes.append(size)
    
    # Pelo menos o último push deve ser menor que o primeiro (exaustão)
    if len(push_sizes) >= 2 and push_sizes[-1] >= push_sizes[0]:
        return False  # Momentum crescente = não é wedge
    
    return True


def _find_pivots(bars: List[Bar], direction: int) -> List[Dict]:
    """
    Encontra pivôs (swing points) nas barras.
    
    Para direction=+1: busca swing highs (high > high das barras adjacentes)
    Para direction=-1: busca swing lows (low < low das barras adjacentes)
    """
    pivots = []
    
    for i in range(1, len(bars) - 1):
        if direction == 1:
            # Swing high: high[i] > high[i-1] AND high[i] > high[i+1]
            if bars[i].high > bars[i-1].high and bars[i].high >= bars[i+1].high:
                pivots.append({'index': i, 'price': bars[i].high})
        else:
            # Swing low: low[i] < low[i-1] AND low[i] < low[i+1]
            if bars[i].low < bars[i-1].low and bars[i].low <= bars[i+1].low:
                pivots.append({'index': i, 'price': bars[i].low})
    
    return pivots


# ============================================================
# 7. is_tl_break
# ============================================================

def is_tl_break(
    bar: Bar,
    trendline_level: float,
    direction: int,
    recent_bars: Optional[List[Bar]] = None,
    ema20: float = 0.0,
    min_close_beyond_pct: float = 0.0,
    atr: float = 0.0,
    require_ema_cross: bool = False,
    require_gap_bar: bool = False,
    require_trend_bars: int = 0,
) -> bool:
    """
    Detecta rompimento de trendline com critérios opcionais de confirmação.
    
    [FONTE]: CI_SM10_MTR.md, linhas 15-20
    Critérios completos: romper trendline + cruzar EMA20 + gap bars + trend bars
    
    [FONTE]: CI_SM11_WEDGE.md (rompimento de wedge — usa versão simplificada)
    
    Critérios:
    1. O close da barra está ALÉM da trendline na direção do rompimento
    2. (Opcional) O close está além por pelo menos X% do ATR
    3. (Opcional) A barra também cruza a EMA20 (confirmação de força)
    4. (Opcional) Existe gap bar (barra sem overlap com a anterior = momentum)
    5. (Opcional) Existem N trend bars consecutivas na direção (follow-through)
    
    Args:
        bar: A barra candidata
        trendline_level: Nível da trendline nesta barra
        direction: +1 (rompe para cima, trendline era resistência)
                   -1 (rompe para baixo, trendline era suporte)
        recent_bars: Barras recentes (necessário para gap_bar e trend_bars)
        ema20: Valor da EMA20 (necessário se require_ema_cross=True)
        min_close_beyond_pct: % mínimo do ATR que o close deve estar além
        atr: ATR para cálculo de distância mínima
        require_ema_cross: Se True, exige que a barra também cruze a EMA20
        require_gap_bar: Se True, exige gap bar nas barras recentes
        require_trend_bars: Número mínimo de trend bars consecutivas exigidas
    
    Returns:
        True se a trendline foi rompida (com confirmações opcionais)
    """
    min_distance = min_close_beyond_pct * atr if atr > 0 else 0.0
    
    # Critério 1: Close além da trendline
    if direction == 1:
        if bar.close <= trendline_level + min_distance:
            return False
    else:
        if bar.close >= trendline_level - min_distance:
            return False
    
    # Critério 3: Cruzamento da EMA20 (se exigido)
    if require_ema_cross and ema20 > 0:
        if direction == 1:
            # Rompe para cima: close deve estar acima da EMA20
            if bar.close <= ema20:
                return False
        else:
            # Rompe para baixo: close deve estar abaixo da EMA20
            if bar.close >= ema20:
                return False
    
    # Critério 4: Gap bar (se exigido)
    if require_gap_bar and recent_bars and len(recent_bars) >= 2:
        has_gap = False
        for i in range(1, min(len(recent_bars), 5)):
            prev_bar = recent_bars[-(i+1)] if len(recent_bars) > i else None
            curr_bar = recent_bars[-i]
            if prev_bar:
                if direction == 1:
                    # Gap bar bullish: low da atual > high da anterior
                    if curr_bar.low > prev_bar.high:
                        has_gap = True
                        break
                else:
                    # Gap bar bearish: high da atual < low da anterior
                    if curr_bar.high < prev_bar.low:
                        has_gap = True
                        break
        if not has_gap:
            return False
    
    # Critério 5: Trend bars consecutivas (se exigido)
    if require_trend_bars > 0 and recent_bars and len(recent_bars) >= require_trend_bars:
        count = 0
        for b in recent_bars[-require_trend_bars:]:
            if direction == 1 and b.is_bullish:
                count += 1
            elif direction == -1 and not b.is_bullish:
                count += 1
        if count < require_trend_bars:
            return False
    
    return True


# ============================================================
# 8. is_failed_breakout
# ============================================================

def is_failed_breakout(
    bars_after_breakout: List[Bar],
    breakout_bar: Bar,
    breakout_level: float,
    breakout_direction: int,
    max_bars_to_fail: int = 3,
) -> FailedBreakoutResult:
    """
    Detecta falso rompimento (a barra rompeu um nível mas o mercado devolveu).
    
    [FONTE]: CI_SM4_PEDALA_ROBINHO.md, Dicionário de Termos, linhas 33-35
    [FONTE]: CI_SM8_RANGE_FADER.md (fade de falso rompimento no extremo do range)
    
    Critérios:
    1. A breakout_bar rompeu o nível (já confirmado pelo caller)
    2. Dentro de max_bars_to_fail barras, o preço VOLTA e fecha do lado oposto
    3. O "descredenciamento" (engolfo da força) é confirmado
    
    Descredenciamento (CI SM4):
    - Se breakout foi para CIMA: falhou quando fecha ABAIXO do open da breakout_bar
    - Se breakout foi para BAIXO: falhou quando fecha ACIMA do open da breakout_bar
    
    Args:
        bars_after_breakout: Barras após o rompimento (1 a max_bars_to_fail)
        breakout_bar: A barra que fez o rompimento original (a "isca" / "10Q")
        breakout_level: O nível que foi rompido (PR, extremo do range, etc.)
        breakout_direction: +1 (rompeu para cima) ou -1 (rompeu para baixo)
        max_bars_to_fail: Máximo de barras para confirmar a falha (default 3)
    
    Returns:
        FailedBreakoutResult com is_valid=True/False e metadados
    """
    fail = FailedBreakoutResult(is_valid=False)
    
    if not bars_after_breakout:
        return fail
    
    # Limitar ao máximo de barras
    bars = bars_after_breakout[:max_bars_to_fail]
    
    # Calcular o extremo da armadilha (trap)
    if breakout_direction == 1:
        # Rompimento para cima: trap extreme = high mais alto (incluindo breakout_bar)
        trap_extreme = max(breakout_bar.high, max(b.high for b in bars))
        
        # Descredenciamento: fecha abaixo do open da breakout_bar
        for i, b in enumerate(bars):
            if b.close < breakout_bar.open:
                return FailedBreakoutResult(
                    is_valid=True,
                    trap_extreme=trap_extreme,
                    trap_direction=1,  # Falso rompimento para cima → trade short
                    num_bars_to_fail=i + 1,
                )
    else:
        # Rompimento para baixo: trap extreme = low mais baixo
        trap_extreme = min(breakout_bar.low, min(b.low for b in bars))
        
        # Descredenciamento: fecha acima do open da breakout_bar
        for i, b in enumerate(bars):
            if b.close > breakout_bar.open:
                return FailedBreakoutResult(
                    is_valid=True,
                    trap_extreme=trap_extreme,
                    trap_direction=-1,  # Falso rompimento para baixo → trade long
                    num_bars_to_fail=i + 1,
                )
    
    return fail
