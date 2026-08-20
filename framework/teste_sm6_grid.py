"""Grid rápido para SM6 — encontrar sweet spot de parâmetros."""
import sys, time
from multiprocessing import Pool
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base
from core.models import Asset


def run_one(params_tuple):
    min_swings, min_trend_bars, min_pb_bars, max_depth, req_ema, stop_atr, target_rr = params_tuple
    config = {
        'id': 'SM6_grid',
        'asset': Asset.WIN,
        'description': 'SM6 Grid',
        'params': {
            'min_swings': min_swings,
            'min_trend_bars': min_trend_bars,
            'macro_filter': True,
            'min_pullback_bars': min_pb_bars,
            'max_pullback_bars': 20,
            'max_depth_pct': max_depth,
            'require_ema_touch': req_ema,
            'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.45,
            'signal_min_range_atr': 0.25,
            'stop_atr_mult': stop_atr,
            'target_rr': target_rr,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 4,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }
    try:
        strategy = SM6Base(config)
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
        if t >= 25:
            return {
                'trades': t, 'pf': pf, 'wr': wr, 'net': net,
                'min_swings': min_swings, 'min_trend_bars': min_trend_bars,
                'min_pb_bars': min_pb_bars, 'max_depth': max_depth,
                'req_ema': req_ema, 'stop_atr': stop_atr, 'target_rr': target_rr,
            }
    except:
        pass
    return None


# Gerar grid
grid = []
for min_swings in [2, 3]:
    for min_trend_bars in [8, 12]:
        for min_pb_bars in [3, 5]:
            for max_depth in [0.50, 0.66, 0.80]:
                for req_ema in [True, False]:
                    for stop_atr in [0.8, 1.0, 1.2]:
                        for target_rr in [1.5, 2.0, 2.5]:
                            grid.append((min_swings, min_trend_bars, min_pb_bars, max_depth, req_ema, stop_atr, target_rr))

print(f"Grid: {len(grid)} combinações, rodando com 4 workers...")
t0 = time.time()

with Pool(4) as pool:
    raw_results = pool.map(run_one, grid)

results = [r for r in raw_results if r is not None]
elapsed = time.time() - t0
print(f"Concluído em {elapsed:.0f}s — {len(results)} resultados válidos (trades >= 25)")

# Ordenar por PF
results.sort(key=lambda x: -x['pf'])

print(f"\nTotal combinações com >= 25 trades: {len(results)}")
print(f"\n{'='*90}")
print(f"TOP 20 por PF (trades >= 25)")
print(f"{'='*90}")
print(f"{'PF':>6} {'WR':>6} {'T':>4} {'Net':>8} | sw mt pb dp ema stop tgt")
print(f"{'-'*90}")

for r in results[:20]:
    print(f"{r['pf']:6.2f} {r['wr']:5.1f}% {r['trades']:4d} {r['net']:8.0f} | "
          f"{r['min_swings']}  {r['min_trend_bars']:2d} {r['min_pb_bars']} {r['max_depth']:.2f} "
          f"{'Y' if r['req_ema'] else 'N'}   {r['stop_atr']:.1f}  {r['target_rr']:.1f}")

# Filtrar aprovados (PF >= 1.30)
approved = [r for r in results if r['pf'] >= 1.30]
print(f"\n\nAPROVADOS (PF >= 1.30): {len(approved)}")
for r in approved[:10]:
    print(f"  PF={r['pf']:.2f} WR={r['wr']:.1f}% T={r['trades']} Net={r['net']:.0f} | "
          f"sw={r['min_swings']} mt={r['min_trend_bars']} pb={r['min_pb_bars']} "
          f"dp={r['max_depth']:.2f} ema={'Y' if r['req_ema'] else 'N'} "
          f"stop={r['stop_atr']:.1f} tgt={r['target_rr']:.1f}")
