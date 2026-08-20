"""
helpers/pr_calculator.py
========================
Calculador de Pontos de Referência (PRs) do João Homem.

PRs são níveis de preço estáticos ou semi-estáticos que servem como:
- Zona de briga (entrada LIMIT)
- Alvos (take profit)
- Trailing stops (mover stop para PR intermediário)
- Vetos (se PR está muito perto, não operar)

Lista completa de PRs:
1. VWAP Mensal (recalculada diariamente)
2. VWAP Semanal (recalculada diariamente)
3. VWAP Diária (acumulada intraday)
4. EMA21 (dinâmica, muda a cada barra)
5. Ajuste (close do dia anterior = prev_close)
6. Ponto Pivô (PP = (H + L + C) / 3 do dia anterior)
7. Máxima do dia anterior (prev_high)
8. Mínima do dia anterior (prev_low)
9. Suportes Pivô: S1 = 2*PP - H; S2 = PP - (H - L)
10. Resistências Pivô: R1 = 2*PP - L; R2 = PP + (H - L)

[FONTE]: CI_SM1_A_CLASSICA.md, seção ARMAMENTO, item "Cruza e fecha além de um PR"
[FONTE]: Apostila SM1 — "Pontos de Referência: VWAP, EMA21, Ajuste, Pivô, Max/Min D-1"
[FONTE]: Manual de Implementação, Capítulo 2.3 (pr_calculator)

Design: Funções puras, sem estado, sem side effects.
"""

import sys
from typing import List, Optional, Tuple
from dataclasses import dataclass

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from core.models import Bar, Indicators, DailyReference


# ============================================================
# DATACLASSES
# ============================================================

@dataclass
class PRLevel:
    """Um Ponto de Referência com metadados."""
    price: float            # Nível de preço
    name: str               # Nome legível (ex: "VWAP_D", "EMA21", "PIVOT")
    pr_type: str            # Categoria: "vwap", "ema", "pivot", "extremo", "ajuste"
    strength: float         # Força relativa 0-1 (VWAP > Pivô > EMA)
    is_dynamic: bool        # True se muda intraday (EMA, VWAP_D)


@dataclass
class PRContext:
    """Contexto completo de PRs para uma barra específica."""
    all_prs: List[PRLevel]              # Todos os PRs ordenados por preço
    nearest_above: Optional[PRLevel]    # PR mais próximo acima do preço atual
    nearest_below: Optional[PRLevel]    # PR mais próximo abaixo do preço atual
    current_price: float                # Preço de referência (close da barra)
    pr_density: float                   # Densidade de PRs (quantos num raio de 1 ATR)


# ============================================================
# CONSTRUÇÃO DA LISTA DE PRs
# ============================================================

