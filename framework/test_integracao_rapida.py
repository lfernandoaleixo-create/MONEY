"""
Teste de integração rápida: SM1.1 contra WIN_2024.
Valida que o pipeline completo funciona end-to-end com dados reais.
"""
import sys
import time as time_module
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from engines.backtest_runner import BacktestRunner
from strategies.sm1_a_classica import create_sm1_instances

# Criar apenas SM1.1 (Clássica Trend WIN)
instances = create_sm1_instances()
sm1_1 = instances[0]  # Primeira instância = WIN trend
print(f'Instância: {sm1_1.instance_id}')
print(f'Asset: {sm1_1.asset}')

# Configurar e rodar backtest
config = {
    'parquet_path': '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
    'asset': Asset.WIN,
    'strategies': [sm1_1],
    'verbose': True,
}

start = time_module.time()
runner = BacktestRunner(config)
results = runner.run()
elapsed = time_module.time() - start

# Mostrar resultados
print(f'\n{"=" * 60}')
print(f'RESULTADOS SM1.1 vs WIN_2024')
print(f'{"=" * 60}')
print(f'Tempo: {elapsed:.1f}s')
print(f'Barras processadas: {results.get("total_bars", "N/A")}')
print(f'Dias processados: {results.get("total_days", "N/A")}')
print(f'Trades gerados: {results.get("total_trades", "N/A")}')
print(f'Equity final: {results.get("equity_final", "N/A")}')
print(f'Max Drawdown: {results.get("max_drawdown", "N/A")}')
print(f'Win Rate: {results.get("win_rate", "N/A")}')
print(f'Profit Factor: {results.get("profit_factor", "N/A")}')
print(f'Avg Trade: {results.get("avg_trade", "N/A")}')
print(f'{"=" * 60}')

# Verificar se gerou trades
total_trades = results.get("total_trades", 0)
if total_trades > 0:
    print(f'\n✅ INTEGRAÇÃO OK — {total_trades} trades gerados com dados reais!')
else:
    print(f'\n⚠️  NENHUM TRADE GERADO — pode ser normal (SM1 é conservadora)')
    print(f'    Verificar se o regime foi classificado corretamente.')
