"""
Calibração Onda 4 — SM10 (MTR) e SM11 (Wedge)
Grid Search com multiprocessing para WIN e WDO.
"""
import sys
import json
import time
from itertools import product
from multiprocessing import Pool, cpu_count
from copy import deepcopy

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

# Gates de aprovação
MIN_PF = 1.30
MIN_TRADES = 25


def run_single_backtest(args):
    """Roda um backtest com parâmetros específicos. Função top-level para multiprocessing."""
    strategy_class, config, parquet_path, asset_enum = args
    
    try:
        from engines.backtest_runner import BacktestRunner
        
        instance = strategy_class(config)
        
        runner = BacktestRunner({
            'parquet_path': parquet_path,
            'asset': asset_enum,
            'strategies': [instance],
        })
        
        result = runner.run()
        
        trades = result.get('total_trades', 0)
        pf = result.get('profit_factor', 0)
        wr = result.get('win_rate', 0)
        equity = result.get('equity_final', 0)
        max_dd = result.get('max_drawdown', 0)
        
        return {
            'params': config.get('params', {}),
            'trades': trades,
            'pf': pf,
            'wr': wr,
            'equity': equity,
            'max_dd': max_dd,
            'approved': pf >= MIN_PF and trades >= MIN_TRADES,
        }
    except Exception as e:
        return {
            'params': config.get('params', {}),
            'error': str(e),
            'trades': 0,
            'pf': 0,
            'approved': False,
        }


