"""
Simulação Definitiva — SM3 Voltadinha WDO (10 Minis)
Parâmetros aprovados na calibração v4:
  - limiar=4.0, volt_pct=0.4, stop_fin=10.0
  - mult_atr=0.5, mult_range=0.7, trail=0.8
  - time_stop=12, max_daily=2
  - regime_filter=None, hora_filter=None
"""
import sys
import json
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from strategies.sm3_momentum import SM3Base
from engines.backtest_runner import BacktestRunner
from helpers.regime_classifier import classify_regime, MarketRegime

# Configuração
LOT_SIZE = 10
CAPITAL = 20000.0
PARQUET = 'calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

# Parâmetros aprovados v4
params = {
    'entry_type': 'voltadinha',
    'lotes_clonados': False,
    'limiar_assimetria': 4.0,
    'max_voltadinha_pct': 0.4,
    'stop_financeiro': 10.0,
    'trailing_trigger_r': 0.8,
}

config = {
    'id': 'SM3_VOLTADINHA_WDO_DEFINITIVA',
    'asset': Asset.WDO,
    'lot_size': LOT_SIZE,
    'max_daily_trades': 2,
    'time_stop_bars': 12,
    'allowed_directions': [1, -1],
    'description': 'SM3 Voltadinha WDO — Simulação Definitiva 10 Minis',
    'params': params,
}

strategy = SM3Base(config)

# Patch stop adaptativo (mesmo da calibração v4)
MULT_ATR = 0.5
MULT_RANGE = 0.7
strategy._v4_mult_atr = MULT_ATR
strategy._v4_mult_range = MULT_RANGE

original_submit = strategy.submit_order
def patched_submit(order, _strat=strategy, _orig=original_submit):
    if _strat._candle_assimetrico is not None and hasattr(_strat, '_last_indicators'):
        stop_pts = _strat._calcular_stop_adaptativo(
            _strat._candle_assimetrico,
            _strat._last_indicators,
            mult_atr=_strat._v4_mult_atr,
            mult_range=_strat._v4_mult_range,
        )
        entry_proxy = _strat._candle_assimetrico.close
        if order.direction == 1:
            order.stop_loss = entry_proxy - stop_pts
        else:
            order.stop_loss = entry_proxy + stop_pts
        order.take_profit = 0  # Trailing gerencia
    _orig(order)
strategy.submit_order = patched_submit

# Patch on_bar para guardar indicators
original_on_bar = strategy.on_bar
def patched_on_bar(bar, indicators, _orig=original_on_bar, _strat=strategy):
    _strat._last_indicators = indicators
    _orig(bar, indicators)
strategy.on_bar = patched_on_bar

# Configurar e rodar backtest
runner_config = {
    'parquet_path': PARQUET,
    'asset': Asset.WDO,
    'strategies': [strategy],
    'verbose': False,
}

print("=" * 70)
print("  SIMULAÇÃO DEFINITIVA — SM3 Voltadinha WDO (10 Minis)")
print("=" * 70)
print(f"  Capital: R$ {CAPITAL:,.2f}")
print(f"  Lotes: {LOT_SIZE} minis")
print(f"  Parâmetros: limiar=4.0, volt=0.4, stop_fin=10.0")
print(f"  Saída: atr=0.5, range=0.7, trail=0.8")
print("=" * 70)

runner = BacktestRunner(runner_config)
result = runner.run()

# Extrair métricas
total_trades = result.get('total_trades', 0)
wins = result.get('wins', 0)
losses = result.get('losses', 0)
wr = result.get('win_rate', 0)
pf = result.get('profit_factor', 0)
equity_final = result.get('equity_final', 0)
max_dd = result.get('max_drawdown', 0)

# equity_final JÁ está em R$ (engine multiplica por qty e point_value)
pnl_reais = equity_final
max_dd_pct = (max_dd / CAPITAL) * 100 if CAPITAL > 0 else 0
retorno_pct = (pnl_reais / CAPITAL) * 100

print()
print("━" * 70)
print("  RESULTADO FINAL")
print("━" * 70)
print(f"  Total Trades: {total_trades}")
print(f"  Wins: {wins} | Losses: {losses}")
print(f"  Win Rate: {wr:.1f}%")
print(f"  Profit Factor: {pf:.2f}")
print(f"  PnL (R$): R$ {pnl_reais:,.2f}")
print(f"  Retorno: {retorno_pct:.1f}%")
print(f"  MaxDD (R$): R$ {max_dd:,.2f}")
print(f"  MaxDD%: {max_dd_pct:.1f}%")
print(f"  Saldo Final: R$ {CAPITAL + pnl_reais:,.2f}")
print("━" * 70)

# Gate de Qualidade
gate_pf = pf >= 1.30
gate_wr = wr >= 30.0
gate_trades = total_trades >= 15
gate_dd = max_dd_pct <= 30.0

print()
print("  GATE DE QUALIDADE:")
print(f"    PF >= 1.30: {pf:.2f} {'✅' if gate_pf else '❌'}")
print(f"    WR >= 30%:  {wr:.1f}% {'✅' if gate_wr else '❌'}")
print(f"    T >= 15:    {total_trades} {'✅' if gate_trades else '❌'}")
print(f"    DD <= 30%:  {max_dd_pct:.1f}% {'✅' if gate_dd else '❌'}")
aprovada = all([gate_pf, gate_wr, gate_trades, gate_dd])
print(f"    VEREDICTO:  {'✅ APROVADA' if aprovada else '❌ REPROVADA'}")
print("━" * 70)

# Salvar resultados
resultado = {
    'estrategia': 'SM3 — Momentum Voltadinha',
    'ativo': 'Mini Dólar (WDO)',
    'lotes': LOT_SIZE,
    'capital': CAPITAL,
    'parametros': {
        'limiar_assimetria': 4.0,
        'volatilidade_pct': 0.4,
        'stop_financeiro': 10.0,
        'mult_atr': MULT_ATR,
        'mult_range': MULT_RANGE,
        'trailing_trigger_r': 0.8,
        'time_stop_bars': 12,
        'max_daily_trades': 2,
    },
    'total_trades': total_trades,
    'wins': wins,
    'losses': losses,
    'win_rate': round(wr, 1),
    'profit_factor': round(pf, 2),
    'pnl_reais': round(pnl_reais, 2),
    'retorno_pct': round(retorno_pct, 1),
    'max_drawdown_reais': round(max_dd, 2),
    'max_drawdown_pct': round(max_dd_pct, 1),
    'saldo_final': round(CAPITAL + pnl_reais, 2),
    'gate_aprovada': aprovada,
}

with open('simulacao_sm3_wdo_10minis_resultado.json', 'w') as f:
    json.dump(resultado, f, indent=2, ensure_ascii=False)

print(f"\n  Resultado salvo em: simulacao_sm3_wdo_10minis_resultado.json")
