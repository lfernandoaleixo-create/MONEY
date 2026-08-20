"""
Debug SM6 — Rodar barra a barra com logs detalhados.
Objetivo: entender por que o BacktestRunner retorna 0 trades.
"""

import sys
import pandas as pd
from datetime import time, date

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.sm6_pullback_trend import SM6Base
from core.models import Bar, Indicators, Asset, State

# Criar instância com parâmetros relaxados
config = {
    'id': 'SM6_DEBUG',
    'asset': Asset.WIN,
    'description': 'SM6 Debug',
    'params': {
        'pullback_legs_target': 2,
        'expiracao_barras': 2,
        'profundidade_max_pct': 0.80,
        'stop_mode': 'pa',
        'min_pullback_bars': 3,
        'max_pullback_bars': 25,
        'trail_trigger_mult': 1.0,
        'target_rr': 2.0,
        'macro_filter_enabled': True,
        'ema20_proximity_atr': 1.0,
        'min_trend_bars': 5,
    },
    'max_daily_trades': 3,
    'time_stop_bars': 20,
    'allowed_directions': [1, -1],
    'lot_size': 1,
}

strategy = SM6Base(config)

# Carregar dados
df = pd.read_parquet('calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet')
print(f"Total barras: {len(df)}")
print(f"Colunas: {list(df.columns)}")
print(f"Primeiras linhas:")
print(df.head())
print(f"\nDtypes:")
print(df.dtypes)

# Verificar se temos as colunas necessárias para criar Bar e Indicators
print(f"\n--- Verificando interface ---")
print(f"Bar precisa: open, high, low, close, time_start")
print(f"Indicators precisa: ema_20, ema_220, atr_14, warmup_complete")

# Verificar o que o BacktestRunner faz
from engines.backtest_runner import BacktestRunner
import inspect
print(f"\n--- BacktestRunner.__init__ signature ---")
print(inspect.signature(BacktestRunner.__init__))

# Tentar rodar um backtest simples e capturar o erro
try:
    runner_config = {
        'strategy': strategy,
        'asset': 'WIN',
        'data_path': 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'initial_capital': 100000,
        'lot_size': 1,
    }
    runner = BacktestRunner(runner_config)
    print(f"\nRunner criado OK")
    print(f"Runner attributes: {[a for a in dir(runner) if not a.startswith('_')]}")
    
    # Tentar rodar
    result = runner.run()
    print(f"\nResultado: {result}")
except Exception as e:
    import traceback
    print(f"\nERRO: {e}")
    traceback.print_exc()
