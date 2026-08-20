"""
Gerar dados mês a mês da SM10 WIN e SM11 WIN para o relatório consolidado.
"""
import sys
import json
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from engines.backtest_runner import BacktestRunner
from strategies.sm10_mtr import SM10Base
from strategies.sm11_wedge import SM11Base

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'


def get_monthly_results(strategy_class, config, parquet_path, asset_enum):
    """Roda backtest e retorna resultados mês a mês."""
    instance = strategy_class(config)
    
    runner = BacktestRunner({
        'parquet_path': parquet_path,
        'asset': asset_enum,
        'strategies': [instance],
    })
    
    result = runner.run()
    trades = result.get('trades', [])
    
    # Agrupar por mês
    monthly = defaultdict(lambda: {'trades': 0, 'result': 0.0, 'wins': 0})
    
    for trade in trades:
        # Determinar o mês do trade
        if hasattr(trade, 'entry_time'):
            dt = trade.entry_time
        elif hasattr(trade, 'entry_bar_time'):
            dt = trade.entry_bar_time
        else:
            continue
        
        month_key = dt.strftime('%b/%Y')
        monthly[month_key]['trades'] += 1
        
        pnl = 0
        if hasattr(trade, 'net_pnl'):
            pnl = trade.net_pnl
        elif hasattr(trade, 'gross_pnl'):
            pnl = trade.gross_pnl
        elif hasattr(trade, 'pnl'):
            pnl = trade.pnl
        
        monthly[month_key]['result'] += pnl
        if pnl > 0:
            monthly[month_key]['wins'] += 1
    
    return monthly, result


if __name__ == '__main__':
    # SM10 WIN
    sm10_config = {
        'id': 'SM10_1_MTR_WIN',
        'asset': Asset.WIN,
        'description': 'SM10 MTR WIN',
        'params': {
            'min_regime_confidence': 0.3,
            'climax_atr_mult': 2.0,
            'max_bars_after_exhaustion': 20,
            'test_proximity_atr': 1.5,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'trail_trigger_mult': 1.0,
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
        },
        'max_daily_trades': 2,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'lot_size': 10,
    }
    
    print("=== SM10 MTR WIN (10 minis) ===")
    sm10_monthly, sm10_result = get_monthly_results(SM10Base, sm10_config, PARQUET_WIN, Asset.WIN)
    
    for month, data in sorted(sm10_monthly.items()):
        wr = (data['wins'] / data['trades'] * 100) if data['trades'] > 0 else 0
        print(f"  {month}: {data['trades']} trades, R$ {data['result']:.0f}, WR={wr:.0f}%")
    
    total_trades = sum(d['trades'] for d in sm10_monthly.values())
    total_result = sum(d['result'] for d in sm10_monthly.values())
    total_wins = sum(d['wins'] for d in sm10_monthly.values())
    wr_total = (total_wins / total_trades * 100) if total_trades > 0 else 0
    print(f"  TOTAL: {total_trades} trades, R$ {total_result:.0f}, WR={wr_total:.0f}%")
    
    # Verificar atributos do trade
    trades = sm10_result.get('trades', [])
    if trades:
        t = trades[0]
        print(f"\n  Atributos do trade: {[a for a in dir(t) if not a.startswith('_')]}")
    
    # SM11 WIN (target 3.0:1)
    sm11_config = {
        'id': 'SM11_1_WEDGE_WIN',
        'asset': Asset.WIN,
        'description': 'SM11 Wedge WIN',
        'params': {
            'wedge_lookback': 20,
            'min_wedge_bars': 6,
            'min_push_size_atr': 0.5,
            'signal_min_body_pct': 0.25,
            'stop_atr_mult': 0.8,
            'target_rr': 3.0,
            'trail_trigger_mult': 1.0,
            'require_diminishing': True,
            'signal_min_range_atr': 0.3,
            'signal_close_beyond_mid': True,
            'stop_beyond_extreme': True,
            'use_measured_move': True,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 10,
    }
    
    print("\n=== SM11 WEDGE WIN (10 minis) ===")
    sm11_monthly, sm11_result = get_monthly_results(SM11Base, sm11_config, PARQUET_WIN, Asset.WIN)
    
    for month, data in sorted(sm11_monthly.items()):
        wr = (data['wins'] / data['trades'] * 100) if data['trades'] > 0 else 0
        print(f"  {month}: {data['trades']} trades, R$ {data['result']:.0f}, WR={wr:.0f}%")
    
    total_trades = sum(d['trades'] for d in sm11_monthly.values())
    total_result = sum(d['result'] for d in sm11_monthly.values())
    total_wins = sum(d['wins'] for d in sm11_monthly.values())
    wr_total = (total_wins / total_trades * 100) if total_trades > 0 else 0
    print(f"  TOTAL: {total_trades} trades, R$ {total_result:.0f}, WR={wr_total:.0f}%")