def build_pr_list(bar: Bar, indicators: Indicators) -> List[PRLevel]:
    """
    Constrói a lista completa de PRs disponíveis para a barra atual.
    
    [FONTE]: CI_SM1_A_CLASSICA.md — "VWAP Mensal, Semanal, Diária, EMA21,
    Ajuste, Pivô, Max/Min D-1"
    
    Args:
        bar: Barra atual
        indicators: Indicadores calculados pelo Data Engine
    
    Returns:
        Lista de PRLevel ordenada por preço (ascendente)
    """
    prs: List[PRLevel] = []
    ref = indicators.daily_ref
    
    # --- VWAPs (força alta: 0.9) ---
    if ref.vwap_monthly > 0:
        prs.append(PRLevel(
            price=ref.vwap_monthly,
            name="VWAP_M",
            pr_type="vwap",
            strength=0.95,
            is_dynamic=False,  # Recalculada diariamente, não intraday
        ))
    
    if ref.vwap_weekly > 0:
        prs.append(PRLevel(
            price=ref.vwap_weekly,
            name="VWAP_W",
            pr_type="vwap",
            strength=0.90,
            is_dynamic=False,
        ))
    
    if bar.vwap_cumulative > 0:
        prs.append(PRLevel(
            price=bar.vwap_cumulative,
            name="VWAP_D",
            pr_type="vwap",
            strength=0.85,
            is_dynamic=True,  # Muda a cada barra
        ))
    
    # --- EMA21 (força média: 0.70) ---
    if indicators.ema_21 > 0:
        prs.append(PRLevel(
            price=indicators.ema_21,
            name="EMA21",
            pr_type="ema",
            strength=0.70,
            is_dynamic=True,
        ))
    
    # --- Ajuste / Close D-1 (força alta: 0.80) ---
    if ref.prev_close > 0:
        prs.append(PRLevel(
            price=ref.prev_close,
            name="AJUSTE",
            pr_type="ajuste",
            strength=0.80,
            is_dynamic=False,
        ))
    
    # --- Pivô e derivados (força média: 0.65-0.75) ---
    if ref.pivot > 0:
        prs.append(PRLevel(
            price=ref.pivot,
            name="PIVOT",
            pr_type="pivot",
            strength=0.75,
            is_dynamic=False,
        ))
    
    # Suportes e Resistências do Pivô
    if ref.prev_high > 0 and ref.prev_low > 0 and ref.pivot > 0:
        s1 = 2 * ref.pivot - ref.prev_high
        s2 = ref.pivot - (ref.prev_high - ref.prev_low)
        r1 = 2 * ref.pivot - ref.prev_low
        r2 = ref.pivot + (ref.prev_high - ref.prev_low)
        
        if s1 > 0:
            prs.append(PRLevel(price=s1, name="S1", pr_type="pivot", strength=0.65, is_dynamic=False))
        if s2 > 0:
            prs.append(PRLevel(price=s2, name="S2", pr_type="pivot", strength=0.60, is_dynamic=False))
        if r1 > 0:
            prs.append(PRLevel(price=r1, name="R1", pr_type="pivot", strength=0.65, is_dynamic=False))
        if r2 > 0:
            prs.append(PRLevel(price=r2, name="R2", pr_type="pivot", strength=0.60, is_dynamic=False))
    
    # --- Extremos D-1 (força alta: 0.85) ---
    if ref.prev_high > 0:
        prs.append(PRLevel(
            price=ref.prev_high,
            name="MAX_D1",
            pr_type="extremo",
            strength=0.85,
            is_dynamic=False,
        ))
    
    if ref.prev_low > 0:
        prs.append(PRLevel(
            price=ref.prev_low,
            name="MIN_D1",
            pr_type="extremo",
            strength=0.85,
            is_dynamic=False,
        ))
    
    # --- SMA200 (força média-alta: 0.75) ---
    # [FONTE]: CI_SM1_A_CLASSICA.md — "SMA200 como suporte/resistência de longo prazo"
    # A SMA200 é um PR clássico que atrai preço em reversões de tendência.
    if indicators.sma_200 > 0:
        prs.append(PRLevel(
            price=indicators.sma_200,
            name="SMA200",
            pr_type="media",
            strength=0.75,
            is_dynamic=True,
        ))
    
    # --- Gap de Abertura (força média: 0.70) ---
    # [FONTE]: CI_SM1_A_CLASSICA.md — "Gap_Abertura = Open_D0 - Close_D-1"
    # O nível de abertura do dia funciona como PR porque o mercado tende a testar
    # o gap (gap fill) ou usar como suporte/resistência após preenchimento.
    if ref.open_day > 0:
        prs.append(PRLevel(
            price=ref.open_day,
            name="OPEN_D0",
            pr_type="gap",
            strength=0.70,
            is_dynamic=False,
        ))
    
    # Remover duplicatas (PRs com preço muito próximo — dentro de 0.01%)
    prs = _deduplicate_prs(prs)
    
    # Ordenar por preço
    prs.sort(key=lambda p: p.price)
    
    return prs


# ============================================================
# FUNÇÕES DE BUSCA
# ============================================================

