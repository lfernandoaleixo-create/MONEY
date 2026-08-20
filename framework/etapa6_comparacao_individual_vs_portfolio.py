"""
ETAPA 6 — Comparação: Trades Individuais vs Portfólio Integrado
================================================================
Objetivo: Verificar se o PM está suprimindo trades de instâncias aprovadas.

Compara:
- Trades de cada instância rodando SOZINHA (BacktestRunner, sem PM)
- Trades de cada instância dentro do portfólio integrado (DualAssetRunner + PM)

Se uma instância tem 50 trades sozinha mas só 30 no portfólio, o PM bloqueou 20.
Precisamos entender se isso é esperado (exposição dupla) ou problemático.
"""

import sys
import json
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.cerebro_factory import create_cerebro_instances
from engines.dual_asset_runner import DualAssetRunner
from engines.backtest_runner import BacktestRunner
from core.models import Asset


def run_individual(instance, parquet_path):
    """Roda uma instância SOZINHA no BacktestRunner (sem PM)."""
    runner_config = {
        'parquet_path': parquet_path,
        'asset': instance.asset,
        'strategies': [instance],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    result = runner.run()
    return result


def run_portfolio_integrated():
    """Roda o portfólio completo com PM e retorna resultados por instância."""
    instances = create_cerebro_instances()
    strategies_win = [inst for inst in instances if inst.asset == Asset.WIN]
    strategies_wdo = [inst for inst in instances if inst.asset == Asset.WDO]
    
    runner_config = {
        'parquet_win': '/home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet',
        'parquet_wdo': '/home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet',
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 1,
            'max_positions_wdo': 1,
            'max_total_positions': 2,
            'enable_correlation_reduction': True,
            'correlation_reduction_factor': 0.5,
            'enable_precedence_rules': True,
        },
        'verbose': False,
        'log_decisions': False,
    }
    runner = DualAssetRunner(runner_config)
    results = runner.run()
    return results


