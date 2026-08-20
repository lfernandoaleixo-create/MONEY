"""
Calibração Onda 3 — SM8 Range Fader + SM9 Breakout Mode
=========================================================
Grid search com multiprocessing para WIN e WDO.
Segue o mesmo processo das Ondas 1 e 2.
"""

import sys
import json
import itertools
from multiprocessing import Pool, cpu_count
from datetime import time as dtime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.sm8_range_fader import SM8Base
from strategies.sm9_breakout_mode import SM9Base
from core.models import Asset
from engines.backtest_runner import BacktestRunner


def run_backtest(args):
    """Worker para multiprocessing."""
    strategy_class, strategy_id, asset, params, parquet_path = args
    
    try:
        strategy = strategy_class({
            'id': strategy_id,
            'asset': asset,
            'lot_size': 1,
            'max_daily_trades': 3,
            'time_stop_bars': params.get('time_stop_bars', 8),
            'allowed_directions': [1, -1],
            'description': f'{strategy_id} calibração',
            'params': params,
        })
        
        runner_config = {
            'parquet_path': parquet_path,
            'asset': asset,
            'strategies': [strategy],
        }
        
        runner = BacktestRunner(runner_config)
        result = runner.run()
        
        return {
            'params': params,
            'trades': result.get('total_trades', 0),
            'pf': result.get('profit_factor', 0),
            'wr': result.get('win_rate', 0),
            'net': result.get('net_result', 0),
            'max_dd': result.get('max_drawdown', 0),
        }
    except Exception as e:
        return {'params': params, 'error': str(e), 'trades': 0, 'pf': 0, 'wr': 0, 'net': 0}


def calibrate_sm8(asset, parquet_path):
    """Grid search SM8."""
    print(f"\n{'='*60}")
    print(f"CALIBRAÇÃO SM8 — {asset.value}")
    print(f"{'='*60}")
    
    # Grid de parâmetros (reduzido para ~432 combos)
    grid = {
        'tr_min_bars': [6, 8, 10],
        'tr_max_amplitude_atr': [2.0, 2.5, 3.0],
        'max_bars_to_fail': [2, 3],
        'min_breakout_pct': [0.10, 0.15, 0.20],
        'min_body_pct': [0.30, 0.40],
        'target_rr': [1.0, 1.5, 2.0],
        'time_stop_bars': [6, 8, 10],
    }
    
    # Parâmetros fixos
    fixed = {
        'stop_buffer_atr': 0.2,
        'target_mode': 'rr',
        'max_rr': 3.0,
        'trail_be_trigger': 1.0,
        'expiracao_barras': 2,
        'gate_absorcao': False,
    }
    
    # Gerar combinações
    keys = list(grid.keys())
    values = list(grid.values())
    combos = list(itertools.product(*values))
    
    print(f"Total combinações: {len(combos)}")
    
    # Preparar args
    args_list = []
    for combo in combos:
        params = {**fixed}
        for i, key in enumerate(keys):
            params[key] = combo[i]
        args_list.append((SM8Base, f'SM8_CAL_{asset.value}', asset, params, parquet_path))
    
    # Rodar com multiprocessing
    workers = min(cpu_count(), 4)
    print(f"Rodando com {workers} workers...")
    
    with Pool(workers) as pool:
        results = pool.map(run_backtest, args_list)
    
    # Filtrar aprovados (PF >= 1.30, trades >= 30)
    approved = [r for r in results if r.get('pf', 0) >= 1.30 and r.get('trades', 0) >= 30]
    approved.sort(key=lambda x: x['pf'], reverse=True)
    
    print(f"\nResultados: {len(results)} testados, {len(approved)} aprovados (PF>=1.30, trades>=30)")
    
    if approved:
        best = approved[0]
        print(f"\nMELHOR: PF={best['pf']:.2f}, Trades={best['trades']}, WR={best['wr']:.1f}%, Net={best['net']:.0f}")
        print(f"Params: {best['params']}")
    
    return approved, results


