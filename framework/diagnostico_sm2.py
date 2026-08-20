"""
Diagnóstico SM2 — Por que gera apenas 6 trades em 40.500 barras?
Vamos instrumentar a lógica para contar:
1. Quantas vezes um candle de força é detectado
2. Quantas vezes o regime é válido
3. Quantas vezes a bandeira se forma
4. Quantas vezes o payoff é suficiente
5. Quantas vezes a ordem é colocada
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.models import Asset, Bar, Indicators, DailyReference
from strategies.sm2_trade_da_bunda import SM2Base
from engines.backtest_runner import BacktestRunner
from engines.data_engine import DataEngine

# Criar instância SM2.1 com verbose
config = {
    'id': 'SM2_1_TDB_TREND_WIN',
    'asset': Asset.WIN,
    'lot_size': 1,
    'max_daily_trades': 2,
    'time_stop_bars': 20,
    'allowed_directions': [1, -1],
    'description': 'SM2.1 — Trade da Bunda Tendência (WIN)',
    'params': {
        'regime_type': 'trend',
        'gate_macro': False,
        'min_payoff': 1.0,
        'max_candles_bandeira': 4,
        'max_depth_pct': 0.50,
        'min_range_forca': 150,
    },
}

strategy = SM2Base(config)

# Monkey-patch para contar eventos
counters = {
    'bars_processed': 0,
    'can_trade_true': 0,
    'regime_valid': 0,
    'candle_forca_detected': 0,
    'armed_count': 0,
    'bandeira_valid': 0,
    'payoff_ok': 0,
    'order_placed': 0,
}

original_check_candle_forca = strategy._check_candle_forca
original_process_armed = strategy._process_armed

def patched_check_candle_forca(bar, indicators):
    # Contar se regime é válido
    if strategy._is_regime_valid(indicators):
        counters['regime_valid'] += 1
    original_check_candle_forca(bar, indicators)
    if strategy.state.name == 'ARMED':
        counters['candle_forca_detected'] += 1
        counters['armed_count'] += 1

strategy._check_candle_forca = patched_check_candle_forca

# Run
runner = BacktestRunner({
    'parquet_path': '/tmp/IS_WIN_concat.parquet',
    'asset': Asset.WIN,
    'strategies': [strategy],
})

# Patch on_bar to count
original_on_bar = strategy.on_bar

def patched_on_bar(bar, indicators):
    counters['bars_processed'] += 1
    if strategy.can_trade():
        counters['can_trade_true'] += 1
    original_on_bar(bar, indicators)

strategy.on_bar = patched_on_bar

results = runner.run()

print("=" * 60)
print("  DIAGNÓSTICO SM2.1 — Funil de Trades")
print("=" * 60)
print(f"  Barras processadas:      {counters['bars_processed']}")
print(f"  can_trade() = True:      {counters['can_trade_true']}")
print(f"  Regime válido (trend):   {counters['regime_valid']}")
print(f"  Candle de força detect:  {counters['candle_forca_detected']}")
print(f"  ARMED (bandeira init):   {counters['armed_count']}")
print(f"  Trades gerados:          {results['total_trades']}")
print(f"  PF:                      {results['profit_factor']:.2f}")
print(f"  WR:                      {results['win_rate']*100:.1f}%")