def main():
    print("=" * 80)
    print("ETAPA 6 — COMPARAÇÃO: INDIVIDUAL vs PORTFÓLIO INTEGRADO")
    print("=" * 80)
    print()
    print("Verificando se o PM está suprimindo trades de instâncias aprovadas.")
    print("Cada instância é rodada SOZINHA (sem PM) e depois dentro do portfólio (com PM).")
    print()
    
    # === FASE 1: Rodar cada instância individualmente ===
    print("--- FASE 1: Rodando cada instância INDIVIDUALMENTE (sem PM) ---")
    
    instances = create_cerebro_instances()
    parquet_win = '/home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet'
    parquet_wdo = '/home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet'
    
    individual_results = {}
    for inst in instances:
        parquet = parquet_win if inst.asset == Asset.WIN else parquet_wdo
        # Precisamos criar uma nova instância para cada rodada individual
        # porque o BacktestRunner modifica o estado interno
        fresh_instances = create_cerebro_instances()
        fresh_inst = [i for i in fresh_instances if i.instance_id == inst.instance_id][0]
        
        result = run_individual(fresh_inst, parquet)
        trades = result.get('total_trades', 0)
        pnl = result.get('equity_final', 0)
        wr = result.get('win_rate', 0)
        pf = result.get('profit_factor', 0)
        individual_results[inst.instance_id] = {
            'trades': trades,
            'pnl': pnl,
            'win_rate': wr,
            'profit_factor': pf,
        }
        print(f"  {inst.instance_id:<40} Trades={trades:>4}  PnL=R${pnl:>10,.2f}  WR={wr*100:.1f}%  PF={pf:.2f}")
    
    # === FASE 2: Rodar portfólio integrado ===
    print("\n--- FASE 2: Rodando PORTFÓLIO INTEGRADO (com PM) ---")
    portfolio_results = run_portfolio_integrated()
    per_instance = portfolio_results.get('per_instance', {})
    
    # === FASE 3: Comparação ===
    print("\n\n" + "=" * 80)
    print("COMPARAÇÃO: TRADES INDIVIDUAIS vs PORTFÓLIO INTEGRADO")
    print("=" * 80)
    
    print(f"\n{'Instância':<40} {'Indiv.':>7} {'Portf.':>7} {'Δ':>5} {'%Suprim':>8} {'PnL Ind':>10} {'PnL Prt':>10} {'ΔPnL':>10}")
    print(f"{'-'*40} {'-'*7} {'-'*7} {'-'*5} {'-'*8} {'-'*10} {'-'*10} {'-'*10}")
    
    total_individual = 0
    total_portfolio = 0
    total_suprimidos = 0
    
    comparison_data = []
    
    for inst_id in sorted(individual_results.keys()):
        ind = individual_results[inst_id]
        port = per_instance.get(inst_id, {})
        
        trades_ind = ind['trades']
        trades_port = port.get('trades', 0)
        pnl_ind = ind['pnl']
        pnl_port = port.get('equity', 0)
        
        delta_trades = trades_port - trades_ind
        suprimidos_pct = ((trades_ind - trades_port) / trades_ind * 100) if trades_ind > 0 else 0
        delta_pnl = pnl_port - pnl_ind
        
        total_individual += trades_ind
        total_portfolio += trades_port
        total_suprimidos += max(0, trades_ind - trades_port)
        
        # Marcar instâncias com supressão significativa
        flag = ""
        if suprimidos_pct > 20:
            flag = " ⚠️"
        elif suprimidos_pct > 50:
            flag = " 🚨"
        
        print(f"{inst_id:<40} {trades_ind:>7} {trades_port:>7} {delta_trades:>+5} {suprimidos_pct:>7.1f}% {pnl_ind:>10,.0f} {pnl_port:>10,.0f} {delta_pnl:>+10,.0f}{flag}")
        
        comparison_data.append({
            'instance_id': inst_id,
            'trades_individual': trades_ind,
            'trades_portfolio': trades_port,
            'trades_suprimidos': max(0, trades_ind - trades_port),
            'pct_suprimido': suprimidos_pct,
            'pnl_individual': pnl_ind,
            'pnl_portfolio': pnl_port,
            'delta_pnl': delta_pnl,
        })
    
    # === TOTAIS ===
    print(f"\n{'TOTAL':<40} {total_individual:>7} {total_portfolio:>7} {total_portfolio-total_individual:>+5} {(total_individual-total_portfolio)/total_individual*100:>7.1f}%")
    
    # === ANÁLISE ===
    print("\n\n" + "=" * 80)
    print("ANÁLISE")
    print("=" * 80)
    
    print(f"\nTotal de trades individuais (sem PM): {total_individual}")
    print(f"Total de trades no portfólio (com PM): {total_portfolio}")
    print(f"Trades suprimidos pelo PM: {total_suprimidos} ({total_suprimidos/total_individual*100:.1f}%)")
    
    # Instâncias mais afetadas
    print("\n--- Instâncias com MAIOR supressão (>10% dos trades bloqueados) ---")
    suprimidas = [c for c in comparison_data if c['pct_suprimido'] > 10]
    suprimidas.sort(key=lambda x: x['pct_suprimido'], reverse=True)
    for c in suprimidas:
        print(f"  {c['instance_id']}: {c['trades_suprimidos']} trades bloqueados ({c['pct_suprimido']:.1f}%) | ΔPnL: R$ {c['delta_pnl']:+,.0f}")
    
    if not suprimidas:
        print("  Nenhuma instância com supressão > 10%!")
    
    # Instâncias sem supressão
    print("\n--- Instâncias SEM supressão (0% bloqueado) ---")
    sem_supressao = [c for c in comparison_data if c['pct_suprimido'] <= 0]
    for c in sem_supressao:
        print(f"  {c['instance_id']}: {c['trades_individual']} trades (100% executados)")
    
    # PnL total
    pnl_total_ind = sum(c['pnl_individual'] for c in comparison_data)
    pnl_total_port = sum(c['pnl_portfolio'] for c in comparison_data)
    print(f"\n--- PnL Total ---")
    print(f"  Soma individual (sem PM): R$ {pnl_total_ind:,.2f}")
    print(f"  Portfólio integrado (com PM): R$ {pnl_total_port:,.2f}")
    print(f"  Diferença: R$ {pnl_total_port - pnl_total_ind:+,.2f}")
    
    # Explicação
    print("\n--- EXPLICAÇÃO ---")
    print("O PM limita a 1 posição WIN + 1 posição WDO simultânea.")
    print("Quando 2+ instâncias do mesmo ativo dão sinal na mesma barra,")
    print("apenas 1 é aprovada (a de maior precedência). As demais são bloqueadas.")
    print("Isso é ESPERADO e CORRETO — é a função do PM.")
    print("A pergunta é: os trades bloqueados eram LUCRATIVOS ou PERDEDORES?")
    
    # Calcular se os trades suprimidos eram bons ou ruins
    pnl_perdido = 0
    for c in comparison_data:
        if c['delta_pnl'] < 0:
            pnl_perdido += c['delta_pnl']
    
    pnl_ganho = 0
    for c in comparison_data:
        if c['delta_pnl'] > 0:
            pnl_ganho += c['delta_pnl']
    
    print(f"\n  PnL perdido por supressão: R$ {pnl_perdido:,.2f}")
    print(f"  PnL ganho por supressão (trades ruins evitados): R$ {pnl_ganho:+,.2f}")
    print(f"  Efeito líquido: R$ {pnl_ganho + pnl_perdido:+,.2f}")
    
    if pnl_ganho + pnl_perdido > 0:
        print("\n  ✅ O PM está AJUDANDO — evita mais trades ruins do que bons.")
    else:
        print(f"\n  ⚠️  O PM suprime R$ {abs(pnl_ganho + pnl_perdido):,.2f} em lucro líquido.")
        print("  Isso é o CUSTO da gestão de risco (max 1 posição por ativo).")
        print("  É aceitável se o drawdown for menor no portfólio integrado.")
    
    # === SALVAR ===
    output = {
        'resumo': {
            'total_trades_individual': total_individual,
            'total_trades_portfolio': total_portfolio,
            'trades_suprimidos': total_suprimidos,
            'pct_suprimido_global': total_suprimidos / total_individual * 100,
            'pnl_soma_individual': pnl_total_ind,
            'pnl_portfolio_integrado': pnl_total_port,
            'delta_pnl': pnl_total_port - pnl_total_ind,
        },
        'por_instancia': comparison_data,
    }
    
    output_path = '/home/ubuntu/projeto_trading/etapa6_comparacao_individual_vs_portfolio.json'
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\n\n✅ Resultados salvos em: {output_path}")
    print("\n" + "=" * 80)
    print("COMPARAÇÃO CONCLUÍDA")
    print("=" * 80)


if __name__ == '__main__':
    main()
