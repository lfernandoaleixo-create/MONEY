"""
Testes do Sprint 3 — Metrics Engine + Report Generator.
=========================================================
Valida:
1. Cálculos matemáticos de métricas (Sharpe, Kelly, Drawdown, PF).
2. Monte Carlo Simulation (reprodutibilidade, percentis).
3. Walk-Forward Analysis (split correto, critério de aprovação).
4. Exportação CSV/JSON/Markdown.
5. Geração de gráficos (sem crash).
6. Integração end-to-end: Runner → Metrics → Report.
"""

import sys
import os
import json
import pytest
from datetime import date, time, datetime
from typing import List

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Trade, Asset, ExitReason
from engines.metrics_engine import (
    MetricsEngine, PerformanceMetrics, MonteCarloResult, WalkForwardResult
)
from engines.report_generator import ReportGenerator


# ================================================================
# HELPERS
# ================================================================

def make_trade(pnl: float, instance_id: str = "SM1_TEST",
               direction: int = 1, exit_date: str = "2024-06-15",
               exit_hour: int = 10, bars_held: int = 5,
               commission: float = 0.50) -> Trade:
    """Cria um trade sintético para testes."""
    return Trade(
        instance_id=instance_id,
        asset=Asset.WIN,
        direction=direction,
        entry_time=datetime(2024, 6, 15, 9, 30),
        entry_price=120000.0,
        exit_time=datetime.fromisoformat(f"{exit_date}T{exit_hour:02d}:00:00"),
        exit_price=120000.0 + (pnl / 0.20),  # point_value WIN = 0.20
        qty=1,
        gross_pnl=pnl + commission,
        net_pnl=pnl,
        exit_reason=ExitReason.TARGET if pnl > 0 else ExitReason.STOP,
        max_favorable_excursion=abs(pnl) * 1.2 if pnl > 0 else abs(pnl) * 0.3,
        max_adverse_excursion=abs(pnl) * 0.3 if pnl > 0 else abs(pnl),
        bars_held=bars_held,
        commission=commission,
        slippage_cost=0.0,
    )


def make_sample_trades(n_wins: int = 60, n_losses: int = 40,
                       avg_win: float = 200.0, avg_loss: float = -150.0) -> List[Trade]:
    """Cria uma lista de trades com distribuição controlada."""
    trades = []
    
    # Gerar trades ao longo de 2024
    day_counter = 0
    for i in range(n_wins):
        day_counter += 1
        d = date(2024, 1, 1) + __import__('datetime').timedelta(days=day_counter)
        if d.weekday() >= 5:
            day_counter += 2
            d = date(2024, 1, 1) + __import__('datetime').timedelta(days=day_counter)
        trades.append(make_trade(
            pnl=avg_win + (i % 5) * 10,  # Variação
            exit_date=d.isoformat(),
            exit_hour=10 + (i % 7),
        ))
    
    for i in range(n_losses):
        day_counter += 1
        d = date(2024, 1, 1) + __import__('datetime').timedelta(days=day_counter)
        if d.weekday() >= 5:
            day_counter += 2
            d = date(2024, 1, 1) + __import__('datetime').timedelta(days=day_counter)
        trades.append(make_trade(
            pnl=avg_loss - (i % 3) * 10,  # Variação
            exit_date=d.isoformat(),
            exit_hour=11 + (i % 5),
        ))
    
    return trades


# ================================================================
# TESTES DO METRICS ENGINE
# ================================================================

