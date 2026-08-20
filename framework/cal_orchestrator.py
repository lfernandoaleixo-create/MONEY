"""
Orchestrator: calibra SM12 Bloco B usando subprocessos para evitar memory leak.
Cada lote de 30 backtests roda em subprocess separado.
"""
import sys, os, json, itertools, subprocess, time, shutil

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'
WORKER = '/home/ubuntu/projeto_trading/framework/cal_worker.py'
OUTPUT = '/home/ubuntu/projeto_trading/framework/cal_bloco_b_result.json'
BATCH_SIZE = 30

# Copiar worker para /tmp para evitar problema de filesystem
shutil.copy(WORKER, '/tmp/cal_worker.py')
WORKER = '/tmp/cal_worker.py'


def run_batch(cls_name, combos, asset_str, parquet, max_daily=3, extra=None):
    """Roda um lote de backtests em subprocess."""
    job = json.dumps({
        'class': cls_name,
        'combos': combos,
        'asset': asset_str,
        'parquet': parquet,
        'max_daily': max_daily,
        'extra': extra or {},
    })
    try:
        proc = subprocess.run(
            ['python3', WORKER],
            input=job, capture_output=True, text=True, timeout=300
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return json.loads(proc.stdout.strip())
        return []
    except:
        return []


def calibrate(cls_name, grid, asset_str, parquet, name, max_daily=3, extra=None):
    """Calibra uma instância com grid search via subprocessos."""
    keys = list(grid.keys())
    all_combos = [dict(zip(keys, combo)) for combo in itertools.product(*[grid[k] for k in keys])]
    n = len(all_combos)
    print(f"\n  {name}: {n} combos (lotes de {BATCH_SIZE})", flush=True)
    
    t0 = time.time()
    approved = []
    
    for batch_start in range(0, n, BATCH_SIZE):
        batch = all_combos[batch_start:batch_start + BATCH_SIZE]
        batch_approved = run_batch(cls_name, batch, asset_str, parquet, max_daily, extra)
        approved.extend(batch_approved)
        
        done = min(batch_start + BATCH_SIZE, n)
        elapsed = time.time() - t0
        eta = elapsed / done * (n - done) if done > 0 else 0
        print(f"    {done}/{n} ({len(approved)} ok) ETA:{eta/60:.0f}min", flush=True)
    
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


# ============================================================
if __name__ == '__main__':
    print("=" * 60)
    print("  CALIBRAÇÃO SM12 BLOCO B (subprocess)")
    print("=" * 60, flush=True)
    
    results = {}
    
    # --- SM12.2 MC ---
    grid_mc = {
        'micro_min_bars': [3, 4, 5],
        'micro_max_bars': [8, 10, 12],
        'micro_max_range_atr': [1.5, 2.0, 2.5],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
        'use_micro_range_stop': [True, False],
    }
    extra_mc = {'trail_trigger_mult': 1.0, 'expiracao_barras': 2, 'time_stop_bars': 20}
    
    results['MC_WIN'] = calibrate('SM12_MicroCanal', grid_mc, 'WIN', PARQUET_WIN, 'SM12_2_MC_WIN', 2, extra_mc)
    save(results)
    results['MC_WDO'] = calibrate('SM12_MicroCanal', grid_mc, 'WDO', PARQUET_WDO, 'SM12_2_MC_WDO', 2, extra_mc)
    save(results)
    
    # --- SM12.4 DL ---
    grid_dl = {
        'trend_min_bars': [8, 10, 12],
        'trend_ema_side_pct': [0.60, 0.65, 0.70],
        'wedge_min_bars': [4, 5, 6],
        'wedge_max_bars': [10, 12, 15],
        'wedge_convergence_min': [0.15, 0.25, 0.35],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
        'use_wedge_range_stop': [True, False],
    }
    extra_dl = {'trail_trigger_mult': 1.0, 'time_stop_bars': 20, 'expiracao_barras': 2}
    
    results['DL_WIN'] = calibrate('SM12_DuelingLines', grid_dl, 'WIN', PARQUET_WIN, 'SM12_4_DL_WIN', 2, extra_dl)
    save(results)
    results['DL_WDO'] = calibrate('SM12_DuelingLines', grid_dl, 'WDO', PARQUET_WDO, 'SM12_4_DL_WDO', 2, extra_dl)
    save(results)
    
    # --- SM12.5 FO ---
    grid_fo = {
        'channel_min_bars': [8, 10, 12],
        'channel_ema_side_pct': [0.55, 0.60, 0.65],
        'overshoot_min_range_atr': [0.8, 1.0, 1.2],
        'overshoot_body_pct': [0.40, 0.50],
        'overshoot_exceed_atr': [0.1, 0.2, 0.3],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
        'use_ema_target': [True, False],
    }
    extra_fo = {'time_stop_bars': 10, 'expiracao_barras': 2}
    
    results['FO_WIN'] = calibrate('SM12_FadeOvershoot', grid_fo, 'WIN', PARQUET_WIN, 'SM12_5_FO_WIN', 3, extra_fo)
    save(results)
    results['FO_WDO'] = calibrate('SM12_FadeOvershoot', grid_fo, 'WDO', PARQUET_WDO, 'SM12_5_FO_WDO', 3, extra_fo)
    save(results)
    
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
