"""
Calibração Onda 2 FINAL — SM6 v3 + SM7 v2
============================================
Grid inteligente com ProcessPoolExecutor.
SM6: foco em qualidade (pullback touch EMA, signal bar forte)
SM7: foco em momentum (breakout score, trend bars)
"""

import sys
import json
import itertools
import time as time_module
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

GATE_PF = 1.30
GATE_TRADES_MIN = 25

# ================================================================
# SM6 GRID
# ================================================================

SM6_GRID = {
    'min_trend_bars': [3, 5, 8, 12],
    'pullback_legs_target': [1, 2],
    'min_pullback_bars': [2, 3, 5],
    'profundidade_max_pct': [0.60, 0.75],
    'target_rr': [2.0, 2.5, 3.0, 4.0],
    'stop_mode': ['pa', 'estrutural'],
    'signal_min_body_pct': [0.40, 0.50, 0.60],
    'signal_min_range_atr': [0.3, 0.5],
    'pullback_touch_ema': [True],
    'trail_trigger_mult': [1.0],
}
# 4*2*3*2*4*2*3*2*1*1 = 2304 — muito. Reduzir.

SM6_GRID = {
    'min_trend_bars': [3, 5, 8],
    'pullback_legs_target': [1, 2],
    'min_pullback_bars': [2, 4],
    'profundidade_max_pct': [0.65, 0.80],
    'target_rr': [2.0, 3.0, 4.0],
    'stop_mode': ['pa', 'estrutural'],
    'signal_min_body_pct': [0.40, 0.55],
    'signal_min_range_atr': [0.3, 0.5],
    'pullback_touch_ema': [True],
    'trail_trigger_mult': [1.0],
}
# 3*2*2*2*3*2*2*2*1*1 = 576 combos

# ================================================================
# SM7 GRID
# ================================================================

SM7_GRID = {
    'min_bars_one_side': [3, 5, 7],
    'min_consecutive_trend': [2, 3],
    'min_breakout_score': [2, 3, 4],
    'min_body_ratio': [0.50, 0.60],
    'max_tail_contra': [0.25, 0.35],
    'target_rr': [1.5, 2.0, 3.0],
    'stop_mode': ['estrutural', 'padrao'],
    'trail_mode': ['bar_by_bar', 'structural'],
    'rubber_band_mult': [3.0],
    'entry_mode': ['market'],
}
# 3*2*3*2*2*3*2*2*1*1 = 864 combos

SM7_GRID = {
    'min_bars_one_side': [3, 5, 8],
    'min_consecutive_trend': [2, 3],
    'min_breakout_score': [2, 3],
    'min_body_ratio': [0.50, 0.60],
    'max_tail_contra': [0.25],
    'target_rr': [1.5, 2.0, 3.0],
    'stop_mode': ['estrutural'],
    'trail_mode': ['bar_by_bar', 'structural'],
    'rubber_band_mult': [3.0],
    'entry_mode': ['market'],
}
# 3*2*2*2*1*3*1*2*1*1 = 144 combos

