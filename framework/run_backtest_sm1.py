"""
Sprint 5 — Primeiro Backtest Real Completo
============================================
Roda SM1 A Clássica (instâncias 1.1 e 1.2) contra TODOS os Parquets disponíveis
(WIN 2023-2026 e WDO 2023-2026), gera relatório completo com métricas, gráficos e CSV.

Autores: Manus e Fernando
Data: 19/07/2026
"""

import sys
import os
import json
from datetime import datetime
from dataclasses import asdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset, Trade
from strategies.sm1_a_classica import SM1Base
from engines.backtest_runner import BacktestRunner
from engines.metrics_engine import MetricsEngine
from engines.report_generator import ReportGenerator


# ================================================================
# CONFIGURAÇÃO
# ================================================================

PARQUET_DIR = '/home/ubuntu/projeto_trading/dados/m5'
OUTPUT_DIR = '/home/ubuntu/projeto_trading/resultados/sm1_backtest_completo'

# Parquets disponíveis
PARQUETS = {
    'WIN': [
        ('WIN_2023', f'{PARQUET_DIR}/WIN_2023_M5.parquet'),
        ('WIN_2024', f'{PARQUET_DIR}/WIN_2024_M5.parquet'),
        ('WIN_2025', f'{PARQUET_DIR}/WIN_2025_M5.parquet'),
        ('WIN_2026', f'{PARQUET_DIR}/WIN_2026_M5.parquet'),
    ],
    'WDO': [
        ('WDO_2023', f'{PARQUET_DIR}/WDO_2023_M5.parquet'),
        ('WDO_2024', f'{PARQUET_DIR}/WDO_2024_M5.parquet'),
        ('WDO_2025', f'{PARQUET_DIR}/WDO_2025_M5.parquet'),
        ('WDO_2026', f'{PARQUET_DIR}/WDO_2026_M5.parquet'),
    ],
}

# Instâncias a rodar (SM1.1 Trend WIN e SM1.2 Trend WDO)
INSTANCES = {
    'SM1_1_TREND': {
        'id': 'SM1_1_CLASSICA_TREND',
        'asset': None,  # Será preenchido por período
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': False,
        },
    },
}


# ================================================================
# EXECUÇÃO
# ================================================================

