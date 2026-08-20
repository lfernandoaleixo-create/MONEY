"""
Testes Smoke para SM6 (Pullback Trend) e SM7 (Momentum Breakout)
=================================================================
Verificam que as instâncias:
1. Instanciam sem erro
2. Processam barras sem crash
3. Armam ordens quando condições são atendidas
4. Resetam corretamente no início do dia
5. Respeitam horários proibidos

Padrão: Mesmo formato de test_sm5_smoke.py
"""

import sys
import pytest
from datetime import date, time, datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason,
    DailyReference, MacroContext
)
from strategies.sm6_pullback_trend import SM6Base, create_sm6_instances
from strategies.sm7_momentum_breakout import SM7Base, create_sm7_instances


# ============================================================
# HELPERS
# ============================================================

def make_bar(
    bar_date=date(2024, 8, 1),
    time_start=time(10, 0),
    time_end=time(10, 5),
    open_=130000.0,
    high=130100.0,
    low=129900.0,
    close=130050.0,
    volume=1000,
    bar_number=10,
    empty_bar=False,
) -> Bar:
    """Cria uma barra sintética para testes."""
    return Bar(
        bar_date=bar_date,
        time_start=time_start,
        time_end=time_end,
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
        trades_count=100,
        financial_vol=1000000.0,
        aggressor_buy_qty=500,
        aggressor_sell_qty=500,
        delta=0,
        rlp_qty=0,
        auction_qty=0,
        vwap_bar=close,
        vwap_cumulative=close,
        max_single_trade=50,
        cum_delta=0,
        bar_number=bar_number,
        empty_bar=empty_bar,
    )


def make_indicators(
    ema_20=130000.0,
    ema_220=129500.0,
    atr_14=150.0,
    warmup_complete=True,
) -> Indicators:
    """Cria indicadores sintéticos para testes."""
    return Indicators(
        ema_9=ema_20 + 10,
        ema_20=ema_20,
        ema_21=ema_20 - 5,
        ema_220=ema_220,
        sma_200=ema_220 + 100,
        atr_14=atr_14,
        atr_10=atr_14 * 0.9,
        bollinger_upper=ema_20 + 2 * atr_14,
        bollinger_middle=ema_20,
        bollinger_lower=ema_20 - 2 * atr_14,
        poc=ema_20,
        value_area_high=ema_20 + atr_14,
        value_area_low=ema_20 - atr_14,
        is_trading_range=False,
        range_high=ema_20 + 2 * atr_14,
        range_low=ema_20 - 2 * atr_14,
        terco_superior=ema_20 + atr_14,
        terco_inferior=ema_20 - atr_14,
        daily_ref=DailyReference(
            prev_close=129800.0,
            prev_high=130200.0,
            prev_low=129600.0,
            pivot=129867.0,
            vwap_weekly=129900.0,
            vwap_monthly=129800.0,
            open_day=130000.0,
        ),
        macro=MacroContext(),
        warmup_complete=warmup_complete,
    )


# ============================================================
# TESTES SM6
# ============================================================

class TestSM6Instantiation:
    """Testes de instanciação da SM6."""
    
    def test_create_all_instances(self):
        """Deve criar 7 instâncias sem erro."""
        instances = create_sm6_instances()
        assert len(instances) == 7
    
    def test_instance_ids_unique(self):
        """IDs devem ser únicos."""
        instances = create_sm6_instances()
        ids = [i.instance_id for i in instances]
        assert len(ids) == len(set(ids))
    
    def test_initial_state_idle(self):
        """Estado inicial deve ser IDLE."""
        instances = create_sm6_instances()
        for inst in instances:
            assert inst.state == State.IDLE
    
    def test_assets_correct(self):
        """Ativos devem estar corretos."""
        instances = create_sm6_instances()
        win_count = sum(1 for i in instances if i.asset == Asset.WIN)
        wdo_count = sum(1 for i in instances if i.asset == Asset.WDO)
        # 6.1=WIN, 6.2=WDO, 6.3=WIN, 6.4=WDO, 6.5=WIN, 6.6=WDO, 6.7=WIN
        assert win_count == 4
        assert wdo_count == 3


