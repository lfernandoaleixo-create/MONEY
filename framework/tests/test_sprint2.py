"""
Testes do Sprint 2 — BaseStrategy + Portfolio Manager + BacktestRunner.
========================================================================
Valida:
1. BaseStrategy: máquina de estados, callbacks, queries, ações.
2. Portfolio Manager: regras de precedência, limites de exposição, correlação.
3. BacktestRunner: orquestração end-to-end com estratégia dummy contra dados reais.
"""

import sys
import pytest
from datetime import date, time, datetime
from typing import List

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason, ContractSpecs,
    DailyReference, MacroContext
)
from strategies.base_strategy import BaseStrategy
from engines.portfolio_manager import PortfolioManager, OrderDecision
from engines.execution_engine import ExecutionEngine


# ================================================================
# HELPERS
# ================================================================

def make_bar(bar_number=1, open_=120000, high=120100, low=119900, close=120050,
             volume=1000, delta=100, date_='2024-01-02', time_start='09:05:00'):
    """Cria uma barra sintética para testes."""
    return Bar(
        bar_date=date.fromisoformat(date_),
        time_start=time.fromisoformat(time_start),
        time_end=time.fromisoformat('09:09:59'),
        open=float(open_),
        high=float(high),
        low=float(low),
        close=float(close),
        volume=volume,
        trades_count=500,
        financial_vol=1e9,
        aggressor_buy_qty=600,
        aggressor_sell_qty=400,
        delta=delta,
        rlp_qty=100,
        auction_qty=0,
        vwap_bar=float(close),
        vwap_cumulative=float(close),
        max_single_trade=50,
        cum_delta=delta,
        bar_number=bar_number,
        empty_bar=False,
    )


def make_indicators(warmup=True, ema_20=120000, atr_14=150):
    """Cria indicadores sintéticos para testes."""
    return Indicators(
        ema_9=120000,
        ema_20=ema_20,
        ema_21=120000,
        ema_220=119500,
        atr_14=atr_14,
        bollinger_upper=120300,
        bollinger_middle=120000,
        bollinger_lower=119700,
        poc=120000,
        value_area_high=120200,
        value_area_low=119800,
        is_trading_range=False,
        daily_ref=DailyReference(),
        macro=MacroContext(),
        warmup_complete=warmup,
    )


class DummyLongStrategy(BaseStrategy):
    """Estratégia dummy que compra na barra 10 de cada dia."""
    
    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        if not self.can_trade():
            return
        if self.is_positioned() or self.is_armed():
            return
        if bar.bar_number == 10:
            order = Order(
                instance_id=self.instance_id,
                direction=1,
                order_type=OrderType.STOP,
                qty=self.lot_size,
                price=bar.high + 5,
                stop_loss=bar.low - 200,
                take_profit=bar.high + 405,
                bars_valid=5,
            )
            self.submit_order(order)


class DummyShortStrategy(BaseStrategy):
    """Estratégia dummy que vende na barra 15 de cada dia."""
    
    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        if not self.can_trade():
            return
        if self.is_positioned() or self.is_armed():
            return
        if bar.bar_number == 15:
            order = Order(
                instance_id=self.instance_id,
                direction=-1,
                order_type=OrderType.STOP,
                qty=self.lot_size,
                price=bar.low - 5,
                stop_loss=bar.high + 200,
                take_profit=bar.low - 405,
                bars_valid=5,
            )
            self.submit_order(order)


# ================================================================
# TESTES DA BASE STRATEGY
# ================================================================

