"""Grid rápido para SM7 — encontrar sweet spot de parâmetros."""
import sys, time
from multiprocessing import Pool
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset


def run_one(params_tuple):
    (min_cons_bars, max_cons_atr, min_overlap, min_body, max_tail,
     min_range_atr, stop_atr, target_rr, entry_mode, rubber_band) = params_tuple
    config = {
        'id': 'SM7_grid',
        'asset': Asset.WIN,
        'description': 'SM7 Grid',
        'params': {
            'min_consolidation_bars': min_cons_bars,
            'max_consolidation_atr': max_cons_atr,
            'min_overlap_pct': min_overlap,
            'min_body_ratio': min_body,
            'max_tail_contra': max_tail,
            'min_range_atr': min_range_atr,
            'must_break_range': True,
            'entry_mode': entry_mode,
            'stop_atr_mult': stop_atr,
            'target_rr': target_rr,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'rubber_band_mult': rubber_band,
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
        if t >= 20:
            return {
                'trades': t, 'pf': pf, 'wr': wr, 'net': net,
                'min_cons_bars': min_cons_bars, 'max_cons_atr': max_cons_atr,
                'min_overlap': min_overlap, 'min_body': min_body,
                'max_tail': max_tail, 'min_range_atr': min_range_atr,
                'stop_atr': stop_atr, 'target_rr': target_rr,
                'entry_mode': entry_mode, 'rubber_band': rubber_band,
            }
    except:
        pass
    return None


# Gerar grid — focado nos parâmetros que mais impactam
grid = []
for min_cons_bars in [5, 8, 12]:
    for max_cons_atr in [1.5, 2.0, 2.5]:
        for min_overlap in [0.40, 0.50]:
            for min_body in [0.55, 0.60]:
                for max_tail in [0.20, 0.25]:
                    for min_range_atr in [0.6, 0.8]:
                        for stop_atr in [0.8, 1.0, 1.2]:
                            for target_rr in [1.5, 2.0, 2.5]:
                                grid.append((min_cons_bars, max_cons_atr, min_overlap,
                                            min_body, max_tail, min_range_atr,
                                            stop_atr, target_rr, 'market', 3.0))

print(f"Grid: {len(grid)} combinações, rodando com 4 workers...")
t0 = time.time()

with Pool(4) as pool:
    raw_results = pool.map(run_one, grid)

results = [r for r in raw_results if r is not None]
elapsed = time.time() - t0
print(f"Concluído em {elapsed:.0f}s — {len(results)} resultados válidos (trades >= 20)")

# Ordenar por PF
results.sort(key=lambda x: -x['pf'])

print(f"\n{'='*100}")
print(f"TOP 20 por PF (trades >= 20)")
print(f"{'='*100}")
print(f"{'PF':>6} {'WR':>6} {'T':>4} {'Net':>8} | cons_b cons_a ovlp body tail rng stop tgt rb")
print(f"{'-'*100}")

for r in results[:20]:
    print(f"{r['pf']:6.2f} {r['wr']:5.1f}% {r['trades']:4d} {r['net']:8.0f} | "
          f"{r['min_cons_bars']:5d} {r['max_cons_atr']:5.1f} {r['min_overlap']:.2f} "
          f"{r['min_body']:.2f} {r['max_tail']:.2f} {r['min_range_atr']:.1f} "
          f"{r['stop_atr']:.1f}  {r['target_rr']:.1f} {r['rubber_band']:.1f}")

# Filtrar aprovados (PF >= 1.30)
approved = [r for r in results if r['pf'] >= 1.30]
print(f"\n\nAPROVADOS (PF >= 1.30): {len(approved)}")
for r in approved[:10]:
    print(f"  PF={r['pf']:.2f} WR={r['wr']:.1f}% T={r['trades']} Net={r['net']:.0f}")
