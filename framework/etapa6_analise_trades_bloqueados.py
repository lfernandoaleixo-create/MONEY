"""
Etapa 6 — Análise Profunda dos Trades Bloqueados pelo PM
=========================================================
Pergunta central: O PM está bloqueando BONS trades por falta de inteligência?

Metodologia:
1. Rodar backtest INDIVIDUAL (sem PM) para cada instância → todos os trades possíveis
2. Rodar backtest INTEGRADO (com PM) → trades aprovados
3. Identificar os trades BLOQUEADOS (diferença entre 1 e 2)
4. Para cada trade bloqueado, verificar se era LUCRATIVO no individual
5. Classificar os bloqueios: "bloqueio justo" vs "bloqueio injusto"
"""

import sys
import json
from datetime import date, time as dtime
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset

# ============================================================
# CONFIGURAÇÃO
# ============================================================
WIN_PARQUET = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
WDO_PARQUET = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

# ============================================================
# CENÁRIO 1: INDIVIDUAL (sem PM — cada instância roda sozinha)
# ============================================================
print("=" * 70)
print("FASE 1: Rodando backtest INDIVIDUAL (sem PM) para cada instância")
print("=" * 70)

instances = create_cerebro_instances()
individual_trades = {}  # {instance_id: [trades]}

for inst in instances:
    # Separar por ativo
    if inst.asset == Asset.WIN:
        strats_win = [inst]
        strats_wdo = []
    else:
        strats_win = []
        strats_wdo = [inst]
    
    runner = DualAssetRunner({
        'parquet_win': WIN_PARQUET,
        'parquet_wdo': WDO_PARQUET,
        'strategies_win': strats_win,
        'strategies_wdo': strats_wdo,
        'portfolio_config': {
            'max_positions_win': 99, 'max_positions_wdo': 99, 'max_total_positions': 99,
            'enable_precedence_rules': False, 'enable_correlation_reduction': False
        },
    })
    result = runner.run()
    trades = result.get('trades', [])
    individual_trades[inst.instance_id] = trades
    print(f"  {inst.instance_id}: {len(trades)} trades, PnL={sum(t.net_pnl for t in trades):.0f}")

total_individual = sum(len(t) for t in individual_trades.values())
total_pnl_individual = sum(sum(t.net_pnl for t in trades) for trades in individual_trades.values())
print(f"\n  TOTAL INDIVIDUAL: {total_individual} trades, PnL=R$ {total_pnl_individual:.0f}")

# ============================================================
# CENÁRIO 2: INTEGRADO (com PM — todas juntas)
# ============================================================
print("\n" + "=" * 70)
print("FASE 2: Rodando backtest INTEGRADO (com PM)")
print("=" * 70)

instances_integrated = create_cerebro_instances()
strats_win_int = [s for s in instances_integrated if s.asset == Asset.WIN]
strats_wdo_int = [s for s in instances_integrated if s.asset == Asset.WDO]

runner_integrated = DualAssetRunner({
    'parquet_win': WIN_PARQUET,
    'parquet_wdo': WDO_PARQUET,
    'strategies_win': strats_win_int,
    'strategies_wdo': strats_wdo_int,
})
result_integrated = runner_integrated.run()
integrated_trades = result_integrated.get('trades', [])

# Agrupar por instância
integrated_by_instance = defaultdict(list)
for t in integrated_trades:
    integrated_by_instance[t.instance_id].append(t)

total_integrated = len(integrated_trades)
total_pnl_integrated = sum(t.net_pnl for t in integrated_trades)
print(f"  TOTAL INTEGRADO: {total_integrated} trades, PnL=R$ {total_pnl_integrated:.0f}")

# ============================================================
# FASE 3: IDENTIFICAR TRADES BLOQUEADOS
# ============================================================
print("\n" + "=" * 70)
print("FASE 3: Análise dos Trades Bloqueados")
print("=" * 70)

# Para cada instância, comparar trades individuais vs integrados
# Um trade é "bloqueado" se aparece no individual mas não no integrado
# Identificação: data + hora de entrada + direção

def trade_key(t):
    """Cria chave única para um trade."""
    return (str(t.entry_time.date()), str(t.entry_time.time()), t.direction)

blocked_trades = []  # Lista de trades que foram bloqueados
blocked_profitable = 0
blocked_losing = 0
blocked_pnl_total = 0.0