def build_pr_context(bar: Bar, indicators: Indicators) -> PRContext:
    """
    Constrói o contexto completo de PRs para a barra atual.
    Inclui PR mais próximo acima/abaixo e densidade.
    
    Args:
        bar: Barra atual
        indicators: Indicadores calculados
    
    Returns:
        PRContext com todos os metadados
    """
    prs = build_pr_list(bar, indicators)
    current_price = bar.close
    atr = indicators.atr_14 if indicators.atr_14 > 0 else 1.0
    
    # Encontrar nearest above/below
    nearest_above = None
    nearest_below = None
    
    for pr in prs:
        if pr.price > current_price:
            if nearest_above is None or pr.price < nearest_above.price:
                nearest_above = pr
        elif pr.price < current_price:
            if nearest_below is None or pr.price > nearest_below.price:
                nearest_below = pr
    
    # Calcular densidade (quantos PRs dentro de 1 ATR do preço)
    density = sum(1 for pr in prs if abs(pr.price - current_price) <= atr)
    
    return PRContext(
        all_prs=prs,
        nearest_above=nearest_above,
        nearest_below=nearest_below,
        current_price=current_price,
        pr_density=density,
    )


def find_entry_pr(prs: List[PRLevel], close: float, direction: int,
                  tolerance: float = 0.0) -> Optional[PRLevel]:
    """
    Encontra o PR mais próximo para entrada (zona de briga).
    
    Para LONG (direction=1): PR logo abaixo do close (preço vai recuar até lá).
    Para SHORT (direction=-1): PR logo acima do close (preço vai recuar até lá).
    
    [FONTE]: CI_SM1_A_CLASSICA.md — "Zona de briga: PR mais próximo na direção do recuo"
    
    Args:
        prs: Lista de PRLevel ordenada por preço
        close: Close da barra de força
        direction: +1 (long) ou -1 (short)
        tolerance: Tolerância em pontos para considerar "próximo"
    
    Returns:
        PRLevel encontrado ou None
    """
    if direction == 1:
        # Long: PR abaixo do close
        candidates = [pr for pr in prs if pr.price < close - tolerance]
        if candidates:
            return max(candidates, key=lambda p: p.price)  # Mais próximo abaixo
    else:
        # Short: PR acima do close
        candidates = [pr for pr in prs if pr.price > close + tolerance]
        if candidates:
            return min(candidates, key=lambda p: p.price)  # Mais próximo acima
    
    return None


def find_target_pr(prs: List[PRLevel], close: float, direction: int,
                   min_distance: float = 0.0) -> Optional[PRLevel]:
    """
    Encontra o próximo PR na direção do trade (alvo).
    
    Para LONG (direction=1): PR acima do close.
    Para SHORT (direction=-1): PR abaixo do close.
    
    [FONTE]: CI_SM1_A_CLASSICA.md — "Alvo: próximo PR na direção do trade"
    
    Args:
        prs: Lista de PRLevel ordenada por preço
        close: Close da barra de força
        direction: +1 (long) ou -1 (short)
        min_distance: Distância mínima em pontos para considerar válido
    
    Returns:
        PRLevel encontrado ou None
    """
    if direction == 1:
        # Long: PR acima do close
        candidates = [pr for pr in prs if pr.price > close + min_distance]
        if candidates:
            return min(candidates, key=lambda p: p.price)  # Mais próximo acima
    else:
        # Short: PR abaixo do close
        candidates = [pr for pr in prs if pr.price < close - min_distance]
        if candidates:
            return max(candidates, key=lambda p: p.price)  # Mais próximo abaixo
    
    return None


