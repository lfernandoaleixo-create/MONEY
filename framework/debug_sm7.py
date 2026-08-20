import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from engines.backtest_runner import BacktestRunner
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset

config = {
    'id': 'SM7_DEBUG',
    'asset': Asset.WIN,
    'description': 'SM7 Debug',
    'params': {
        'entry_mode': 'market',
        'min_breakout_score': 2,
        'min_bars_one_side': 5,
        'min_consecutive_trend': 2,
        'min_body_ratio': 0.50,
        'max_tail_contra': 0.25,
        'stop_mode': 'estrutural',
        'trail_mode': 'bar_by_bar',
        'target_rr': 2.0,
        'trail_trigger_mult': 1.0,
        'regime_target': 'trend_forte',
        'rubber_band_mult': 3.0,
    },
    'max_daily_trades': 3,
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
    print(f'OK: trades={result.get("total_trades",0)}, PF={result.get("profit_factor",0):.2f}')
except Exception as e:
    import traceback
    traceback.print_exc()
