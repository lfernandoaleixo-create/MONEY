"""
Simulação SM5 WDO com 8 minis — Confirmação do Gate
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm5_segunda_barra import SM5Base
from core.models import Asset
import json

CAPITAL = 20_000
WDO_LOTES = 8

PARAMS_WDO = {
    'tamanho_min_mult': 0.8,
    'body_ratio_min': 0.30,
    'stop_meia_barra_pct': 0.60,
    'min_payoff_ratio': 1.5,
    'max_amplitude_megabarra': 50,
    'min_amplitude_absoluta': 5.0,
    'sniper_enabled': False,
}

config = {
    'id': 'SM5_WDO_8MINIS',
    'asset': Asset.WDO,
    'lot_size': WDO_LOTES,
    'lot_size_boost': WDO_LOTES,
    'max_daily_trades': 1,
    'time_stop_bars': 12,
    'allowed_directions': [1, -1],
    'description': 'SM5 WDO — 8 minis fixo (sem boost)',
    'params': PARAMS_WDO,
}

strategy = SM5Base(config)
runner = BacktestRunner({
    'parquet_path': '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet',
    'asset': Asset.WDO,
    'strategies': [strategy],
    'verbose': False,
})

results = runner.run()
trades = runner._all_trades

# Análise
total = len(trades)
wins = sum(1 for t in trades if t.net_pnl > 0)
pnl_total = sum(t.net_pnl for t in trades)
gross_profit = sum(t.net_pnl for t in trades if t.net_pnl > 0)
gross_loss = abs(sum(t.net_pnl for t in trades if t.net_pnl <= 0))
pf = gross_profit / gross_loss if gross_loss > 0 else float('inf')

# MaxDD
equity = 0
max_eq = 0
max_dd = 0
for t in trades:
    equity += t.net_pnl
    if equity > max_eq:
        max_eq = equity
    dd = max_eq - equity
    if dd > max_dd:
        max_dd = dd

print("=" * 70)
print("  SM5 WDO — 8 MINIS — SIMULAÇÃO DEFINITIVA")
print("=" * 70)
print(f"  Trades:              {total}")
print(f"  Win Rate:            {wins/total*100:.1f}%")
print(f"  Profit Factor:       {pf:.2f}")
print(f"  PnL Total (R$):     R$ {pnl_total:,.2f}")
print(f"  MaxDD (R$):         R$ {max_dd:,.2f}")
print(f"  MaxDD%:              {max_dd/CAPITAL*100:.1f}%")
if max_dd > 0:
    print(f"  Retorno/DD:          {pnl_total/max_dd:.2f}x")
print(f"  Capital base:        R$ {CAPITAL:,.2f}")
print(f"  Retorno s/ capital:  {pnl_total/CAPITAL*100:.1f}%")
print()
print("  --- GATE DE QUALIDADE ---")
gate_pf = pf >= 1.30
gate_wr = (wins/total*100) >= 30.0
gate_trades = total >= 15
gate_dd = (max_dd/CAPITAL*100) <= 30.0
print(f"  PF >= 1.30:     {pf:.2f} {'✅' if gate_pf else '❌'}")
print(f"  WR >= 30%:      {wins/total*100:.1f}% {'✅' if gate_wr else '❌'}")
print(f"  Trades >= 15:   {total} {'✅' if gate_trades else '❌'}")
print(f"  MaxDD <= 30%:   {max_dd/CAPITAL*100:.1f}% {'✅' if gate_dd else '❌'}")
aprovada = gate_pf and gate_wr and gate_trades and gate_dd
print(f"\n  VEREDICTO: {'✅ APROVADA' if aprovada else '❌ REPROVADA'}")

# Salvar resultado
result_data = {
    'asset': 'WDO',
    'lot_size': WDO_LOTES,
    'trades': total,
    'win_rate': round(wins/total*100, 1),
    'profit_factor': round(pf, 2),
    'pnl_total_reais': round(pnl_total, 2),
    'max_drawdown_reais': round(max_dd, 2),
    'max_drawdown_pct': round(max_dd/CAPITAL*100, 1),
    'retorno_dd': round(pnl_total/max_dd, 2) if max_dd > 0 else None,
    'aprovada_gate': aprovada,
}
print(f"\n  Resultado: {json.dumps(result_data, indent=2)}")
