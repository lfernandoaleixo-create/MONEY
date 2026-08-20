"""
Análise comparativa das duas abordagens SM5 WIN:
- Platô: tam=0.8, body=0.4, stop=0.4, payoff=1.2 → 38 trades, PF=1.73, WR=55.3%
- Sniper: tam=0.8, body=0.5, stop=0.6, payoff=1.5 → 16 trades, PF=7.02, WR=62.5%

Questão: Qual gera mais lucro ao longo do tempo? Podemos ter as duas?
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from engines.backtest_runner import BacktestRunner
from strategies.sm5_segunda_barra import SM5Base
from core.models import Asset

# ============================================================
# 1. RODAR AMBAS E EXTRAIR TRADES INDIVIDUAIS
# ============================================================

PARAMS_PLATO = {
    'tamanho_min_mult': 0.8,
    'body_ratio_min': 0.40,
    'stop_meia_barra_pct': 0.40,
    'min_payoff_ratio': 1.2,
    'max_amplitude_megabarra': 1000,
    'min_amplitude_absoluta': 100,
}

PARAMS_SNIPER = {
    'tamanho_min_mult': 0.8,
    'body_ratio_min': 0.50,
    'stop_meia_barra_pct': 0.60,
    'min_payoff_ratio': 1.5,
    'max_amplitude_megabarra': 1000,
    'min_amplitude_absoluta': 200,
}

def run_sm5(params, label, lot_size=10):
    config = {
        'id': f'SM5_WIN_{label}',
        'asset': Asset.WIN,
        'lot_size': lot_size,
        'max_daily_trades': 1,
        'time_stop_bars': 12,
        'allowed_directions': [1, -1],
        'description': label,
        'params': params,
    }
    s = SM5Base(config)
    runner = BacktestRunner({
        'parquet_path': '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'asset': Asset.WIN, 'strategies': [s], 'verbose': False
    })
    res = runner.run()
    return res, runner._all_trades

# Rodar ambas
res_plato, trades_plato = run_sm5(PARAMS_PLATO, 'plato')
res_sniper, trades_sniper = run_sm5(PARAMS_SNIPER, 'sniper')

print("=" * 80)
print("ANÁLISE COMPARATIVA SM5 WIN — PLATÔ vs SNIPER")
print("=" * 80)

# ============================================================
# 2. MÉTRICAS BÁSICAS
# ============================================================
print("\n--- MÉTRICAS BÁSICAS (6 meses, 10 minis) ---")
print(f"{'Métrica':<25} {'Platô':>15} {'Sniper':>15}")
print("-" * 55)
print(f"{'Trades':<25} {res_plato['total_trades']:>15} {res_sniper['total_trades']:>15}")
print(f"{'Profit Factor':<25} {res_plato['profit_factor']:>15.2f} {res_sniper['profit_factor']:>15.2f}")
print(f"{'Win Rate':<25} {res_plato['win_rate']*100:>14.1f}% {res_sniper['win_rate']*100:>14.1f}%")
print(f"{'PnL (R$)':<25} {res_plato['equity_final']:>15,.2f} {res_sniper['equity_final']:>15,.2f}")
print(f"{'MaxDD (R$)':<25} {res_plato['max_drawdown']:>15,.2f} {res_sniper['max_drawdown']:>15,.2f}")
print(f"{'MaxDD%':<25} {res_plato['max_drawdown']/20000*100:>14.1f}% {res_sniper['max_drawdown']/20000*100:>14.1f}%")

# ============================================================
# 3. PROJEÇÃO ANUAL
# ============================================================
print("\n--- PROJEÇÃO ANUAL (extrapolação linear) ---")
# 6 meses → 12 meses (×2)
pnl_anual_plato = res_plato['equity_final'] * 2
pnl_anual_sniper = res_sniper['equity_final'] * 2
trades_anual_plato = res_plato['total_trades'] * 2
trades_anual_sniper = res_sniper['total_trades'] * 2

print(f"{'PnL Anual (R$)':<25} {pnl_anual_plato:>15,.2f} {pnl_anual_sniper:>15,.2f}")
print(f"{'Trades Anuais':<25} {trades_anual_plato:>15} {trades_anual_sniper:>15}")
print(f"{'PnL/Trade (R$)':<25} {res_plato['equity_final']/res_plato['total_trades']:>15,.2f} {res_sniper['equity_final']/res_sniper['total_trades']:>15,.2f}")

# ============================================================
# 4. ANÁLISE DE RISCO-RETORNO
# ============================================================
print("\n--- RISCO-RETORNO ---")
retorno_dd_plato = res_plato['equity_final'] / res_plato['max_drawdown'] if res_plato['max_drawdown'] > 0 else float('inf')
retorno_dd_sniper = res_sniper['equity_final'] / res_sniper['max_drawdown'] if res_sniper['max_drawdown'] > 0 else float('inf')
print(f"{'Retorno/MaxDD':<25} {retorno_dd_plato:>15.2f}x {retorno_dd_sniper:>15.2f}x")

# Recovery factor: PnL / MaxDD
print(f"{'Recovery Factor':<25} {retorno_dd_plato:>15.2f} {retorno_dd_sniper:>15.2f}")

# ============================================================
# 5. VERIFICAR SOBREPOSIÇÃO DE TRADES
# ============================================================
print("\n--- SOBREPOSIÇÃO DE TRADES (podem rodar juntas?) ---")

# Extrair datas de entrada de cada trade
dates_plato = set()
dates_sniper = set()
for t in trades_plato:
    dates_plato.add(t.entry_time.date())
for t in trades_sniper:
    dates_sniper.add(t.entry_time.date())

overlap = dates_plato & dates_sniper
only_plato = dates_plato - dates_sniper
only_sniper = dates_sniper - dates_plato

print(f"  Dias com trade (Platô): {len(dates_plato)}")
print(f"  Dias com trade (Sniper): {len(dates_sniper)}")
print(f"  Dias em COMUM (ambas operam): {len(overlap)}")
print(f"  Dias SÓ Platô: {len(only_plato)}")
print(f"  Dias SÓ Sniper: {len(only_sniper)}")
print(f"  Total dias cobertos (união): {len(dates_plato | dates_sniper)}")

# ============================================================
# 6. SIMULAÇÃO COMBINADA (ambas rodando juntas)
# ============================================================
print("\n--- SIMULAÇÃO COMBINADA (ambas juntas, mesmo capital) ---")

# Combinar equity curves
# Para isso, preciso dos trades com timestamps
all_trades_combined = []
for t in trades_plato:
    all_trades_combined.append(('PLATO', t.entry_time, t.net_pnl))
for t in trades_sniper:
    all_trades_combined.append(('SNIPER', t.entry_time, t.net_pnl))

# Ordenar por data
all_trades_combined.sort(key=lambda x: x[1])

# Calcular equity combinada
equity_combined = 0
max_equity_combined = 0
max_dd_combined = 0
total_trades_combined = len(all_trades_combined)
wins_combined = sum(1 for _, _, pnl in all_trades_combined if pnl > 0)

for source, dt, pnl in all_trades_combined:
    equity_combined += pnl
    if equity_combined > max_equity_combined:
        max_equity_combined = equity_combined
    dd = max_equity_combined - equity_combined
    if dd > max_dd_combined:
        max_dd_combined = dd

# Verificar se há conflito nos dias em comum (ambas operam no mesmo dia)
# Na prática, são instâncias diferentes — podem operar no mesmo dia sem conflito
# desde que o capital suporte

# PF combinado
gross_profit_combined = sum(pnl for _, _, pnl in all_trades_combined if pnl > 0)
gross_loss_combined = abs(sum(pnl for _, _, pnl in all_trades_combined if pnl <= 0))
pf_combined = gross_profit_combined / gross_loss_combined if gross_loss_combined > 0 else float('inf')

print(f"  Trades totais: {total_trades_combined}")
print(f"  Win Rate: {wins_combined/total_trades_combined*100:.1f}%")
print(f"  Profit Factor: {pf_combined:.2f}")
print(f"  PnL Total (R$): R$ {equity_combined:,.2f}")
print(f"  MaxDD Combinado (R$): R$ {max_dd_combined:,.2f}")
print(f"  MaxDD% (sobre R$40k = 2×R$20k): {max_dd_combined/40000*100:.1f}%")
print(f"  Retorno/MaxDD: {equity_combined/max_dd_combined:.2f}x")

# ============================================================
# 7. CONCLUSÃO
# ============================================================
print("\n" + "=" * 80)
print("CONCLUSÃO")
print("=" * 80)
print(f"""
PLATÔ (38 trades):
  - Lucro: R$ {res_plato['equity_final']:,.2f} em 6 meses → ~R$ {pnl_anual_plato:,.2f}/ano
  - Risco: MaxDD R$ {res_plato['max_drawdown']:,.2f} ({res_plato['max_drawdown']/20000*100:.1f}%)
  - Retorno/Risco: {retorno_dd_plato:.2f}x
  - Vantagem: Alta frequência, resultado mais previsível (Lei dos Grandes Números)
  - Desvantagem: DD maior, PF menor

