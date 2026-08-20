"""
Teste: 2 posições WIN + 2 posições WDO simultâneas
Com Cérebro completo (PM + Gate de Regime) ativo.
"""

import sys
import json
from datetime import datetime
from collections import defaultdict
import numpy as np

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset


def run_scenario(max_win, max_wdo, label):
    """Roda um cenário com limites específicos."""
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    pm_config = {
        'max_positions_win': max_win,
        'max_positions_wdo': max_wdo,
        'max_total_positions': max_win + max_wdo,
        'enable_correlation_reduction': True,
        'enable_precedence_rules': True,
        'enable_regime_gate': True,
        'regime_gate_min_confidence': 0.3,
    }
    
    runner_config = {
        'parquet_win': '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'parquet_wdo': '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet',
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': pm_config,
        'verbose': False,
    }
    
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    
    # Calcular drawdown máximo real (equity curve diária)
    all_trades = result['trades']
    daily_pnl = defaultdict(float)
    for t in all_trades:
        if t.entry_time:
            day_key = t.entry_time.strftime('%Y-%m-%d')
            daily_pnl[day_key] += t.net_pnl
    
    # Equity curve acumulada
    days_sorted = sorted(daily_pnl.keys())
    equity = []
    cumsum = 0
    for d in days_sorted:
        cumsum += daily_pnl[d]
        equity.append(cumsum)
    
    equity_arr = np.array(equity)
    peak = np.maximum.accumulate(equity_arr)
    drawdowns = equity_arr - peak
    max_dd = abs(drawdowns.min()) if len(drawdowns) > 0 else 0
    
    # Métricas mensais
    monthly_pnl = defaultdict(float)
    for t in all_trades:
        if t.entry_time:
            month_key = t.entry_time.strftime('%Y-%m')
            monthly_pnl[month_key] += t.net_pnl
    
    meses_positivos = sum(1 for v in monthly_pnl.values() if v > 0)
    
    # Pior dia
    pior_dia = min(daily_pnl.values()) if daily_pnl else 0
    melhor_dia = max(daily_pnl.values()) if daily_pnl else 0
    
    return {
        'label': label,
        'max_win': max_win,
        'max_wdo': max_wdo,
        'trades': result['total_trades'],
        'wins': result['total_wins'],
        'losses': result['total_losses'],
        'win_rate': result['win_rate'],
        'profit_factor': result['profit_factor'],
        'pnl_total': result['equity_final'],
        'gross_profit': result['gross_profit'],
        'gross_loss': result['gross_loss'],
        'max_drawdown': max_dd,
        'max_dd_runner': result['max_drawdown'],
        'avg_trade': result['avg_trade'],
        'meses_positivos': meses_positivos,
        'total_meses': len(monthly_pnl),
        'pior_dia': pior_dia,
        'melhor_dia': melhor_dia,
        'monthly_pnl': dict(monthly_pnl),
        'per_instance': result['per_instance'],
    }


