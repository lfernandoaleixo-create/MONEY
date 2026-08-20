"""
Testes unitários para helpers/regime_classifier.py
===================================================
"""

import sys
import pytest
from datetime import date, time as dtime
from dataclasses import dataclass, field

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Bar, Indicators, DailyReference, MacroContext
from helpers.regime_classifier import (
    classify_regime,
    MarketRegime,
    RegimeResult,
    is_trend,
    is_consolidation,
    is_transition,
    can_trade_trend_strategy,
    can_trade_range_strategy,
)


# ============================================================
# HELPERS
# ============================================================

def make_bar(open_=100, high=105, low=95, close=104, volume=1000):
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
        vwap_bar=100.0,
        vwap_cumulative=100.0,
        max_single_trade=10,
        cum_delta=0,
        bar_number=5,
        empty_bar=False,
    )


def make_indicators(ema_20=120300.0, atr_14=100.0):
    return Indicators(
        ema_9=120300.0,
        ema_20=ema_20,
        ema_21=ema_20,
        ema_220=120000.0,
        atr_14=atr_14,
        bollinger_upper=120500.0,
        bollinger_middle=120300.0,
        bollinger_lower=120100.0,
        poc=120300.0,
        value_area_high=120400.0,
        value_area_low=120200.0,
        is_trading_range=False,
        range_high=120500.0,
        range_low=120100.0,
        terco_superior=120400.0,
        terco_inferior=120200.0,
        daily_ref=DailyReference(),
        macro=MacroContext(),
        warmup_complete=True,
    )


# ============================================================
# TESTES: classify_regime
# ============================================================

class TestClassifyRegime:
    """Testes para o classificador de regime."""
    
    def test_consolidation_detected(self):
        """Barras laterais com overlap alto → CONSOLIDATION."""
        # 12 barras oscilando num range apertado
        bars = []
        for i in range(22):
            base = 120020 + (i % 3) * 10
            bars.append(make_bar(
                open_=base,
                high=base + 40,
                low=base - 20,
                close=base + 20,
            ))
        
        indicators = make_indicators(ema_20=120040.0, atr_14=80.0)
        
        result = classify_regime(bars, indicators)
        
        assert result.regime == MarketRegime.CONSOLIDATION
        assert result.trend_direction == 0
        assert result.confidence > 0.0
    
    def test_trend_bull_detected(self):
        """Barras subindo consistentemente acima da EMA → TREND_BULL."""
        bars = []
        for i in range(22):
            base = 120000 + i * 30  # Sobe 30 por barra
            bars.append(make_bar(
                open_=base,
                high=base + 50,
                low=base - 20,
                close=base + 40,
            ))
        
        # EMA abaixo do preço, distância < 3*ATR
        # Última barra close = 120000 + 21*30 + 40 = 120670
        indicators = make_indicators(ema_20=120500.0, atr_14=100.0)
        
        result = classify_regime(bars, indicators)
        
        assert result.regime == MarketRegime.TREND_BULL
        assert result.trend_direction == 1
        assert result.confidence > 0.3
    
    def test_trend_bear_detected(self):
        """Barras caindo consistentemente abaixo da EMA → TREND_BEAR."""
        bars = []
        for i in range(22):
            base = 120700 - i * 30  # Cai 30 por barra
            bars.append(make_bar(
                open_=base,
                high=base + 20,
                low=base - 50,
                close=base - 40,
            ))
        
        # EMA acima do preço
        # Última barra close = 120700 - 21*30 - 40 = 120030
        indicators = make_indicators(ema_20=120200.0, atr_14=100.0)
        
        result = classify_regime(bars, indicators)
        
        assert result.regime == MarketRegime.TREND_BEAR
        assert result.trend_direction == -1
    
    def test_transition_insufficient_data(self):
        """Poucas barras → TRANSITION."""
        bars = [make_bar() for _ in range(5)]
        indicators = make_indicators()
        
        result = classify_regime(bars, indicators)
        
        assert result.regime == MarketRegime.TRANSITION
        assert result.confidence == 0.0
    
    def test_transition_atr_zero(self):
        """ATR = 0 → TRANSITION (proteção contra divisão por zero)."""
        bars = [make_bar() for _ in range(25)]
        indicators = make_indicators(atr_14=0.0)
        
        result = classify_regime(bars, indicators)
        
        assert result.regime == MarketRegime.TRANSITION
    
    def test_consolidation_priority_over_trend(self):
        """Se é TR E BC ao mesmo tempo, TR tem prioridade."""
        # Criar barras que poderiam ser ambíguas
        # Range apertado (TR) mas com leve inclinação (poderia ser BC)
        bars = []
        for i in range(22):
            base = 120000 + (i % 4) * 10  # Oscila pouco
            bars.append(make_bar(
                open_=base,
                high=base + 30,
                low=base - 15,
                close=base + 15,
            ))
        
        # ATR grande o suficiente para que amplitude < 2*ATR
        indicators = make_indicators(ema_20=120020.0, atr_14=50.0)
        
        result = classify_regime(bars, indicators)
        
        # Deve ser CONSOLIDATION (prioridade sobre trend)
        assert result.regime == MarketRegime.CONSOLIDATION


