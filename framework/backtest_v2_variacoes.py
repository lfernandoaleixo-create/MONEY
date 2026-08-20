"""
Backtest v2 — Variações do Trail Trigger
==========================================
Testa trail_trigger em 1.0R, 1.5R e 2.0R para encontrar o ponto ótimo.
Roda apenas as instâncias com trades significativos (SM1 Trend + SM3).
"""

import sys
import time
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from backtest_exploratorio_v2 import (
    BacktestRunnerV2, ALL_INSTANCES, DATA_PATHS, OUTPUT_DIR,
    run_single_instance
)
from core.models import Asset

# Instâncias relevantes (as que geraram trades significativos)
INSTANCIAS_RELEVANTES = [
    ALL_INSTANCES[0],   # SM1 Classica Trend WIN
    ALL_INSTANCES[1],   # SM1 Classica Trend WDO
    ALL_INSTANCES[4],   # SM1 Emendada WIN
    ALL_INSTANCES[5],   # SM1 Emendada WDO
    ALL_INSTANCES[10],  # SM3 Voltadinha WIN
    ALL_INSTANCES[11],  # SM3 Voltadinha WDO
    ALL_INSTANCES[12],  # SM3 Susto WIN
    ALL_INSTANCES[13],  # SM3 Susto WDO
]

# Cenários de trail_trigger
CENARIOS = [
    {'nome': 'Baseline (1.0R)', 'trail_trigger': 1.0},
    {'nome': 'Cenário A (1.5R)', 'trail_trigger': 1.5},
    {'nome': 'Cenário B (2.0R)', 'trail_trigger': 2.0},
    {'nome': 'Cenário C (Sem Trailing)', 'trail_trigger': 0},  # Sem trailing — só time stop
]

def main():
    print("=" * 80)
    print("BACKTEST v2 — VARIAÇÕES DO TRAIL TRIGGER")
    print("=" * 80)
    print(f"Instâncias: {len(INSTANCIAS_RELEVANTES)} | Cenários: {len(CENARIOS)}")
    print(f"Total backtests: {len(INSTANCIAS_RELEVANTES) * len(CENARIOS)}")
    print(f"Início: {datetime.now().strftime('%H:%M:%S')}")
    print("-" * 80, flush=True)
    
    all_results = {}
    
    for cenario in CENARIOS:
        print(f"\n{'='*60}")
        print(f"  {cenario['nome']} — trail_trigger = {cenario['trail_trigger']}R")
        print(f"{'='*60}", flush=True)
        
        v2_params = {
            'mult_atr': 1.0,
            'mult_range': 0.5,
            'trail_trigger': cenario['trail_trigger'],
            'time_stop_bars': 20,
        }
        
        cenario_results = []
        
        for instance in INSTANCIAS_RELEVANTES:
            print(f"  {instance['name']:<30}", end=" ", flush=True)
            
            try:
                result = run_single_instance(instance, v2_params)
                cenario_results.append(result)
                
                pf = result['profit_factor']
                trades = result['total_trades']
                wr = result['win_rate']
                pnl = result['equity_final']
                
                pf_str = f"{pf:.2f}" if pf < 100 else "inf"
                print(f"PF={pf_str:>6} | Trades={trades:>4} | WR={wr:>5.1%} | PnL=R${pnl:>7.0f}", flush=True)
                
            except Exception as e:
                print(f"ERRO: {e}", flush=True)
                cenario_results.append({'instance_id': instance['id'], 'name': instance['name'], 'error': str(e)})
        
        all_results[cenario['nome']] = cenario_results
    
    # === TABELA COMPARATIVA ===
    print("\n\n" + "=" * 100)
    print("TABELA COMPARATIVA — TODAS AS VARIAÇÕES")
    print("=" * 100)
    
    # Header
    header = f"{'Instância':<30}"
    for cenario in CENARIOS:
        header += f" | {cenario['nome']:>20}"
    print(header)
    print("-" * 100)
    
    # PF por instância
    print("\n--- PROFIT FACTOR ---")
    for i, instance in enumerate(INSTANCIAS_RELEVANTES):
        row = f"{instance['name']:<30}"
        for cenario in CENARIOS:
            results = all_results[cenario['nome']]
            r = results[i]
            if 'error' in r:
                row += f" | {'ERR':>20}"
            else:
                pf = r['profit_factor']
                pf_str = f"{pf:.2f}" if pf < 100 else "inf"
                row += f" | {pf_str:>20}"
        print(row)
    
    # WR por instância
    print("\n--- WIN RATE ---")
    for i, instance in enumerate(INSTANCIAS_RELEVANTES):
        row = f"{instance['name']:<30}"
        for cenario in CENARIOS:
            results = all_results[cenario['nome']]
            r = results[i]
            if 'error' in r:
                row += f" | {'ERR':>20}"
            else:
                row += f" | {r['win_rate']:>19.1%}"
        print(row)
    
    # PnL por instância
    print("\n--- PnL (R$) ---")
    for i, instance in enumerate(INSTANCIAS_RELEVANTES):
        row = f"{instance['name']:<30}"
        for cenario in CENARIOS:
            results = all_results[cenario['nome']]
            r = results[i]
            if 'error' in r:
                row += f" | {'ERR':>20}"
            else:
                row += f" | {r['equity_final']:>19.0f}"
        print(row)
    
    # Totais
    print("\n--- TOTAIS ---")
    for cenario in CENARIOS:
        results = all_results[cenario['nome']]
        valid = [r for r in results if 'error' not in r and r['total_trades'] > 0]
        if valid:
            total_pnl = sum(r['equity_final'] for r in valid)
            avg_pf = sum(r['profit_factor'] for r in valid if r['profit_factor'] < 100) / len([r for r in valid if r['profit_factor'] < 100])
            total_trades = sum(r['total_trades'] for r in valid)
            print(f"  {cenario['nome']:<25}: PF_médio={avg_pf:.2f} | Trades={total_trades} | PnL_total=R${total_pnl:.0f}")
    
    # Salvar
    output_file = OUTPUT_DIR / 'variacoes_trail_trigger.json'
    with open(output_file, 'w') as f:
        json.dump({
            'cenarios': [c['nome'] for c in CENARIOS],
            'timestamp': datetime.now().isoformat(),
            'results': all_results,
        }, f, indent=2, default=str)
    
    print(f"\nResultados salvos em: {output_file}")
    print(f"Fim: {datetime.now().strftime('%H:%M:%S')}")


if __name__ == '__main__':
    main()