def find_trailing_pr(prs: List[PRLevel], entry_price: float, current_price: float,
                     direction: int) -> Optional[PRLevel]:
    """
    Encontra o PR intermediário para trailing stop.
    
    O trailing stop é movido para o PR que o preço JÁ ULTRAPASSOU na direção
    do trade, mas que está entre a entrada e o preço atual.
    
    [FONTE]: CI_SM1_A_CLASSICA.md — "Trailing: mover stop para PR intermediário
    conforme preço avança"
    
    Args:
        prs: Lista de PRLevel ordenada por preço
        entry_price: Preço de entrada
        current_price: Preço atual (close da barra)
        direction: +1 (long) ou -1 (short)
    
    Returns:
        PRLevel para usar como novo stop, ou None se nenhum disponível
    """
    if direction == 1:
        # Long: PRs entre entry e current_price (já ultrapassados)
        candidates = [pr for pr in prs if entry_price < pr.price < current_price]
        if candidates:
            return max(candidates, key=lambda p: p.price)  # O mais alto (mais protetor)
    else:
        # Short: PRs entre current_price e entry (já ultrapassados)
        candidates = [pr for pr in prs if current_price < pr.price < entry_price]
        if candidates:
            return min(candidates, key=lambda p: p.price)  # O mais baixo (mais protetor)
    
    return None


def crosses_pr(bar: Bar, prs: List[PRLevel]) -> List[PRLevel]:
    """
    Retorna todos os PRs que a barra cruzou e fechou além.
    
    [FONTE]: CI_SM1_A_CLASSICA.md — "Critério 4: Cruza e fecha além de um PR"
    
    Para barra bullish: abriu abaixo do PR e fechou acima.
    Para barra bearish: abriu acima do PR e fechou abaixo.
    
    Args:
        bar: Barra a verificar
        prs: Lista de PRLevel
    
    Returns:
        Lista de PRs cruzados (pode ser vazia)
    """
    crossed = []
    
    for pr in prs:
        if bar.is_bullish:
            if bar.open <= pr.price and bar.close > pr.price:
                crossed.append(pr)
        elif bar.is_bearish:
            if bar.open >= pr.price and bar.close < pr.price:
                crossed.append(pr)
    
    return crossed


def get_pr_prices(prs: List[PRLevel]) -> List[float]:
    """Extrai apenas os preços dos PRs (para compatibilidade com código existente)."""
    return [pr.price for pr in prs]


def calculate_payoff_ratio(entry_pr: PRLevel, stop_price: float,
                           target_pr: PRLevel, direction: int) -> float:
    """
    Calcula o payoff ratio (retorno / risco) de um trade.
    
    [FONTE]: CI_SM1_A_CLASSICA.md — "Payoff mínimo 1.5:1 para SM1"
    
    Args:
        entry_pr: PR de entrada (zona de briga)
        stop_price: Preço do stop loss
        target_pr: PR alvo
        direction: +1 (long) ou -1 (short)
    
    Returns:
        Ratio retorno/risco (ex: 2.0 = 2:1)
    """
    if direction == 1:
        risco = entry_pr.price - stop_price
        retorno = target_pr.price - entry_pr.price
    else:
        risco = stop_price - entry_pr.price
        retorno = entry_pr.price - target_pr.price
    
    if risco <= 0:
        return 0.0
    
    return retorno / risco


# ============================================================
# FUNÇÕES AUXILIARES INTERNAS
# ============================================================

def _deduplicate_prs(prs: List[PRLevel], min_distance_pct: float = 0.0001) -> List[PRLevel]:
    """
    Remove PRs com preço muito próximo (dentro de 0.01%).
    Mantém o PR com maior strength.
    
    Args:
        prs: Lista de PRLevel
        min_distance_pct: Distância mínima percentual entre PRs
    
    Returns:
        Lista filtrada
    """
    if not prs:
        return prs
    
    # Ordenar por preço
    sorted_prs = sorted(prs, key=lambda p: p.price)
    result = [sorted_prs[0]]
    
    for pr in sorted_prs[1:]:
        last = result[-1]
        if last.price > 0:
            distance_pct = abs(pr.price - last.price) / last.price
        else:
            distance_pct = 1.0  # Sempre adicionar se o anterior é 0
        
        if distance_pct < min_distance_pct:
            # Muito próximo — manter o mais forte
            if pr.strength > last.strength:
                result[-1] = pr
        else:
            result.append(pr)
    
    return result
