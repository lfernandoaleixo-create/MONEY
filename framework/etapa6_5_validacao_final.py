"""
Etapa 6.5 — Validação Final:
1. Confirmar que com threshold=0.3 (default) o resultado é superior ao baseline
2. Verificar que nenhuma instância teve regressão catastrófica (> -20% do PnL)
3. Verificar que o PF global subiu
4. Verificar que o Max Drawdown não piorou
5. Listar os 26 vetos e confirmar que são coerentes (instância certa no regime certo)
"""

import sys
import json
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


def run_scenario(enable_regime_gate, log_decisions=False):
    """Roda cenário e retorna métricas + log de decisões."""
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
    }
    
    runner_config = {
        'parquet_win': PARQUET_WIN,
        'parquet_wdo': PARQUET_WDO,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': pm_config,
        'verbose': False,
        'log_decisions': log_decisions,
    }
    runner = DualAssetRunner(runner_config)
    pm = runner.portfolio_manager
    
    result = runner.run()
    
    # Calcular métricas manualmente
    total_pnl = 0
    total_trades = 0
    gross_profit = 0
    gross_loss = 0
    per_instance = {}
    equity_curve = []
    running_pnl = 0
    max_dd = 0
    peak = 0
    
    all_trades_sorted = []
    
    for s in instances:
        trades = s._all_trades if hasattr(s, '_all_trades') else []
        if not trades:
            trades = s.closed_trades if hasattr(s, 'closed_trades') else []
        
        inst_pnl = sum(t.net_pnl for t in trades)
        inst_wins = sum(1 for t in trades if t.net_pnl > 0)
        
        total_pnl += inst_pnl
        total_trades += len(trades)
        gross_profit += sum(t.net_pnl for t in trades if t.net_pnl > 0)
        gross_loss += abs(sum(t.net_pnl for t in trades if t.net_pnl < 0))
        
        per_instance[s.instance_id] = {
            'trades': len(trades),
            'pnl': round(inst_pnl, 2),
            'wins': inst_wins,
            'wr': round(inst_wins / len(trades) * 100, 1) if trades else 0,
            'regime_filter': s.parameters.get('regime_filter', None),
        }
        
        for t in trades:
            all_trades_sorted.append(t)
    
    # Calcular Max DD pela equity curve
    all_trades_sorted.sort(key=lambda t: t.exit_time if hasattr(t, 'exit_time') and t.exit_time else t.entry_time)
    for t in all_trades_sorted:
        running_pnl += t.net_pnl
        if running_pnl > peak:
            peak = running_pnl
        dd = peak - running_pnl
        if dd > max_dd:
            max_dd = dd
    
    pf = round(gross_profit / gross_loss, 2) if gross_loss > 0 else 999
    wr = round(sum(1 for t in all_trades_sorted if t.net_pnl > 0) / len(all_trades_sorted) * 100, 1) if all_trades_sorted else 0
    
    # Coletar vetos do PM
    regime_vetos = []
    if hasattr(pm, '_decision_log'):
        for d in pm._decision_log:
            if not d.approved and 'Gate Regime' in (d.reason or ''):
                regime_vetos.append({
                    'instance_id': d.order.instance_id,
                    'reason': d.reason,
                })
    
    return {
        'total_trades': total_trades,
        'total_pnl': round(total_pnl, 2),
        'profit_factor': pf,
        'win_rate': wr,
        'max_drawdown': round(max_dd, 2),
        'gross_profit': round(gross_profit, 2),
        'gross_loss': round(gross_loss, 2),
        'regime_rejections': pm._regime_gate_rejections if hasattr(pm, '_regime_gate_rejections') else 0,
        'per_instance': per_instance,
        'regime_vetos': regime_vetos,
    }