class TestBaseStrategy:
    """Testes da classe BaseStrategy."""

    def test_initialization(self):
        """Verifica que a strategy inicializa corretamente."""
        config = {
            'id': 'SM1_CLASSICA_LONG_TREND_WIN',
            'asset': Asset.WIN,
            'params': {'stop_pts': 200, 'target_pts': 400},
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1],
            'lot_size': 5,
            'description': 'A Clássica - Long em Tendência',
        }
        strategy = DummyLongStrategy(config)
        
        assert strategy.instance_id == 'SM1_CLASSICA_LONG_TREND_WIN'
        assert strategy.asset == Asset.WIN
        assert strategy.state == State.IDLE
        assert strategy.lot_size == 5
        assert strategy.max_daily_trades == 2
        assert strategy.time_stop_bars == 20
        assert strategy.position is None
        assert strategy._daily_trades == 0

    def test_can_trade_warmup_not_complete(self):
        """Verifica que can_trade() retorna False antes do warmup."""
        config = {'id': 'TEST', 'asset': Asset.WIN}
        strategy = DummyLongStrategy(config)
        assert strategy.can_trade() is False

    def test_can_trade_after_warmup(self):
        """Verifica que can_trade() retorna True após warmup."""
        config = {'id': 'TEST', 'asset': Asset.WIN}
        strategy = DummyLongStrategy(config)
        strategy._set_warmup_complete(True)
        assert strategy.can_trade() is True

    def test_can_trade_blocked(self):
        """Verifica que can_trade() retorna False quando bloqueada."""
        config = {'id': 'TEST', 'asset': Asset.WIN}
        strategy = DummyLongStrategy(config)
        strategy._set_warmup_complete(True)
        strategy._block("Teste de bloqueio")
        assert strategy.can_trade() is False

    def test_can_trade_daily_limit(self):
        """Verifica que can_trade() retorna False após atingir limite diário."""
        config = {'id': 'TEST', 'asset': Asset.WIN, 'max_daily_trades': 2}
        strategy = DummyLongStrategy(config)
        strategy._set_warmup_complete(True)
        strategy._daily_trades = 2
        assert strategy.can_trade() is False

    def test_submit_order_transitions_to_armed(self):
        """Verifica que submit_order() transita de IDLE para ARMED."""
        config = {'id': 'SM1_TEST', 'asset': Asset.WIN, 'lot_size': 1}
        strategy = DummyLongStrategy(config)
        strategy._set_warmup_complete(True)
        
        bar = make_bar(bar_number=10)
        indicators = make_indicators()
        strategy.on_bar(bar, indicators)
        
        assert strategy.state == State.ARMED
        assert len(strategy._pending_orders) == 1

    def test_on_order_filled_transitions_to_positioned(self):
        """Verifica que on_order_filled() transita para POSITIONED."""
        config = {'id': 'TEST', 'asset': Asset.WIN}
        strategy = DummyLongStrategy(config)
        
        order = Order(instance_id='TEST', direction=1, order_type=OrderType.STOP,
                      qty=1, price=120000)
        strategy.on_order_filled(order, 120005.0)
        
        assert strategy.state == State.POSITIONED
        assert strategy._bars_since_entry == 0

    def test_on_position_closed_transitions_to_finished(self):
        """Verifica que on_position_closed() transita para FINISHED."""
        config = {'id': 'TEST', 'asset': Asset.WIN}
        strategy = DummyLongStrategy(config)
        strategy.state = State.POSITIONED
        strategy.position = Position(
            instance_id='TEST', direction=1, qty=1, entry_price=120000,
            entry_time=datetime.now(), stop_loss=119800, take_profit=120400,
            asset=Asset.WIN, order_id='abc'
        )
        
        trade = Trade(instance_id='TEST', net_pnl=100.0, exit_reason=ExitReason.TARGET)
        strategy.on_position_closed(trade)
        
        assert strategy.state == State.FINISHED
        assert strategy._daily_trades == 1
        assert strategy._daily_pnl == 100.0
        assert strategy.position is None

    def test_on_day_start_resets_counters(self):
        """Verifica que on_day_start() reseta contadores diários."""
        config = {'id': 'TEST', 'asset': Asset.WIN}
        strategy = DummyLongStrategy(config)
        strategy._daily_trades = 3
        strategy._daily_pnl = 500.0
        strategy.state = State.FINISHED
        
        strategy.on_day_start(date(2024, 1, 3))
        
        assert strategy._daily_trades == 0
        assert strategy._daily_pnl == 0.0
        assert strategy.state == State.IDLE

    def test_update_stop_only_tightens_long(self):
        """Verifica que update_stop() só aperta para Long."""
        config = {'id': 'TEST', 'asset': Asset.WIN}
        strategy = DummyLongStrategy(config)
        strategy.position = Position(
            instance_id='TEST', direction=1, qty=1, entry_price=120000,
            entry_time=datetime.now(), stop_loss=119800, take_profit=120400,
            asset=Asset.WIN, order_id='abc'
        )
        
        # Tentar apertar (deve funcionar)
        strategy.update_stop(119900)
        assert strategy.position.stop_loss == 119900
        
        # Tentar afastar (deve ser ignorado)
        strategy.update_stop(119700)
        assert strategy.position.stop_loss == 119900  # Não mudou

    def test_update_stop_only_tightens_short(self):
        """Verifica que update_stop() só aperta para Short."""
        config = {'id': 'TEST', 'asset': Asset.WIN}
        strategy = DummyShortStrategy(config)
        strategy.position = Position(
            instance_id='TEST', direction=-1, qty=1, entry_price=120000,
            entry_time=datetime.now(), stop_loss=120200, take_profit=119600,
            asset=Asset.WIN, order_id='abc'
        )
        
        # Tentar apertar (deve funcionar)
        strategy.update_stop(120100)
        assert strategy.position.stop_loss == 120100
        
        # Tentar afastar (deve ser ignorado)
        strategy.update_stop(120300)
        assert strategy.position.stop_loss == 120100  # Não mudou

    def test_time_stop_check(self):
        """Verifica que _check_time_stop() funciona corretamente."""
        config = {'id': 'TEST', 'asset': Asset.WIN, 'time_stop_bars': 10}
        strategy = DummyLongStrategy(config)
        strategy.position = Position(
            instance_id='TEST', direction=1, qty=1, entry_price=120000,
            entry_time=datetime.now(), stop_loss=119800, take_profit=120400,
            asset=Asset.WIN, order_id='abc'
        )
        
        strategy._bars_since_entry = 9
        assert strategy._check_time_stop() is False
        
        strategy._bars_since_entry = 10
        assert strategy._check_time_stop() is True


