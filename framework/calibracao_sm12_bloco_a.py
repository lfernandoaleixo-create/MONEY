"""
Calibração SM12 Bloco A — Grid Search para 12.1 TFO, 12.3 Spike&Channel, 12.6 Retorno à Origem
WIN e WDO separados.
"""
import sys
import json
import itertools
from datetime import time as dtime
from multiprocessing import Pool, cpu_count

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm12_spike_channel import SM12_TFO, SM12_SpikeChannel, SM12_RetornoOrigem
from core.models import Asset

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

# Gates
MIN_PF = 1.30
MIN_TRADES = 15  # TFO tem poucos trades naturalmente, relaxar para 15


def run_backtest(args):
    """Worker function para multiprocessing."""
    strategy_class, config_dict, parquet, asset = args
    try:
        inst = strategy_class(config_dict)
        runner_config = {
            'parquet_path': parquet,
            'asset': asset,
            'strategies': [inst],
            'capital_inicial': 100000,
            'custo_por_contrato': 0.5 if asset == Asset.WDO else 0.31,
        }
        runner = BacktestRunner(runner_config)
        result = runner.run()
        return {
            'params': config_dict['params'],
            'trades': result.get('total_trades', 0),
            'pf': result.get('profit_factor', 0),
            'wr': result.get('win_rate', 0),
            'equity': result.get('equity_final', 0),
        }
    except Exception as e:
        return {'params': config_dict.get('params', {}), 'trades': 0, 'pf': 0, 'wr': 0, 'equity': 0, 'error': str(e)}