class TestSM6OnBar:
    """Testes de processamento de barras da SM6."""
    
    def test_process_bars_no_crash(self):
        """Deve processar múltiplas barras sem crash."""
        inst = create_sm6_instances()[0]  # SM6_H2L2_WIN
        inst._warmup_complete = True
        inst.on_day_start(date(2024, 8, 1))
        
        indicators = make_indicators()
        
        # Simular 50 barras
        for i in range(50):
            bar = make_bar(
                time_start=time(9, 15 + (i * 5) // 60, (i * 5) % 60),
                bar_number=i + 1,
                open_=130000 + i * 10,
                high=130000 + i * 10 + 50,
                low=130000 + i * 10 - 50,
                close=130000 + i * 10 + 30,
            )
            inst.on_bar(bar, indicators)
        
        # Não deve crashar
        assert True
    
    def test_warmup_blocks_operation(self):
        """Não deve operar antes do warmup."""
        inst = create_sm6_instances()[0]
        inst.on_day_start(date(2024, 8, 1))
        
        indicators = make_indicators(warmup_complete=False)
        bar = make_bar()
        
        inst.on_bar(bar, indicators)
        assert inst.state == State.IDLE
    
    def test_horario_proibido(self):
        """Não deve operar em horário proibido."""
        inst = create_sm6_instances()[0]
        inst._warmup_complete = True
        inst.on_day_start(date(2024, 8, 1))
        
        indicators = make_indicators()
        
        # Barra antes do horário permitido
        bar = make_bar(time_start=time(9, 0))
        inst.on_bar(bar, indicators)
        assert inst.state == State.IDLE
    
    def test_day_reset(self):
        """Reset diário deve limpar estado."""
        inst = create_sm6_instances()[0]
        inst._warmup_complete = True
        inst._pullback_started = True
        inst._pullback_bars_count = 10
        inst._trend_direction = 1
        
        inst.on_day_start(date(2024, 8, 2))
        
        assert inst._pullback_started == False
        assert inst._pullback_bars_count == 0
        assert inst._trend_direction == 0


class TestSM6TrendDetection:
    """Testes de detecção de tendência da SM6."""
    
    def test_bull_trend_detected(self):
        """Deve detectar tendência de alta."""
        inst = create_sm6_instances()[0]
        inst._warmup_complete = True
        inst.on_day_start(date(2024, 8, 1))
        
        # Criar buffer com barras acima da EMA20
        ema20 = 130000.0
        for i in range(15):
            bar = make_bar(
                time_start=time(9, 15 + (i * 5) // 60, (i * 5) % 60),
                bar_number=i + 1,
                close=ema20 + 100 + i * 10,  # Sempre acima da EMA20
                open_=ema20 + 80 + i * 10,
                high=ema20 + 150 + i * 10,
                low=ema20 + 50 + i * 10,
            )
            inst._bars_buffer.append(bar)
        
        indicators = make_indicators(ema_20=ema20, ema_220=ema20 - 500)
        
        # Barra atual acima da EMA20
        current_bar = make_bar(
            time_start=time(10, 30),
            bar_number=16,
            close=ema20 + 250,
            open_=ema20 + 200,
            high=ema20 + 300,
            low=ema20 + 180,
        )
        
        trend = inst._detect_trend(current_bar, indicators)
        assert trend == 1  # Bull


# ============================================================
# TESTES SM7
# ============================================================

class TestSM7Instantiation:
    """Testes de instanciação da SM7."""
    
    def test_create_all_instances(self):
        """Deve criar 6 instâncias sem erro."""
        instances = create_sm7_instances()
        assert len(instances) == 6
    
    def test_instance_ids_unique(self):
        """IDs devem ser únicos."""
        instances = create_sm7_instances()
        ids = [i.instance_id for i in instances]
        assert len(ids) == len(set(ids))
    
    def test_initial_state_idle(self):
        """Estado inicial deve ser IDLE."""
        instances = create_sm7_instances()
        for inst in instances:
            assert inst.state == State.IDLE
    
    def test_entry_modes_correct(self):
        """Modos de entrada devem estar corretos."""
        instances = create_sm7_instances()
        # 7.1 e 7.2 = market, 7.3/7.4/7.6 = stop, 7.5 = market
        assert instances[0].entry_mode == 'market'  # 7.1
        assert instances[1].entry_mode == 'market'  # 7.2
        assert instances[2].entry_mode == 'stop'    # 7.3
        assert instances[3].entry_mode == 'stop'    # 7.4
        assert instances[4].entry_mode == 'market'  # 7.5
        assert instances[5].entry_mode == 'stop'    # 7.6


class TestSM7OnBar:
    """Testes de processamento de barras da SM7."""
    
    def test_process_bars_no_crash(self):
        """Deve processar múltiplas barras sem crash."""
        inst = create_sm7_instances()[0]  # SM7_BUY_SELL_CLOSE_WIN
        inst._warmup_complete = True
        inst.on_day_start(date(2024, 8, 1))
        
        indicators = make_indicators()
        
        # Simular 50 barras
        for i in range(50):
            bar = make_bar(
                time_start=time(9, 5 + (i * 5) // 60, (i * 5) % 60),
                bar_number=i + 1,
                open_=130000 + i * 20,
                high=130000 + i * 20 + 100,
                low=130000 + i * 20 - 20,
                close=130000 + i * 20 + 80,
            )
            inst.on_bar(bar, indicators)
        
        assert True
    
    def test_warmup_blocks_operation(self):
        """Não deve operar antes do warmup."""
        inst = create_sm7_instances()[0]
        inst.on_day_start(date(2024, 8, 1))
        
        indicators = make_indicators(warmup_complete=False)
        bar = make_bar()
        
        inst.on_bar(bar, indicators)
        assert inst.state == State.IDLE
    
    def test_horario_proibido(self):
        """Não deve operar após 15h."""
        inst = create_sm7_instances()[0]
        inst._warmup_complete = True
        inst.on_day_start(date(2024, 8, 1))
        
        indicators = make_indicators()
        bar = make_bar(time_start=time(15, 5))
        
        inst.on_bar(bar, indicators)
        assert inst.state == State.IDLE
    
    def test_day_reset(self):
        """Reset diário deve limpar estado."""
        inst = create_sm7_instances()[0]
        inst._warmup_complete = True
        inst._bars_one_side_count = 15
        inst._consecutive_trend_bars = 5
        inst._in_spike = True
        
        inst.on_day_start(date(2024, 8, 2))
        
        assert inst._bars_one_side_count == 0
        assert inst._consecutive_trend_bars == 0
        assert inst._in_spike == False


class TestSM7BreakoutScore:
    """Testes do cálculo de breakout score."""
    
    def test_strong_breakout_bar(self):
        """Barra forte deve ter score alto."""
        inst = create_sm7_instances()[0]
        inst._warmup_complete = True
        inst.on_day_start(date(2024, 8, 1))
        
        # Criar buffer com barra anterior
        prev_bar = make_bar(
            bar_number=1,
            open_=130000,
            high=130050,
            low=129950,
            close=130020,
        )
        inst._bars_buffer = [prev_bar]
        inst._range_high = 130050
        inst._range_low = 129950
        inst._consecutive_trend_bars = 3
        
        indicators = make_indicators(atr_14=100)
        
        # Barra de breakout forte: corpo grande, fecha no extremo, rompe range
        strong_bar = make_bar(
            bar_number=2,
            open_=130050,
            high=130300,
            low=130040,
            close=130290,  # Corpo = 240, range = 260, ratio = 92%
        )
        
        score = inst._calculate_breakout_score(strong_bar, indicators, direction=1)
        assert score >= 3  # Deve ter pelo menos 3 pontos
    
    def test_weak_bar_low_score(self):
        """Barra fraca (doji) deve ter score baixo."""
        inst = create_sm7_instances()[0]
        inst._warmup_complete = True
        inst.on_day_start(date(2024, 8, 1))
        
        prev_bar = make_bar(bar_number=1)
        inst._bars_buffer = [prev_bar]
        inst._range_high = 130100
        inst._range_low = 129900
        inst._consecutive_trend_bars = 0
        
        indicators = make_indicators(atr_14=150)
        
        # Doji: corpo pequeno
        doji = make_bar(
            bar_number=2,
            open_=130000,
            high=130050,
            low=129950,
            close=130010,  # Corpo = 10, range = 100, ratio = 10%
        )
        
        score = inst._calculate_breakout_score(doji, indicators, direction=1)
        assert score <= 2


class TestSM7Lateral:
    """Testes de detecção de regime lateral."""
    
    def test_lateral_blocks_entry(self):
        """Regime lateral deve bloquear entrada."""
        inst = create_sm7_instances()[0]
        inst._warmup_complete = True
        inst.on_day_start(date(2024, 8, 1))
        
        ema20 = 130000.0
        indicators = make_indicators(ema_20=ema20)
        
        # Criar barras que cruzam EMA20 repetidamente (lateral)
        for i in range(15):
            if i % 2 == 0:
                close = ema20 + 50
            else:
                close = ema20 - 50
            bar = make_bar(
                time_start=time(9, 15 + (i * 5) // 60, (i * 5) % 60),
                bar_number=i + 1,
                close=close,
                open_=close - 20,
                high=close + 30,
                low=close - 60,
            )
            inst._bars_buffer.append(bar)
        
        is_lat = inst._is_lateral(bar, indicators)
        assert is_lat == True


# ============================================================
# MAIN
# ============================================================

if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