# ================================================================
# TESTES DO PORTFOLIO MANAGER
# ================================================================

class TestPortfolioManager:
    """Testes do Portfolio Manager."""

    def _make_pm_with_strategies(self):
        """Cria um PM com estratégias registradas."""
        pm = PortfolioManager()
        
        strategies = [
            DummyLongStrategy({'id': 'SM1_CLASSICA_WIN', 'asset': Asset.WIN, 'lot_size': 5}),
            DummyLongStrategy({'id': 'SM6_PULLBACK_WIN', 'asset': Asset.WIN, 'lot_size': 3}),
            DummyLongStrategy({'id': 'SM7_MOMENTUM_WIN', 'asset': Asset.WIN, 'lot_size': 3}),
            DummyLongStrategy({'id': 'SM8_FADER_WIN', 'asset': Asset.WIN, 'lot_size': 2}),
            DummyLongStrategy({'id': 'SM1_CLASSICA_WDO', 'asset': Asset.WDO, 'lot_size': 5}),
        ]
        
        for s in strategies:
            s._set_warmup_complete(True)
            pm.register_strategy(s)
        
        return pm, strategies

    def test_approve_single_order(self):
        """Verifica que uma única ordem é aprovada sem conflitos."""
        pm, strategies = self._make_pm_with_strategies()
        
        order = Order(instance_id='SM1_CLASSICA_WIN', direction=1,
                      order_type=OrderType.STOP, qty=5, price=120000)
        
        decisions = pm.evaluate_orders([order])
        assert len(decisions) == 1
        assert decisions[0].approved is True

    def test_reject_blocked_instance(self):
        """Verifica que ordens de instâncias bloqueadas são rejeitadas."""
        pm, strategies = self._make_pm_with_strategies()
        strategies[0]._block("Teste")
        
        order = Order(instance_id='SM1_CLASSICA_WIN', direction=1,
                      order_type=OrderType.STOP, qty=5, price=120000)
        
        decisions = pm.evaluate_orders([order])
        assert decisions[0].approved is False
        assert "bloqueada" in decisions[0].reason.lower()

    def test_reject_daily_limit_exceeded(self):
        """Verifica rejeição quando limite diário atingido."""
        pm, strategies = self._make_pm_with_strategies()
        strategies[0].max_daily_trades = 2
        strategies[0]._daily_trades = 2
        
        order = Order(instance_id='SM1_CLASSICA_WIN', direction=1,
                      order_type=OrderType.STOP, qty=5, price=120000)
        
        decisions = pm.evaluate_orders([order])
        assert decisions[0].approved is False
        assert "limite" in decisions[0].reason.lower()

    def test_precedence_sm1_wins_over_sm6(self):
        """Verifica que SM1 tem precedência sobre SM6 (menor número)."""
        pm, strategies = self._make_pm_with_strategies()
        
        orders = [
            Order(instance_id='SM1_CLASSICA_WIN', direction=1,
                  order_type=OrderType.STOP, qty=5, price=120000),
            Order(instance_id='SM6_PULLBACK_WIN', direction=1,
                  order_type=OrderType.STOP, qty=3, price=120000),
        ]
        
        decisions = pm.evaluate_orders(orders)
        approved = [d for d in decisions if d.approved]
        rejected = [d for d in decisions if not d.approved]
        
        assert len(approved) == 1
        assert approved[0].order.instance_id == 'SM1_CLASSICA_WIN'
        assert len(rejected) == 1
        assert rejected[0].order.instance_id == 'SM6_PULLBACK_WIN'

    def test_exposure_limit_win(self):
        """Verifica que o limite de 1 posição WIN é respeitado."""
        pm, strategies = self._make_pm_with_strategies()
        
        # Simular que já tem posição WIN
        pos = Position(instance_id='SM1_CLASSICA_WIN', direction=1, qty=5,
                       entry_price=120000, entry_time=datetime.now(),
                       stop_loss=119800, take_profit=120400, asset=Asset.WIN,
                       order_id='abc')
        pm.on_position_opened(pos)
        
        # Tentar abrir outra posição WIN
        order = Order(instance_id='SM6_PULLBACK_WIN', direction=1,
                      order_type=OrderType.STOP, qty=3, price=120100)
        
        decisions = pm.evaluate_orders([order])
        assert decisions[0].approved is False
        assert "limite" in decisions[0].reason.lower()

    def test_correlation_reduction(self):
        """Verifica que ordens WIN+WDO na mesma direção sofrem redução de lote."""
        pm, strategies = self._make_pm_with_strategies()
        
        orders = [
            Order(instance_id='SM1_CLASSICA_WIN', direction=1,
                  order_type=OrderType.STOP, qty=10, price=120000),
            Order(instance_id='SM1_CLASSICA_WDO', direction=1,
                  order_type=OrderType.STOP, qty=10, price=5800),
        ]
        
        decisions = pm.evaluate_orders(orders)
        approved = [d for d in decisions if d.approved]
        
        # Ambas devem ser aprovadas mas com lote reduzido
        assert len(approved) == 2
        for d in approved:
            assert d.final_qty == 5  # 10 * 0.5 = 5

    def test_sm8_no_correlation_reduction(self):
        """Verifica que SM8 não sofre redução por correlação."""
        pm, strategies = self._make_pm_with_strategies()
        
        # Adicionar SM8 WDO
        sm8_wdo = DummyLongStrategy({'id': 'SM8_FADER_WDO', 'asset': Asset.WDO, 'lot_size': 2})
        sm8_wdo._set_warmup_complete(True)
        pm.register_strategy(sm8_wdo)
        
        orders = [
            Order(instance_id='SM8_FADER_WIN', direction=1,
                  order_type=OrderType.STOP, qty=4, price=120000),
            Order(instance_id='SM8_FADER_WDO', direction=1,
                  order_type=OrderType.STOP, qty=4, price=5800),
        ]
        
        decisions = pm.evaluate_orders(orders)
        approved = [d for d in decisions if d.approved]
        
        # SM8 não sofre redução
        assert len(approved) == 2
        for d in approved:
            assert d.final_qty == 4  # Sem redução

    def test_max_total_positions(self):
        """Verifica que o limite total de 2 posições é respeitado."""
        pm, strategies = self._make_pm_with_strategies()
        
        # Simular 2 posições já abertas
        pos1 = Position(instance_id='SM1_CLASSICA_WIN', direction=1, qty=5,
                        entry_price=120000, entry_time=datetime.now(),
                        stop_loss=119800, take_profit=120400, asset=Asset.WIN,
                        order_id='abc')
        pos2 = Position(instance_id='SM1_CLASSICA_WDO', direction=1, qty=5,
                        entry_price=5800, entry_time=datetime.now(),
                        stop_loss=5790, take_profit=5820, asset=Asset.WDO,
                        order_id='def')
        pm.on_position_opened(pos1)
        pm.on_position_opened(pos2)
        
        # Tentar abrir terceira (deve falhar)
        order = Order(instance_id='SM6_PULLBACK_WIN', direction=-1,
                      order_type=OrderType.STOP, qty=3, price=119900)
        
        decisions = pm.evaluate_orders([order])
        assert decisions[0].approved is False

    def test_day_start_resets_state(self):
        """Verifica que on_day_start() reseta o estado do PM."""
        pm, strategies = self._make_pm_with_strategies()
        pm.state.sm4_blocked_today = True
        pm.state.daily_trades_win = 5
        
        pm.on_day_start(date(2024, 1, 3))
        
        assert pm.state.sm4_blocked_today is False
        assert pm.state.daily_trades_win == 0


