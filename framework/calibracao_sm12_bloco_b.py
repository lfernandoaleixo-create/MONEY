"""
Calibração SM12 Bloco B — Grid Search Exaustivo
Instâncias: SM12.2 MicroCanal (WIN/WDO), SM12.4 DuelingLines (WIN/WDO), SM12.5 FadeOvershoot (WIN/WDO)
Gate: PF >= 1.30 e trades >= 15
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import json
import itertools
from datetime import time as dtime
from multiprocessing import Pool
from engines.backtest_runner import BacktestRunner
from strategies.sm12_spike_channel import SM12_MicroCanal, SM12_DuelingLines, SM12_FadeOvershoot
from core.models import Asset

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

GATE_PF = 1.30
GATE_TRADES = 15


def run_single_backtest(args):
    """Roda um backtest com parâmetros específicos."""
    strategy_class, config, parquet_path, asset_enum = args
    try:
        inst = strategy_class(config)
        runner = BacktestRunner({
            'parquet_path': parquet_path,
            'asset': asset_enum,
            'strategies': [inst],
        })
        result = runner.run()
        return {
            'params': config['params'],
            'trades': result.get('total_trades', 0),
            'pf': result.get('profit_factor', 0),
            'wr': result.get('win_rate', 0),
            'equity': result.get('equity_final', 0),
        }
    except Exception as e:
        return {'params': config['params'], 'trades': 0, 'pf': 0, 'wr': 0, 'equity': 0, 'error': str(e)}


def calibrate_micro_canal(asset_enum, parquet_path):
    """Grid search para SM12.2 MicroCanal."""
    asset_str = asset_enum.value
    print(f"\n{'='*70}")
    print(f"  CALIBRANDO SM12.2 MICRO CANAL — {asset_str}")
    print(f"{'='*70}")
    
    grid = {
        'micro_min_bars': [3, 4, 5],
        'micro_max_bars': [8, 10, 12],
        'micro_max_range_atr': [1.5, 2.0, 2.5],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
        'use_micro_range_stop': [True, False],
        'time_stop_bars': [15, 20, 25],
    }
    
    keys = list(grid.keys())
    combos = list(itertools.product(*[grid[k] for k in keys]))
    print(f"  Total combinações: {len(combos)}")
    sys.stdout.flush()
    
    tasks = []
    for combo in combos:
        params = dict(zip(keys, combo))
        params['trail_trigger_mult'] = 1.0
        params['expiracao_barras'] = 2
        config = {
            'id': f'SM12_2_MC_{asset_str}_CAL',
            'asset': asset_enum,
            'description': f'Cal MC {asset_str}',
            'params': params,
            'max_daily_trades': 2,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        tasks.append((SM12_MicroCanal, config, parquet_path, asset_enum))
    
    with Pool(4) as pool:
        results = pool.map(run_single_backtest, tasks)
    
    approved = [r for r in results if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES]
    approved.sort(key=lambda x: x['equity'], reverse=True)
    
    print(f"  Aprovados: {len(approved)}/{len(results)}")
    if approved:
        best = approved[0]
        print(f"  MELHOR: PF={best['pf']:.2f}, trades={best['trades']}, Eq=R${best['equity']:.2f}")
        print(f"  Params: {best['params']}")
    sys.stdout.flush()
    
    return {'instance': f'SM12_2_MC_{asset_str}', 'total': len(results), 'approved': len(approved),
            'best': approved[0] if approved else None, 'top5': approved[:5]}


def calibrate_dueling_lines(asset_enum, parquet_path):
    """Grid search para SM12.4 DuelingLines."""
    asset_str = asset_enum.value
    print(f"\n{'='*70}")
    print(f"  CALIBRANDO SM12.4 DUELING LINES — {asset_str}")
    print(f"{'='*70}")
    
    grid = {
        'trend_min_bars': [8, 10, 12],
        'trend_ema_side_pct': [0.60, 0.65, 0.70],
        'wedge_min_bars': [4, 5, 6],
        'wedge_max_bars': [10, 12, 15],
        'wedge_convergence_min': [0.2, 0.3, 0.4],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
        'use_wedge_range_stop': [True, False],
    }
    
    keys = list(grid.keys())
    combos = list(itertools.product(*[grid[k] for k in keys]))
    print(f"  Total combinações: {len(combos)}")
    sys.stdout.flush()
    
    tasks = []
    for combo in combos:
        params = dict(zip(keys, combo))
        params['trail_trigger_mult'] = 1.0
        params['time_stop_bars'] = 20
        params['expiracao_barras'] = 2
        config = {
            'id': f'SM12_4_DL_{asset_str}_CAL',
            'asset': asset_enum,
            'description': f'Cal DL {asset_str}',
            'params': params,
            'max_daily_trades': 2,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        tasks.append((SM12_DuelingLines, config, parquet_path, asset_enum))
    
    with Pool(4) as pool:
        results = pool.map(run_single_backtest, tasks)
    
    approved = [r for r in results if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES]
    approved.sort(key=lambda x: x['equity'], reverse=True)
    
    print(f"  Aprovados: {len(approved)}/{len(results)}")
    if approved:
        best = approved[0]
        print(f"  MELHOR: PF={best['pf']:.2f}, trades={best['trades']}, Eq=R${best['equity']:.2f}")
        print(f"  Params: {best['params']}")
    sys.stdout.flush()
    
    return {'instance': f'SM12_4_DL_{asset_str}', 'total': len(results), 'approved': len(approved),
            'best': approved[0] if approved else None, 'top5': approved[:5]}


def calibrate_fade_overshoot(asset_enum, parquet_path):
    """Grid search para SM12.5 FadeOvershoot."""
    asset_str = asset_enum.value
    print(f"\n{'='*70}")
    print(f"  CALIBRANDO SM12.5 FADE OVERSHOOT — {asset_str}")
    print(f"{'='*70}")
    
    grid = {
        'channel_min_bars': [8, 10, 12],
        'channel_ema_side_pct': [0.55, 0.60, 0.65],
        'overshoot_min_range_atr': [0.8, 1.0, 1.2],
        'overshoot_body_pct': [0.40, 0.50, 0.55],
        'overshoot_exceed_atr': [0.1, 0.2, 0.3],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
        'use_ema_target': [True, False],
    }
    
    keys = list(grid.keys())
    combos = list(itertools.product(*[grid[k] for k in keys]))
    print(f"  Total combinações: {len(combos)}")
    sys.stdout.flush()
    
    tasks = []
    for combo in combos:
        params = dict(zip(keys, combo))
        params['time_stop_bars'] = 10
        params['expiracao_barras'] = 2
        config = {
            'id': f'SM12_5_FO_{asset_str}_CAL',
            'asset': asset_enum,
            'description': f'Cal FO {asset_str}',
            'params': params,
            'max_daily_trades': 3,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        tasks.append((SM12_FadeOvershoot, config, parquet_path, asset_enum))
    
    with Pool(4) as pool:
        results = pool.map(run_single_backtest, tasks)
    
    approved = [r for r in results if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES]
    approved.sort(key=lambda x: x['equity'], reverse=True)
    
    print(f"  Aprovados: {len(approved)}/{len(results)}")
    if approved:
        best = approved[0]
        print(f"  MELHOR: PF={best['pf']:.2f}, trades={best['trades']}, Eq=R${best['equity']:.2f}")
        print(f"  Params: {best['params']}")
    sys.stdout.flush()
    
    return {'instance': f'SM12_5_FO_{asset_str}', 'total': len(results), 'approved': len(approved),
            'best': approved[0] if approved else None, 'top5': approved[:5]}


if __name__ == '__main__':
    print("=" * 70)
    print("  CALIBRAÇÃO SM12 BLOCO B — GRID SEARCH EXAUSTIVO")
    print("=" * 70)
    sys.stdout.flush()
    
    all_results = {}
    
    # SM12.2 MicroCanal
    all_results['MC_WIN'] = calibrate_micro_canal(Asset.WIN, PARQUET_WIN)
    all_results['MC_WDO'] = calibrate_micro_canal(Asset.WDO, PARQUET_WDO)
    
    # SM12.4 DuelingLines
    all_results['DL_WIN'] = calibrate_dueling_lines(Asset.WIN, PARQUET_WIN)
    all_results['DL_WDO'] = calibrate_dueling_lines(Asset.WDO, PARQUET_WDO)
    
    # SM12.5 FadeOvershoot
    all_results['FO_WIN'] = calibrate_fade_overshoot(Asset.WIN, PARQUET_WIN)
    all_results['FO_WDO'] = calibrate_fade_overshoot(Asset.WDO, PARQUET_WDO)
    
    # Resumo final
    print(f"\n\n{'='*70}")
    print("  RESUMO FINAL — CALIBRAÇÃO BLOCO B")
    print(f"{'='*70}\n")
    
    for key, res in all_results.items():
        status = "APROVADO" if res['approved'] > 0 else "REPROVADO"
        best_str = ""
        if res['best']:
            best_str = f"PF={res['best']['pf']:.2f}, trades={res['best']['trades']}, Eq=R${res['best']['equity']:.2f}"
        print(f"  {res['instance']}: {status} ({res['approved']}/{res['total']}) — {best_str}")
    
    # Salvar resultados em JSON
    output_path = '/home/ubuntu/projeto_trading/framework/calibracao_sm12_bloco_b_resultado.json'
    
    json_results = {}
    for key, res in all_results.items():
        json_results[key] = {
            'instance': res['instance'],
            'total': res['total'],
            'approved': res['approved'],
            'best': res['best'],
            'top5': res['top5'],
        }
    
    with open(output_path, 'w') as f:
        json.dump(json_results, f, indent=2, default=str)
    
    print(f"\n  Resultados salvos em: {output_path}")
    print(f"\n{'='*70}")
    print("  CALIBRAÇÃO COMPLETA")
    print("=" * 70)
    sys.stdout.flush()
