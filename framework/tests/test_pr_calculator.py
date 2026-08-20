"""
Testes unitários para helpers/pr_calculator.py
===============================================
"""

import sys
import pytest
from datetime import date, time as dtime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Bar, Indicators, DailyReference, MacroContext
from helpers.pr_calculator import (
    build_pr_list,
    build_pr_context,
    find_entry_pr,
    find_target_pr,
    find_trailing_pr,
    crosses_pr,
    get_pr_prices,
    calculate_payoff_ratio,
    PRLevel,
    PRContext,
)


# ============================================================
# HELPERS
# ============================================================

def make_bar(open_=120100, high=120200, low=120000, close=120150, volume=1000):
    return Bar(
        bar_date=date(2024, 1, 2),
        time_start=dtime(10, 0),
        time_end=dtime(10, 5),
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
        trades_count=50,
        financial_vol=1000000.0,
        aggressor_buy_qty=500,
        aggressor_sell_qty=500,
        delta=0,
        rlp_qty=0,
        auction_qty=0,
        vwap_bar=120100.0,
        vwap_cumulative=120050.0,
        max_single_trade=10,
        cum_delta=0,
        bar_number=5,
        empty_bar=False,
    )


def make_indicators(
    ema_21=120100.0,
    atr_14=100.0,
    prev_close=120000.0,
    prev_high=120300.0,
    prev_low=119800.0,
    pivot=120033.0,
    vwap_monthly=120200.0,
    vwap_weekly=120150.0,
):
    return Indicators(
        ema_9=120100.0,
        ema_20=120100.0,
        ema_21=ema_21,
        ema_220=119500.0,
        atr_14=atr_14,
        bollinger_upper=120400.0,
        bollinger_middle=120100.0,
        bollinger_lower=119800.0,
        poc=120100.0,
        value_area_high=120300.0,
        value_area_low=119900.0,
        is_trading_range=False,
        range_high=120400.0,
        range_low=119800.0,
        terco_superior=120267.0,
        terco_inferior=119933.0,
        daily_ref=DailyReference(
            prev_close=prev_close,
            prev_high=prev_high,
            prev_low=prev_low,
            pivot=pivot,
            vwap_weekly=vwap_weekly,
            vwap_monthly=vwap_monthly,
        ),
        macro=MacroContext(),
        warmup_complete=True,
    )


# ============================================================
# TESTES: build_pr_list
# ============================================================

class TestBuildPRList:
    """Testes para construção da lista de PRs."""
    
    def test_all_prs_present(self):
        """Deve incluir VWAP_M, VWAP_W, VWAP_D, EMA21, AJUSTE, PIVOT, MAX_D1, MIN_D1, S1, S2, R1, R2."""
        bar = make_bar()
        indicators = make_indicators()
        
        prs = build_pr_list(bar, indicators)
        names = [pr.name for pr in prs]
        
        assert "VWAP_M" in names
        assert "VWAP_W" in names
        assert "VWAP_D" in names
        assert "EMA21" in names
        assert "AJUSTE" in names
        assert "PIVOT" in names
        assert "MAX_D1" in names
        assert "MIN_D1" in names
        assert "S1" in names or "R1" in names  # Pelo menos um derivado do pivô
    
    def test_prs_sorted_by_price(self):
        """PRs devem estar ordenados por preço ascendente."""
        bar = make_bar()
        indicators = make_indicators()
        
        prs = build_pr_list(bar, indicators)
        prices = [pr.price for pr in prs]
        
        assert prices == sorted(prices)
    
    def test_no_duplicates(self):
        """PRs com preço muito próximo devem ser deduplicados."""
        bar = make_bar()
        # Criar indicadores onde EMA21 = prev_close (mesmo preço)
        indicators = make_indicators(ema_21=120000.0, prev_close=120000.0)
        
        prs = build_pr_list(bar, indicators)
        prices = [pr.price for pr in prs]
        
        # Não deve ter preços duplicados (ou muito próximos)
        for i in range(1, len(prices)):
            if prices[i-1] > 0:
                assert abs(prices[i] - prices[i-1]) / prices[i-1] >= 0.0001 or prices[i] == prices[i-1] == 0
    
    def test_missing_data_handled(self):
        """PRs com valor 0 não devem ser incluídos."""
        bar = make_bar()
        indicators = make_indicators(
            vwap_monthly=0.0,
            vwap_weekly=0.0,
            prev_close=0.0,
        )
        
        prs = build_pr_list(bar, indicators)
        names = [pr.name for pr in prs]
        
        assert "VWAP_M" not in names
        assert "VWAP_W" not in names
        assert "AJUSTE" not in names
    
    def test_pivot_derivatives_calculated(self):
        """S1, S2, R1, R2 devem ser calculados corretamente a partir do pivô."""
        bar = make_bar()
        # pivot=120033, prev_high=120300, prev_low=119800
        # S1 = 2*120033 - 120300 = 119766
        # S2 = 120033 - (120300 - 119800) = 119533
        # R1 = 2*120033 - 119800 = 120266
        # R2 = 120033 + (120300 - 119800) = 120533
        indicators = make_indicators()
        
        prs = build_pr_list(bar, indicators)
        pr_dict = {pr.name: pr.price for pr in prs}
        
        assert abs(pr_dict.get("S1", 0) - 119766.0) < 1.0
        assert abs(pr_dict.get("R1", 0) - 120266.0) < 1.0


