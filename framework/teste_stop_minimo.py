"""
Teste: Stop mínimo de 1 ATR + diferentes targets
=================================================
Hipótese: o problema é que o stop está muito apertado.
Se forçarmos stop mínimo de 1 ATR, o WR deve subir significativamente.
"""

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset

def run_test(strategy_class, config, asset_name, label):
    asset = Asset.WIN if asset_name == 'WIN' else Asset.WDO
    config['asset'] = asset
    strategy = strategy_class(config)
    runner = BacktestRunner({
        'parquet_path': f'calibracao_dados/{asset_name}_6MESES_REPRESENTATIVOS.parquet',
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    })
    result = runner.run()
    t = result.get('total_trades', 0)
    pf = result.get('profit_factor', 0)
    wr = result.get('win_rate', 0) * 100
    net = result.get('equity_final', 0)
    dd = result.get('max_drawdown', 0)
    print(f"  {label:40s} | T={t:4d} PF={pf:.2f} WR={wr:.1f}% Net={net:7.0f} DD={dd:.0f}")
    return result

print("=" * 80)
print("TESTE: STOP MÍNIMO 1 ATR")
print("=" * 80)

# SM6 com diferentes configurações de stop
print("\n--- SM6 WIN ---")
for stop_min_atr in [0.3, 0.5, 0.8, 1.0, 1.5]:
    for target_rr in [1.5, 2.0, 2.5]:
        config = {
            'id': f'SM6_test',
            'description': 'SM6',
            'params': {
                'pullback_legs_target': 2,
                'expiracao_barras': 2,
                'profundidade_max_pct': 0.75,
                'stop_mode': 'atr_based',  # Novo modo
                'min_pullback_bars': 3,
                'max_pullback_bars': 25,
                'trail_trigger_mult': 1.0,
                'target_rr': target_rr,
                'macro_filter_enabled': True,
                'min_trend_bars': 5,
                'signal_min_body_pct': 0.45,
                'signal_min_range_atr': 0.4,
                'pullback_touch_ema': True,
                'ema_slope_min': 0.0,
                'stop_atr_mult': stop_min_atr,  # Novo parâmetro
            },
            'max_daily_trades': 3,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        run_test(SM6Base, config, 'WIN', f'stop={stop_min_atr}ATR target={target_rr}:1')

# SM7 com diferentes configurações
print("\n--- SM7 WIN ---")
for stop_min_atr in [0.5, 0.8, 1.0, 1.5]:
    for target_rr in [1.5, 2.0, 2.5]:
        config = {
            'id': f'SM7_test',
            'description': 'SM7',
            'params': {
                'entry_mode': 'market',
                'min_breakout_score': 2,
                'min_bars_one_side': 5,
                'min_consecutive_trend': 2,
                'min_body_ratio': 0.50,
                'max_tail_contra': 0.25,
                'stop_mode': 'atr_based',  # Novo modo
                'trail_mode': 'bar_by_bar',
                'target_rr': target_rr,
                'trail_trigger_mult': 1.0,
                'regime_target': 'trend_forte',
                'rubber_band_mult': 3.0,
                'stop_atr_mult': stop_min_atr,  # Novo parâmetro
            },
            'max_daily_trades': 3,
            'time_stop_bars': 15,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        run_test(SM7Base, config, 'WIN', f'stop={stop_min_atr}ATR target={target_rr}:1')
