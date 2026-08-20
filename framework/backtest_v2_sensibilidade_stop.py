"""
Backtest v2 — Sensibilidade do Stop Adaptativo
================================================
Testa diferentes multiplicadores de ATR para encontrar o ponto ótimo.
O diagnóstico mostrou que:
- O trailing BE funciona (protege no zero)
- O payoff é excelente (3.21:1 na SM3)
- O problema é o WR baixo (19%) porque o stop é muito largo

Hipótese: um stop mais curto vai stopar mais rápido os trades ruins
(que já estão errados) sem afetar os wins (que andam muito a favor).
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

# Instâncias relevantes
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

# Cenários de mult_atr (com trail_trigger fixo em 1.0R)
CENARIOS = [
    {'nome': 'Stop 0.5×ATR', 'mult_atr': 0.5, 'mult_range': 0.3},
    {'nome': 'Stop 0.7×ATR', 'mult_atr': 0.7, 'mult_range': 0.4},
    {'nome': 'Stop 1.0×ATR (baseline)', 'mult_atr': 1.0, 'mult_range': 0.5},
    {'nome': 'Stop 1.5×ATR', 'mult_atr': 1.5, 'mult_range': 0.7},
]

def main():
    print("=" * 90)
    print("BACKTEST v2 — SENSIBILIDADE DO STOP ADAPTATIVO")
    print("=" * 90)
    print(f"Instâncias: {len(INSTANCIAS_RELEVANTES)} | Cenários: {len(CENARIOS)}")
    print(f"Trail trigger fixo: 1.0R | Time stop: 20 barras")
    print(f"Início: {datetime.now().strftime('%H:%M:%S')}")
    print("-" * 90, flush=True)
    
    all_results = {}
    
    for cenario in CENARIOS:
        print(f"\n{'='*60}")
        print(f"  {cenario['nome']}")
        print(f"{'='*60}", flush=True)
        
        v2_params = {
            'mult_atr': cenario['mult_atr'],
            'mult_range': cenario['mult_range'],
            'trail_trigger': 1.0,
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
                avg_w = result['avg_win']
                avg_l = result['avg_loss']
                
                pf_str = f"{pf:.2f}" if pf < 100 else "inf"
                print(f"PF={pf_str:>6} | T={trades:>4} | WR={wr:>5.1%} | AvgW={avg_w:>6.1f} | AvgL={avg_l:>7.1f} | PnL=R${pnl:>7.0f}", flush=True)
                
            except Exception as e:
                print(f"ERRO: {e}", flush=True)
                cenario_results.append({'instance_id': instance['id'], 'name': instance['name'], 'error': str(e)})
        
        all_results[cenario['nome']] = cenario_results
    
    # === TABELA COMPARATIVA ===
    print("\n\n" + "=" * 110)
    print("TABELA COMPARATIVA — SENSIBILIDADE DO STOP")
    print("=" * 110)
    
    # PF
    print("\n--- PROFIT FACTOR ---")
    header = f"{'Instância':<30}"
    for c in CENARIOS:
        header += f" | {c['nome']:>22}"
    print(header)
    print("-" * 110)
    for i, inst in enumerate(INSTANCIAS_RELEVANTES):
        row = f"{inst['name']:<30}"
        for c in CENARIOS:
            r = all_results[c['nome']][i]
            if 'error' in r:
                row += f" | {'ERR':>22}"
            else:
                pf = r['profit_factor']
                pf_s = f"{pf:.2f}" if pf < 100 else "inf"
                row += f" | {pf_s:>22}"
        print(row)
    
    # WR
    print("\n--- WIN RATE ---")
    for i, inst in enumerate(INSTANCIAS_RELEVANTES):
        row = f"{inst['name']:<30}"
        for c in CENARIOS:
            r = all_results[c['nome']][i]
            if 'error' in r:
                row += f" | {'ERR':>22}"
            else:
                row += f" | {r['win_rate']:>21.1%}"
        print(row)
    
    # Avg Win / Avg Loss
    print("\n--- PAYOFF (AvgWin / |AvgLoss|) ---")
    for i, inst in enumerate(INSTANCIAS_RELEVANTES):
        row = f"{inst['name']:<30}"
        for c in CENARIOS:
            r = all_results[c['nome']][i]
            if 'error' in r or r['avg_loss'] == 0:
                row += f" | {'N/A':>22}"
            else:
                payoff = abs(r['avg_win'] / r['avg_loss']) if r['avg_loss'] != 0 else 0
                row += f" | {payoff:>21.2f}"
        print(row)
    
    # PnL
    print("\n--- PnL (R$) ---")
    for i, inst in enumerate(INSTANCIAS_RELEVANTES):
        row = f"{inst['name']:<30}"
        for c in CENARIOS:
            r = all_results[c['nome']][i]
            if 'error' in r:
                row += f" | {'ERR':>22}"
            else:
                row += f" | {r['equity_final']:>21.0f}"
        print(row)
    
    # Totais
    print("\n--- TOTAIS ---")
    for c in CENARIOS:
        results = all_results[c['nome']]
        valid = [r for r in results if 'error' not in r and r['total_trades'] > 0]
        if valid:
            total_pnl = sum(r['equity_final'] for r in valid)
            pfs = [r['profit_factor'] for r in valid if r['profit_factor'] < 100]
            avg_pf = sum(pfs) / len(pfs) if pfs else 0
            total_trades = sum(r['total_trades'] for r in valid)
            aprovadas = len([r for r in valid if r['profit_factor'] >= 1.30 and r['total_trades'] >= 15])
            print(f"  {c['nome']:<25}: PF_médio={avg_pf:.2f} | Trades={total_trades} | PnL=R${total_pnl:.0f} | Aprovadas={aprovadas}")
    
    # Salvar
    output_file = OUTPUT_DIR / 'sensibilidade_stop.json'
    with open(output_file, 'w') as f:
        json.dump({
            'cenarios': [{k: v for k, v in c.items()} for c in CENARIOS],
            'timestamp': datetime.now().isoformat(),
            'results': all_results,
        }, f, indent=2, default=str)
    
    print(f"\nResultados salvos em: {output_file}")
    print(f"Fim: {datetime.now().strftime('%H:%M:%S')}")


if __name__ == '__main__':
    main()