print(f"\n{'Instância':<35} {'Individual':>10} {'Integrado':>10} {'Bloqueados':>10} {'PnL Bloq':>12} {'Lucr/Perd':>10}")
print("-" * 95)

for inst_id in sorted(individual_trades.keys()):
    ind_trades = individual_trades[inst_id]
    int_trades = integrated_by_instance.get(inst_id, [])
    
    # Criar sets de chaves
    ind_keys = set()
    ind_map = {}
    for t in ind_trades:
        k = trade_key(t)
        ind_keys.add(k)
        ind_map[k] = t
    
    int_keys = set()
    for t in int_trades:
        int_keys.add(trade_key(t))
    
    # Trades bloqueados = no individual mas não no integrado
    blocked_keys = ind_keys - int_keys
    
    inst_blocked_pnl = 0
    inst_profitable = 0
    inst_losing = 0
    
    for k in blocked_keys:
        t = ind_map[k]
        pnl = t.net_pnl
        inst_blocked_pnl += pnl
        blocked_pnl_total += pnl
        if pnl > 0:
            blocked_profitable += 1
            inst_profitable += 1
        else:
            blocked_losing += 1
            inst_losing += 1
        blocked_trades.append({
            'instance_id': inst_id,
            'entry_date': str(t.entry_time.date()),
            'entry_time': str(t.entry_time.time()),
            'direction': t.direction,
            'net_pnl': pnl,
            'exit_reason': str(t.exit_reason),
        })
    
    n_blocked = len(blocked_keys)
    if n_blocked > 0:
        print(f"  {inst_id:<33} {len(ind_trades):>10} {len(int_trades):>10} {n_blocked:>10} R${inst_blocked_pnl:>10,.0f} {inst_profitable}W/{inst_losing}L")

# ============================================================
# FASE 4: RESUMO FINAL
# ============================================================
print("\n" + "=" * 70)
print("RESUMO: DIAGNÓSTICO DOS TRADES BLOQUEADOS")
print("=" * 70)

total_blocked = blocked_profitable + blocked_losing
print(f"\n  Total de trades bloqueados pelo PM: {total_blocked}")
print(f"  Trades bloqueados LUCRATIVOS:       {blocked_profitable} ({blocked_profitable/total_blocked*100:.1f}%)")
print(f"  Trades bloqueados PERDEDORES:       {blocked_losing} ({blocked_losing/total_blocked*100:.1f}%)")
print(f"\n  PnL total dos trades bloqueados:    R$ {blocked_pnl_total:,.0f}")
print(f"  PnL médio por trade bloqueado:      R$ {blocked_pnl_total/total_blocked:,.0f}")

if blocked_profitable > blocked_losing:
    print(f"\n  ⚠️  ALERTA: O PM está bloqueando MAIS trades lucrativos do que perdedores!")
    print(f"      Isso sugere que a seleção não é inteligente — é apenas limitação de vaga.")
else:
    print(f"\n  ✅ O PM está bloqueando mais trades perdedores do que lucrativos.")
    print(f"     Isso sugere que a seleção tem algum valor preditivo.")

# Análise por tipo de bloqueio
print(f"\n  --- Análise de Oportunidade Perdida ---")
print(f"  Se o PM tivesse inteligência contextual para ESCOLHER os trades certos:")
print(f"  - Poderia ter aprovado os {blocked_profitable} trades lucrativos")
print(f"  - E mantido bloqueados os {blocked_losing} trades perdedores")
print(f"  - Ganho potencial de inteligência: R$ {sum(t['net_pnl'] for t in blocked_trades if t['net_pnl'] > 0):,.0f}")

# Salvar resultado detalhado
output = {
    'resumo': {
        'total_individual': total_individual,
        'total_integrado': total_integrated,
        'total_bloqueados': total_blocked,
        'bloqueados_lucrativos': blocked_profitable,
        'bloqueados_perdedores': blocked_losing,
        'pnl_bloqueados_total': blocked_pnl_total,
        'pnl_individual': total_pnl_individual,
        'pnl_integrado': total_pnl_integrated,
    },
    'trades_bloqueados': blocked_trades,
}

with open('/home/ubuntu/projeto_trading/framework/output_trades_bloqueados.json', 'w') as f:
    json.dump(output, f, indent=2, default=str)

print(f"\n  Resultado salvo em: output_trades_bloqueados.json")