class TestMetricsEngine:
    """Testes de cálculos matemáticos do Metrics Engine."""

    def test_win_rate_calculation(self):
        """Verifica cálculo correto do win rate."""
        trades = [
            make_trade(100),
            make_trade(200),
            make_trade(-50),
            make_trade(150),
            make_trade(-100),
        ]
        
        engine = MetricsEngine()
        metrics = engine.calculate(trades)
        
        assert metrics.total_trades == 5
        assert metrics.total_wins == 3
        assert metrics.total_losses == 2
        assert abs(metrics.win_rate - 0.6) < 0.001

    def test_profit_factor_calculation(self):
        """Verifica cálculo correto do profit factor."""
        trades = [
            make_trade(200),
            make_trade(300),
            make_trade(-100),
            make_trade(-100),
        ]
        
        engine = MetricsEngine()
        metrics = engine.calculate(trades)
        
        # PF = 500 / 200 = 2.5
        assert abs(metrics.profit_factor - 2.5) < 0.01

    def test_expectancy_calculation(self):
        """Verifica cálculo correto da expectância."""
        trades = [
            make_trade(200),
            make_trade(-100),
            make_trade(200),
            make_trade(-100),
        ]
        
        engine = MetricsEngine()
        metrics = engine.calculate(trades)
        
        # Expectância = (200 - 100 + 200 - 100) / 4 = 50
        assert abs(metrics.expectancy - 50.0) < 0.01

    def test_max_drawdown_calculation(self):
        """Verifica cálculo correto do max drawdown."""
        # Sequência: +100, +100, -300, +50
        # Equity: 0, 100, 200, -100, -50
        # Peak: 200, DD = 200 - (-100) = 300
        trades = [
            make_trade(100, exit_date="2024-01-02"),
            make_trade(100, exit_date="2024-01-03"),
            make_trade(-300, exit_date="2024-01-04"),
            make_trade(50, exit_date="2024-01-05"),
        ]
        
        engine = MetricsEngine()
        metrics = engine.calculate(trades)
        
        assert abs(metrics.max_drawdown_abs - 300.0) < 0.01

    def test_kelly_fraction_calculation(self):
        """Verifica cálculo correto da fração de Kelly."""
        engine = MetricsEngine()
        
        # Kelly = W - (1-W)/R
        # W=0.6, R=2.0 → Kelly = 0.6 - 0.4/2.0 = 0.6 - 0.2 = 0.4
        # Mas limitado a 0.25
        kelly = engine._calculate_kelly(0.6, 2.0)
        assert abs(kelly - 0.25) < 0.001  # Capped at 25%
        
        # W=0.5, R=1.5 → Kelly = 0.5 - 0.5/1.5 = 0.5 - 0.333 = 0.167
        kelly = engine._calculate_kelly(0.5, 1.5)
        assert abs(kelly - 0.167) < 0.01
        
        # Estratégia não lucrativa: W=0.3, R=1.0 → Kelly = 0.3 - 0.7 = -0.4 → 0
        kelly = engine._calculate_kelly(0.3, 1.0)
        assert kelly == 0.0

    def test_sharpe_ratio_positive(self):
        """Verifica que Sharpe é positivo para estratégia lucrativa."""
        trades = make_sample_trades(n_wins=60, n_losses=40, avg_win=200, avg_loss=-100)
        
        engine = MetricsEngine()
        metrics = engine.calculate(trades)
        
        assert metrics.sharpe_ratio > 0

    def test_consecutive_wins_losses(self):
        """Verifica contagem de sequências consecutivas."""
        trades = [
            make_trade(100, exit_date="2024-01-02"),
            make_trade(100, exit_date="2024-01-03"),
            make_trade(100, exit_date="2024-01-04"),
            make_trade(-50, exit_date="2024-01-05"),
            make_trade(-50, exit_date="2024-01-08"),
            make_trade(100, exit_date="2024-01-09"),
        ]
        
        engine = MetricsEngine()
        metrics = engine.calculate(trades)
        
        assert metrics.max_consecutive_wins == 3
        assert metrics.max_consecutive_losses == 2

    def test_empty_trades_list(self):
        """Verifica que lista vazia retorna métricas zeradas."""
        engine = MetricsEngine()
        metrics = engine.calculate([])
        
        assert metrics.total_trades == 0
        assert metrics.win_rate == 0.0
        assert metrics.profit_factor == 0.0


# ================================================================
# TESTES DO MONTE CARLO
# ================================================================

class TestMonteCarlo:
    """Testes da simulação Monte Carlo."""

    def test_reproducibility(self):
        """Verifica que Monte Carlo é reprodutível com mesma seed."""
        trades = make_sample_trades()
        engine = MetricsEngine()
        
        mc1 = engine.monte_carlo(trades, seed=42)
        mc2 = engine.monte_carlo(trades, seed=42)
        
        assert mc1.drawdown_95 == mc2.drawdown_95
        assert mc1.equity_median == mc2.equity_median

    def test_drawdown_percentiles_ordered(self):
        """Verifica que percentis de drawdown estão em ordem crescente."""
        trades = make_sample_trades()
        engine = MetricsEngine()
        
        mc = engine.monte_carlo(trades)
        
        assert mc.drawdown_median <= mc.drawdown_95
        assert mc.drawdown_95 <= mc.drawdown_99

    def test_ruin_probability_bounded(self):
        """Verifica que probabilidade de ruína está entre 0 e 1."""
        trades = make_sample_trades()
        engine = MetricsEngine()
        
        mc = engine.monte_carlo(trades, capital_risk=50000)
        
        assert 0.0 <= mc.ruin_probability <= 1.0


