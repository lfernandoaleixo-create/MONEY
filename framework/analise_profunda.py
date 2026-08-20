"""
Análise Profunda SM6 e SM7
===========================
Rodar com verbose para entender:
1. Quantos trades são stop vs target vs time_stop vs EOD
2. Distribuição de PnL por trade
3. Se o problema é entrada ou saída
"""

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset, ExitReason

def analyze_strategy(strategy_class, config, asset_name, label):
    """Roda backtest e analisa distribuição de saídas."""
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
    
    trades = runner._all_trades
    total = len(trades)
    
    if total == 0:
        print(f"\n{label}: 0 trades")
        return
    
    # Contagem por tipo de saída
    exit_counts = {}
    for t in trades:
        reason = t.exit_reason.name if hasattr(t.exit_reason, 'name') else str(t.exit_reason)
        exit_counts[reason] = exit_counts.get(reason, 0) + 1
    
    # PnL stats
    pnls = [t.net_pnl for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]
    
    print(f"\n{'='*50}")
    print(f"{label} — {asset_name}")
    print(f"{'='*50}")
    print(f"Total trades: {total}")
    print(f"PF: {result.get('profit_factor', 0):.2f}")
    print(f"Win Rate: {result.get('win_rate', 0)*100:.1f}%")
    print(f"Net: R$ {result.get('equity_final', 0):.0f}")
    print(f"\nSaídas:")
    for reason, count in sorted(exit_counts.items(), key=lambda x: -x[1]):
        pct = count / total * 100
        # PnL médio por tipo
        reason_pnls = [t.net_pnl for t in trades if (t.exit_reason.name if hasattr(t.exit_reason, 'name') else str(t.exit_reason)) == reason]
        avg_pnl = sum(reason_pnls) / len(reason_pnls) if reason_pnls else 0
        print(f"  {reason:20s}: {count:4d} ({pct:5.1f}%) — PnL médio: R$ {avg_pnl:.1f}")
    
    print(f"\nDistribuição PnL:")
    print(f"  Wins: {len(wins)} — Avg: R$ {sum(wins)/len(wins):.1f}" if wins else "  Wins: 0")
    print(f"  Losses: {len(losses)} — Avg: R$ {sum(losses)/len(losses):.1f}" if losses else "  Losses: 0")
    
    if wins and losses:
        avg_win = sum(wins) / len(wins)
        avg_loss = abs(sum(losses) / len(losses))
        print(f"  Payoff Ratio (avg_win/avg_loss): {avg_win/avg_loss:.2f}")
    
    # Verificar se time_stop e EOD estão matando trades bons
    time_stop_trades = [t for t in trades if hasattr(t.exit_reason, 'name') and t.exit_reason.name in ['TIME_STOP', 'END_OF_DAY']]
    if time_stop_trades:
        ts_wins = sum(1 for t in time_stop_trades if t.net_pnl > 0)
        ts_pnl = sum(t.net_pnl for t in time_stop_trades)
        print(f"\n  Time/EOD stops: {len(time_stop_trades)} trades, {ts_wins} wins, PnL total: R$ {ts_pnl:.0f}")

# ================================================================
# SM6
# ================================================================

sm6_config = {
    'id': 'SM6_ANALISE',
    'description': 'SM6 Análise',
    'params': {
        'pullback_legs_target': 2,
        'expiracao_barras': 2,
        'profundidade_max_pct': 0.75,
        'stop_mode': 'pa',
        'min_pullback_bars': 3,
        'max_pullback_bars': 25,
        'trail_trigger_mult': 1.0,
        'target_rr': 3.0,
        'macro_filter_enabled': True,
        'min_trend_bars': 5,
        'signal_min_body_pct': 0.45,
        'signal_min_range_atr': 0.4,
        'pullback_touch_ema': True,
        'ema_slope_min': 0.0,
    },
    'max_daily_trades': 3,
    'time_stop_bars': 20,
    'allowed_directions': [1, -1],
    'lot_size': 1,
}

analyze_strategy(SM6Base, sm6_config, 'WIN', 'SM6 (target 3:1)')

# SM6 com target 2:1
sm6_config2 = dict(sm6_config)
sm6_config2['id'] = 'SM6_2RR'
sm6_config2['params'] = dict(sm6_config['params'])
sm6_config2['params']['target_rr'] = 2.0
analyze_strategy(SM6Base, sm6_config2, 'WIN', 'SM6 (target 2:1)')

# SM6 com target 1.5:1
sm6_config3 = dict(sm6_config)
sm6_config3['id'] = 'SM6_15RR'
sm6_config3['params'] = dict(sm6_config['params'])
sm6_config3['params']['target_rr'] = 1.5
analyze_strategy(SM6Base, sm6_config3, 'WIN', 'SM6 (target 1.5:1)')

# ================================================================
# SM7
# ================================================================

sm7_config = {
    'id': 'SM7_ANALISE',
    'description': 'SM7 Análise',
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

analyze_strategy(SM7Base, sm7_config, 'WIN', 'SM7 (target 2:1)')

# SM7 com score mais alto
sm7_config2 = dict(sm7_config)
sm7_config2['id'] = 'SM7_SCORE3'
sm7_config2['params'] = dict(sm7_config['params'])
sm7_config2['params']['min_breakout_score'] = 3
analyze_strategy(SM7Base, sm7_config2, 'WIN', 'SM7 (score>=3)')

# SM7 com target 3:1
sm7_config3 = dict(sm7_config)
sm7_config3['id'] = 'SM7_3RR'
sm7_config3['params'] = dict(sm7_config['params'])
sm7_config3['params']['target_rr'] = 3.0
analyze_strategy(SM7Base, sm7_config3, 'WIN', 'SM7 (target 3:1)')
