
import sys, os, json, itertools, subprocess, time
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'
OUTPUT = '/home/ubuntu/projeto_trading/framework/cal_bloco_b_result.json'
BATCH_SIZE = 25
WORKER = '/home/ubuntu/projeto_trading/framework/cal_worker_inline.py'

# Escrever worker
WORKER_CODE = """
import sys, json
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from engines.backtest_runner import BacktestRunner
from strategies.sm12_spike_channel import SM12_MicroCanal, SM12_DuelingLines, SM12_FadeOvershoot
from core.models import Asset
CLASS_MAP = {'SM12_MicroCanal': SM12_MicroCanal, 'SM12_DuelingLines': SM12_DuelingLines, 'SM12_FadeOvershoot': SM12_FadeOvershoot}
job = json.loads(sys.stdin.read())
cls = CLASS_MAP[job['class']]
asset = Asset.WIN if job['asset'] == 'WIN' else Asset.WDO
approved = []
for params in job['combos']:
    params.update(job.get('extra', {}))
    try:
        inst = cls({'id':'C','asset':asset,'description':'c','params':params,'max_daily_trades':job.get('max_daily',3),'allowed_directions':[1,-1],'lot_size':1})
        runner = BacktestRunner({'parquet_path':job['parquet'],'asset':asset,'strategies':[inst]})
        r = runner.run()
        pf, trades = r.get('profit_factor',0), r.get('total_trades',0)
        if pf >= 1.30 and trades >= 15:
            approved.append({'params':params,'trades':trades,'pf':pf,'wr':r.get('win_rate',0),'equity':r.get('equity_final',0)})
    except:
        pass
print(json.dumps(approved))
"""
with open(WORKER, 'w') as f:
    f.write(WORKER_CODE)

def run_batch(cls_name, combos, asset_str, parquet, max_daily=3, extra=None):
    job = json.dumps({'class':cls_name,'combos':combos,'asset':asset_str,'parquet':parquet,'max_daily':max_daily,'extra':extra or {}})
    try:
        proc = subprocess.run(['python3', WORKER], input=job, capture_output=True, text=True, timeout=300)
        if proc.returncode == 0 and proc.stdout.strip():
            return json.loads(proc.stdout.strip())
    except:
        pass
    return []

def calibrate(cls_name, grid, asset_str, parquet, name, max_daily=3, extra=None):
    keys = list(grid.keys())
    all_combos = [dict(zip(keys, combo)) for combo in itertools.product(*[grid[k] for k in keys])]
    n = len(all_combos)
    print(f"  {name}: {n} combos", flush=True)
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
    print(f"  => {len(approved)}/{n} em {(time.time()-t0)/60:.1f}min", flush=True)
    if approved:
        b = approved[0]
        print(f"     TOP: PF={b['pf']:.2f}, t={b['trades']}, Eq=R${b['equity']:.2f}")
    return {'instance':name,'total':n,'approved':len(approved),'best':approved[0] if approved else None,'top5':approved[:5]}

def save(results):
    with open(OUTPUT, 'w') as f:
        json.dump(results, f, indent=2, default=str)

print("="*60)
print("  CALIBRACAO SM12 BLOCO B")
print("="*60, flush=True)
results = {}

# MC
g = {'micro_min_bars':[3,4,5],'micro_max_bars':[8,10,12],'micro_max_range_atr':[1.5,2.0,2.5],'stop_atr_mult':[0.8,1.0,1.2],'target_rr':[1.5,2.0,2.5],'use_micro_range_stop':[True,False]}
e = {'trail_trigger_mult':1.0,'expiracao_barras':2,'time_stop_bars':20}
results['MC_WIN'] = calibrate('SM12_MicroCanal', g, 'WIN', PARQUET_WIN, 'SM12_2_MC_WIN', 2, e)
save(results)
results['MC_WDO'] = calibrate('SM12_MicroCanal', g, 'WDO', PARQUET_WDO, 'SM12_2_MC_WDO', 2, e)
save(results)

# DL
g = {'trend_min_bars':[8,10,12],'trend_ema_side_pct':[0.60,0.65,0.70],'wedge_min_bars':[4,5,6],'wedge_max_bars':[10,12,15],'wedge_convergence_min':[0.15,0.25,0.35],'stop_atr_mult':[0.8,1.0,1.2],'target_rr':[1.5,2.0,2.5],'use_wedge_range_stop':[True,False]}
e = {'trail_trigger_mult':1.0,'time_stop_bars':20,'expiracao_barras':2}
results['DL_WIN'] = calibrate('SM12_DuelingLines', g, 'WIN', PARQUET_WIN, 'SM12_4_DL_WIN', 2, e)
save(results)
results['DL_WDO'] = calibrate('SM12_DuelingLines', g, 'WDO', PARQUET_WDO, 'SM12_4_DL_WDO', 2, e)
save(results)

# FO
g = {'channel_min_bars':[8,10,12],'channel_ema_side_pct':[0.55,0.60,0.65],'overshoot_min_range_atr':[0.8,1.0,1.2],'overshoot_body_pct':[0.40,0.50],'overshoot_exceed_atr':[0.1,0.2,0.3],'stop_atr_mult':[0.8,1.0,1.2],'target_rr':[1.5,2.0,2.5],'use_ema_target':[True,False]}
e = {'time_stop_bars':10,'expiracao_barras':2}
results['FO_WIN'] = calibrate('SM12_FadeOvershoot', g, 'WIN', PARQUET_WIN, 'SM12_5_FO_WIN', 3, e)
save(results)
results['FO_WDO'] = calibrate('SM12_FadeOvershoot', g, 'WDO', PARQUET_WDO, 'SM12_5_FO_WDO', 3, e)
save(results)

print(f"\n{'='*60}")
print("  RESUMO FINAL")
print(f"{'='*60}")
for k, v in results.items():
    s = "OK" if v['approved'] > 0 else "FAIL"
    b = f"PF={v['best']['pf']:.2f}, t={v['best']['trades']}, Eq=R${v['best']['equity']:.2f}" if v['best'] else ""
    print(f"  {v['instance']}: {s} ({v['approved']}/{v['total']}) -- {b}")
print("="*60, flush=True)
