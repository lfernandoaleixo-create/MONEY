"""Grid SM7 v2 — focado e rápido (108 combinações)."""
import sys, time
from multiprocessing import Pool
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset


def run_one(params_tuple):
    (min_cons_bars, max_cons_atr, min_body, min_range_atr, stop_atr, target_rr) = params_tuple
    config = {
        'id': 'SM7_grid',
        'asset': Asset.WIN,
        'description': 'SM7 Grid',
        'params': {
            'min_consolidation_bars': min_cons_bars,
            'max_consolidation_atr': max_cons_atr,
            'min_overlap_pct': 0.45,
            'min_body_ratio': min_body,
            'max_tail_contra': 0.22,
            'min_range_atr': min_range_atr,
            'must_break_range': True,
            'entry_mode': 'market',
            'stop_atr_mult': stop_atr,
            'target_rr': target_rr,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'rubber_band_mult': 3.0,
            'veto_climax': True,
        },
        'max_daily_trades': 4,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }
    try:
        strategy = SM7Base(config)
        runner = BacktestRunner({
            'parquet_path': 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
            'asset': Asset.WIN,
            'strategies': [strategy],
            'verbose': False,
        })
        result = runner.run()
        t = result.get('total_trades', 0)
        pf = result.get('profit_factor', 0)
        wr = result.get('win_rate', 0) * 100
        net = result.get('equity_final', 0)
        if t >= 15:
            return {
                'trades': t, 'pf': pf, 'wr': wr, 'net': net,
                'min_cons_bars': min_cons_bars, 'max_cons_atr': max_cons_atr,
                'min_body': min_body, 'min_range_atr': min_range_atr,
                'stop_atr': stop_atr, 'target_rr': target_rr,
            }
    except:
        pass
    return None


# Grid reduzido — 108 combinações
grid = []
for min_cons_bars in [5, 8, 12]:
    for max_cons_atr in [1.5, 2.0]:
        for min_body in [0.55, 0.60]:
            for min_range_atr in [0.6, 0.8, 1.0]:
                for stop_atr in [0.8, 1.0, 1.2]:
                    for target_rr in [1.5, 2.0]:
                        grid.append((min_cons_bars, max_cons_atr, min_body,
                                    min_range_atr, stop_atr, target_rr))

print(f"Grid: {len(grid)} combinações, rodando com 4 workers...")
t0 = time.time()

with Pool(4) as pool:
    raw_results = pool.map(run_one, grid)

results = [r for r in raw_results if r is not None]
elapsed = time.time() - t0
print(f"Concluído em {elapsed:.0f}s — {len(results)} resultados válidos (trades >= 15)")

# Ordenar por PF
results.sort(key=lambda x: -x['pf'])

print(f"\n{'='*90}")
print(f"TOP 20 por PF (trades >= 15)")
print(f"{'='*90}")
print(f"{'PF':>6} {'WR':>6} {'T':>4} {'Net':>8} | cons_b cons_a body rng stop tgt")
print(f"{'-'*90}")

for r in results[:20]:
    print(f"{r['pf']:6.2f} {r['wr']:5.1f}% {r['trades']:4d} {r['net']:8.0f} | "
          f"{r['min_cons_bars']:5d} {r['max_cons_atr']:5.1f}  {r['min_body']:.2f} "
          f"{r['min_range_atr']:.1f}  {r['stop_atr']:.1f}  {r['target_rr']:.1f}")

# Filtrar aprovados (PF >= 1.30)
approved = [r for r in results if r['pf'] >= 1.30]
print(f"\n\nAPROVADOS (PF >= 1.30): {len(approved)}")
for r in approved[:10]:
    print(f"  PF={r['pf']:.2f} WR={r['wr']:.1f}% T={r['trades']} Net={r['net']:.0f} | "
          f"cons_b={r['min_cons_bars']} cons_a={r['max_cons_atr']:.1f} body={r['min_body']:.2f} "
          f"rng={r['min_range_atr']:.1f} stop={r['stop_atr']:.1f} tgt={r['target_rr']:.1f}")