# ================================================================
# TESTES DO WALK-FORWARD
# ================================================================

class TestWalkForward:
    """Testes da Walk-Forward Analysis."""

    def test_split_date_correct(self):
        """Verifica que o split divide corretamente os trades."""
        # Trades antes e depois de 2025-01-01
        trades = [
            make_trade(100, exit_date="2024-06-15"),
            make_trade(200, exit_date="2024-09-15"),
            make_trade(-50, exit_date="2024-12-15"),
            make_trade(150, exit_date="2025-03-15"),
            make_trade(-80, exit_date="2025-06-15"),
        ]
        
        engine = MetricsEngine()
        wf = engine.walk_forward(trades, split_date=date(2025, 1, 1))
        
        assert wf.in_sample_trades == 3
        assert wf.out_sample_trades == 2

    def test_valid_strategy_passes(self):
        """Verifica que estratégia consistente passa no WFA."""
        # In-sample: PF = 2.0, Out-sample: PF = 1.8 → degradação = 10% → válida
        in_trades = [
            make_trade(200, exit_date="2024-03-15"),
            make_trade(200, exit_date="2024-06-15"),
            make_trade(-100, exit_date="2024-09-15"),
            make_trade(-100, exit_date="2024-12-15"),
        ]
        out_trades = [
            make_trade(180, exit_date="2025-03-15"),
            make_trade(180, exit_date="2025-06-15"),
            make_trade(-100, exit_date="2025-09-15"),
            make_trade(-100, exit_date="2025-12-15"),
        ]
        
        engine = MetricsEngine()
        wf = engine.walk_forward(in_trades + out_trades, split_date=date(2025, 1, 1))
        
        assert wf.is_valid is True
        assert wf.degradation_pct < 30.0


# ================================================================
# TESTES DO REPORT GENERATOR
# ================================================================

class TestReportGenerator:
    """Testes de exportação e geração de gráficos."""

    def setup_method(self):
        """Setup: criar diretório temporário."""
        self.output_dir = '/tmp/test_reports'
        os.makedirs(self.output_dir, exist_ok=True)

    def test_csv_export(self):
        """Verifica que CSV é gerado corretamente."""
        trades = [make_trade(100), make_trade(-50)]
        
        gen = ReportGenerator(self.output_dir, "TEST")
        filepath = gen.export_trades_csv(trades)
        
        assert os.path.exists(filepath)
        with open(filepath) as f:
            lines = f.readlines()
        assert len(lines) == 3  # Header + 2 trades

    def test_json_export(self):
        """Verifica que JSON é gerado com métricas corretas."""
        trades = [make_trade(100), make_trade(200), make_trade(-50)]
        
        engine = MetricsEngine()
        metrics = engine.calculate(trades, instance_id="TEST")
        
        gen = ReportGenerator(self.output_dir, "TEST")
        filepath = gen.export_metrics_json(metrics)
        
        assert os.path.exists(filepath)
        with open(filepath) as f:
            data = json.load(f)
        assert data['metrics']['total_trades'] == 3
        assert data['metrics']['win_rate'] > 0.5

    def test_markdown_export(self):
        """Verifica que relatório Markdown é gerado."""
        trades = make_sample_trades()
        engine = MetricsEngine()
        metrics = engine.calculate(trades, instance_id="TEST")
        report_text = engine.format_report(metrics)
        
        gen = ReportGenerator(self.output_dir, "TEST")
        filepath = gen.export_report_markdown(report_text)
        
        assert os.path.exists(filepath)
        with open(filepath) as f:
            content = f.read()
        assert "Manus e Fernando" in content
        assert "Win Rate" in content

    def test_equity_curve_plot(self):
        """Verifica que gráfico de equity é gerado sem crash."""
        trades = make_sample_trades()
        
        gen = ReportGenerator(self.output_dir, "TEST")
        filepath = gen.plot_equity_curve(trades)
        
        assert os.path.exists(filepath)
        assert os.path.getsize(filepath) > 1000  # PNG não-vazio

    def test_pnl_distribution_plot(self):
        """Verifica que histograma de PnL é gerado sem crash."""
        trades = make_sample_trades()
        
        gen = ReportGenerator(self.output_dir, "TEST")
        filepath = gen.plot_pnl_distribution(trades)
        
        assert os.path.exists(filepath)
        assert os.path.getsize(filepath) > 1000

    def test_monthly_returns_plot(self):
        """Verifica que gráfico mensal é gerado sem crash."""
        trades = make_sample_trades()
        
        gen = ReportGenerator(self.output_dir, "TEST")
        filepath = gen.plot_monthly_returns(trades)
        
        assert os.path.exists(filepath)
        assert os.path.getsize(filepath) > 1000

    def test_full_report_generation(self):
        """Verifica que generate_full_report() gera todos os arquivos."""
        trades = make_sample_trades()
        
        gen = ReportGenerator(self.output_dir, "FULL_TEST")
        files = gen.generate_full_report(trades)
        
        assert 'csv' in files
        assert 'json' in files
        assert 'markdown' in files
        assert 'equity_curve' in files
        assert 'pnl_distribution' in files
        assert 'monthly_returns' in files
        
        for key, path in files.items():
            assert os.path.exists(path), f"Arquivo não encontrado: {key} → {path}"