# ============================================================
# TESTES: Funções de conveniência
# ============================================================

class TestConvenienceFunctions:
    """Testes para is_trend, is_consolidation, etc."""
    
    def test_is_trend_true(self):
        result = RegimeResult(
            regime=MarketRegime.TREND_BULL,
            confidence=0.8, trend_direction=1,
            amplitude_atr=3.0, ema_slope=0.005, bars_in_regime=15
        )
        assert is_trend(result) is True
        assert is_consolidation(result) is False
        assert is_transition(result) is False
    
    def test_is_consolidation_true(self):
        result = RegimeResult(
            regime=MarketRegime.CONSOLIDATION,
            confidence=0.7, trend_direction=0,
            amplitude_atr=1.5, ema_slope=0.0001, bars_in_regime=20
        )
        assert is_consolidation(result) is True
        assert is_trend(result) is False
    
    def test_can_trade_trend_strategy(self):
        """Estratégia de tendência só opera se regime=TREND e confiança >= 0.5."""
        high_conf = RegimeResult(
            regime=MarketRegime.TREND_BULL,
            confidence=0.8, trend_direction=1,
            amplitude_atr=3.0, ema_slope=0.005, bars_in_regime=15
        )
        low_conf = RegimeResult(
            regime=MarketRegime.TREND_BULL,
            confidence=0.3, trend_direction=1,
            amplitude_atr=3.0, ema_slope=0.001, bars_in_regime=5
        )
        consolidation = RegimeResult(
            regime=MarketRegime.CONSOLIDATION,
            confidence=0.9, trend_direction=0,
            amplitude_atr=1.5, ema_slope=0.0, bars_in_regime=20
        )
        
        assert can_trade_trend_strategy(high_conf) is True
        assert can_trade_trend_strategy(low_conf) is False  # Confiança baixa
        assert can_trade_trend_strategy(consolidation) is False  # Regime errado
    
    def test_can_trade_range_strategy(self):
        """Estratégia de consolidação só opera se regime=CONSOLIDATION e confiança >= 0.5."""
        consolidation = RegimeResult(
            regime=MarketRegime.CONSOLIDATION,
            confidence=0.7, trend_direction=0,
            amplitude_atr=1.5, ema_slope=0.0, bars_in_regime=20
        )
        trend = RegimeResult(
            regime=MarketRegime.TREND_BULL,
            confidence=0.8, trend_direction=1,
            amplitude_atr=3.0, ema_slope=0.005, bars_in_regime=15
        )
        
        assert can_trade_range_strategy(consolidation) is True
        assert can_trade_range_strategy(trend) is False


# ============================================================
# EXECUÇÃO
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
