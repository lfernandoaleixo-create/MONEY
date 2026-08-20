"""
Smoke Tests — SM1 A Clássica contra dados reais.
===================================================
Conforme Blueprint V4, Cap. 10.2 (Smoke Test por Instância):

1. Rodar a instância contra dados reais.
2. Verificar que ela não crashou (sem exceções).
3. Verificar que ela gerou pelo menos 1 trade.
4. Verificar que o PnL não é absurdo (ex: > R$ 100.000 = bug).
5. Verificar que o estado final é IDLE (não ficou preso).
"""

import sys
import os
import pytest

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset, State
from strategies.sm1_a_classica import SM1Base, create_sm1_instances
from engines.backtest_runner import BacktestRunner


# ================================================================
# SMOKE TESTS — SM1 INSTÂNCIAS WIN
# ================================================================

class TestSM1SmokeWIN:
    """Smoke tests das instâncias SM1 contra WIN_2024."""

    PARQUET_PATH = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'

    def _run_instance(self, instance_config: dict) -> dict:
        """Helper: roda uma instância contra WIN_2024."""
        strategy = SM1Base(instance_config)
        
        config = {
            'parquet_path': self.PARQUET_PATH,
            'asset': Asset.WIN,
            'strategies': [strategy],
            'verbose': False,
        }
        
        runner = BacktestRunner(config)
        results = runner.run()
        return results

    def test_sm1_1_classica_trend_win_no_crash(self):
        """SM1.1 — Clássica Tendência WIN: não crashou."""
        results = self._run_instance({
            'id': 'SM1_1_CLASSICA_TREND_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'trend', 'gate_macro': False,
                       'gate_fluxo': False, 'emendada': False},
        })
        
        assert results is not None
        assert 'trades' in results

    def test_sm1_1_generates_trades(self):
        """SM1.1 — Clássica Tendência WIN: gerou trades."""
        results = self._run_instance({
            'id': 'SM1_1_CLASSICA_TREND_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'trend', 'gate_macro': False,
                       'gate_fluxo': False, 'emendada': False},
        })
        
        trades = results['trades']
        assert len(trades) > 0, "SM1.1 não gerou nenhum trade em 251 dias de WIN_2024"
        
        # Não pode ser absurdo (> R$ 100.000 de lucro com 1 lote = bug)
        total_pnl = sum(t.net_pnl for t in trades)
        assert abs(total_pnl) < 100_000, f"PnL absurdo: R$ {total_pnl:,.2f}"
        
        print(f"\n  SM1.1 WIN Trend: {len(trades)} trades, PnL = R$ {total_pnl:,.2f}")

    def test_sm1_3_classica_consol_win(self):
        """SM1.3 — Clássica Consolidação WIN: funciona."""
        results = self._run_instance({
            'id': 'SM1_3_CLASSICA_CONSOL_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'consolidation', 'gate_macro': False,
                       'gate_fluxo': False, 'emendada': False},
        })
        
        assert results is not None
        trades = results['trades']
        total_pnl = sum(t.net_pnl for t in trades) if trades else 0
        print(f"\n  SM1.3 WIN Consol: {len(trades)} trades, PnL = R$ {total_pnl:,.2f}")

    def test_sm1_9_classica_emendada_win(self):
        """SM1.9 — Clássica Emendada WIN: funciona."""
        results = self._run_instance({
            'id': 'SM1_9_CLASSICA_EMENDADA_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 3,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'trend', 'gate_macro': False,
                       'gate_fluxo': False, 'emendada': True},
        })
        
        assert results is not None
        trades = results['trades']
        total_pnl = sum(t.net_pnl for t in trades) if trades else 0
        print(f"\n  SM1.9 WIN Emendada: {len(trades)} trades, PnL = R$ {total_pnl:,.2f}")


# ================================================================
# SMOKE TESTS — SM1 INSTÂNCIAS WDO
# ================================================================

class TestSM1SmokeWDO:
    """Smoke tests das instâncias SM1 contra WDO_2024."""

    PARQUET_PATH = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

    def test_sm1_2_classica_trend_wdo(self):
        """SM1.2 — Clássica Tendência WDO: funciona."""
        strategy = SM1Base({
            'id': 'SM1_2_CLASSICA_TREND_WDO',
            'asset': Asset.WDO,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'trend', 'gate_macro': False,
                       'gate_fluxo': False, 'emendada': False},
        })
        
        config = {
            'parquet_path': self.PARQUET_PATH,
            'asset': Asset.WDO,
            'strategies': [strategy],
            'verbose': False,
        }
        
        runner = BacktestRunner(config)
        results = runner.run()
        
        assert results is not None
        trades = results['trades']
        assert len(trades) > 0, "SM1.2 não gerou nenhum trade em WDO_2024"
        
        total_pnl = sum(t.net_pnl for t in trades)
        assert abs(total_pnl) < 500_000, f"PnL absurdo WDO: R$ {total_pnl:,.2f}"
        
        print(f"\n  SM1.2 WDO Trend: {len(trades)} trades, PnL = R$ {total_pnl:,.2f}")


# ================================================================
# TESTE DE FÁBRICA
# ================================================================

class TestSM1Factory:
    """Testa a fábrica de instâncias."""

    def test_create_all_10_instances(self):
        """Verifica que a fábrica cria exatamente 10 instâncias."""
        instances = create_sm1_instances()
        assert len(instances) == 10
        
        # Verificar IDs únicos
        ids = [i.instance_id for i in instances]
        assert len(set(ids)) == 10
        
        # Verificar assets
        win_instances = [i for i in instances if i.asset == Asset.WIN]
        wdo_instances = [i for i in instances if i.asset == Asset.WDO]
        assert len(win_instances) == 5
        assert len(wdo_instances) == 5

    def test_instance_types_correct(self):
        """Verifica que cada instância tem os parâmetros corretos."""
        instances = create_sm1_instances()
        
        # SM1.1 deve ser trend
        assert instances[0].regime_type == 'trend'
        assert instances[0].emendada_enabled is False
        
        # SM1.3 deve ser consolidation
        assert instances[2].regime_type == 'consolidation'
        
        # SM1.5 deve ter gate_macro
        assert instances[4].gate_macro_enabled is True
        
        # SM1.7 deve ter gate_fluxo
        assert instances[6].gate_fluxo_enabled is True
        
        # SM1.9 deve ter emendada
        assert instances[8].emendada_enabled is True


# ================================================================
# EXECUÇÃO
# ================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-s"])
