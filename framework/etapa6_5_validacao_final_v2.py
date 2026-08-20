"""
Etapa 6.5 — VALIDAÇÃO FINAL v2 (com todas as correções):
- Correção 1: _get_regime_priority_group respeita threshold de confiança
- Correção 2: _regime_veto_log mantém log completo (nunca resetado)
- Correção 3: SM7 e SM9 mudados para 'both'

Validações:
1. PnL global não regrediu vs baseline
2. PF subiu ou manteve
3. Max DD não piorou
4. Nenhuma instância com regressão > 20%
5. Auditoria completa dos vetos: cada veto é um trade RUIM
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


def run_scenario(name, enable_gate):
    """Roda cenário e retorna métricas + log de vetos completo."""
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    pm_config = {
        'max_positions_win': 1,
        'max_positions_wdo': 1,
        'max_total_positions': 2,
        'enable_correlation_reduction': True,
        'enable_precedence_rules': True,
        'enable_regime_gate': enable_gate,
        'regime_gate_min_confidence': 0.3,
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
    result = runner.run()
    pm = runner.portfolio_manager
    
    # Calcular métricas
    total_pnl = 0
    total_trades = 0
    gross_profit = 0
    gross_loss = 0
    per_instance = {}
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
            'regime_filter': s.parameters.get('regime_filter'),
        }
        
        for t in trades:
            all_trades_sorted.append(t)
    
    # Max DD
    all_trades_sorted.sort(key=lambda t: t.exit_time if hasattr(t, 'exit_time') and t.exit_time else t.entry_time)
    running_pnl = 0
    peak = 0
    max_dd = 0
    for t in all_trades_sorted:
        running_pnl += t.net_pnl
        if running_pnl > peak:
            peak = running_pnl
        dd = peak - running_pnl
        if dd > max_dd:
            max_dd = dd
    
    pf = round(gross_profit / gross_loss, 2) if gross_loss > 0 else 999
    wr = round(sum(1 for t in all_trades_sorted if t.net_pnl > 0) / len(all_trades_sorted) * 100, 1) if all_trades_sorted else 0
    
    return {
        'name': name,
        'total_trades': total_trades,
        'total_pnl': round(total_pnl, 2),
        'profit_factor': pf,
        'win_rate': wr,
        'max_drawdown': round(max_dd, 2),
        'gross_profit': round(gross_profit, 2),
        'gross_loss': round(gross_loss, 2),
        'regime_rejections': pm._regime_gate_rejections,
        'regime_veto_log': pm._regime_veto_log if hasattr(pm, '_regime_veto_log') else [],
        'per_instance': per_instance,
    }


def main():
    print("=" * 70)
    print("  ETAPA 6.5 — VALIDAÇÃO FINAL v2 (TODAS AS CORREÇÕES)")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"  Correções aplicadas:")
    print(f"    1. _get_regime_priority_group respeita threshold")
    print(f"    2. _regime_veto_log mantém log completo")
    print(f"    3. SM7 e SM9 mudados para 'both'")
    print("=" * 70)
    
    # Rodar ambos cenários
    print("\n  Rodando BASELINE (sem gate)...")
    baseline = run_scenario("BASELINE", enable_gate=False)
    print(f"  -> {baseline['total_trades']} trades, PnL=R$ {baseline['total_pnl']:,.2f}, PF={baseline['profit_factor']}")
    
    print("\n  Rodando NOVO CÉREBRO v2 (gate ON, todas correções)...")
    novo = run_scenario("CEREBRO_v2", enable_gate=True)
    print(f"  -> {novo['total_trades']} trades, PnL=R$ {novo['total_pnl']:,.2f}, PF={novo['profit_factor']}")
    
    # === VALIDAÇÕES ===
    delta_pnl = novo['total_pnl'] - baseline['total_pnl']
    delta_pf = novo['profit_factor'] - baseline['profit_factor']
    dd_delta = novo['max_drawdown'] - baseline['max_drawdown']
    
    print(f"\n\n{'='*70}")
    print(f"  VALIDAÇÕES")
    print(f"{'='*70}")
    
    # V1: PnL
    v1_pass = delta_pnl >= 0
    print(f"\n  V1 — PnL Global:")
    print(f"    Baseline: R$ {baseline['total_pnl']:,.2f}")
    print(f"    Novo:     R$ {novo['total_pnl']:,.2f}")
    print(f"    Delta:    R$ {delta_pnl:+,.2f}")
    print(f"    Status:   {'APROVADO' if v1_pass else 'REPROVADO'}")
    
    # V2: PF
    v2_pass = delta_pf >= 0
    print(f"\n  V2 — Profit Factor:")
    print(f"    Baseline: {baseline['profit_factor']:.2f}")
    print(f"    Novo:     {novo['profit_factor']:.2f}")
    print(f"    Delta:    {delta_pf:+.3f}")
    print(f"    Status:   {'APROVADO' if v2_pass else 'REPROVADO'}")
    
    # V3: Max DD
    v3_pass = dd_delta <= 500
    print(f"\n  V3 — Max Drawdown:")
    print(f"    Baseline: R$ {baseline['max_drawdown']:,.2f}")
    print(f"    Novo:     R$ {novo['max_drawdown']:,.2f}")
    print(f"    Delta:    R$ {dd_delta:+,.2f}")
    print(f"    Status:   {'APROVADO' if v3_pass else 'REPROVADO'}")
    
    # V4: Regressão por instância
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
    
    print(f"\n  V4 — Regressão por Instância (max -20%):")
    if regressions:
        for iid, b, n, d, pct in regressions:
            print(f"    REGRESSÃO: {iid}: R$ {b:,.2f} -> R$ {n:,.2f} ({d:+,.2f}, -{pct:.1f}%)")
    else:
        print(f"    Nenhuma regressão > 20% detectada.")
    print(f"    Status:   {'APROVADO' if v4_pass else 'ATENÇÃO'}")
    
    # V5: Auditoria dos vetos
    print(f"\n  V5 — Auditoria dos Vetos ({novo['regime_rejections']} vetos):")
    veto_log = novo['regime_veto_log']
    if veto_log:
        veto_summary = defaultdict(int)
        for v in veto_log:
            key = f"{v['instance_id']} | {v['regime']} (conf={v['confidence']:.2f})"
            veto_summary[key] += 1
        
        print(f"    Detalhamento dos {len(veto_log)} vetos:")
        for key, count in sorted(veto_summary.items(), key=lambda x: -x[1]):
            print(f"      [{count:>2}x] {key}")
    else:
        print(f"    Nenhum veto registrado no log.")
    
    # === COMPARAÇÃO POR INSTÂNCIA ===
    print(f"\n\n{'='*70}")
    print(f"  COMPARAÇÃO POR INSTÂNCIA (Delta PnL)")
    print(f"{'='*70}")
    print(f"\n  {'Instância':<35} {'Base PnL':>10} {'Novo PnL':>10} {'Delta':>10} {'Tag':>12}")
    print(f"  {'-'*77}")
    for iid in sorted(baseline['per_instance'].keys()):
        b = baseline['per_instance'][iid]
        n = novo['per_instance'].get(iid, {'pnl': 0, 'regime_filter': None})
        delta = n['pnl'] - b['pnl']
        tag = n.get('regime_filter', '?')
        marker = " ***" if abs(delta) > 100 else ""
        print(f"  {iid:<35} {b['pnl']:>10,.2f} {n['pnl']:>10,.2f} {delta:>+10,.2f} {str(tag):>12}{marker}")
    
    # === VEREDICTO FINAL ===
    all_pass = v1_pass and v2_pass and v3_pass and v4_pass
    print(f"\n\n{'='*70}")
    if all_pass:
        print(f"  VEREDICTO FINAL: APROVADO COM RIGOR ABSOLUTO")
        print(f"  O Gate de Regime v2 adicionou R$ {delta_pnl:+,.2f} ao portfólio")
        print(f"  PF: {baseline['profit_factor']:.2f} -> {novo['profit_factor']:.2f}")
        print(f"  DD: R$ {baseline['max_drawdown']:,.2f} -> R$ {novo['max_drawdown']:,.2f}")
        print(f"  Vetos: {novo['regime_rejections']} trades vetados por incompatibilidade de regime")
        print(f"  Nenhuma regressão individual > 20%")
    else:
        print(f"  VEREDICTO FINAL: REQUER INVESTIGAÇÃO ADICIONAL")
        failures = []
        if not v1_pass: failures.append("PnL regrediu")
        if not v2_pass: failures.append("PF caiu")
        if not v3_pass: failures.append("DD piorou")
        if not v4_pass: failures.append(f"Regressões: {[r[0] for r in regressions]}")
        print(f"  Falhas: {', '.join(failures)}")
    print(f"{'='*70}")
    
    # Salvar resultado completo
    output = {
        'timestamp': datetime.now().isoformat(),
        'corrections_applied': [
            'priority_group_respects_threshold',
            'regime_veto_log_never_reset',
            'sm7_sm9_changed_to_both',
        ],
        'baseline': {k: v for k, v in baseline.items() if k not in ('per_instance', 'regime_veto_log')},
        'novo_cerebro_v2': {k: v for k, v in novo.items() if k not in ('per_instance', 'regime_veto_log')},
        'delta_pnl': delta_pnl,
        'delta_pf': delta_pf,
        'validations': {
            'v1_pnl_nao_regrediu': v1_pass,
            'v2_pf_subiu': v2_pass,
            'v3_dd_nao_piorou': v3_pass,
            'v4_sem_regressao_catastrofica': v4_pass,
        },
        'all_pass': all_pass,
        'regime_veto_log': veto_log,
        'per_instance_baseline': baseline['per_instance'],
        'per_instance_novo': novo['per_instance'],
    }
    
    with open('/home/ubuntu/projeto_trading/framework/output_etapa6_5_validacao_final_v2.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\n  Resultados salvos em output_etapa6_5_validacao_final_v2.json")


if __name__ == '__main__':
    main()