def calibrate_tfo(asset, parquet):
    """Grid search para SM12.1 TFO."""
    print(f"\n{'='*60}")
    print(f"SM12.1 TFO — {asset.name}")
    print(f"{'='*60}")
    
    grid = {
        'spike_max_bar_index': [5, 6, 8],
        'spike_body_pct': [0.45, 0.50, 0.55],
        'spike_min_range_atr': [0.5, 0.6],
        'stop_atr_mult': [0.8, 1.0, 1.5],
        'target_rr': [1.5, 2.0, 2.5, 3.0],
        'time_stop_bars': [15, 20],
    }
    
    keys = list(grid.keys())
    combos = list(itertools.product(*[grid[k] for k in keys]))
    print(f"  Combinações: {len(combos)}")
    
    tasks = []
    for combo in combos:
        params = dict(zip(keys, combo))
        params['spike_min_bars'] = 2
        params['use_spike_midpoint_stop'] = True
        params['trail_trigger_mult'] = 1.0
        params['expiracao_barras'] = 2
        params['time_start'] = dtime(9, 5)
        params['time_end'] = dtime(10, 30)
        
        config_dict = {
            'id': 'TFO_cal',
            'asset': asset,
            'params': params,
            'max_daily_trades': 1,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        tasks.append((SM12_TFO, config_dict, parquet, asset))
    
    with Pool(cpu_count()) as pool:
        results = pool.map(run_backtest, tasks)
    
    # Filtrar aprovados
    approved = [r for r in results if r['trades'] >= MIN_TRADES and r['pf'] >= MIN_PF]
    approved.sort(key=lambda x: x['pf'], reverse=True)
    
    print(f"  Testados: {len(results)} | Aprovados: {len(approved)}")
    if approved:
        best = approved[0]
        print(f"  MELHOR: PF={best['pf']:.2f} | Trades={best['trades']} | WR={best['wr']:.1f}% | Eq=R${best['equity']:.0f}")
        print(f"  Params: {best['params']}")
    
    return approved


def calibrate_spike_channel(asset, parquet):
    """Grid search para SM12.3 Spike & Channel."""
    print(f"\n{'='*60}")
    print(f"SM12.3 SPIKE & CHANNEL — {asset.name}")
    print(f"{'='*60}")
    
    grid = {
        'spike_min_bars': [2, 3],
        'spike_body_pct': [0.45, 0.55],
        'spike_min_range_atr': [0.5, 0.7],
        'spike_same_dir_pct': [0.65, 0.75],
        'channel_min_bars': [6, 8],
        'pullback_max_depth_atr': [1.0, 1.5, 2.0],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5],
    }
    
    keys = list(grid.keys())
    combos = list(itertools.product(*[grid[k] for k in keys]))
    print(f"  Combinações: {len(combos)}")
    
    tasks = []
    for combo in combos:
        params = dict(zip(keys, combo))
        params['tight_ema_side_pct'] = 0.65
        params['signal_min_body_pct'] = 0.30
        params['signal_close_favor'] = True
        params['use_measured_move'] = False
        params['trail_trigger_mult'] = 1.0
        params['time_stop_bars'] = 25
        params['expiracao_barras'] = 2
        params['veto_three_pushes'] = True
        params['max_trades_per_channel'] = 2
        params['time_start'] = dtime(9, 15)
        params['time_end'] = dtime(16, 30)
        
        config_dict = {
            'id': 'SC_cal',
            'asset': asset,
            'params': params,
            'max_daily_trades': 3,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        tasks.append((SM12_SpikeChannel, config_dict, parquet, asset))
    
    with Pool(cpu_count()) as pool:
        results = pool.map(run_backtest, tasks)
    
    # Filtrar aprovados (gate relaxado para trades >= 20)
    approved = [r for r in results if r['trades'] >= 20 and r['pf'] >= MIN_PF]
    approved.sort(key=lambda x: x['pf'], reverse=True)
    
    print(f"  Testados: {len(results)} | Aprovados: {len(approved)}")
    if approved:
        best = approved[0]
        print(f"  MELHOR: PF={best['pf']:.2f} | Trades={best['trades']} | WR={best['wr']:.1f}% | Eq=R${best['equity']:.0f}")
        print(f"  Params: {best['params']}")
    
    return approved


def calibrate_retorno_origem(asset, parquet):
    """Grid search para SM12.6 Retorno à Origem."""
    print(f"\n{'='*60}")
    print(f"SM12.6 RETORNO À ORIGEM — {asset.name}")
    print(f"{'='*60}")
    
    grid = {
        'channel_min_bars': [10, 15, 20],
        'channel_ema_side_pct': [0.55, 0.65, 0.75],
        'max_bars_for_signal': [5, 8, 10],
        'stop_atr_mult': [0.8, 1.0, 1.2],
        'target_rr': [1.5, 2.0, 2.5, 3.0],
        'time_stop_bars': [20, 30],
    }
    
    keys = list(grid.keys())
    combos = list(itertools.product(*[grid[k] for k in keys]))
    print(f"  Combinações: {len(combos)}")
    
    tasks = []
    for combo in combos:
        params = dict(zip(keys, combo))
        params['tl_break_ema_cross'] = True
        params['max_bars_for_tl_break'] = 20
        params['signal_min_body_pct'] = 0.30
        params['use_origin_target'] = True
        params['trail_trigger_mult'] = 1.0
        params['expiracao_barras'] = 3
        params['time_start'] = dtime(9, 30)
        params['time_end'] = dtime(16, 30)
        
        config_dict = {
            'id': 'RO_cal',
            'asset': asset,
            'params': params,
            'max_daily_trades': 2,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        tasks.append((SM12_RetornoOrigem, config_dict, parquet, asset))
    
    with Pool(cpu_count()) as pool:
        results = pool.map(run_backtest, tasks)
    
    # Filtrar aprovados
    approved = [r for r in results if r['trades'] >= 30 and r['pf'] >= MIN_PF]
    approved.sort(key=lambda x: x['pf'], reverse=True)
    
    print(f"  Testados: {len(results)} | Aprovados: {len(approved)}")
    if approved:
        best = approved[0]
        print(f"  MELHOR: PF={best['pf']:.2f} | Trades={best['trades']} | WR={best['wr']:.1f}% | Eq=R${best['equity']:.0f}")
        print(f"  Params: {best['params']}")
    
    return approved


if __name__ == '__main__':
    all_results = {}
    
    # SM12.1 TFO
    all_results['SM12_1_TFO_WIN'] = calibrate_tfo(Asset.WIN, PARQUET_WIN)
    all_results['SM12_1_TFO_WDO'] = calibrate_tfo(Asset.WDO, PARQUET_WDO)
    
    # SM12.3 Spike & Channel
    all_results['SM12_3_SC_WIN'] = calibrate_spike_channel(Asset.WIN, PARQUET_WIN)
    all_results['SM12_3_SC_WDO'] = calibrate_spike_channel(Asset.WDO, PARQUET_WDO)
    
    # SM12.6 Retorno à Origem
    all_results['SM12_6_RO_WIN'] = calibrate_retorno_origem(Asset.WIN, PARQUET_WIN)
    all_results['SM12_6_RO_WDO'] = calibrate_retorno_origem(Asset.WDO, PARQUET_WDO)
    
    # Salvar resultados
    output = {}
    for key, approved in all_results.items():
        output[key] = {
            'total_approved': len(approved),
            'best': approved[0] if approved else None,
            'top_5': approved[:5] if approved else [],
        }
    
    with open('/home/ubuntu/projeto_trading/framework/calibracao_sm12_bloco_a_resultado.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print("\n\n" + "=" * 60)
    print("RESUMO FINAL — SM12 BLOCO A")
    print("=" * 60)
    for key, data in output.items():
        status = "APROVADO" if data['total_approved'] > 0 else "REPROVADO"
        best_pf = data['best']['pf'] if data['best'] else 0
        best_trades = data['best']['trades'] if data['best'] else 0
        print(f"  {key:25s}: {status:10s} | Aprovados: {data['total_approved']:3d} | Melhor PF: {best_pf:.2f} | Trades: {best_trades}")
    
    print(f"\nResultados salvos em calibracao_sm12_bloco_a_resultado.json")