# ================================================================
# TESTE DE INTEGRAÇÃO: RUNNER → METRICS → REPORT
# ================================================================

class TestIntegrationSprint3:
    """Teste end-to-end: BacktestRunner gera trades, MetricsEngine calcula, ReportGenerator exporta."""

    def test_full_pipeline(self):
        """Roda o pipeline completo contra WIN_2024."""
        from engines.backtest_runner import BacktestRunner
        from strategies.base_strategy import BaseStrategy
        from core.models import Bar, Indicators, Order, OrderType
        
        class SimpleLongStrategy(BaseStrategy):
            """Compra na barra 10 de cada dia."""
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
                        qty=1,
                        price=bar.high + 5,
                        stop_loss=bar.low - 200,
                        take_profit=bar.high + 405,
                        bars_valid=5,
                    )
                    self.submit_order(order)
        
        strategy = SimpleLongStrategy({
            'id': 'SM1_INTEGRATION_TEST',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 1,
        })
        
        config = {
            'parquet_path': '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
            'asset': Asset.WIN,
            'strategies': [strategy],
            'verbose': False,
        }
        
        # Rodar backtest
        runner = BacktestRunner(config)
        results = runner.run()
        
        trades = results['trades']
        assert len(trades) > 0
        
        # Calcular métricas
        engine = MetricsEngine(capital_inicial=100_000)
        metrics = engine.calculate(trades, instance_id='SM1_INTEGRATION_TEST', asset='WIN')
        
        assert metrics.total_trades > 0
        assert metrics.win_rate >= 0.0
        assert metrics.win_rate <= 1.0
        
        # Monte Carlo
        mc = engine.monte_carlo(trades)
        assert mc.n_simulations == 10_000
        assert mc.drawdown_95 > 0
        
        # Walk-Forward (pode não ter trades suficientes em ambos os períodos)
        wf = engine.walk_forward(trades, split_date=date(2024, 7, 1))
        
        # Gerar relatório completo
        output_dir = '/tmp/test_integration_sprint3'
        gen = ReportGenerator(output_dir, 'SM1_INTEGRATION_TEST')
        files = gen.generate_full_report(trades)
        
        # Verificar que todos os arquivos existem
        for key, path in files.items():
            assert os.path.exists(path), f"Arquivo não gerado: {key}"
        
        # Verificar conteúdo do JSON
        with open(files['json']) as f:
            data = json.load(f)
        assert data['metrics']['total_trades'] == metrics.total_trades
        
        print(f"\n{'='*60}")
        print(f"INTEGRAÇÃO SPRINT 3 — RESULTADO:")
        print(f"  Trades: {metrics.total_trades}")
        print(f"  Win Rate: {metrics.win_rate*100:.1f}%")
        print(f"  Profit Factor: {metrics.profit_factor:.2f}")
        print(f"  Sharpe: {metrics.sharpe_ratio:.2f}")
        print(f"  Max DD: R$ {metrics.max_drawdown_abs:,.2f}")
        print(f"  Kelly: {metrics.kelly_fraction*100:.1f}%")
        print(f"  MC DD 95%: R$ {mc.drawdown_95:,.2f}")
        print(f"  Arquivos gerados: {len(files)}")
        print(f"{'='*60}")


# ================================================================
# EXECUÇÃO
# ================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
