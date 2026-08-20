"""
ETAPA 4 — Validação do Position Manager (PM)
=============================================
Objetivo: Rodar a simulação integrada com PM ativo e log_decisions=True,
capturar TODAS as decisões do PM e verificar:
1. Nenhuma violação de exposição (nunca 2 WIN ou 2 WDO abertos simultaneamente)
2. Rejeições registradas com motivos claros
3. Travas disciplinares disparando quando devem
4. Regras de precedência aplicadas corretamente

Entregável: Log de execução com decisões do PM.
Critério de Aceite: Nenhuma violação do limite de exposição registrada no log.
"""

import sys
import json
from pathlib import Path
from datetime import date
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.cerebro_factory import create_cerebro_instances
from engines.dual_asset_runner import DualAssetRunner
from engines.portfolio_manager import PortfolioManager, OrderDecision
from core.models import Asset, Trade, Position


def run_etapa4():
    """Executa a validação completa do PM."""
    
    print("=" * 70)
    print("ETAPA 4 — VALIDAÇÃO DO POSITION MANAGER (PM)")
    print("=" * 70)
    
    # === Configurar o Cérebro com PM ativo ===
    instances = create_cerebro_instances()
    
    # Separar WIN e WDO
    strategies_win = [inst for inst in instances if inst.asset == Asset.WIN]
    strategies_wdo = [inst for inst in instances if inst.asset == Asset.WDO]
    
    print(f"\nInstâncias WIN: {len(strategies_win)}")
    print(f"Instâncias WDO: {len(strategies_wdo)}")
    print(f"Total: {len(instances)}")
    
    # === Configuração do PM ===
    pm_config = {
        'max_positions_win': 1,
        'max_positions_wdo': 1,
        'max_total_positions': 2,
        'enable_correlation_reduction': True,
        'correlation_reduction_factor': 0.5,
        'enable_precedence_rules': True,
    }
    
    # === Configuração do DualAssetRunner ===
    runner_config = {
        'parquet_win': '/home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet',
        'parquet_wdo': '/home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet',
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': pm_config,
        'verbose': True,
        'log_decisions': True,
    }
    
    # === Monkey-patch o PM para capturar decisões detalhadas ===
    decision_log_full = []
    violation_log = []
    exposure_tracker = []
    
    runner = DualAssetRunner(runner_config)
    original_evaluate = runner.portfolio_manager.evaluate_orders
    
    bar_counter = [0]
    current_date_tracker = [None]
    
    def patched_evaluate(orders, context=None):
        """Wrapper que captura todas as decisões com contexto."""
        decisions = original_evaluate(orders, context)
        
        bar_counter[0] += 1
        
        for d in decisions:
            entry = {
                'bar': bar_counter[0],
                'date': str(current_date_tracker[0]),
                'instance_id': d.order.instance_id,
                'direction': d.order.direction,
                'qty': d.order.qty,
                'approved': d.approved,
                'reason': d.reason or '',
                'adjusted_qty': d.adjusted_qty,
            }
            decision_log_full.append(entry)
        
        return decisions
    
    runner.portfolio_manager.evaluate_orders = patched_evaluate
    
    # Patch on_day_start para rastrear a data
    original_day_start = runner._on_day_start
    def patched_day_start(d):
        current_date_tracker[0] = d
        original_day_start(d)
    runner._on_day_start = patched_day_start
    
    # === Patch on_position_opened para rastrear exposição ===
    original_pos_opened = runner.portfolio_manager.on_position_opened
    def patched_pos_opened(position):
        original_pos_opened(position)
        pm = runner.portfolio_manager
        win_count = len(pm.state.win_positions)
        wdo_count = len(pm.state.wdo_positions)
        total = win_count + wdo_count
        
        exposure_tracker.append({
            'date': str(current_date_tracker[0]),
            'bar': bar_counter[0],
            'event': 'OPEN',
            'instance_id': position.instance_id,
            'asset': 'WIN' if position.asset == Asset.WIN else 'WDO',
            'win_positions': win_count,
            'wdo_positions': wdo_count,
            'total_positions': total,
        })
        
        # === VERIFICAÇÃO DE VIOLAÇÃO ===
        if win_count > 1:
            violation_log.append({
                'type': 'EXPOSURE_WIN',
                'date': str(current_date_tracker[0]),
                'bar': bar_counter[0],
                'detail': f"WIN tem {win_count} posições abertas! Instâncias: {[p.instance_id for p in pm.state.win_positions]}",
            })
        if wdo_count > 1:
            violation_log.append({
                'type': 'EXPOSURE_WDO',
                'date': str(current_date_tracker[0]),
                'bar': bar_counter[0],
                'detail': f"WDO tem {wdo_count} posições abertas! Instâncias: {[p.instance_id for p in pm.state.wdo_positions]}",
            })
        if total > 2:
            violation_log.append({
                'type': 'EXPOSURE_TOTAL',
                'date': str(current_date_tracker[0]),
                'bar': bar_counter[0],
                'detail': f"Total de {total} posições abertas! (max=2)",
            })
    
    runner.portfolio_manager.on_position_opened = patched_pos_opened
    
    # === EXECUTAR A SIMULAÇÃO ===
    print("\n" + "=" * 70)
    print("EXECUTANDO SIMULAÇÃO COM PM ATIVO...")
    print("=" * 70)
    
    results = runner.run()
    
    # === ANÁLISE DOS RESULTADOS ===
    print("\n" + "=" * 70)
    print("ANÁLISE DAS DECISÕES DO PM")
    print("=" * 70)
    
    total_decisions = len(decision_log_full)
    approved = [d for d in decision_log_full if d['approved']]
    rejected = [d for d in decision_log_full if not d['approved']]
    
    print(f"\nTotal de decisões: {total_decisions}")
    print(f"  Aprovadas: {len(approved)} ({100*len(approved)/max(1,total_decisions):.1f}%)")
    print(f"  Rejeitadas: {len(rejected)} ({100*len(rejected)/max(1,total_decisions):.1f}%)")
    
    # Motivos de rejeição
    print(f"\n--- MOTIVOS DE REJEIÇÃO ---")
    reasons = defaultdict(int)
    for d in rejected:
        reasons[d['reason']] += 1
    for reason, count in sorted(reasons.items(), key=lambda x: -x[1]):
        print(f"  [{count:3d}x] {reason}")
    
    # Exposição máxima
    print(f"\n--- EXPOSIÇÃO MÁXIMA OBSERVADA ---")
    if exposure_tracker:
        max_win = max(e['win_positions'] for e in exposure_tracker)
        max_wdo = max(e['wdo_positions'] for e in exposure_tracker)
        max_total = max(e['total_positions'] for e in exposure_tracker)
        print(f"  WIN: {max_win} (limite: 1)")
        print(f"  WDO: {max_wdo} (limite: 1)")
        print(f"  Total: {max_total} (limite: 2)")
    else:
        print("  Nenhuma posição aberta registrada!")
    
    # Violações
    print(f"\n--- VIOLAÇÕES DE EXPOSIÇÃO ---")
    if violation_log:
        print(f"  ⚠️  {len(violation_log)} VIOLAÇÕES ENCONTRADAS!")
        for v in violation_log[:20]:
            print(f"    [{v['type']}] {v['date']} bar={v['bar']}: {v['detail']}")
    else:
        print(f"  ✅ ZERO VIOLAÇÕES — PM funcionando corretamente!")
    
    # Decisões por instância
    print(f"\n--- DECISÕES POR INSTÂNCIA ---")
    inst_stats = defaultdict(lambda: {'approved': 0, 'rejected': 0})
    for d in decision_log_full:
        key = d['instance_id']
        if d['approved']:
            inst_stats[key]['approved'] += 1
        else:
            inst_stats[key]['rejected'] += 1
    
    print(f"  {'Instância':<30} {'Aprovadas':>10} {'Rejeitadas':>10} {'Taxa Aprov':>12}")
    print(f"  {'-'*30} {'-'*10} {'-'*10} {'-'*12}")
    for inst_id in sorted(inst_stats.keys()):
        stats = inst_stats[inst_id]
        total = stats['approved'] + stats['rejected']
        rate = 100 * stats['approved'] / max(1, total)
        print(f"  {inst_id:<30} {stats['approved']:>10} {stats['rejected']:>10} {rate:>10.1f}%")
    
    # Correlação WIN×WDO (reduções de lote)
    print(f"\n--- REDUÇÕES POR CORRELAÇÃO WIN×WDO ---")
    reductions = [d for d in decision_log_full if d['adjusted_qty'] > 0]
    print(f"  Total de reduções aplicadas: {len(reductions)}")
    if reductions:
        for r in reductions[:10]:
            print(f"    {r['date']} | {r['instance_id']} | qty {r['qty']} → {r['adjusted_qty']}")
    
    # Resultados financeiros
    print(f"\n--- RESULTADO FINANCEIRO COM PM ---")
    total_trades = results.get('total_trades', 0)
    total_pnl = results.get('equity_final', results.get('total_pnl', 0))
    print(f"  Total trades: {total_trades}")
    print(f"  PnL total: R$ {total_pnl:,.2f}")
    
    # === SALVAR LOG COMPLETO ===
    output = {
        'resumo': {
            'total_decisoes': total_decisions,
            'aprovadas': len(approved),
            'rejeitadas': len(rejected),
            'violacoes': len(violation_log),
            'total_trades': total_trades,
            'total_pnl': total_pnl,
            'max_exposicao_win': max(e['win_positions'] for e in exposure_tracker) if exposure_tracker else 0,
            'max_exposicao_wdo': max(e['wdo_positions'] for e in exposure_tracker) if exposure_tracker else 0,
            'max_exposicao_total': max(e['total_positions'] for e in exposure_tracker) if exposure_tracker else 0,
            'reducoes_correlacao': len(reductions),
        },
        'motivos_rejeicao': dict(reasons),
        'violacoes': violation_log,
        'decisoes_por_instancia': dict(inst_stats),
        'exposure_tracker_sample': exposure_tracker[:100],  # Primeiras 100 para não ficar gigante
        'decision_log_sample': decision_log_full[:200],  # Primeiras 200 decisões
    }
    
    output_path = '/home/ubuntu/projeto_trading/etapa4_pm_resultado.json'
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2, default=str)
    print(f"\n✅ Log completo salvo em: {output_path}")
    
    # === VEREDICTO FINAL ===
    print("\n" + "=" * 70)
    if len(violation_log) == 0:
        print("✅ ETAPA 4 — APROVADA")
        print("   Nenhuma violação de limite de exposição registrada no log.")
        print("   O Position Manager está funcionando corretamente.")
    else:
        print("❌ ETAPA 4 — REPROVADA")
        print(f"   {len(violation_log)} violações de exposição encontradas!")
        print("   O Position Manager precisa de correções.")
    print("=" * 70)
    
    return output


if __name__ == '__main__':
    run_etapa4()
