import json
import pandas as pd
from datetime import datetime

# Carregar os resultados
file_path = '/home/ubuntu/projeto_trading/etapa9_simulacao_4_abordagens_resultado.json'
try:
    with open(file_path, 'r') as f:
        data = json.load(f)
except Exception as e:
    print(f"Erro ao ler o arquivo JSON: {e}")
    exit(1)

def get_monthly_pnl(trades_list):
    """Agrupa trades por mês e calcula o PnL"""
    if not trades_list:
        return pd.Series(dtype=float)
        
    df = pd.DataFrame(trades_list)
    # Garantir que temos as colunas necessárias
    if 'exit_time' not in df.columns or 'net_pnl' not in df.columns:
        print("Aviso: colunas 'exit_time' ou 'net_pnl' não encontradas nos trades.")
        return pd.Series(dtype=float)
        
    df['exit_time'] = pd.to_datetime(df['exit_time'])
    df['month'] = df['exit_time'].dt.to_period('M')
    
    return df.groupby('month')['net_pnl'].sum()

# Extrair trades
baseline_trades = data.get('baseline', {}).get('trades', [])
ab1_trades = data.get('abordagem_1', {}).get('trades', [])

print(f"Total trades baseline: {len(baseline_trades)}")
print(f"Total trades abordagem 1: {len(ab1_trades)}")

# Calcular PnL mensal
baseline_monthly = get_monthly_pnl(baseline_trades)
ab1_monthly = get_monthly_pnl(ab1_trades)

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
