"""
Calibração SM6 FINAL — 2 fases
================================
Fase 1: Grid grosso (108 combos) — identifica regiões promissoras
Fase 2: Refina top 5 regiões com grid fino

Cada backtest = ~6s. Fase 1 = ~11 min. Fase 2 = ~5 min.
Total: ~16 min.
"""

import sys
import json
import itertools
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base
from core.models import Asset

GATE_PF = 1.30
GATE_TRADES_MIN = 25  # Mínimo 25 trades em 6 meses (~4/mês)

def run_backtest(params, asset_name):
    """Roda um backtest individual."""
    import sys
    sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
    from engines.backtest_runner import BacktestRunner
    from strategies.sm6_pullback_trend import SM6Base
    from core.models import Asset
    
    asset = Asset.WIN if asset_name == 'WIN' else Asset.WDO
    
    config = {
        'id': f'SM6_CAL',
        'asset': asset,
        'description': 'SM6 Cal',
        'params': {
            'pullback_legs_target': params['pullback_legs_target'],
            'expiracao_barras': 2,
            'profundidade_max_pct': params['profundidade_max_pct'],
            'stop_mode': params['stop_mode'],
            'min_pullback_bars': params['min_pullback_bars'],
            'max_pullback_bars': 25,
            'trail_trigger_mult': params['trail_trigger_mult'],
            'target_rr': params['target_rr'],
            'macro_filter_enabled': params.get('macro_filter_enabled', True),
            'ema20_proximity_atr': params['ema20_proximity_atr'],
            'min_trend_bars': params['min_trend_bars'],
        },
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }
    
    strategy = SM6Base(config)
    
    runner_config = {
        'parquet_path': f'/home/ubuntu/projeto_trading/framework/calibracao_dados/{asset_name}_6MESES_REPRESENTATIVOS.parquet',
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    
    runner = BacktestRunner(runner_config)
    result = runner.run()
    
    return {
        'params': params,
        'asset': asset_name,
        'pf': result.get('profit_factor', 0),
        'trades': result.get('total_trades', 0),
        'win_rate': result.get('win_rate', 0),
        'net_profit': result.get('equity_final', 0),
        'max_dd': result.get('max_drawdown', 0),
    }

def _worker(args):
    """Worker para ProcessPoolExecutor."""
    params, asset = args
    try:
        return run_backtest(params, asset)
    except Exception as e:
        return {'error': str(e), 'params': params, 'asset': asset}

def run_grid(grid, asset_name, label=""):
    """Roda um grid completo para um ativo."""
    keys = list(grid.keys())
    values = [grid[k] for k in keys]
    
    combos = []
    for combo in itertools.product(*values):
        params = dict(zip(keys, combo))
        combos.append((params, asset_name))
    
    total = len(combos)
    print(f"\n  [{label}] {asset_name}: {total} combinações")
    
    results = []
    with ProcessPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(_worker, c): c for c in combos}
        done = 0
        for future in as_completed(futures):
            done += 1
            result = future.result()
            if result and 'error' not in result and result.get('trades', 0) > 0:
                results.append(result)
            if done % 20 == 0:
                approved = sum(1 for r in results if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES_MIN)
                print(f"    {done}/{total} — {len(results)} válidos, {approved} aprovados")
    
    return results