# ============================================================
# TESTES: find_entry_pr
# ============================================================

class TestFindEntryPR:
    """Testes para encontrar PR de entrada."""
    
    def test_long_entry_below_close(self):
        """Para LONG, deve retornar PR logo abaixo do close."""
        prs = [
            PRLevel(price=119800, name="MIN_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
            PRLevel(price=120000, name="AJUSTE", pr_type="ajuste", strength=0.80, is_dynamic=False),
            PRLevel(price=120100, name="EMA21", pr_type="ema", strength=0.70, is_dynamic=True),
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
        ]
        
        # Close = 120150, direction = 1 (long)
        result = find_entry_pr(prs, close=120150.0, direction=1)
        
        assert result is not None
        assert result.price == 120100.0  # EMA21 — mais próximo abaixo
    
    def test_short_entry_above_close(self):
        """Para SHORT, deve retornar PR logo acima do close."""
        prs = [
            PRLevel(price=119800, name="MIN_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
            PRLevel(price=120000, name="AJUSTE", pr_type="ajuste", strength=0.80, is_dynamic=False),
            PRLevel(price=120100, name="EMA21", pr_type="ema", strength=0.70, is_dynamic=True),
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
        ]
        
        # Close = 119900, direction = -1 (short)
        result = find_entry_pr(prs, close=119900.0, direction=-1)
        
        assert result is not None
        assert result.price == 120000.0  # AJUSTE — mais próximo acima
    
    def test_no_pr_available(self):
        """Se não há PR na direção do recuo, retorna None."""
        prs = [
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
        ]
        
        # Close = 120150, direction = 1 → precisa PR abaixo, mas não tem
        result = find_entry_pr(prs, close=120150.0, direction=1)
        
        assert result is None


# ============================================================
# TESTES: find_target_pr
# ============================================================

class TestFindTargetPR:
    """Testes para encontrar PR alvo."""
    
    def test_long_target_above_close(self):
        """Para LONG, deve retornar PR logo acima do close."""
        prs = [
            PRLevel(price=119800, name="MIN_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
            PRLevel(price=120100, name="EMA21", pr_type="ema", strength=0.70, is_dynamic=True),
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
            PRLevel(price=120500, name="R2", pr_type="pivot", strength=0.60, is_dynamic=False),
        ]
        
        # Close = 120150, direction = 1 (long)
        result = find_target_pr(prs, close=120150.0, direction=1)
        
        assert result is not None
        assert result.price == 120300.0  # MAX_D1 — mais próximo acima
    
    def test_short_target_below_close(self):
        """Para SHORT, deve retornar PR logo abaixo do close."""
        prs = [
            PRLevel(price=119800, name="MIN_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
            PRLevel(price=120000, name="AJUSTE", pr_type="ajuste", strength=0.80, is_dynamic=False),
            PRLevel(price=120100, name="EMA21", pr_type="ema", strength=0.70, is_dynamic=True),
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
        ]
        
        # Close = 119900, direction = -1 (short)
        result = find_target_pr(prs, close=119900.0, direction=-1)
        
        assert result is not None
        assert result.price == 119800.0  # MIN_D1 — mais próximo abaixo
    
    def test_min_distance_respected(self):
        """min_distance deve filtrar PRs muito próximos."""
        prs = [
            PRLevel(price=120100, name="EMA21", pr_type="ema", strength=0.70, is_dynamic=True),
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
        ]
        
        # Close = 120050, min_distance = 100 → EMA21 (120100) está a 50 pts (< 100), deve pular
        result = find_target_pr(prs, close=120050.0, direction=1, min_distance=100.0)
        
        assert result is not None
        assert result.price == 120300.0  # Pula EMA21, vai para MAX_D1


# ============================================================
# TESTES: find_trailing_pr
# ============================================================

class TestFindTrailingPR:
    """Testes para trailing stop por PR."""
    
    def test_trailing_long(self):
        """Para LONG, trailing deve ser o PR mais alto entre entry e current."""
        prs = [
            PRLevel(price=120000, name="AJUSTE", pr_type="ajuste", strength=0.80, is_dynamic=False),
            PRLevel(price=120100, name="EMA21", pr_type="ema", strength=0.70, is_dynamic=True),
            PRLevel(price=120200, name="VWAP_M", pr_type="vwap", strength=0.95, is_dynamic=False),
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
        ]
        
        # Entry=120050, current=120250, direction=1
        # PRs entre 120050 e 120250: EMA21(120100), VWAP_M(120200)
        result = find_trailing_pr(prs, entry_price=120050.0, current_price=120250.0, direction=1)
        
        assert result is not None
        assert result.price == 120200.0  # VWAP_M — o mais alto entre entry e current
    
    def test_trailing_short(self):
        """Para SHORT, trailing deve ser o PR mais baixo entre current e entry."""
        prs = [
            PRLevel(price=119800, name="MIN_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
            PRLevel(price=120000, name="AJUSTE", pr_type="ajuste", strength=0.80, is_dynamic=False),
            PRLevel(price=120100, name="EMA21", pr_type="ema", strength=0.70, is_dynamic=True),
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
        ]
        
        # Entry=120250, current=119900, direction=-1
        # PRs entre 119900 e 120250: AJUSTE(120000), EMA21(120100)
        result = find_trailing_pr(prs, entry_price=120250.0, current_price=119900.0, direction=-1)
        
        assert result is not None
        assert result.price == 120000.0  # AJUSTE — o mais baixo entre current e entry
    
    def test_trailing_no_pr_between(self):
        """Se não há PR entre entry e current, retorna None."""
        prs = [
            PRLevel(price=119800, name="MIN_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
        ]
        
        # Entry=120000, current=120200, direction=1 → nenhum PR entre 120000 e 120200
        result = find_trailing_pr(prs, entry_price=120000.0, current_price=120200.0, direction=1)
        
        assert result is None


# ============================================================
# TESTES: crosses_pr
# ============================================================

class TestCrossesPR:
    """Testes para detecção de cruzamento de PR."""
    
    def test_bullish_cross(self):
        """Barra bullish que abre abaixo e fecha acima de um PR."""
        bar = make_bar(open_=119950, high=120200, low=119900, close=120150)
        prs = [
            PRLevel(price=120000, name="AJUSTE", pr_type="ajuste", strength=0.80, is_dynamic=False),
            PRLevel(price=120100, name="EMA21", pr_type="ema", strength=0.70, is_dynamic=True),
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
        ]
        
        crossed = crosses_pr(bar, prs)
        
        # Abriu em 119950, fechou em 120150 → cruzou AJUSTE(120000) e EMA21(120100)
        crossed_names = [pr.name for pr in crossed]
        assert "AJUSTE" in crossed_names
        assert "EMA21" in crossed_names
        assert "MAX_D1" not in crossed_names  # Não fechou acima de 120300
    
    def test_bearish_cross(self):
        """Barra bearish que abre acima e fecha abaixo de um PR."""
        bar = make_bar(open_=120150, high=120200, low=119900, close=119950)
        prs = [
            PRLevel(price=119800, name="MIN_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
            PRLevel(price=120000, name="AJUSTE", pr_type="ajuste", strength=0.80, is_dynamic=False),
            PRLevel(price=120100, name="EMA21", pr_type="ema", strength=0.70, is_dynamic=True),
        ]
        
        crossed = crosses_pr(bar, prs)
        
        # Abriu em 120150, fechou em 119950 → cruzou EMA21(120100) e AJUSTE(120000)
        crossed_names = [pr.name for pr in crossed]
        assert "EMA21" in crossed_names
        assert "AJUSTE" in crossed_names
        assert "MIN_D1" not in crossed_names
    
    def test_no_cross(self):
        """Barra que não cruza nenhum PR."""
        bar = make_bar(open_=120050, high=120080, low=120020, close=120070)
        prs = [
            PRLevel(price=119800, name="MIN_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
            PRLevel(price=120300, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False),
        ]
        
        crossed = crosses_pr(bar, prs)
        
        assert len(crossed) == 0


# ============================================================
# TESTES: calculate_payoff_ratio
# ============================================================

class TestPayoffRatio:
    """Testes para cálculo de payoff."""
    
    def test_long_payoff_2_to_1(self):
        """Long com retorno 2x o risco → payoff 2.0."""
        entry = PRLevel(price=120000, name="AJUSTE", pr_type="ajuste", strength=0.80, is_dynamic=False)
        target = PRLevel(price=120200, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False)
        stop = 119900.0
        
        # Risco = 120000 - 119900 = 100
        # Retorno = 120200 - 120000 = 200
        # Payoff = 200/100 = 2.0
        ratio = calculate_payoff_ratio(entry, stop, target, direction=1)
        
        assert abs(ratio - 2.0) < 0.01
    
    def test_short_payoff_1_5_to_1(self):
        """Short com retorno 1.5x o risco → payoff 1.5."""
        entry = PRLevel(price=120200, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False)
        target = PRLevel(price=119900, name="MIN_D1", pr_type="extremo", strength=0.85, is_dynamic=False)
        stop = 120400.0
        
        # Risco = 120400 - 120200 = 200
        # Retorno = 120200 - 119900 = 300
        # Payoff = 300/200 = 1.5
        ratio = calculate_payoff_ratio(entry, stop, target, direction=-1)
        
        assert abs(ratio - 1.5) < 0.01
    
    def test_zero_risk_returns_zero(self):
        """Risco zero deve retornar payoff 0 (evitar divisão por zero)."""
        entry = PRLevel(price=120000, name="AJUSTE", pr_type="ajuste", strength=0.80, is_dynamic=False)
        target = PRLevel(price=120200, name="MAX_D1", pr_type="extremo", strength=0.85, is_dynamic=False)
        stop = 120000.0  # Stop = entry → risco 0
        
        ratio = calculate_payoff_ratio(entry, stop, target, direction=1)
        
        assert ratio == 0.0


# ============================================================
# TESTES: build_pr_context
# ============================================================

class TestBuildPRContext:
    """Testes para construção do contexto completo."""
    
    def test_context_has_nearest(self):
        """Contexto deve ter nearest_above e nearest_below."""
        bar = make_bar(close=120150)
        indicators = make_indicators()
        
        ctx = build_pr_context(bar, indicators)
        
        assert ctx.current_price == 120150.0
        assert ctx.nearest_above is not None
        assert ctx.nearest_above.price > 120150.0
        assert ctx.nearest_below is not None
        assert ctx.nearest_below.price < 120150.0
    
    def test_context_density(self):
        """Densidade deve contar PRs dentro de 1 ATR."""
        bar = make_bar(close=120100)
        indicators = make_indicators(atr_14=200.0)  # ATR grande → muitos PRs dentro
        
        ctx = build_pr_context(bar, indicators)
        
        # Com ATR=200, PRs entre 119900 e 120300 contam
        assert ctx.pr_density >= 2  # Pelo menos AJUSTE e EMA21


# ============================================================
# EXECUÇÃO
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