def calibrate_sm9(asset, parquet_path):
    """Grid search SM9."""
    print(f"\n{'='*60}")
    print(f"CALIBRAÇÃO SM9 — {asset.value}")
    print(f"{'='*60}")
    
    # Grid de parâmetros
    grid = {
        'compression_min_bars': [4, 5, 7],
        'compression_max_range_atr': [1.2, 1.5, 2.0],
        'compression_min_overlap': [0.40, 0.50, 0.60],
        'target_mm_mult': [0.8, 1.0, 1.5, 2.0],
        'time_stop_bars': [4, 5, 7],
        'stop_mode': ['estrutural', 'apertado'],
    }
    
    # Parâmetros fixos
    fixed = {
        'compression_max_bars': 20,
        'entry_mode': 'bilateral_oco',
        'entry_buffer_ticks': 1,
        'expiracao_barras': 5,
        'stop_buffer_atr': 0.1,
        'target_mode': 'measured_move',
        'target_rr': 2.0,
        'trail_be_trigger': 1.0,
        'gate_macro': False,
    }
    
    # Gerar combinações
    keys = list(grid.keys())
    values = list(grid.values())
    combos = list(itertools.product(*values))
    
    print(f"Total combinações: {len(combos)}")
    
    # Preparar args
    args_list = []
    for combo in combos:
        params = {**fixed}
        for i, key in enumerate(keys):
            params[key] = combo[i]
        args_list.append((SM9Base, f'SM9_CAL_{asset.value}', asset, params, parquet_path))
    
    # Rodar com multiprocessing
    workers = min(cpu_count(), 4)
    print(f"Rodando com {workers} workers...")
    
    with Pool(workers) as pool:
        results = pool.map(run_backtest, args_list)
    
    # Filtrar aprovados (PF >= 1.30, trades >= 30)
    approved = [r for r in results if r.get('pf', 0) >= 1.30 and r.get('trades', 0) >= 30]
    approved.sort(key=lambda x: x['pf'], reverse=True)
    
    print(f"\nResultados: {len(results)} testados, {len(approved)} aprovados (PF>=1.30, trades>=30)")
    
    if approved:
        best = approved[0]
        print(f"\nMELHOR: PF={best['pf']:.2f}, Trades={best['trades']}, WR={best['wr']:.1f}%, Net={best['net']:.0f}")
        print(f"Params: {best['params']}")
    
    return approved, results


if __name__ == '__main__':
    WIN_PATH = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
    WDO_PATH = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'
    
    all_results = {}
    
    # SM8 WIN
    sm8_win_approved, sm8_win_all = calibrate_sm8(Asset.WIN, WIN_PATH)
    all_results['sm8_win'] = {
        'approved': sm8_win_approved[:10],
        'total_tested': len(sm8_win_all),
        'total_approved': len(sm8_win_approved),
    }
    
    # SM8 WDO
    sm8_wdo_approved, sm8_wdo_all = calibrate_sm8(Asset.WDO, WDO_PATH)
    all_results['sm8_wdo'] = {
        'approved': sm8_wdo_approved[:10],
        'total_tested': len(sm8_wdo_all),
        'total_approved': len(sm8_wdo_approved),
    }
    
    # SM9 WIN
    sm9_win_approved, sm9_win_all = calibrate_sm9(Asset.WIN, WIN_PATH)
    all_results['sm9_win'] = {
        'approved': sm9_win_approved[:10],
        'total_tested': len(sm9_win_all),
        'total_approved': len(sm9_win_approved),
    }
    
    # SM9 WDO
    sm9_wdo_approved, sm9_wdo_all = calibrate_sm9(Asset.WDO, WDO_PATH)
    all_results['sm9_wdo'] = {
        'approved': sm9_wdo_approved[:10],
        'total_tested': len(sm9_wdo_all),
        'total_approved': len(sm9_wdo_approved),
    }
    
    # Salvar
    with open('calibracao_onda3_resultado.json', 'w') as f:
        json.dump(all_results, f, indent=2, default=str)
    
    print(f"\n{'='*60}")
    print("RESUMO FINAL:")
    print(f"  SM8 WIN: {all_results['sm8_win']['total_approved']} aprovados de {all_results['sm8_win']['total_tested']}")
    print(f"  SM8 WDO: {all_results['sm8_wdo']['total_approved']} aprovados de {all_results['sm8_wdo']['total_tested']}")
    print(f"  SM9 WIN: {all_results['sm9_win']['total_approved']} aprovados de {all_results['sm9_win']['total_tested']}")
    print(f"  SM9 WDO: {all_results['sm9_wdo']['total_approved']} aprovados de {all_results['sm9_wdo']['total_tested']}")
    print(f"{'='*60}")
    print("\nResultados salvos em calibracao_onda3_resultado.json")
