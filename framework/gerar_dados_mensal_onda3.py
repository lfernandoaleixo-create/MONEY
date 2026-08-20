"""Gerar dados mês a mês da SM8 WDO, SM9 WIN e SM9 WDO para o relatório."""
import sys
from collections import defaultdict
from datetime import time as dtime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.sm8_range_fader import SM8Base
from strategies.sm9_breakout_mode import SM9Base
from core.models import Asset
from engines.backtest_runner import BacktestRunner

WIN_PATH = 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
WDO_PATH = 'calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

configs = [
    ('SM8_WDO', SM8Base, Asset.WDO, WDO_PATH, {
        'stop_buffer_atr': 0.2, 'target_mode': 'rr', 'max_rr': 3.0,
        'trail_be_trigger': 0.5, 'expiracao_barras': 2, 'gate_absorcao': False,
        'tr_min_bars': 6, 'tr_max_amplitude_atr': 2.5, 'max_bars_to_fail': 2,
        'min_breakout_pct': 0.2, 'min_body_pct': 0.4, 'target_rr': 2.0, 'time_stop_bars': 8,
    }),
    ('SM9_WIN', SM9Base, Asset.WIN, WIN_PATH, {
        'compression_max_bars': 20, 'entry_mode': 'bilateral_oco',
        'entry_buffer_ticks': 1, 'expiracao_barras': 5, 'stop_buffer_atr': 0.1,
        'target_mode': 'measured_move', 'target_rr': 2.0, 'trail_be_trigger': 1.0,
        'gate_macro': False, 'compression_min_bars': 5, 'compression_max_range_atr': 1.2,
        'compression_min_overlap': 0.6, 'target_mm_mult': 1.0, 'time_stop_bars': 7,
        'stop_mode': 'estrutural',
    }),
    ('SM9_WDO', SM9Base, Asset.WDO, WDO_PATH, {
        'compression_max_bars': 20, 'entry_mode': 'bilateral_oco',
        'entry_buffer_ticks': 1, 'expiracao_barras': 5, 'stop_buffer_atr': 0.1,
        'target_mode': 'measured_move', 'target_rr': 2.0, 'trail_be_trigger': 1.0,
        'gate_macro': False, 'compression_min_bars': 5, 'compression_max_range_atr': 1.2,
        'compression_min_overlap': 0.4, 'target_mm_mult': 2.0, 'time_stop_bars': 4,
        'stop_mode': 'estrutural',
        'time_start': dtime(9, 30), 'time_end': dtime(16, 30),
    }),
]

for name, cls, asset, path, params in configs:
    strategy = cls({
        'id': name, 'asset': asset, 'lot_size': 10,
        'max_daily_trades': 3, 'time_stop_bars': params.get('time_stop_bars', 8),
        'allowed_directions': [1, -1], 'description': name, 'params': params,
    })
    runner = BacktestRunner({'parquet_path': path, 'asset': asset, 'strategies': [strategy]})
    result = runner.run()
    trades = result.get('trades', [])
    
    # Agrupar por mês
    monthly = defaultdict(lambda: {'trades': 0, 'net': 0.0, 'wins': 0})
    for t in trades:
        month_key = t.entry_time.strftime('%b/%Y')
        monthly[month_key]['trades'] += 1
        monthly[month_key]['net'] += t.net_pnl
        if t.net_pnl > 0:
            monthly[month_key]['wins'] += 1
    
    print(f'\n=== {name} ({len(trades)} trades, Equity=R$ {result["equity_final"]:.0f}, MaxDD=R$ {result["max_drawdown"]:.0f}) ===')
    total_net = 0.0
    total_trades = 0
    total_wins = 0
    for month in sorted(monthly.keys(), key=lambda m: trades[0].entry_time if not monthly else m):
        data = monthly[month]
        wr = data['wins'] / data['trades'] * 100 if data['trades'] > 0 else 0
        print(f"  {month}: {data['trades']} trades, R$ {data['net']:+.0f}, WR={wr:.0f}%")
        total_net += data['net']
        total_trades += data['trades']
        total_wins += data['wins']
    wr_total = total_wins / total_trades * 100 if total_trades > 0 else 0
    print(f"  TOTAL: {total_trades} trades, R$ {total_net:+.0f}, WR={wr_total:.0f}%")
