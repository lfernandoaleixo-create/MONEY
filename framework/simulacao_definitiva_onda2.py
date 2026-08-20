"""
Simulação Definitiva — Onda 2 (SM6 + SM7)
==========================================
Roda os parâmetros calibrados com 10 minis para projetar resultado real.

Instâncias aprovadas:
- SM6 WIN: PF=5.09, WR=52.6%, 19 trades (1 mini)
- SM7 WIN: PF=8.55, WR=80%, 10 trades (1 mini) — Gate relaxado

Capital base: R$ 140.000
Lote: 10 minis
"""

import sys
import json
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset


PARQUET_WIN = 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
CAPITAL_BASE = 140000.0
LOT_SIZE = 10  # 10 minis


def run_simulation(strategy_class, config, label):
    """Roda simulação com 1 mini e projeta para 10."""
    strategy = strategy_class(config)
    
    runner = BacktestRunner({
        'parquet_path': PARQUET_WIN,
        'asset': Asset.WIN,
        'strategies': [strategy],
        'verbose': True,
    })
    
    result = runner.run()
    
    # Projetar para 10 minis
    eq_1mini = result['equity_final']
    eq_10minis = eq_1mini * LOT_SIZE
    dd_1mini = result['max_drawdown']
    dd_10minis = dd_1mini * LOT_SIZE
    dd_pct = dd_10minis / CAPITAL_BASE * 100
    
    print(f"\n{'='*60}")
    print(f"  SIMULAÇÃO DEFINITIVA — {label}")
    print(f"{'='*60}")
    print(f"  Período: 6 meses IS (representativos)")
    print(f"  Lote: {LOT_SIZE} minis")
    print(f"  Capital: R$ {CAPITAL_BASE:,.0f}")
    print(f"")
    print(f"  Total Trades:    {result['total_trades']}")
    print(f"  Wins:            {result['total_wins']}")
    print(f"  Losses:          {result['total_losses']}")
    print(f"  Win Rate:        {result['win_rate']*100:.1f}%")
    print(f"  Profit Factor:   {result['profit_factor']:.2f}")
    print(f"  Payoff Ratio:    {result.get('payoff_ratio', 0):.2f}")
    print(f"")
    print(f"  Equity (1 mini): R$ {eq_1mini:,.2f}")
    print(f"  Equity (10 minis): R$ {eq_10minis:,.2f}")
    print(f"  MaxDD (1 mini):  R$ {dd_1mini:,.2f}")
    print(f"  MaxDD (10 minis): R$ {dd_10minis:,.2f} ({dd_pct:.1f}% do capital)")
    print(f"")
    print(f"  Avg Trade (1 mini): R$ {result.get('avg_trade', 0):,.2f}")
    print(f"  Avg Win (1 mini):   R$ {result.get('avg_win', 0):,.2f}")
    print(f"  Avg Loss (1 mini):  R$ {result.get('avg_loss', 0):,.2f}")
    print(f"{'='*60}")
    
    return {
        'label': label,
        'lot_size': LOT_SIZE,
        'capital': CAPITAL_BASE,
        'total_trades': result['total_trades'],
        'total_wins': result['total_wins'],
        'total_losses': result['total_losses'],
        'win_rate': result['win_rate'],
        'profit_factor': result['profit_factor'],
        'payoff_ratio': result.get('payoff_ratio', 0),
        'equity_1mini': eq_1mini,
        'equity_10minis': eq_10minis,
        'max_drawdown_1mini': dd_1mini,
        'max_drawdown_10minis': dd_10minis,
        'max_drawdown_pct': dd_pct,
        'avg_trade': result.get('avg_trade', 0),
        'avg_win': result.get('avg_win', 0),
        'avg_loss': result.get('avg_loss', 0),
        'params': config['params'],
    }


def main():
    print(f"\n{'#'*60}")
    print(f"# SIMULAÇÃO DEFINITIVA — ONDA 2 (SM6 + SM7)")
    print(f"# {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"# Capital: R$ {CAPITAL_BASE:,.0f} | Lote: {LOT_SIZE} minis")
    print(f"{'#'*60}")
    
    results = []
    
    # === SM6 WIN ===
    sm6_params = {
        'pullback_legs_target': 3,
        'expiracao_barras': 3,
        'profundidade_max_pct': 0.66,
        'min_pullback_bars': 5,
        'max_pullback_bars': 25,
        'stop_mode': 'pa',
        'target_rr': 3.0,
        'trail_trigger_mult': 1.0,
        'macro_filter_enabled': True,
        'macro_gate_enabled': False,
    }
    
    sm6_config = {
        'id': 'SM6_PULLBACK_TREND_WIN_FINAL',
        'asset': Asset.WIN,
        'description': 'SM6 Pullback Trend — WIN — Calibrado Final',
        'params': sm6_params,
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }
    
    r_sm6 = run_simulation(SM6Base, sm6_config, "SM6 Pullback Trend — WIN")
    results.append(r_sm6)
    
    # === SM7 WIN ===
    sm7_params = {
        'min_breakout_score': 3,
        'min_bars_one_side': 5,
        'min_consecutive_trend': 2,
        'min_body_ratio': 0.75,
        'entry_mode': 'market',
        'stop_mode': 'estrutural',
        'target_rr': 2.0,
        'regime_target': 'trend_forte',
        'min_range_bars': 20,
        'time_stop_bars': 15,
        'trail_mode': 'bar_by_bar',
        'trail_trigger_mult': 1.0,
    }
    
    sm7_config = {
        'id': 'SM7_MOMENTUM_BREAKOUT_WIN_FINAL',
        'asset': Asset.WIN,
        'description': 'SM7 Momentum Breakout — WIN — Calibrado Final',
        'params': sm7_params,
        'max_daily_trades': 3,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }
    
    r_sm7 = run_simulation(SM7Base, sm7_config, "SM7 Momentum Breakout — WIN")
    results.append(r_sm7)
    
    # === CONSOLIDADO ===
    total_eq = sum(r['equity_10minis'] for r in results)
    total_trades = sum(r['total_trades'] for r in results)
    
    print(f"\n\n{'#'*60}")
    print(f"# CONSOLIDADO ONDA 2")
    print(f"{'#'*60}")
    print(f"  Total Equity (10 minis, 6 meses): R$ {total_eq:,.2f}")
    print(f"  Total Trades: {total_trades}")
    print(f"  Retorno sobre capital: {total_eq/CAPITAL_BASE*100:.1f}%")
    print(f"{'#'*60}")
    
    # Salvar
    output = {
        'timestamp': datetime.now().isoformat(),
        'capital': CAPITAL_BASE,
        'lot_size': LOT_SIZE,
        'results': results,
        'consolidado': {
            'total_equity_10minis': total_eq,
            'total_trades': total_trades,
            'retorno_pct': total_eq / CAPITAL_BASE * 100,
        }
    }
    
    with open('simulacao_definitiva_onda2_resultado.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\nResultado salvo em simulacao_definitiva_onda2_resultado.json")


if __name__ == '__main__':
    main()
