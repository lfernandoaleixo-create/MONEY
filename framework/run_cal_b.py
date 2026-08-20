"""
Calibração SM12 Bloco B — Robusto (1 instância por vez, salva parciais)
Roda em processo único, sem multiprocessing, sem OOM.
"""
import sys, os, json, itertools, gc, time
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm12_spike_channel import SM12_MicroCanal, SM12_DuelingLines, SM12_FadeOvershoot
from core.models import Asset

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'
OUTPUT = '/home/ubuntu/projeto_trading/framework/cal_bloco_b_result.json'

GATE_PF = 1.30
GATE_TRADES = 15


def run_grid(cls, grid, asset, parquet, name, extra=None, max_daily=3):
    """Grid search sequencial."""
    keys = list(grid.keys())
    combos = list(itertools.product(*[grid[k] for k in keys]))
    n = len(combos)
    print(f"\n  {name}: {n} combos", flush=True)
    t0 = time.time()
    approved = []
    
    for i, combo in enumerate(combos):
        params = dict(zip(keys, combo))
        if extra:
            params.update(extra)
        try:
            inst = cls({
                'id': 'C', 'asset': asset, 'description': 'c',
                'params': params, 'max_daily_trades': max_daily,
                'allowed_directions': [1, -1], 'lot_size': 1,
            })
            runner = BacktestRunner({'parquet_path': parquet, 'asset': asset, 'strategies': [inst]})
            result = runner.run()
            pf = result.get('profit_factor', 0)
            trades = result.get('total_trades', 0)
            if pf >= GATE_PF and trades >= GATE_TRADES:
                approved.append({
                    'params': params,
                    'trades': trades,
                    'pf': pf,
                    'wr': result.get('win_rate', 0),
                    'equity': result.get('equity_final', 0),
                })
        except:
            pass
        
        if (i+1) % 50 == 0:
            elapsed = time.time() - t0
            eta = elapsed / (i+1) * (n - i - 1)
            print(f"    {i+1}/{n} ({len(approved)} ok) ETA: {eta/60:.0f}min", flush=True)
    
    approved.sort(key=lambda x: x['equity'], reverse=True)
    elapsed = time.time() - t0
    print(f"  => {len(approved)}/{n} aprovados em {elapsed/60:.1f}min", flush=True)
    if approved:
        b = approved[0]
        print(f"     TOP: PF={b['pf']:.2f}, t={b['trades']}, WR={b['wr']:.1f}%, Eq=R${b['equity']:.2f}")
        print(f"     Params: {b['params']}")
    
    return {'instance': name, 'total': n, 'approved': len(approved),
            'best': approved[0] if approved else None, 'top5': approved[:5]}


def save(results):
    with open(OUTPUT, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    print(f"  [Salvo parcial: {OUTPUT}]", flush=True)


# ============================================================
if __name__ == '__main__':
    print("=" * 60)
    print("  CALIBRAÇÃO SM12 BLOCO B")
    print("=" * 60, flush=True)
    
    results = {}
    
    # --- MC WIN ---
    grid = {
        'micro_min_bars': [3, 4, 5],
        'micro_max_bars': [8, 10, 12],
        'micro_max_range_atr': [1.5, 2.0, 2.5],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
        'use_micro_range_stop': [True, False],
    }
    extra = {'trail_trigger_mult': 1.0, 'expiracao_barras': 2, 'time_stop_bars': 20}
    results['MC_WIN'] = run_grid(SM12_MicroCanal, grid, Asset.WIN, PARQUET_WIN, 'SM12_2_MC_WIN', extra, 2)
    save(results); gc.collect()
    
    # --- MC WDO ---
    results['MC_WDO'] = run_grid(SM12_MicroCanal, grid, Asset.WDO, PARQUET_WDO, 'SM12_2_MC_WDO', extra, 2)
    save(results); gc.collect()
    
    # --- DL WIN ---
    grid = {
        'trend_min_bars': [8, 10, 12],
        'trend_ema_side_pct': [0.60, 0.65, 0.70],
        'wedge_min_bars': [4, 5, 6],
        'wedge_max_bars': [10, 12, 15],
        'wedge_convergence_min': [0.15, 0.25, 0.35],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
        'use_wedge_range_stop': [True, False],
    }
    extra = {'trail_trigger_mult': 1.0, 'time_stop_bars': 20, 'expiracao_barras': 2}
    results['DL_WIN'] = run_grid(SM12_DuelingLines, grid, Asset.WIN, PARQUET_WIN, 'SM12_4_DL_WIN', extra, 2)
    save(results); gc.collect()
    
    # --- DL WDO ---
    results['DL_WDO'] = run_grid(SM12_DuelingLines, grid, Asset.WDO, PARQUET_WDO, 'SM12_4_DL_WDO', extra, 2)
    save(results); gc.collect()
    
    # --- FO WIN ---
    grid = {
        'channel_min_bars': [8, 10, 12],
        'channel_ema_side_pct': [0.55, 0.60, 0.65],
        'overshoot_min_range_atr': [0.8, 1.0, 1.2],
        'overshoot_body_pct': [0.40, 0.50],
        'overshoot_exceed_atr': [0.1, 0.2, 0.3],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
        'use_ema_target': [True, False],
    }
    extra = {'time_stop_bars': 10, 'expiracao_barras': 2}
    results['FO_WIN'] = run_grid(SM12_FadeOvershoot, grid, Asset.WIN, PARQUET_WIN, 'SM12_5_FO_WIN', extra, 3)
    save(results); gc.collect()
    
    # --- FO WDO ---
    results['FO_WDO'] = run_grid(SM12_FadeOvershoot, grid, Asset.WDO, PARQUET_WDO, 'SM12_5_FO_WDO', extra, 3)
    save(results); gc.collect()
    
    # --- RESUMO ---
    print(f"\n{'='*60}")
    print("  RESUMO FINAL")
    print(f"{'='*60}")
    for k, v in results.items():
        s = "OK" if v['approved'] > 0 else "FAIL"
        b = ""
        if v['best']:
            b = f"PF={v['best']['pf']:.2f}, t={v['best']['trades']}, Eq=R${v['best']['equity']:.2f}"
        print(f"  {v['instance']}: {s} ({v['approved']}/{v['total']}) — {b}")
    print("=" * 60, flush=True)