def run_single_backtest(parquet_name: str, parquet_path: str, asset: Asset) -> dict:
    """Roda um backtest individual e retorna resultados."""
    print(f"  ▶ Rodando {parquet_name} ({asset.value})...", end=" ", flush=True)
    
    # Criar instância
    config = INSTANCES['SM1_1_TREND'].copy()
    config['id'] = f"SM1_1_CLASSICA_TREND_{asset.value}"
    config['asset'] = asset
    
    strategy = SM1Base(config)
    
    # Configurar runner
    runner_config = {
        'parquet_path': parquet_path,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    
    runner = BacktestRunner(runner_config)
    results = runner.run()
    
    trades = results.get('trades', [])
    total_pnl = sum(t.net_pnl for t in trades) if trades else 0
    
    print(f"{len(trades)} trades, PnL = R$ {total_pnl:,.2f}")
    
    return {
        'parquet_name': parquet_name,
        'asset': asset.value,
        'trades': trades,
        'total_pnl': total_pnl,
        'num_trades': len(trades),
    }


def run_all_backtests() -> dict:
    """Roda todos os backtests e consolida resultados."""
    all_results = {}
    all_trades_win = []
    all_trades_wdo = []
    
    print("=" * 60)
    print("  SPRINT 5 — BACKTEST COMPLETO SM1 A CLÁSSICA")
    print("=" * 60)
    print()
    
    # WIN
    print("📊 WIN (Mini Índice):")
    for name, path in PARQUETS['WIN']:
        if os.path.exists(path):
            result = run_single_backtest(name, path, Asset.WIN)
            all_results[name] = result
            all_trades_win.extend(result['trades'])
        else:
            print(f"  ⚠ {path} não encontrado — pulando.")
    
    print()
    
    # WDO
    print("📊 WDO (Mini Dólar):")
    for name, path in PARQUETS['WDO']:
        if os.path.exists(path):
            result = run_single_backtest(name, path, Asset.WDO)
            all_results[name] = result
            all_trades_wdo.extend(result['trades'])
        else:
            print(f"  ⚠ {path} não encontrado — pulando.")
    
    print()
    print("=" * 60)
    
    return {
        'individual': all_results,
        'all_trades_win': all_trades_win,
        'all_trades_wdo': all_trades_wdo,
        'all_trades_combined': all_trades_win + all_trades_wdo,
    }


def generate_reports(backtest_results: dict) -> None:
    """Gera relatórios completos (métricas, gráficos, CSV)."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    metrics_engine = MetricsEngine()
    report_gen = ReportGenerator(output_dir=OUTPUT_DIR)
    
    # === Relatório WIN consolidado ===
    trades_win = backtest_results['all_trades_win']
    if trades_win:
        print("\n📈 Gerando relatório WIN consolidado...")
        report_win = ReportGenerator(output_dir=OUTPUT_DIR, instance_id='SM1_WIN_CONSOLIDADO')
        report_win.generate_full_report(trades=trades_win)
        print(f"   ✅ {len(trades_win)} trades WIN processados")
    
    # === Relatório WDO consolidado ===
    trades_wdo = backtest_results['all_trades_wdo']
    if trades_wdo:
        print("\n📈 Gerando relatório WDO consolidado...")
        report_wdo = ReportGenerator(output_dir=OUTPUT_DIR, instance_id='SM1_WDO_CONSOLIDADO')
        report_wdo.generate_full_report(trades=trades_wdo)
        print(f"   ✅ {len(trades_wdo)} trades WDO processados")
    
    # === Relatório COMBINADO (WIN + WDO) ===
    trades_all = backtest_results['all_trades_combined']
    if trades_all:
        print("\n📈 Gerando relatório COMBINADO (WIN + WDO)...")
        report_all = ReportGenerator(output_dir=OUTPUT_DIR, instance_id='SM1_COMBINADO')
        report_all.generate_full_report(trades=trades_all)
        print(f"   ✅ {len(trades_all)} trades totais processados")
    
    # === Monte Carlo separado (com mais simulações) ===
    mc_results = None
    if trades_all:
        print("\n🎲 Rodando Monte Carlo (10.000 simulações)...")
        mc_engine = MetricsEngine()
        mc_results = mc_engine.monte_carlo(trades_all, n_simulations=10000)
        
        mc_path = os.path.join(OUTPUT_DIR, 'SM1_MONTE_CARLO.json')
        with open(mc_path, 'w') as f:
            json.dump(asdict(mc_results), f, indent=2)
        print(f"   ✅ Monte Carlo salvo em {mc_path}")
    
    # === Resumo consolidado ===
    print("\n" + "=" * 60)
    print("  RESUMO FINAL")
    print("=" * 60)
    
    # WIN
    if trades_win:
        m_win = MetricsEngine().calculate(trades_win)
        print(f"\n  WIN (SM1.1 Trend) — {len(trades_win)} trades:")
        print(f"    PnL Total:      R$ {m_win.net_pnl:>10,.2f}")
        print(f"    Win Rate:       {m_win.win_rate*100:>10.1f}%")
        print(f"    Profit Factor:  {m_win.profit_factor:>10.2f}")
        print(f"    Sharpe Ratio:   {m_win.sharpe_ratio:>10.2f}")
        print(f"    Max Drawdown:   R$ {m_win.max_drawdown_abs:>10,.2f}")
        print(f"    Expectância:    R$ {m_win.expectancy:>10,.2f} / trade")
        print(f"    Payoff Ratio:   {m_win.payoff_ratio:>10.2f}")
        print(f"    Kelly:          {m_win.kelly_fraction*100:>10.1f}%")
    
    # WDO
    if trades_wdo:
        m_wdo = MetricsEngine().calculate(trades_wdo)
        print(f"\n  WDO (SM1.2 Trend) — {len(trades_wdo)} trades:")
        print(f"    PnL Total:      R$ {m_wdo.net_pnl:>10,.2f}")
        print(f"    Win Rate:       {m_wdo.win_rate*100:>10.1f}%")
        print(f"    Profit Factor:  {m_wdo.profit_factor:>10.2f}")
        print(f"    Sharpe Ratio:   {m_wdo.sharpe_ratio:>10.2f}")
        print(f"    Max Drawdown:   R$ {m_wdo.max_drawdown_abs:>10,.2f}")
        print(f"    Expectância:    R$ {m_wdo.expectancy:>10,.2f} / trade")
        print(f"    Payoff Ratio:   {m_wdo.payoff_ratio:>10.2f}")
        print(f"    Kelly:          {m_wdo.kelly_fraction*100:>10.1f}%")
    
    # Combinado
    if trades_all:
        m_all = MetricsEngine().calculate(trades_all)
        print(f"\n  COMBINADO — {len(trades_all)} trades:")
        print(f"    PnL Total:      R$ {m_all.net_pnl:>10,.2f}")
        print(f"    Win Rate:       {m_all.win_rate*100:>10.1f}%")
        print(f"    Profit Factor:  {m_all.profit_factor:>10.2f}")
        print(f"    Sharpe Ratio:   {m_all.sharpe_ratio:>10.2f}")
        print(f"    Max Drawdown:   R$ {m_all.max_drawdown_abs:>10,.2f}")
        print(f"    Expectância:    R$ {m_all.expectancy:>10,.2f} / trade")
        print(f"    Payoff Ratio:   {m_all.payoff_ratio:>10.2f}")
        print(f"    Kelly:          {m_all.kelly_fraction*100:>10.1f}%")
        
        if mc_results:
            print(f"\n  Monte Carlo (10k simulações):")
            print(f"    DD Mediano:     R$ {mc_results.drawdown_median:>10,.2f}")
            print(f"    DD 95%:         R$ {mc_results.drawdown_95:>10,.2f}")
            print(f"    DD 99%:         R$ {mc_results.drawdown_99:>10,.2f}")
            print(f"    P(Ruína):       {mc_results.ruin_probability*100:>10.2f}%")
    
    print("\n" + "=" * 60)
    print(f"  Relatórios salvos em: {OUTPUT_DIR}")
    print("=" * 60)


# ================================================================
# MAIN
# ================================================================

if __name__ == "__main__":
    start_time = datetime.now()
    
    # Rodar todos os backtests
    results = run_all_backtests()
    
    # Gerar relatórios
    generate_reports(results)
    
    elapsed = (datetime.now() - start_time).total_seconds()
    print(f"\n⏱ Tempo total: {elapsed:.1f} segundos")
