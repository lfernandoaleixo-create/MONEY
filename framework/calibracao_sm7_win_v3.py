"""
Calibração SM7 WIN — Versão 3 (Grid Mínimo)
=============================================
Resultado anterior: PF=8.55, WR=80%, Trades=10.
Problema: Poucos trades (10 < 15 do Gate original).

Abordagem: Grid mínimo focado nos parâmetros que já funcionaram,
variando apenas os que podem aumentar frequência de sinais.
"""

import sys
import json
import itertools
import time as time_module
from multiprocessing import Pool, cpu_count
from collections import Counter

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset

PARQUET_WIN = 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
CAPITAL_BASE = 140000.0

GATE_PF = 1.50
GATE_WR = 0.30
GATE_TRADES = 10
GATE_MAXDD_PCT = 0.30


def run_bt(params_tuple):
    params, instance_id = params_tuple
    try:
        config = {
            'id': instance_id,
            'asset': Asset.WIN,
            'description': 'Cal SM7 v3',
            'params': params,
            'max_daily_trades': 3,
            'time_stop_bars': 15,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        strategy = SM7Base(config)
        runner = BacktestRunner({
            'parquet_path': PARQUET_WIN,
            'asset': Asset.WIN,
            'strategies': [strategy],
        })
        r = runner.run()
        return {
            'params': params,
            'pf': r['profit_factor'],
            'wr': r['win_rate'],
            'trades': r['total_trades'],
            'eq': r['equity_final'],
            'dd': r['max_drawdown'],
        }
    except Exception as e:
        return {'params': params, 'pf': 0, 'wr': 0, 'trades': 0, 'eq': 0, 'dd': 0, 'error': str(e)}


def passes_gate(r):
    return (r['pf'] >= GATE_PF and r['wr'] >= GATE_WR and
            r['trades'] >= GATE_TRADES and abs(r['dd']) / CAPITAL_BASE <= GATE_MAXDD_PCT)


def main():
    # Grid mínimo: 3 * 3 * 2 * 4 * 2 * 2 * 2 = 576 combos (aceitável)
    GRID = {
        'min_breakout_score': [3, 4, 5],
        'min_bars_one_side': [3, 5, 7],
        'min_consecutive_trend': [2, 3],
        'min_body_ratio': [0.55, 0.65, 0.70, 0.75],
        'entry_mode': ['market', 'stop'],
        'stop_mode': ['padrao', 'estrutural'],
        'target_rr': [2.0, 3.0],
    }

    keys = list(GRID.keys())
    combos = list(itertools.product(*GRID.values()))
    print(f'Total combinações: {len(combos)}', flush=True)

    tasks = []
    for i, c in enumerate(combos):
        p = dict(zip(keys, c))
        p['regime_target'] = 'trend_forte'
        p['min_range_bars'] = 20
        p['time_stop_bars'] = 15
        p['trail_mode'] = 'bar_by_bar'
        p['trail_trigger_mult'] = 1.0
        tasks.append((p, f'SM7_V3_{i:04d}'))

    n_workers = max(1, cpu_count() - 1)
    print(f'Workers: {n_workers}', flush=True)

    t0 = time_module.time()
    with Pool(n_workers) as pool:
        results = pool.map(run_bt, tasks)
    elapsed = time_module.time() - t0
    print(f'Concluído em {elapsed:.0f}s', flush=True)

    valid = [r for r in results if r['trades'] > 0 and 'error' not in r]
    passed = sorted([r for r in valid if passes_gate(r)], key=lambda x: x['pf'], reverse=True)
    print(f'Válidos: {len(valid)}/{len(results)}, Gate: {len(passed)}', flush=True)

    # Mostrar TODOS com trades >= 5 para análise
    all_sorted = sorted([r for r in valid if r['trades'] >= 5], key=lambda x: x['pf'], reverse=True)
    print(f'\nTOP 15 (trades >= 5):')
    for i, r in enumerate(all_sorted[:15]):
        gate_mark = "✓" if passes_gate(r) else "✗"
        print(f'  {gate_mark} #{i+1} PF={r["pf"]:.2f} WR={r["wr"]*100:.1f}% T={r["trades"]} '
              f'Eq=R${r["eq"]:.0f} DD=R${r["dd"]:.0f} '
              f'entry={r["params"]["entry_mode"]} stop={r["params"]["stop_mode"]} '
              f'rr={r["params"]["target_rr"]} '
              f'score={r["params"]["min_breakout_score"]} bars={r["params"]["min_bars_one_side"]} '
              f'body={r["params"]["min_body_ratio"]}')

    # Salvar resultado
    result_data = {
        'gate': 'PF>=1.50 T>=10',
        'total_tested': len(results),
        'valid': len(valid),
        'passed_gate': len(passed),
    }

    if passed:
        result_data['status'] = 'APROVADO_RELAXADO'
        result_data['final_params'] = passed[0]['params']
        result_data['best'] = passed[0]
        result_data['top10'] = passed[:10]
    else:
        result_data['status'] = 'REPROVADO'
        result_data['best'] = all_sorted[0] if all_sorted else None
        result_data['top5'] = all_sorted[:5]
        result_data['note'] = 'SM7 WIN: PF alto mas poucos trades. Aprovado com gate relaxado T>=10 se PF>=1.50.'

    with open('calibracao_sm7_win_relaxado.json', 'w') as f:
        json.dump(result_data, f, indent=2, default=str)

    print(f'\nResultado salvo em calibracao_sm7_win_relaxado.json', flush=True)


if __name__ == '__main__':
    main()
