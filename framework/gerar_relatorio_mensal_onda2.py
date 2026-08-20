"""
Gerar dados mês a mês da SM6 e SM7 para o relatório do Bruno (Onda 2).
"""
from strategies.sm6_pullback_trend import SM6Base
from strategies.sm7_momentum_breakout import SM7Base
from engines.backtest_runner import BacktestRunner
from core.models import Asset
from datetime import time as dtime
import json

# SM6 WIN com filtro de horário otimizado
config_sm6 = {
    'id': 'SM6_WIN', 'asset': Asset.WIN, 'description': 'SM6 Pullback Trend WIN',
    'params': {
        'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
        'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.80,
        'require_ema_touch': True, 'ema_proximity_atr': 0.5,
        'signal_min_body_pct': 0.45, 'signal_min_range_atr': 0.25,
        'stop_atr_mult': 1.0, 'target_rr': 2.0, 'use_measured_move': True,
        'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
        'time_start': dtime(9, 30), 'time_end': dtime(16, 30),
    },
    'max_daily_trades': 4, 'time_stop_bars': 20,
    'allowed_directions': [1, -1], 'lot_size': 10,
}

# SM7 WIN baseline
config_sm7 = {
    'id': 'SM7_WIN', 'asset': Asset.WIN, 'description': 'SM7 Momentum Breakout WIN',
    'params': {
        'consol_min_bars': 8, 'consol_max_bars': 30,
        'consol_max_range_pct': 0.70, 'consol_overlap_pct': 0.60,
        'ignition_min_body_pct': 0.55, 'ignition_min_range_atr': 0.8,
        'ignition_max_tail_pct': 0.30, 'must_break_range': True,
        'stop_atr_mult': 1.0, 'target_rr': 2.0,
        'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
    },
    'max_daily_trades': 4, 'time_stop_bars': 20,
    'allowed_directions': [1, -1], 'lot_size': 10,
}

results_all = {}

for name, config, StratClass in [('SM6_WIN', config_sm6, SM6Base), ('SM7_WIN', config_sm7, SM7Base)]:
    strategy = StratClass(config)
    runner = BacktestRunner({
        'parquet_path': 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'asset': Asset.WIN,
        'strategies': [strategy],
        'verbose': False,
    })
    result = runner.run()
    
    # Agrupar trades por mês
    trades = result.get('trades', [])
    monthly = {}
    for t in trades:
        month_key = t.entry_time.strftime('%Y-%m')
        if month_key not in monthly:
            monthly[month_key] = {'trades': 0, 'pnl': 0.0, 'wins': 0}
        monthly[month_key]['trades'] += 1
        monthly[month_key]['pnl'] += t.net_pnl
        if t.net_pnl > 0:
            monthly[month_key]['wins'] += 1
    
    # Calcular max drawdown
    equity_curve = []
    running = 0
    for t in sorted(trades, key=lambda x: x.entry_time):
        running += t.net_pnl
        equity_curve.append(running)
    
    max_dd = 0
    peak = 0
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        dd = peak - eq
        if dd > max_dd:
            max_dd = dd
    
    total_pnl = sum(t.net_pnl for t in trades)
    total_wins = sum(1 for t in trades if t.net_pnl > 0)
    
    print(f'\n=== {name} (10 minis) ===')
    print(f'Total trades: {len(trades)}')
    print(f'PF: {result["profit_factor"]:.2f}')
    print(f'WR: {total_wins/len(trades)*100:.0f}%')
    print(f'Equity: R$ {total_pnl:+,.0f}')
    print(f'MaxDD: R$ {max_dd:,.0f}')
    print(f'\nMês a mês:')
    
    results_all[name] = {
        'total_trades': len(trades),
        'total_pnl': total_pnl,
        'max_dd': max_dd,
        'wr': total_wins/len(trades)*100,
        'monthly': {}
    }
    
    for k in sorted(monthly.keys()):
        m = monthly[k]
        wr = m['wins']/m['trades']*100 if m['trades'] > 0 else 0
        print(f'  {k}: {m["trades"]} trades, R$ {m["pnl"]:+,.0f}, WR={wr:.0f}%')
        results_all[name]['monthly'][k] = {
            'trades': m['trades'],
            'pnl': m['pnl'],
            'wr': wr
        }

# Salvar JSON
with open('relatorio_mensal_onda2_dados.json', 'w') as f:
    json.dump(results_all, f, indent=2, default=str)

print(f'\n\n=== PORTFÓLIO ONDA 2 ===')
total = sum(r['total_pnl'] for r in results_all.values())
total_trades = sum(r['total_trades'] for r in results_all.values())
print(f'Lucro Total: R$ {total:+,.0f}')
print(f'Trades Totais: {total_trades}')
print(f'Média/Mês: R$ {total/6:,.0f}')