# ================================================================
# TESTE DE INTEGRAÇÃO: BACKTEST RUNNER COM DADOS REAIS
# ================================================================

class TestBacktestRunner:
    """Teste de integração do BacktestRunner com dados reais."""

    def test_runner_with_single_strategy(self):
        """Roda o Runner com uma estratégia dummy contra WIN_2024."""
        from engines.backtest_runner import BacktestRunner
        
        strategy = DummyLongStrategy({
            'id': 'SM1_DUMMY_LONG_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 1,
            'time_stop_bars': 50,
            'description': 'Dummy Long para teste',
        })
        
        config = {
            'parquet_path': '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
            'asset': Asset.WIN,
            'strategies': [strategy],
            'verbose': False,
        }
        
        runner = BacktestRunner(config)
        results = runner.run()
        
        # Verificações básicas
        assert results['total_bars'] == 27108
        assert results['total_days'] == 251
        assert results['total_trades'] > 0
        assert results['time_elapsed_s'] > 0
        assert results['bars_per_second'] > 100
        
        # Verificar consistência
        equity_from_trades = sum(t.net_pnl for t in results['trades'])
        assert abs(results['equity_final'] - equity_from_trades) < 0.01

    def test_runner_with_multiple_strategies(self):
        """Roda o Runner com 2 estratégias (long + short) contra WIN_2024."""
        from engines.backtest_runner import BacktestRunner
        
        long_strategy = DummyLongStrategy({
            'id': 'SM1_DUMMY_LONG_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 1,
        })
        
        short_strategy = DummyShortStrategy({
            'id': 'SM2_DUMMY_SHORT_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 1,
        })
        
        config = {
            'parquet_path': '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
            'asset': Asset.WIN,
            'strategies': [long_strategy, short_strategy],
            'verbose': False,
        }
        
        runner = BacktestRunner(config)
        results = runner.run()
        
        # Com PM ativo, apenas 1 posição WIN por vez
        # Ambas as strategies devem ter gerado trades
        assert results['total_trades'] > 0
        assert results['total_bars'] == 27108
        
        # Verificar que o PM bloqueou a segunda strategy quando a primeira estava posicionada
        long_trades = [t for t in results['trades'] if t.instance_id == 'SM1_DUMMY_LONG_WIN']
        short_trades = [t for t in results['trades'] if t.instance_id == 'SM2_DUMMY_SHORT_WIN']
        
        # Ambas devem ter operado (em barras diferentes)
        assert len(long_trades) > 0
        assert len(short_trades) > 0


# ================================================================
# EXECUÇÃO
# ================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
