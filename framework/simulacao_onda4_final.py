"""
Simulação Definitiva — Onda 4 (10 minis)
SM10 WIN: Baseline (PF=1.64, 48 trades)
SM11 WIN: Target 3.0:1 (PF=1.76, 71 trades)
"""
import sys
import json

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from engines.backtest_runner import BacktestRunner
from strategies.sm10_mtr import SM10Base
from strategies.sm11_wedge import SM11Base

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'

def run_simulation(name, strategy_class, config, parquet_path, asset_enum, lot_size):
    """Roda simulação com lot_size específico."""
    config['lot_size'] = lot_size
    instance = strategy_class(config)
    
    runner = BacktestRunner({
        'parquet_path': parquet_path,
        'asset': asset_enum,
        'strategies': [instance],
    })
    
    result = runner.run()
    
    trades = result.get('total_trades', 0)
    pf = result.get('profit_factor', 0)
    wr = result.get('win_rate', 0)
    equity = result.get('equity_final', 0)
    max_dd = result.get('max_drawdown', 0)
    
    print(f"\n  {name} ({lot_size} minis)")
    print(f"    Trades: {trades}")
    print(f"    PF: {pf:.2f}")
    print(f"    WR: {wr*100:.1f}%")
    print(f"    Equity: R$ {equity:.2f}")
    print(f"    MaxDD: R$ {max_dd:.2f}")
    
    return {
        'name': name,
        'asset': 'WIN',
        'lot_size': lot_size,
        'trades': trades,
        'pf': round(pf, 2),
        'wr': round(wr * 100, 1),
        'equity': round(equity, 2),
        'max_dd': round(max_dd, 2),
    }


if __name__ == '__main__':
    print("="*60)
    print("  SIMULAÇÃO DEFINITIVA — ONDA 4 (10 minis)")
    print("="*60)
    
    results = []
    
    # SM10 WIN — Baseline (melhor da calibração)
    sm10_config = {
        'id': 'SM10_1_MTR_WIN',
        'asset': Asset.WIN,
        'description': 'SM10 MTR WIN — Major Trend Reversal',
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
    
    r1 = run_simulation('SM10 MTR WIN', SM10Base, sm10_config, PARQUET_WIN, Asset.WIN, 10)
    results.append(r1)
    
    # SM11 WIN — Target 3.0:1 (melhor das melhorias)
    sm11_config = {
        'id': 'SM11_1_WEDGE_WIN',
        'asset': Asset.WIN,
        'description': 'SM11 Wedge WIN — 3 Pushes Reversal',
        'params': {
            'wedge_lookback': 20,
            'min_wedge_bars': 6,
            'min_push_size_atr': 0.5,
            'signal_min_body_pct': 0.25,
            'stop_atr_mult': 0.8,
            'target_rr': 3.0,  # OTIMIZADO (era 2.5)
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
    
    r2 = run_simulation('SM11 Wedge WIN', SM11Base, sm11_config, PARQUET_WIN, Asset.WIN, 10)
    results.append(r2)
    
    # Consolidado
    total_equity = sum(r['equity'] for r in results)
    total_trades = sum(r['trades'] for r in results)
    
    print(f"\n{'='*60}")
    print(f"  CONSOLIDADO ONDA 4 (10 minis, 6 meses)")
    print(f"{'='*60}")
    print(f"  Total Trades: {total_trades}")
    print(f"  Total Equity: R$ {total_equity:.2f}")
    print(f"  Média/mês: R$ {total_equity/6:.2f}")
    
    # Salvar
    output = {
        'simulacoes': results,
        'consolidado': {
            'total_trades': total_trades,
            'total_equity': round(total_equity, 2),
            'media_mensal': round(total_equity / 6, 2),
        }
    }
    
    with open('/home/ubuntu/projeto_trading/framework/simulacao_onda4_final_resultado.json', 'w') as f:
        json.dump(output, f, indent=2)
    
    print(f"\n  Salvo em simulacao_onda4_final_resultado.json")