def calibrate_sm10(asset_str, parquet_path, asset_enum):
    """Calibra SM10 MTR para um ativo."""
    from strategies.sm10_mtr import SM10Base
    
    print(f"\n{'='*60}")
    print(f"  CALIBRANDO SM10 MTR — {asset_str}")
    print(f"{'='*60}")
    
    # Grid de parâmetros para SM10 (reduzido para ~486 combos)
    grid = {
        'min_regime_confidence': [0.3, 0.5],
        'climax_atr_mult': [1.5, 2.0, 2.5],
        'max_bars_after_exhaustion': [10, 15, 20],
        'test_proximity_atr': [0.8, 1.0, 1.5],
        'stop_atr_mult': [1.0, 1.5],
        'target_rr': [1.5, 2.0, 2.5],
        'trail_trigger_mult': [1.0, 1.5],
    }
    
    keys = list(grid.keys())
    values = list(grid.values())
    combos = list(product(*values))
    
    print(f"  Total de combinações: {len(combos)}")
    
    # Montar args para multiprocessing
    args_list = []
    for combo in combos:
        params = dict(zip(keys, combo))
        # Adicionar parâmetros fixos
        params.update({
            'min_trend_bars': 15,
            'wedge_lookback': 30,
            'require_wedge_or_climax': False,
            'tl_break_margin_atr': 0.1,
            'max_bars_for_test': 20,
            'test_must_hold': True,
            'signal_min_body_pct': 0.33,
            'signal_min_range_atr': 0.3,
            'use_measured_move': True,
            'expiracao_barras': 2,
        })
        
        config = {
            'id': f'SM10_CAL_{asset_str}',
            'asset': asset_enum,
            'description': f'SM10 Calibração {asset_str}',
            'params': params,
            'max_daily_trades': 2,
            'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        
        args_list.append((SM10Base, config, parquet_path, asset_enum))
    
    # Rodar com multiprocessing
    start = time.time()
    with Pool(processes=min(4, cpu_count())) as pool:
        results = pool.map(run_single_backtest, args_list)
    elapsed = time.time() - start
    
    # Filtrar aprovados
    approved = [r for r in results if r.get('approved', False)]
    approved.sort(key=lambda x: x['pf'], reverse=True)
    
    print(f"  Tempo: {elapsed:.1f}s")
    print(f"  Aprovados (PF>={MIN_PF}, trades>={MIN_TRADES}): {len(approved)}/{len(results)}")
    
    if approved:
        best = approved[0]
        print(f"  MELHOR: PF={best['pf']:.2f}, Trades={best['trades']}, WR={best['wr']:.1f}%, Equity={best['equity']:.2f}")
        print(f"  Params: {best['params']}")
    else:
        # Mostrar top 5 por PF mesmo sem aprovação
        valid = [r for r in results if r.get('trades', 0) >= 15 and r.get('pf', 0) > 0]
        valid.sort(key=lambda x: x['pf'], reverse=True)
        print(f"  NENHUM APROVADO. Top 5 por PF (trades>=15):")
        for r in valid[:5]:
            print(f"    PF={r['pf']:.2f}, Trades={r['trades']}, Equity={r['equity']:.2f}")
    
    return {
        'asset': asset_str,
        'total_tested': len(results),
        'approved': len(approved),
        'best': approved[0] if approved else (valid[0] if valid else None),
        'top5': approved[:5] if approved else valid[:5],
    }


def calibrate_sm11(asset_str, parquet_path, asset_enum):
    """Calibra SM11 Wedge para um ativo."""
    from strategies.sm11_wedge import SM11Base
    
    print(f"\n{'='*60}")
    print(f"  CALIBRANDO SM11 WEDGE — {asset_str}")
    print(f"{'='*60}")
    
    # Grid de parâmetros para SM11 (reduzido para ~486 combos)
    grid = {
        'wedge_lookback': [20, 25, 30],
        'min_wedge_bars': [6, 8, 10],
        'min_push_size_atr': [0.2, 0.3, 0.5],
        'signal_min_body_pct': [0.25, 0.33],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
        'trail_trigger_mult': [1.0, 1.5],
    }
    
    keys = list(grid.keys())
    values = list(grid.values())
    combos = list(product(*values))
    
    print(f"  Total de combinações: {len(combos)}")
    
    # Montar args
    args_list = []
    for combo in combos:
        params = dict(zip(keys, combo))
        params.update({
            'require_diminishing': True,
            'signal_min_range_atr': 0.3,
            'signal_close_beyond_mid': True,
            'stop_beyond_extreme': True,
            'use_measured_move': True,
            'expiracao_barras': 2,
        })
        
        config = {
            'id': f'SM11_CAL_{asset_str}',
            'asset': asset_enum,
            'description': f'SM11 Calibração {asset_str}',
            'params': params,
            'max_daily_trades': 3,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        
        args_list.append((SM11Base, config, parquet_path, asset_enum))
    
    # Rodar
    start = time.time()
    with Pool(processes=min(4, cpu_count())) as pool:
        results = pool.map(run_single_backtest, args_list)
    elapsed = time.time() - start
    
    # Filtrar aprovados
    approved = [r for r in results if r.get('approved', False)]
    approved.sort(key=lambda x: x['pf'], reverse=True)
    
    print(f"  Tempo: {elapsed:.1f}s")
    print(f"  Aprovados (PF>={MIN_PF}, trades>={MIN_TRADES}): {len(approved)}/{len(results)}")
    
    if approved:
        best = approved[0]
        print(f"  MELHOR: PF={best['pf']:.2f}, Trades={best['trades']}, WR={best['wr']:.1f}%, Equity={best['equity']:.2f}")
        print(f"  Params: {best['params']}")
    else:
        valid = [r for r in results if r.get('trades', 0) >= 15 and r.get('pf', 0) > 0]
        valid.sort(key=lambda x: x['pf'], reverse=True)
        print(f"  NENHUM APROVADO. Top 5 por PF (trades>=15):")
        for r in valid[:5]:
            print(f"    PF={r['pf']:.2f}, Trades={r['trades']}, Equity={r['equity']:.2f}")
    
    return {
        'asset': asset_str,
        'total_tested': len(results),
        'approved': len(approved),
        'best': approved[0] if approved else (valid[0] if valid else None),
        'top5': approved[:5] if approved else valid[:5],
    }


if __name__ == '__main__':
    print("="*60)
    print("  CALIBRAÇÃO ONDA 4 — SM10 + SM11")
    print("="*60)
    
    all_results = {}
    
    # SM10 WIN
    all_results['SM10_WIN'] = calibrate_sm10('WIN', PARQUET_WIN, Asset.WIN)
    
    # SM10 WDO
    all_results['SM10_WDO'] = calibrate_sm10('WDO', PARQUET_WDO, Asset.WDO)
    
    # SM11 WIN
    all_results['SM11_WIN'] = calibrate_sm11('WIN', PARQUET_WIN, Asset.WIN)
    
    # SM11 WDO
    all_results['SM11_WDO'] = calibrate_sm11('WDO', PARQUET_WDO, Asset.WDO)
    
    # Salvar resultados
    output_path = '/home/ubuntu/projeto_trading/framework/calibracao_onda4_resultado.json'
    
    # Converter para serializable
    def make_serializable(obj):
        if isinstance(obj, dict):
            return {k: make_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [make_serializable(i) for i in obj]
        elif isinstance(obj, (int, float, str, bool, type(None))):
            return obj
        else:
            return str(obj)
    
    with open(output_path, 'w') as f:
        json.dump(make_serializable(all_results), f, indent=2)
    
    print(f"\n{'='*60}")
    print(f"  RESULTADO SALVO: {output_path}")
    print("="*60)
    
    # Resumo final
    print(f"\n  RESUMO:")
    for key, res in all_results.items():
        status = "APROVADO" if res['approved'] > 0 else "REPROVADO"
        best_pf = res['best']['pf'] if res['best'] else 0
        best_trades = res['best']['trades'] if res['best'] else 0
        print(f"    {key}: {status} — Melhor PF={best_pf:.2f}, Trades={best_trades}")