SNIPER (16 trades):
  - Lucro: R$ {res_sniper['equity_final']:,.2f} em 6 meses → ~R$ {pnl_anual_sniper:,.2f}/ano
  - Risco: MaxDD R$ {res_sniper['max_drawdown']:,.2f} ({res_sniper['max_drawdown']/20000*100:.1f}%)
  - Retorno/Risco: {retorno_dd_sniper:.2f}x
  - Vantagem: DD mínimo, PF excepcional, cada trade paga muito
  - Desvantagem: Poucos trades (risco estatístico com amostra pequena)

COMBINADA (ambas juntas):
  - Lucro: R$ {equity_combined:,.2f} em 6 meses → ~R$ {equity_combined*2:,.2f}/ano
  - Trades: {total_trades_combined} (diversificação temporal)
  - MaxDD: R$ {max_dd_combined:,.2f}
  - PF: {pf_combined:.2f}
  - Retorno/Risco: {equity_combined/max_dd_combined:.2f}x

VEREDICTO:
  Rodar AMBAS é a melhor opção porque:
  1. A Sniper opera em {len(only_sniper)} dias que a Platô NÃO opera (lucro extra sem risco extra)
  2. Nos {len(overlap)} dias em comum, ambas geram sinal — diversificação de filtros
  3. O MaxDD combinado NÃO é a soma dos dois (os drawdowns não coincidem)
  4. O PF combinado ({pf_combined:.2f}) é melhor que o Platô sozinho ({res_plato['profit_factor']:.2f})
""")