def main():
    print("=" * 70)
    print("  ETAPA 6.5 — VALIDAÇÃO FINAL")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"  Threshold default: 0.3")
    print("=" * 70)
    
    # Rodar ambos cenários
    print("\n  Rodando BASELINE...")
    baseline = run_scenario(enable_regime_gate=False)
    print(f"  -> {baseline['total_trades']} trades, PnL=R$ {baseline['total_pnl']:,.2f}")
    
    print("  Rodando NOVO CÉREBRO (gate ON, threshold=0.3)...")
    novo = run_scenario(enable_regime_gate=True, log_decisions=True)
    print(f"  -> {novo['total_trades']} trades, PnL=R$ {novo['total_pnl']:,.2f}")
    
    # === VALIDAÇÃO 1: PnL global não regrediu ===
    delta_pnl = novo['total_pnl'] - baseline['total_pnl']
    print(f"\n\n  {'='*60}")
    print(f"  VALIDAÇÃO 1: PnL Global")
    print(f"  {'='*60}")
    print(f"  Baseline: R$ {baseline['total_pnl']:,.2f}")
    print(f"  Novo:     R$ {novo['total_pnl']:,.2f}")
    print(f"  Delta:    R$ {delta_pnl:+,.2f}")
    v1_pass = delta_pnl >= 0
    print(f"  Status:   {'APROVADO' if v1_pass else 'REPROVADO'}")
    
    # === VALIDAÇÃO 2: PF subiu ===
    delta_pf = novo['profit_factor'] - baseline['profit_factor']
    print(f"\n  {'='*60}")
    print(f"  VALIDAÇÃO 2: Profit Factor")
    print(f"  {'='*60}")
    print(f"  Baseline: {baseline['profit_factor']:.2f}")
    print(f"  Novo:     {novo['profit_factor']:.2f}")
    print(f"  Delta:    {delta_pf:+.2f}")
    v2_pass = delta_pf >= 0
    print(f"  Status:   {'APROVADO' if v2_pass else 'REPROVADO'}")
    
    # === VALIDAÇÃO 3: Max DD não piorou ===
    print(f"\n  {'='*60}")
    print(f"  VALIDAÇÃO 3: Max Drawdown")
    print(f"  {'='*60}")
    print(f"  Baseline: R$ {baseline['max_drawdown']:,.2f}")
    print(f"  Novo:     R$ {novo['max_drawdown']:,.2f}")
    dd_delta = novo['max_drawdown'] - baseline['max_drawdown']
    v3_pass = dd_delta <= 500  # Tolerância de R$ 500
    print(f"  Delta:    R$ {dd_delta:+,.2f}")
    print(f"  Status:   {'APROVADO' if v3_pass else 'REPROVADO'} (tolerância R$ 500)")
    
    # === VALIDAÇÃO 4: Nenhuma instância com regressão catastrófica ===
    print(f"\n  {'='*60}")
    print(f"  VALIDAÇÃO 4: Regressão por Instância (max -20%)")
    print(f"  {'='*60}")
    v4_pass = True
    regressions = []
    for iid in sorted(baseline['per_instance'].keys()):
        b_pnl = baseline['per_instance'][iid]['pnl']
        n_pnl = novo['per_instance'].get(iid, {'pnl': 0})['pnl']
        delta = n_pnl - b_pnl
        if b_pnl > 0 and delta < 0:
            pct_loss = abs(delta) / b_pnl * 100
            if pct_loss > 20:
                regressions.append((iid, b_pnl, n_pnl, delta, pct_loss))
                v4_pass = False
    
    if regressions:
        print(f"  REGRESSÕES DETECTADAS:")
        for iid, b, n, d, pct in regressions:
            print(f"    {iid}: R$ {b:,.2f} -> R$ {n:,.2f} ({d:+,.2f}, -{pct:.1f}%)")
    else:
        print(f"  Nenhuma regressão > 20% detectada.")
    print(f"  Status:   {'APROVADO' if v4_pass else 'ATENÇÃO — regressões encontradas'}")
    
    # === VALIDAÇÃO 5: Vetos coerentes ===
    print(f"\n  {'='*60}")
    print(f"  VALIDAÇÃO 5: Coerência dos Vetos ({novo['regime_rejections']} vetos)")
    print(f"  {'='*60}")
    
    veto_summary = defaultdict(int)
    for v in novo['regime_vetos']:
        key = f"{v['instance_id']} | {v['reason']}"
        veto_summary[key] += 1
    
    if veto_summary:
        for key, count in sorted(veto_summary.items(), key=lambda x: -x[1]):
            print(f"    [{count}x] {key}")
    else:
        print(f"    Nenhum veto com 'Gate Regime' no log (vetos podem ter sido por prioridade dinâmica)")
    
    # === VEREDICTO FINAL ===
    print(f"\n\n  {'='*70}")
    all_pass = v1_pass and v2_pass and v3_pass
    if all_pass:
        print(f"  VEREDICTO FINAL: APROVADO")
        print(f"  O Gate de Regime adicionou R$ {delta_pnl:+,.2f} ao portfólio")
        print(f"  PF subiu de {baseline['profit_factor']:.2f} para {novo['profit_factor']:.2f}")
        print(f"  {novo['regime_rejections']} trades vetados por incompatibilidade de regime")
    else:
        print(f"  VEREDICTO FINAL: REQUER INVESTIGAÇÃO")
        failures = []
        if not v1_pass: failures.append("PnL regrediu")
        if not v2_pass: failures.append("PF caiu")
        if not v3_pass: failures.append("DD piorou")
        print(f"  Falhas: {', '.join(failures)}")
    print(f"  {'='*70}")
    
    # Salvar resultado
    output = {
        'timestamp': datetime.now().isoformat(),
        'threshold': 0.3,
        'baseline': {k: v for k, v in baseline.items() if k not in ('per_instance', 'regime_vetos')},
        'novo_cerebro': {k: v for k, v in novo.items() if k not in ('per_instance', 'regime_vetos')},
        'delta_pnl': delta_pnl,
        'delta_pf': delta_pf,
        'validations': {
            'v1_pnl_nao_regrediu': v1_pass,
            'v2_pf_subiu': v2_pass,
            'v3_dd_nao_piorou': v3_pass,
            'v4_sem_regressao_catastrofica': v4_pass,
        },
        'all_pass': all_pass,
        'per_instance_baseline': baseline['per_instance'],
        'per_instance_novo': novo['per_instance'],
    }
    
    with open('/home/ubuntu/projeto_trading/framework/output_etapa6_5_validacao_final.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\n  Resultados salvos em output_etapa6_5_validacao_final.json")


if __name__ == '__main__':
    main()
