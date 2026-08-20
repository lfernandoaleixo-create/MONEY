"""
Etapa 6.5 — Investigação v3:
1. Investigar por que SM12_MC perdeu R$ 705
2. Testar com confidence threshold 0.3
3. Calcular PnL total corretamente (somando por instância)
"""

import sys
import json
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


def run_with_threshold(name, enable_regime_gate, threshold=0.5):
    """Roda cenário e retorna métricas calculadas manualmente."""
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    pm_config = {
        'max_positions_win': 1,
        'max_positions_wdo': 1,
        'max_total_positions': 2,
        'enable_correlation_reduction': True,
        'enable_precedence_rules': True,
        'enable_regime_gate': enable_regime_gate,
        'regime_gate_min_confidence': threshold,
    }
    
    runner_config = {
        'parquet_win': PARQUET_WIN,
        'parquet_wdo': PARQUET_WDO,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': pm_config,
        'verbose': False,
    }
    runner = DualAssetRunner(runner_config)
    pm = runner.portfolio_manager
    
    result = runner.run()
    
    # Calcular PnL manualmente somando trades de cada instância
    total_pnl = 0
    total_trades = 0
    total_wins = 0
    total_losses = 0
    gross_profit = 0
    gross_loss = 0
    per_instance = {}
    
    for s in instances:
        trades = s._all_trades if hasattr(s, '_all_trades') else []
        if not trades:
            trades = s.closed_trades if hasattr(s, 'closed_trades') else []
        
        inst_pnl = sum(t.net_pnl for t in trades)
        inst_wins = sum(1 for t in trades if t.net_pnl > 0)
        inst_losses = sum(1 for t in trades if t.net_pnl <= 0)
        
        total_pnl += inst_pnl
        total_trades += len(trades)
        total_wins += inst_wins
        total_losses += inst_losses
        gross_profit += sum(t.net_pnl for t in trades if t.net_pnl > 0)
        gross_loss += abs(sum(t.net_pnl for t in trades if t.net_pnl < 0))
        
        per_instance[s.instance_id] = {
            'trades': len(trades),
            'pnl': round(inst_pnl, 2),
            'wins': inst_wins,
            'wr': round(inst_wins / len(trades) * 100, 1) if trades else 0,
            'regime_filter': s.parameters.get('regime_filter', None),
        }
    
    pf = round(gross_profit / gross_loss, 2) if gross_loss > 0 else 999
    wr = round(total_wins / total_trades * 100, 1) if total_trades > 0 else 0
    
    regime_rejections = pm._regime_gate_rejections if hasattr(pm, '_regime_gate_rejections') else 0
    
    return {
        'name': name,
        'threshold': threshold,
        'total_trades': total_trades,
        'total_pnl': round(total_pnl, 2),
        'profit_factor': pf,
        'win_rate': wr,
        'gross_profit': round(gross_profit, 2),
        'gross_loss': round(gross_loss, 2),
        'regime_rejections': regime_rejections,
        'per_instance': per_instance,
    }


def main():
    print("=" * 70)
    print("  ETAPA 6.5 — INVESTIGAÇÃO v3: THRESHOLD ÓTIMO")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)
    
    # Cenário 1: BASELINE
    baseline = run_with_threshold("BASELINE", enable_regime_gate=False)
    print(f"\n  BASELINE: {baseline['total_trades']} trades, PnL=R$ {baseline['total_pnl']:,.2f}, PF={baseline['profit_factor']}")
    
    # Cenário 2: Threshold 0.3
    t03 = run_with_threshold("THRESHOLD 0.3", enable_regime_gate=True, threshold=0.3)
    print(f"  T=0.3:    {t03['total_trades']} trades, PnL=R$ {t03['total_pnl']:,.2f}, PF={t03['profit_factor']}, Vetos={t03['regime_rejections']}")
    
    # Cenário 3: Threshold 0.5
    t05 = run_with_threshold("THRESHOLD 0.5", enable_regime_gate=True, threshold=0.5)
    print(f"  T=0.5:    {t05['total_trades']} trades, PnL=R$ {t05['total_pnl']:,.2f}, PF={t05['profit_factor']}, Vetos={t05['regime_rejections']}")
    
    # Cenário 4: Threshold 0.7
    t07 = run_with_threshold("THRESHOLD 0.7", enable_regime_gate=True, threshold=0.7)
    print(f"  T=0.7:    {t07['total_trades']} trades, PnL=R$ {t07['total_pnl']:,.2f}, PF={t07['profit_factor']}, Vetos={t07['regime_rejections']}")
    
    # === COMPARAÇÃO ===
    print("\n\n" + "=" * 70)
    print("  COMPARAÇÃO DE THRESHOLDS")
    print("=" * 70)
    
    scenarios = [baseline, t03, t05, t07]
    print(f"\n  {'Cenário':<20} {'Trades':>8} {'PnL':>12} {'PF':>6} {'WR':>6} {'Vetos':>6} {'Delta PnL':>12}")
    print(f"  {'-'*70}")
    for s in scenarios:
        delta = s['total_pnl'] - baseline['total_pnl']
        print(f"  {s['name']:<20} {s['total_trades']:>8} {s['total_pnl']:>12,.2f} {s['profit_factor']:>6.2f} {s['win_rate']:>5.1f}% {s['regime_rejections']:>6} {delta:>+12,.2f}")
    
    # Melhor cenário
    best = max(scenarios[1:], key=lambda x: x['total_pnl'])
    print(f"\n  MELHOR CENÁRIO: {best['name']} (+R$ {best['total_pnl'] - baseline['total_pnl']:,.2f})")
    
    # Investigar SM12_MC no threshold 0.5
    print("\n\n" + "=" * 70)
    print("  INVESTIGAÇÃO SM12_MC_WIN")
    print("=" * 70)
    mc_baseline = baseline['per_instance'].get('SM12_2_MC_WIN', {})
    mc_t05 = t05['per_instance'].get('SM12_2_MC_WIN', {})
    print(f"  Baseline: {mc_baseline.get('trades', 0)} trades, PnL=R$ {mc_baseline.get('pnl', 0):,.2f}")
    print(f"  T=0.5:    {mc_t05.get('trades', 0)} trades, PnL=R$ {mc_t05.get('pnl', 0):,.2f}")
    print(f"  Delta:    {mc_t05.get('trades', 0) - mc_baseline.get('trades', 0)} trades, R$ {mc_t05.get('pnl', 0) - mc_baseline.get('pnl', 0):,.2f}")
    print(f"  Nota: SM12_MC tem regime_filter='both' — não deveria ser vetada pelo gate.")
    print(f"        A perda provavelmente vem da prioridade dinâmica (outra instância ganhou a vaga)")
    
    # Salvar
    output = {
        'timestamp': datetime.now().isoformat(),
        'baseline': {k: v for k, v in baseline.items() if k != 'per_instance'},
        'threshold_03': {k: v for k, v in t03.items() if k != 'per_instance'},
        'threshold_05': {k: v for k, v in t05.items() if k != 'per_instance'},
        'threshold_07': {k: v for k, v in t07.items() if k != 'per_instance'},
        'best_threshold': best['name'],
    }
    
    with open('/home/ubuntu/projeto_trading/framework/output_etapa6_5_thresholds.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\n  Resultados salvos em output_etapa6_5_thresholds.json")


if __name__ == '__main__':
    main()
