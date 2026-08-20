import sys
import pandas as pd
from datetime import date, datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from etapa9_simulacao_4_abordagens import run_baseline_backtest, build_daily_data, simulate_approach_1

print("Executando backtest e gerando dados diários...")
trades, df_win, df_wdo = run_baseline_backtest()
daily_data = build_daily_data(df_win, df_wdo)

print("Simulando Abordagem 1...")
ab1_trades_data = simulate_approach_1(trades, daily_data)

# ab1_trades_data é uma lista de tuplas (date, pnl)
# precisamos pegar os trades originais do baseline também no formato (date, pnl)
baseline_trades_data = []
for t in trades:
    t_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
    baseline_trades_data.append((t_date, t.net_pnl))

def get_monthly_pnl(trades_list):
    """Agrupa trades (date, pnl) por mês e calcula o PnL"""
    if not trades_list:
        return pd.Series(dtype=float)
        
    df = pd.DataFrame(trades_list, columns=['date', 'pnl'])
    df['date'] = pd.to_datetime(df['date'])
    df['month'] = df['date'].dt.to_period('M')
    
    return df.groupby('month')['pnl'].sum()

# Calcular PnL mensal
baseline_monthly = get_monthly_pnl(baseline_trades_data)
ab1_monthly = get_monthly_pnl(ab1_trades_data)

# Combinar resultados
df_result = pd.DataFrame({
    'Baseline (R$)': baseline_monthly,
    'Abordagem 1 (R$)': ab1_monthly
}).fillna(0)

df_result['Delta (R$)'] = df_result['Abordagem 1 (R$)'] - df_result['Baseline (R$)']

# Formatar para exibição
print("\n=== PnL MENSAL: ABORDAGEM 1 vs BASELINE ===")
print("-" * 55)
print(f"{'Mês':<10} | {'Baseline':<12} | {'Abordagem 1':<12} | {'Delta':<12}")
print("-" * 55)

total_base = 0
total_ab1 = 0

for month, row in df_result.iterrows():
    base = row['Baseline (R$)']
    ab1 = row['Abordagem 1 (R$)']
    delta = row['Delta (R$)']
    
    total_base += base
    total_ab1 += ab1
    
    print(f"{str(month):<10} | R$ {base:>9.2f} | R$ {ab1:>9.2f} | R$ {delta:>9.2f}")

print("-" * 55)
print(f"{'TOTAL':<10} | R$ {total_base:>9.2f} | R$ {total_ab1:>9.2f} | R$ {(total_ab1 - total_base):>9.2f}")

# Salvar em Markdown
md_content = f"""# Simulação Mês a Mês: Abordagem 1 vs Baseline

## Data: 2026-08-05
**Elaborado por:** Manos e Fernando

A tabela abaixo mostra o resultado financeiro (PnL) detalhado mês a mês nos 18 meses de backtest (Jul/2023 a Dez/2024), comparando o cenário sem filtro (Baseline) com a **Abordagem 1 (Amplitude Fixa em Pontos)**.

| Mês | PnL Baseline (Sem Filtro) | PnL Abordagem 1 | Diferença (Delta) |
|-----|---------------------------|-----------------|-------------------|
"""

for month, row in df_result.iterrows():
    base = row['Baseline (R$)']
    ab1 = row['Abordagem 1 (R$)']
    delta = row['Delta (R$)']
    md_content += f"| {str(month)} | R$ {base:,.2f} | R$ {ab1:,.2f} | R$ {delta:,.2f} |\n"

md_content += f"| **TOTAL** | **R$ {total_base:,.2f}** | **R$ {total_ab1:,.2f}** | **R$ {(total_ab1 - total_base):,.2f}** |\n"

with open('/home/ubuntu/projeto_trading/etapa9_pnl_mensal_ab1.md', 'w') as f:
    f.write(md_content)

print("\nRelatório salvo em: /home/ubuntu/projeto_trading/etapa9_pnl_mensal_ab1.md")
