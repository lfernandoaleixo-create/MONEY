"""Teste rápido da SM6 reescrita para verificar volume de trades e PF."""
import sys, time
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base
from core.models import Asset

configs = [
    # Config 1: Default (stop 1.0 ATR, target 2:1)
    {
        'id': 'SM6_default',
        'asset': Asset.WIN,
        'description': 'SM6 Default',
        'params': {
            'min_swings': 2,
            'min_trend_bars': 10,
            'macro_filter': True,
            'min_pullback_bars': 5,
            'max_pullback_bars': 20,
            'max_depth_pct': 0.66,
            'require_ema_touch': True,
            'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.50,
            'signal_min_range_atr': 0.3,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    },
    # Config 2: Mais relaxado (stop 0.8 ATR, target 1.5:1, sem exigir toque EMA)
    {
        'id': 'SM6_relaxed',
        'asset': Asset.WIN,
        'description': 'SM6 Relaxed',
        'params': {
            'min_swings': 2,
            'min_trend_bars': 8,
            'macro_filter': True,
            'min_pullback_bars': 3,
            'max_pullback_bars': 25,
            'max_depth_pct': 0.75,
            'require_ema_touch': False,
            'ema_proximity_atr': 1.0,
            'signal_min_body_pct': 0.45,
            'signal_min_range_atr': 0.25,
            'stop_atr_mult': 0.8,
            'target_rr': 1.5,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 3,
        },
        'max_daily_trades': 4,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    },
    # Config 3: Tight (mais seletivo)
    {
        'id': 'SM6_tight',
        'asset': Asset.WIN,
        'description': 'SM6 Tight',
        'params': {
            'min_swings': 3,
            'min_trend_bars': 15,
            'macro_filter': True,
            'min_pullback_bars': 5,
            'max_pullback_bars': 15,
            'max_depth_pct': 0.50,
            'require_ema_touch': True,
            'ema_proximity_atr': 0.3,
            'signal_min_body_pct': 0.55,
            'signal_min_range_atr': 0.4,
            'stop_atr_mult': 1.2,
            'target_rr': 2.5,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    },
]

print("=" * 70)
print("SM6 REESCRITA — TESTE RÁPIDO (WIN)")
print("=" * 70)

for config in configs:
    strategy = SM6Base(config)
    runner = BacktestRunner({
        'parquet_path': 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'asset': Asset.WIN,
        'strategies': [strategy],
        'verbose': False,
    })
    t0 = time.time()
    result = runner.run()
    elapsed = time.time() - t0
    
    t = result.get('total_trades', 0)
    pf = result.get('profit_factor', 0)
    wr = result.get('win_rate', 0) * 100
    net = result.get('equity_final', 0)
    dd = result.get('max_drawdown', 0)
    
    print(f"  {config['id']:20s} | T={t:4d} PF={pf:.2f} WR={wr:.1f}% Net={net:7.0f} DD={dd:.0f} ({elapsed:.1f}s)")

print()