if __name__ == '__main__':
    start = datetime.now()
    
    for asset_name in ['WIN', 'WDO']:
        print(f"\n{'='*60}")
        print(f"CALIBRAÇÃO SM6 FINAL — {asset_name}")
        print(f"{'='*60}")
        
        # ============================================
        # FASE 1: Grid Grosso
        # ============================================
        grid_fase1 = {
            'min_trend_bars': [3, 5, 8],
            'ema20_proximity_atr': [0.6, 1.0, 1.5],
            'pullback_legs_target': [1, 2],
            'min_pullback_bars': [2, 4],
            'profundidade_max_pct': [0.65, 0.85],
            'target_rr': [2.0, 3.0, 4.0],
            'stop_mode': ['pa'],
            'trail_trigger_mult': [1.0],
        }
        # 3*3*2*2*2*3*1*1 = 216 combos
        
        results_f1 = run_grid(grid_fase1, asset_name, "FASE 1")
        
        # Filtrar aprovados
        approved_f1 = [r for r in results_f1 if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES_MIN]
        print(f"\n  FASE 1 resultado: {len(results_f1)} válidos, {len(approved_f1)} aprovados")
        
        if approved_f1:
            approved_f1.sort(key=lambda x: x['pf'] * (x['trades'] ** 0.5), reverse=True)
            print(f"\n  TOP 5 FASE 1:")
            for r in approved_f1[:5]:
                p = r['params']
                print(f"    PF={r['pf']:.2f} WR={r['win_rate']*100:.1f}% T={r['trades']} Net={r['net_profit']:.0f} | "
                      f"t={p['min_trend_bars']} px={p['ema20_proximity_atr']} lg={p['pullback_legs_target']} "
                      f"pb={p['min_pullback_bars']} d={p['profundidade_max_pct']} rr={p['target_rr']}")
        
        # ============================================
        # FASE 2: Refinar top regiões
        # ============================================
        if approved_f1:
            best = approved_f1[0]['params']
            
            # Criar grid fino ao redor dos melhores parâmetros
            def neighborhood(val, options):
                """Gera vizinhança de um valor."""
                idx = options.index(val) if val in options else 0
                start = max(0, idx - 1)
                end = min(len(options), idx + 2)
                return options[start:end]
            
            # Grid fino: variações ao redor do melhor
            grid_fase2 = {
                'min_trend_bars': [max(2, best['min_trend_bars']-1), best['min_trend_bars'], best['min_trend_bars']+1],
                'ema20_proximity_atr': [best['ema20_proximity_atr']-0.2, best['ema20_proximity_atr'], best['ema20_proximity_atr']+0.2],
                'pullback_legs_target': [best['pullback_legs_target']],
                'min_pullback_bars': [max(1, best['min_pullback_bars']-1), best['min_pullback_bars'], best['min_pullback_bars']+1],
                'profundidade_max_pct': [best['profundidade_max_pct']-0.1, best['profundidade_max_pct'], best['profundidade_max_pct']+0.1],
                'target_rr': [best['target_rr']-0.5, best['target_rr'], best['target_rr']+0.5],
                'stop_mode': ['pa', 'estrutural'],
                'trail_trigger_mult': [0.8, 1.0, 1.2],
            }
            
            results_f2 = run_grid(grid_fase2, asset_name, "FASE 2")
            
            approved_f2 = [r for r in results_f2 if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES_MIN]
            print(f"\n  FASE 2 resultado: {len(results_f2)} válidos, {len(approved_f2)} aprovados")
            
            # Combinar resultados
            all_approved = approved_f1 + approved_f2
            all_approved.sort(key=lambda x: x['pf'] * (x['trades'] ** 0.5), reverse=True)
            
            # Deduplicate
            seen = set()
            unique_approved = []
            for r in all_approved:
                key = json.dumps(r['params'], sort_keys=True)
                if key not in seen:
                    seen.add(key)
                    unique_approved.append(r)
            
            print(f"\n  RESULTADO FINAL {asset_name}: {len(unique_approved)} configurações aprovadas")
            print(f"\n  TOP 10:")
            print(f"  {'PF':>6} {'WR%':>5} {'Trades':>6} {'Net':>8} {'DD':>6}")
            for r in unique_approved[:10]:
                p = r['params']
                print(f"  {r['pf']:6.2f} {r['win_rate']*100:5.1f} {r['trades']:6d} {r['net_profit']:8.0f} {r['max_dd']:6.0f} | "
                      f"t={p['min_trend_bars']} px={p['ema20_proximity_atr']:.1f} lg={p['pullback_legs_target']} "
                      f"pb={p['min_pullback_bars']} d={p['profundidade_max_pct']:.2f} rr={p['target_rr']:.1f} "
                      f"st={p['stop_mode']} tr={p['trail_trigger_mult']:.1f}")
        else:
            unique_approved = []
            # Mostrar melhores mesmo sem aprovação
            results_f1.sort(key=lambda x: x['pf'], reverse=True)
            print(f"\n  Nenhum aprovado. TOP 10 (abaixo do gate):")
            for r in results_f1[:10]:
                p = r['params']
                print(f"  PF={r['pf']:.2f} WR={r['win_rate']*100:.1f}% T={r['trades']} Net={r['net_profit']:.0f} | "
                      f"t={p['min_trend_bars']} px={p['ema20_proximity_atr']} lg={p['pullback_legs_target']} "
                      f"rr={p['target_rr']}")
            unique_approved = results_f1[:10]
        
        # Salvar
        output = {
            'asset': asset_name,
            'gate': {'pf': GATE_PF, 'min_trades': GATE_TRADES_MIN},
            'approved_count': len(unique_approved),
            'top_10': unique_approved[:10],
            'top_50': unique_approved[:50],
        }
        
        with open(f'calibracao_sm6_final_{asset_name}.json', 'w') as f:
            json.dump(output, f, indent=2, default=str)
    
    elapsed = (datetime.now() - start).total_seconds()
    print(f"\n{'='*60}")
    print(f"CALIBRAÇÃO SM6 FINAL CONCLUÍDA em {elapsed:.0f}s ({elapsed/60:.1f}min)")
    print(f"{'='*60}")