def main():
    print("=" * 70)
    print("  COMPARAÇÃO: 1x1 vs 2x2 (com Cérebro ativo)")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)
    
    # Cenário 1: Baseline (1 WIN + 1 WDO)
    print("\n  Rodando cenário 1x1 (baseline)...")
    c1 = run_scenario(1, 1, "1 WIN + 1 WDO")
    
    # Cenário 2: 2 WIN + 2 WDO
    print("  Rodando cenário 2x2...")
    c2 = run_scenario(2, 2, "2 WIN + 2 WDO")
    
    # Comparação
    print(f"\n{'='*70}")
    print("  RESULTADO COMPARATIVO")
    print(f"{'='*70}")
    
    print(f"\n  {'Métrica':<25} {'1x1 (atual)':>15} {'2x2 (proposto)':>15} {'Delta':>12}")
    print(f"  {'-'*70}")
    print(f"  {'Trades':<25} {c1['trades']:>15} {c2['trades']:>15} {c2['trades']-c1['trades']:>+12}")
    print(f"  {'Win Rate':<25} {c1['win_rate']*100:>14.1f}% {c2['win_rate']*100:>14.1f}% {(c2['win_rate']-c1['win_rate'])*100:>+11.1f}%")
    print(f"  {'Profit Factor':<25} {c1['profit_factor']:>15.2f} {c2['profit_factor']:>15.2f} {c2['profit_factor']-c1['profit_factor']:>+12.2f}")
    
    pnl1 = f"R$ {c1['pnl_total']:,.0f}"
    pnl2 = f"R$ {c2['pnl_total']:,.0f}"
    delta_pnl = f"R$ {c2['pnl_total']-c1['pnl_total']:+,.0f}"
    print(f"  {'PnL Total':<25} {pnl1:>15} {pnl2:>15} {delta_pnl:>12}")
    
    dd1 = f"R$ {c1['max_drawdown']:,.0f}"
    dd2 = f"R$ {c2['max_drawdown']:,.0f}"
    delta_dd = f"R$ {c2['max_drawdown']-c1['max_drawdown']:+,.0f}"
    print(f"  {'Max Drawdown':<25} {dd1:>15} {dd2:>15} {delta_dd:>12}")
    
    avg1 = f"R$ {c1['avg_trade']:,.0f}"
    avg2 = f"R$ {c2['avg_trade']:,.0f}"
    print(f"  {'Média/Trade':<25} {avg1:>15} {avg2:>15}")
    
    pd1 = f"R$ {c1['pior_dia']:,.0f}"
    pd2 = f"R$ {c2['pior_dia']:,.0f}"
    print(f"  {'Pior Dia':<25} {pd1:>15} {pd2:>15}")
    
    md1 = f"R$ {c1['melhor_dia']:,.0f}"
    md2 = f"R$ {c2['melhor_dia']:,.0f}"
    print(f"  {'Melhor Dia':<25} {md1:>15} {md2:>15}")
    
    print(f"  {'Meses Positivos':<25} {c1['meses_positivos']}/{c1['total_meses']:>11} {c2['meses_positivos']}/{c2['total_meses']:>11}")
    
    # Análise de risco/retorno
    print(f"\n{'='*70}")
    print("  ANÁLISE RISCO/RETORNO")
    print(f"{'='*70}")
    
    ratio1 = c1['pnl_total'] / c1['max_drawdown'] if c1['max_drawdown'] > 0 else 0
    ratio2 = c2['pnl_total'] / c2['max_drawdown'] if c2['max_drawdown'] > 0 else 0
    
    print(f"\n  Retorno/Risco (PnL / Max DD):")
    print(f"    1x1: R$ {c1['pnl_total']:,.0f} / R$ {c1['max_drawdown']:,.0f} = {ratio1:.1f}x")
    print(f"    2x2: R$ {c2['pnl_total']:,.0f} / R$ {c2['max_drawdown']:,.0f} = {ratio2:.1f}x")
    
    ganho_pct = (c2['pnl_total'] - c1['pnl_total']) / c1['pnl_total'] * 100
    risco_pct = (c2['max_drawdown'] - c1['max_drawdown']) / c1['max_drawdown'] * 100 if c1['max_drawdown'] > 0 else 0
    
    print(f"\n  Ganho adicional: {ganho_pct:+.1f}% mais lucro")
    print(f"  Risco adicional: {risco_pct:+.1f}% mais drawdown")
    
    # Detalhamento mensal 2x2
    print(f"\n{'='*70}")
    print("  DETALHAMENTO MENSAL (2x2)")
    print(f"{'='*70}")
    print(f"\n  {'Mês':<10} {'PnL 1x1':>12} {'PnL 2x2':>12} {'Delta':>12}")
    print(f"  {'-'*48}")
    
    for month in sorted(c2['monthly_pnl'].keys()):
        pnl_1 = c1['monthly_pnl'].get(month, 0)
        pnl_2 = c2['monthly_pnl'].get(month, 0)
        print(f"  {month:<10} {'R$ '+f'{pnl_1:,.0f}':>12} {'R$ '+f'{pnl_2:,.0f}':>12} {'R$ '+f'{pnl_2-pnl_1:+,.0f}':>12}")
    
    # Detalhamento por instância 2x2
    print(f"\n{'='*70}")
    print("  POR INSTÂNCIA (2x2)")
    print(f"{'='*70}")
    print(f"\n  {'Instância':<32} {'Trades':>6} {'PF':>6} {'PnL':>10}")
    print(f"  {'-'*56}")
    
    for inst_id in sorted(c2['per_instance'].keys()):
        pi = c2['per_instance'][inst_id]
        pnl_str = f"R$ {pi['equity']:,.0f}"
        print(f"  {inst_id:<32} {pi['trades']:>6} {pi['pf']:>5.2f} {pnl_str:>10}")
    
    # Salvar resultado
    output = {
        'timestamp': datetime.now().isoformat(),
        'cenario_1x1': {k: v for k, v in c1.items() if k != 'per_instance'},
        'cenario_2x2': {k: v for k, v in c2.items() if k != 'per_instance'},
        'per_instance_2x2': c2['per_instance'],
    }
    
    with open('/home/ubuntu/projeto_trading/framework/output_teste_2x2.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\n  Resultado salvo em output_teste_2x2.json")


if __name__ == '__main__':
    main()
