"""
Simulação Definitiva — Onda 3 (10 minis)
==========================================
SM8 WDO (otimizado com trail_be=0.5)
SM9 WIN (baseline)
SM9 WDO (otimizado com hora 9h30-16h30)
"""

import sys
import json
from datetime import time as dtime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.sm8_range_fader import SM8Base
from strategies.sm9_breakout_mode import SM9Base
from core.models import Asset
from engines.backtest_runner import BacktestRunner


WIN_PATH = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
WDO_PATH = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


def run_simulation(name, cls, asset, params, path, lot_size=10):
    """Roda simulação com lote real (10 minis)."""
    strategy = cls({
        'id': name,
        'asset': asset,
        'lot_size': lot_size,
        'max_daily_trades': 3,
        'time_stop_bars': params.get('time_stop_bars', 8),
        'allowed_directions': [1, -1],
        'description': name,
        'params': params,
    })
    
    runner_config = {
        'parquet_path': path,
        'asset': asset,
        'strategies': [strategy],
    }
    
    runner = BacktestRunner(runner_config)
    result = runner.run()
    return result


if __name__ == '__main__':
    results = {}
    
    # SM8 WDO — otimizado com trail_be_trigger=0.5
    print("Rodando SM8 WDO (10 minis)...")
    sm8_wdo_params = {
        'stop_buffer_atr': 0.2, 'target_mode': 'rr', 'max_rr': 3.0,
        'trail_be_trigger': 0.5, 'expiracao_barras': 2, 'gate_absorcao': False,
        'tr_min_bars': 6, 'tr_max_amplitude_atr': 2.5, 'max_bars_to_fail': 2,
        'min_breakout_pct': 0.2, 'min_body_pct': 0.4, 'target_rr': 2.0, 'time_stop_bars': 8,
    }
    r = run_simulation('SM8_WDO_FINAL', SM8Base, Asset.WDO, sm8_wdo_params, WDO_PATH)
    results['SM8_WDO'] = {
        'trades': r.get('total_trades', 0),
        'pf': r.get('profit_factor', 0),
        'wr': r.get('win_rate', 0),
        'net': r.get('equity_final', 0),
        'max_dd': r.get('max_drawdown', 0),
        'params': sm8_wdo_params,
    }
    print(f"  SM8 WDO: {r.get('total_trades',0)} trades, PF={r.get('profit_factor',0):.2f}, WR={r.get('win_rate',0)*100:.1f}%, Net=R$ {r.get('equity_final',0):.0f}, MaxDD=R$ {r.get('max_drawdown',0):.0f}")
    
    # SM9 WIN — baseline (já é o melhor)
    print("Rodando SM9 WIN (10 minis)...")
    sm9_win_params = {
        'compression_max_bars': 20, 'entry_mode': 'bilateral_oco',
        'entry_buffer_ticks': 1, 'expiracao_barras': 5, 'stop_buffer_atr': 0.1,
        'target_mode': 'measured_move', 'target_rr': 2.0, 'trail_be_trigger': 1.0,
        'gate_macro': False, 'compression_min_bars': 5, 'compression_max_range_atr': 1.2,
        'compression_min_overlap': 0.6, 'target_mm_mult': 1.0, 'time_stop_bars': 7,
        'stop_mode': 'estrutural',
    }
    r = run_simulation('SM9_WIN_FINAL', SM9Base, Asset.WIN, sm9_win_params, WIN_PATH)
    results['SM9_WIN'] = {
        'trades': r.get('total_trades', 0),
        'pf': r.get('profit_factor', 0),
        'wr': r.get('win_rate', 0),
        'net': r.get('equity_final', 0),
        'max_dd': r.get('max_drawdown', 0),
        'params': sm9_win_params,
    }
    print(f"  SM9 WIN: {r.get('total_trades',0)} trades, PF={r.get('profit_factor',0):.2f}, WR={r.get('win_rate',0)*100:.1f}%, Net=R$ {r.get('equity_final',0):.0f}, MaxDD=R$ {r.get('max_drawdown',0):.0f}")
    
    # SM9 WDO — otimizado com hora 9h30-16h30
    print("Rodando SM9 WDO (10 minis)...")
    sm9_wdo_params = {
        'compression_max_bars': 20, 'entry_mode': 'bilateral_oco',
        'entry_buffer_ticks': 1, 'expiracao_barras': 5, 'stop_buffer_atr': 0.1,
        'target_mode': 'measured_move', 'target_rr': 2.0, 'trail_be_trigger': 1.0,
        'gate_macro': False, 'compression_min_bars': 5, 'compression_max_range_atr': 1.2,
        'compression_min_overlap': 0.4, 'target_mm_mult': 2.0, 'time_stop_bars': 4,
        'stop_mode': 'estrutural',
        'time_start': dtime(9, 30), 'time_end': dtime(16, 30),
    }
    r = run_simulation('SM9_WDO_FINAL', SM9Base, Asset.WDO, sm9_wdo_params, WDO_PATH)
    results['SM9_WDO'] = {
        'trades': r.get('total_trades', 0),
        'pf': r.get('profit_factor', 0),
        'wr': r.get('win_rate', 0),
        'net': r.get('equity_final', 0),
        'max_dd': r.get('max_drawdown', 0),
        'params': sm9_wdo_params,
    }
    print(f"  SM9 WDO: {r.get('total_trades',0)} trades, PF={r.get('profit_factor',0):.2f}, WR={r.get('win_rate',0)*100:.1f}%, Net=R$ {r.get('equity_final',0):.0f}, MaxDD=R$ {r.get('max_drawdown',0):.0f}")
    
    # Portfólio combinado
    total_net = sum(v['net'] for v in results.values())
    total_trades = sum(v['trades'] for v in results.values())
    print(f"\n{'='*60}")
    print(f"PORTF\u00d3LIO ONDA 3 (10 minis, 6 meses):")
    print(f"  Total trades: {total_trades}")
    print(f"  Net total: R$ {total_net:.0f}")
    print(f"  Trades/m\u00eas: {total_trades/6:.0f}")
    print(f"{'='*60}")
    
    # Salvar
    with open('simulacao_onda3_final_resultado.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print("\nResultados salvos em simulacao_onda3_final_resultado.json")