def _run_sm6(args):
    """Worker SM6."""
    params, asset_name = args
    try:
        import sys
        sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
        from engines.backtest_runner import BacktestRunner
        from strategies.sm6_pullback_trend import SM6Base
        from core.models import Asset
        
        asset = Asset.WIN if asset_name == 'WIN' else Asset.WDO
        
        config = {
            'id': 'SM6_CAL',
            'asset': asset,
            'description': 'SM6',
            'params': {
                'pullback_legs_target': params['pullback_legs_target'],
                'expiracao_barras': 2,
                'profundidade_max_pct': params['profundidade_max_pct'],
                'stop_mode': params['stop_mode'],
                'min_pullback_bars': params['min_pullback_bars'],
                'max_pullback_bars': 25,
                'trail_trigger_mult': params['trail_trigger_mult'],
                'target_rr': params['target_rr'],
                'macro_filter_enabled': True,
                'min_trend_bars': params['min_trend_bars'],
                'signal_min_body_pct': params['signal_min_body_pct'],
                'signal_min_range_atr': params['signal_min_range_atr'],
                'pullback_touch_ema': params['pullback_touch_ema'],
                'ema_slope_min': 0.0,
            },
            'max_daily_trades': 3,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        
        strategy = SM6Base(config)
        runner = BacktestRunner({
            'parquet_path': f'/home/ubuntu/projeto_trading/framework/calibracao_dados/{asset_name}_6MESES_REPRESENTATIVOS.parquet',
            'asset': asset,
            'strategies': [strategy],
            'verbose': False,
        })
        result = runner.run()
        
        t = result.get('total_trades', 0)
        if t > 0:
            return {
                'params': params, 'asset': asset_name,
                'pf': result.get('profit_factor', 0),
                'trades': t,
                'win_rate': result.get('win_rate', 0),
                'net_profit': result.get('equity_final', 0),
                'max_dd': result.get('max_drawdown', 0),
            }
    except Exception as e:
        return {'error': str(e)[:100]}
    return None

def _run_sm7(args):
    """Worker SM7."""
    params, asset_name = args
    try:
        import sys
        sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
        from engines.backtest_runner import BacktestRunner
        from strategies.sm7_momentum_breakout import SM7Base
        from core.models import Asset
        
        asset = Asset.WIN if asset_name == 'WIN' else Asset.WDO
        
        config = {
            'id': 'SM7_CAL',
            'asset': asset,
            'description': 'SM7',
            'params': {
                'entry_mode': params['entry_mode'],
                'min_breakout_score': params['min_breakout_score'],
                'min_bars_one_side': params['min_bars_one_side'],
                'min_consecutive_trend': params['min_consecutive_trend'],
                'min_body_ratio': params['min_body_ratio'],
                'max_tail_contra': params['max_tail_contra'],
                'stop_mode': params['stop_mode'],
                'trail_mode': params['trail_mode'],
                'target_rr': params['target_rr'],
                'trail_trigger_mult': 1.0,
                'regime_target': 'trend_forte',
                'rubber_band_mult': params['rubber_band_mult'],
            },
            'max_daily_trades': 3,
            'time_stop_bars': 15,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        
        strategy = SM7Base(config)
        runner = BacktestRunner({
            'parquet_path': f'/home/ubuntu/projeto_trading/framework/calibracao_dados/{asset_name}_6MESES_REPRESENTATIVOS.parquet',
            'asset': asset,
            'strategies': [strategy],
            'verbose': False,
        })
        result = runner.run()
        
        t = result.get('total_trades', 0)
        if t > 0:
            return {
                'params': params, 'asset': asset_name,
                'pf': result.get('profit_factor', 0),
                'trades': t,
                'win_rate': result.get('win_rate', 0),
                'net_profit': result.get('equity_final', 0),
                'max_dd': result.get('max_drawdown', 0),
            }
    except Exception as e:
        return {'error': str(e)[:100]}
    return None

def run_grid(worker_fn, grid, asset_name, label):
    """Roda grid com ProcessPoolExecutor."""
    keys = list(grid.keys())
    values = [grid[k] for k in keys]
    
    combos = [(dict(zip(keys, combo)), asset_name) for combo in itertools.product(*values)]
    total = len(combos)
    print(f"\n  [{label}] {asset_name}: {total} combinações")
    
    results = []
    errors = 0
    t0 = time_module.time()
    
    with ProcessPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(worker_fn, c): c for c in combos}
        done = 0
        for future in as_completed(futures):
            done += 1
            result = future.result()
            if result is not None:
                if 'error' in result:
                    errors += 1
                else:
                    results.append(result)
            if done % 50 == 0:
                elapsed = time_module.time() - t0
                approved = sum(1 for r in results if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES_MIN)
                print(f"    {done}/{total} ({elapsed:.0f}s) — {len(results)} válidos, {approved} aprovados")
    
    elapsed = time_module.time() - t0
    approved = [r for r in results if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES_MIN]
    approved.sort(key=lambda x: x['pf'] * (x['trades'] ** 0.5), reverse=True)
    
    print(f"    Concluído em {elapsed:.0f}s — {len(results)} válidos, {len(approved)} aprovados, {errors} erros")
    
    if approved:
        print(f"\n    TOP 5:")
        for r in approved[:5]:
            print(f"      PF={r['pf']:.2f} WR={r['win_rate']*100:.1f}% T={r['trades']} Net={r['net_profit']:.0f} DD={r['max_dd']:.0f}")
    elif results:
        results.sort(key=lambda x: x['pf'], reverse=True)
        print(f"\n    TOP 5 (abaixo gate):")
        for r in results[:5]:
            print(f"      PF={r['pf']:.2f} WR={r['win_rate']*100:.1f}% T={r['trades']} Net={r['net_profit']:.0f}")
    
    return results, approved

if __name__ == '__main__':
    start = datetime.now()
    all_results = {}
    
    for asset_name in ['WIN', 'WDO']:
        print(f"\n{'='*60}")
        print(f"CALIBRAÇÃO ONDA 2 — {asset_name}")
        print(f"{'='*60}")
        
        # SM6
        sm6_results, sm6_approved = run_grid(_run_sm6, SM6_GRID, asset_name, "SM6")
        
        # SM7
        sm7_results, sm7_approved = run_grid(_run_sm7, SM7_GRID, asset_name, "SM7")
        
        all_results[asset_name] = {
            'SM6': {
                'valid': len(sm6_results),
                'approved': len(sm6_approved),
                'top_10': sm6_approved[:10] if sm6_approved else sorted(sm6_results, key=lambda x: x['pf'], reverse=True)[:10],
            },
            'SM7': {
                'valid': len(sm7_results),
                'approved': len(sm7_approved),
                'top_10': sm7_approved[:10] if sm7_approved else sorted(sm7_results, key=lambda x: x['pf'], reverse=True)[:10],
            },
        }
    
    elapsed = (datetime.now() - start).total_seconds()
    print(f"\n{'='*60}")
    print(f"CALIBRAÇÃO ONDA 2 CONCLUÍDA em {elapsed:.0f}s ({elapsed/60:.1f}min)")
    print(f"{'='*60}")
    
    for asset in ['WIN', 'WDO']:
        for strat in ['SM6', 'SM7']:
            r = all_results[asset][strat]
            print(f"  {strat} {asset}: {r['approved']} aprovados / {r['valid']} válidos")
    
    # Salvar
    output = {
        'timestamp': datetime.now().isoformat(),
        'gate': {'pf': GATE_PF, 'min_trades': GATE_TRADES_MIN},
        'elapsed_seconds': elapsed,
        'results': all_results,
    }
    
    with open('calibracao_onda2_final.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\nSalvo: calibracao_onda2_final.json")
