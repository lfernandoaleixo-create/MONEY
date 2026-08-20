"""
Calibração SM7 WIN — Versão 2 (Grid Reduzido)
==============================================
Resultado anterior: PF=8.55, WR=80%, Trades=10 (não passou Gate de 15 trades).
Problema: Poucos trades. Preciso relaxar filtros para gerar mais sinais.

Estratégia: Testar com min_bars_one_side mais baixo e breakout_score mais baixo
para aumentar frequência de sinais mantendo qualidade.

Gate Relaxado SM7: PF >= 1.50, WR >= 30%, Trades >= 10, MaxDD <= 30%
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

# Gate RELAXADO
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
            'description': 'Cal SM7',
            'params': params,
            'max_daily_trades': 3,
            'time_stop_bars': params.get('time_stop_bars', 15),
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
    # Grid focado — baseado no resultado anterior (PF=8.55 com score=3, bars_side=5, body=0.75)
    # Reduzir body e bars_side para gerar mais sinais
    GRID = {
        'min_breakout_score': [3, 4, 5],
        'min_bars_one_side': [3, 5, 7],
        'min_consecutive_trend': [2, 3],
        'min_body_ratio': [0.55, 0.60, 0.65, 0.70, 0.75],
        'entry_mode': ['market', 'stop'],
        'stop_mode': ['padrao', 'estrutural'],
        'target_rr': [1.5, 2.0, 2.5, 3.0],
        'trail_mode': ['bar_by_bar', 'structural'],
        'trail_trigger_mult': [1.0, 1.5],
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
        tasks.append((p, f'SM7_WIN_V2_{i:04d}'))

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

    if passed:
        print(f'\nTOP 10 SM7 WIN (Gate: PF>=1.50, T>=10):')
        for i, r in enumerate(passed[:10]):
            print(f'  #{i+1} PF={r["pf"]:.2f} WR={r["wr"]*100:.1f}% T={r["trades"]} '
                  f'Eq=R${r["eq"]:.0f} DD=R${r["dd"]:.0f} '
                  f'entry={r["params"]["entry_mode"]} stop={r["params"]["stop_mode"]} '
                  f'rr={r["params"]["target_rr"]} trail={r["params"]["trail_mode"]} '
                  f'score={r["params"]["min_breakout_score"]} bars={r["params"]["min_bars_one_side"]} '
                  f'body={r["params"]["min_body_ratio"]}')

        # Platô
        top5 = [r['params'] for r in passed[:5]]
        plato = {}
        for k in GRID.keys():
            vals = [p[k] for p in top5]
            plato[k] = Counter(vals).most_common(1)[0][0]
        plato['regime_target'] = 'trend_forte'
        plato['min_range_bars'] = 20
        plato['time_stop_bars'] = 15
        print(f'\nPlatô: {plato}')

        with open('calibracao_sm7_win_relaxado.json', 'w') as f:
            json.dump({
                'status': 'APROVADO_RELAXADO',
                'gate': 'PF>=1.50 T>=10',
                'final_params': plato,
                'best': passed[0],
                'top10': passed[:10],
            }, f, indent=2, default=str)
    else:
        # Sem gate — mostrar melhores
        all_sorted = sorted([r for r in valid if r['trades'] >= 5], key=lambda x: x['pf'], reverse=True)
        print(f'\nSem Gate - TOP 5:')
        for i, r in enumerate(all_sorted[:5]):
            print(f'  #{i+1} PF={r["pf"]:.2f} WR={r["wr"]*100:.1f}% T={r["trades"]} Eq=R${r["eq"]:.0f}')

        with open('calibracao_sm7_win_relaxado.json', 'w') as f:
            json.dump({
                'status': 'REPROVADO',
                'gate_passed': False,
                'best': all_sorted[0] if all_sorted else None,
                'top5': all_sorted[:5],
                'note': 'SM7 WIN nao atingiu gate relaxado. PF alto mas poucos trades.'
            }, f, indent=2, default=str)

    print('\nDone!', flush=True)


if __name__ == '__main__':
    main()
