"""
Diagnóstico: Verificar se conflitos de precedência realmente ocorrem nos dados.
Se o cenário SEM precedência dá resultado idêntico ao baseline, pode ser que
nenhum conflito esteja ocorrendo (todas as instâncias operam em barras diferentes).
"""

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.cerebro_factory import create_cerebro_instances
from engines.dual_asset_runner import DualAssetRunner
from engines.portfolio_manager import PortfolioManager, OrderDecision
from core.models import Asset, Order


def run_diagnostico():
    """Roda o sistema com logging de conflitos para ver se algum ocorre."""
    
    instances = create_cerebro_instances()
    strategies_win = [inst for inst in instances if inst.asset == Asset.WIN]
    strategies_wdo = [inst for inst in instances if inst.asset == Asset.WDO]
    
    pm_config = {
        'max_positions_win': 1,
        'max_positions_wdo': 1,
        'max_total_positions': 2,
        'enable_correlation_reduction': True,
        'correlation_reduction_factor': 0.5,
        'enable_precedence_rules': True,
    }
    
    runner_config = {
        'parquet_win': '/home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet',
        'parquet_wdo': '/home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet',
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': pm_config,
        'verbose': False,
        'log_decisions': False,
    }
    
    runner = DualAssetRunner(runner_config)
    pm = runner.portfolio_manager
    
    # Monkey-patch evaluate_orders para contar conflitos
    original_evaluate = pm.evaluate_orders
    conflict_log = []
    bars_with_multiple_orders = []
    
    def patched_evaluate(orders, context=None):
        if len(orders) > 1:
            bars_with_multiple_orders.append({
                'num_orders': len(orders),
                'instances': [o.instance_id for o in orders],
                'assets': [('WIN' if 'WIN' in o.instance_id else 'WDO') for o in orders],
                'directions': [o.direction for o in orders],
            })
        result = original_evaluate(orders, context)
        # Verificar se alguma foi rejeitada por precedência
        rejected = [d for d in result if not d.approved and 'precedência' in d.reason.lower()]
        if rejected:
            conflict_log.append({
                'rejected': [(d.order.instance_id, d.reason) for d in rejected],
                'approved': [(d.order.instance_id, d.reason) for d in result if d.approved],
            })
        return result
    
    pm.evaluate_orders = patched_evaluate
    
    results = runner.run()
    
    print("=" * 70)
    print("DIAGNÓSTICO DE CONFLITOS DE PRECEDÊNCIA")
    print("=" * 70)
    print(f"\nTotal de barras com múltiplas ordens simultâneas: {len(bars_with_multiple_orders)}")
    print(f"Total de conflitos resolvidos por precedência: {len(conflict_log)}")
    
    if bars_with_multiple_orders:
        print(f"\n--- Primeiras 20 barras com múltiplas ordens ---")
        for i, b in enumerate(bars_with_multiple_orders[:20]):
            print(f"  [{i+1}] {b['num_orders']} ordens: {b['instances']} | dirs: {b['directions']}")
    
    if conflict_log:
        print(f"\n--- Primeiros 20 conflitos de precedência ---")
        for i, c in enumerate(conflict_log[:20]):
            print(f"  [{i+1}] Rejeitadas: {c['rejected']}")
            print(f"       Aprovadas: {c['approved']}")
    else:
        print("\n⚠️  NENHUM conflito de precedência detectado!")
        print("   Isso explica por que desativar precedência não muda o resultado.")
        print("   Possíveis causas:")
        print("   1. Nenhuma instância gera sinais na mesma barra")
        print("   2. Quando 2+ instâncias sinalizam, já são rejeitadas por exposição (Fase 1)")
        print("   3. As instâncias operam em ativos/direções diferentes")
    
    # Analisar rejeições por exposição
    all_decisions = pm._decision_log
    exposure_rejections = [d for d in all_decisions if not d.approved and 'exposição' in d.reason.lower()]
    position_rejections = [d for d in all_decisions if not d.approved and 'posição' in d.reason.lower()]
    pending_rejections = [d for d in all_decisions if not d.approved and 'pendente' in d.reason.lower()]
    all_rejections = [d for d in all_decisions if not d.approved]
    
    print(f"\n--- Resumo de Rejeições ---")
    print(f"  Total de ordens avaliadas: {len(all_decisions)}")
    print(f"  Total rejeitadas: {len(all_rejections)}")
    print(f"  Por exposição: {len(exposure_rejections)}")
    print(f"  Por posição ativa: {len(position_rejections)}")
    print(f"  Por ordens pendentes: {len(pending_rejections)}")
    
    # Contar razões
    from collections import Counter
    reasons = Counter(d.reason for d in all_rejections)
    print(f"\n--- Top 10 razões de rejeição ---")
    for reason, count in reasons.most_common(10):
        print(f"  [{count:>4}] {reason}")
    
    print(f"\n\nResultado final: {results.get('total_trades', 0)} trades | R$ {results.get('equity_final', 0):,.2f}")


if __name__ == '__main__':
    run_diagnostico()
