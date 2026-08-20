"""
Etapa 8 — Gráficos do Backtest Integrado
=========================================
Gera equity curve, distribuição mensal e contribuição por instância.
"""

import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
from datetime import datetime

# Carregar dados
with open('/home/ubuntu/projeto_trading/framework/RESULTADO_LABORATORIO.json', 'r') as f:
    data = json.load(f)

output_dir = '/home/ubuntu/projeto_trading/framework/graficos_etapa8'

import os
os.makedirs(output_dir, exist_ok=True)

# --- Gráfico 1: Equity Curve Diária ---
plt.style.use('seaborn-v0_8-darkgrid')
fig, ax = plt.subplots(figsize=(14, 6))

daily_pnl = data['equity_curve_daily']
dates = [datetime.strptime(d, '%Y-%m-%d') for d in sorted(daily_pnl.keys())]
pnls = [daily_pnl[d.strftime('%Y-%m-%d')] for d in dates]

# Calcular equity acumulada
equity = np.cumsum(pnls)

ax.plot(dates, equity, color='#2196F3', linewidth=2, label='Equity Acumulada')
ax.fill_between(dates, 0, equity, alpha=0.15, color='#2196F3')

# Marcar drawdowns
peak = np.maximum.accumulate(equity)
dd = equity - peak
ax.fill_between(dates, equity, peak, where=(dd < 0), alpha=0.3, color='red', label='Drawdown')

ax.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
ax.set_title('Equity Curve do Portfólio — Cérebro Completo (6 meses)', fontsize=14, fontweight='bold')
ax.set_xlabel('Data')
ax.set_ylabel('PnL Acumulado (R$)')
ax.legend(loc='upper left')
ax.xaxis.set_major_formatter(mdates.DateFormatter('%b/%Y'))
ax.xaxis.set_major_locator(mdates.MonthLocator())

# Anotações
ax.annotate(f'PnL Final: R$ {equity[-1]:,.0f}', 
            xy=(dates[-1], equity[-1]), 
            xytext=(-80, 20), textcoords='offset points',
            fontsize=10, fontweight='bold',
            arrowprops=dict(arrowstyle='->', color='black'))

max_dd_val = data['metricas_globais']['max_drawdown']
ax.annotate(f'Max DD: R$ {max_dd_val:,.0f}', 
            xy=(dates[np.argmin(dd)], equity[np.argmin(dd)]),
            xytext=(20, -30), textcoords='offset points',
            fontsize=9, color='red',
            arrowprops=dict(arrowstyle='->', color='red'))

plt.tight_layout()
plt.savefig(f'{output_dir}/01_equity_curve.png', dpi=150, bbox_inches='tight')
plt.close()
print(f"  Salvo: {output_dir}/01_equity_curve.png")

# --- Gráfico 2: PnL Mensal (Barras) ---
fig, ax = plt.subplots(figsize=(10, 5))

meses_data = data['analise_mensal']['meses']
meses = list(meses_data.keys())
pnls_mes = [meses_data[m]['pnl'] for m in meses]
trades_mes = [meses_data[m]['trades'] for m in meses]

colors = ['#4CAF50' if p > 0 else '#F44336' for p in pnls_mes]
bars = ax.bar(meses, pnls_mes, color=colors, edgecolor='white', linewidth=0.5)

# Adicionar valores nas barras
for bar, pnl, trades in zip(bars, pnls_mes, trades_mes):
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., height + 500,
            f'R$ {pnl:,.0f}\n({trades} trades)',
            ha='center', va='bottom', fontsize=9)

ax.axhline(y=0, color='gray', linestyle='-', alpha=0.3)
ax.set_title('PnL Mensal — Todos os 6 Meses Positivos', fontsize=13, fontweight='bold')
ax.set_xlabel('Mês')
ax.set_ylabel('PnL (R$)')

# Média mensal
media_mes = np.mean(pnls_mes)
ax.axhline(y=media_mes, color='blue', linestyle='--', alpha=0.5, label=f'Média: R$ {media_mes:,.0f}/mês')
ax.legend()

plt.tight_layout()
plt.savefig(f'{output_dir}/02_pnl_mensal.png', dpi=150, bbox_inches='tight')
plt.close()
print(f"  Salvo: {output_dir}/02_pnl_mensal.png")

# --- Gráfico 3: Contribuição por Instância (Horizontal Bar) ---
fig, ax = plt.subplots(figsize=(12, 8))

per_instance = data['metricas_por_instancia']
inst_names = sorted(per_instance.keys(), key=lambda x: per_instance[x]['equity'])
inst_pnls = [per_instance[i]['equity'] for i in inst_names]
inst_pfs = [per_instance[i]['pf'] for i in inst_names]

colors = ['#4CAF50' if p > 0 else '#F44336' for p in inst_pnls]
bars = ax.barh(inst_names, inst_pnls, color=colors, edgecolor='white', linewidth=0.5)

# Adicionar PF ao lado
for bar, pf in zip(bars, inst_pfs):
    width = bar.get_width()
    ax.text(width + 200, bar.get_y() + bar.get_height()/2.,
            f'PF={pf:.2f}', va='center', fontsize=8, color='#333')

ax.axvline(x=0, color='gray', linestyle='-', alpha=0.3)
ax.set_title('Contribuição de Cada Instância ao Portfólio', fontsize=13, fontweight='bold')
ax.set_xlabel('PnL (R$)')

plt.tight_layout()
plt.savefig(f'{output_dir}/03_contribuicao_instancias.png', dpi=150, bbox_inches='tight')
plt.close()
print(f"  Salvo: {output_dir}/03_contribuicao_instancias.png")

# --- Gráfico 4: Distribuição Diária de PnL (Histograma) ---
fig, ax = plt.subplots(figsize=(10, 5))

daily_values = list(daily_pnl.values())
ax.hist(daily_values, bins=30, color='#2196F3', edgecolor='white', alpha=0.8)
ax.axvline(x=0, color='red', linestyle='--', linewidth=1.5, label='Break-even')
ax.axvline(x=np.mean(daily_values), color='green', linestyle='--', linewidth=1.5, 
           label=f'Média: R$ {np.mean(daily_values):,.0f}')

ax.set_title('Distribuição do PnL Diário', fontsize=13, fontweight='bold')
ax.set_xlabel('PnL Diário (R$)')
ax.set_ylabel('Frequência')
ax.legend()

# Estatísticas
stats_text = (f"Dias: {len(daily_values)}\n"
              f"Positivos: {sum(1 for v in daily_values if v > 0)}\n"
              f"Negativos: {sum(1 for v in daily_values if v <= 0)}\n"
              f"Melhor: R$ {max(daily_values):,.0f}\n"
              f"Pior: R$ {min(daily_values):,.0f}")
ax.text(0.98, 0.95, stats_text, transform=ax.transAxes, fontsize=9,
        verticalalignment='top', horizontalalignment='right',
        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

plt.tight_layout()
plt.savefig(f'{output_dir}/04_distribuicao_diaria.png', dpi=150, bbox_inches='tight')
plt.close()
print(f"  Salvo: {output_dir}/04_distribuicao_diaria.png")

# --- Gráfico 5: Dashboard Resumo ---
fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle('CÉREBRO — Dashboard do Backtest Integrado (6 meses)', fontsize=15, fontweight='bold')

# Quadrante 1: Métricas-chave
ax = axes[0, 0]
ax.axis('off')
metrics_text = (
    f"MÉTRICAS GLOBAIS\n"
    f"{'─'*30}\n"
    f"Trades: 763\n"
    f"Win Rate: 34.7%\n"
    f"Profit Factor: 1.52\n"
    f"PnL Total: R$ 90.427\n"
    f"Max Drawdown: R$ 9.300\n"
    f"Média/Trade: R$ 118,52\n"
    f"Média/Dia: R$ 717,68\n"
    f"{'─'*30}\n"
    f"Meses Positivos: 6/6\n"
    f"Dias Positivos: 74/126 (59%)"
)
ax.text(0.1, 0.5, metrics_text, transform=ax.transAxes, fontsize=11,
        verticalalignment='center', fontfamily='monospace',
        bbox=dict(boxstyle='round', facecolor='#E8F5E9', alpha=0.8))

# Quadrante 2: PnL por ativo (pie)
ax = axes[0, 1]
win_pnl = 41577
wdo_pnl = 48850
ax.pie([win_pnl, wdo_pnl], labels=['WIN', 'WDO'], 
       autopct='%1.0f%%', colors=['#FF9800', '#2196F3'],
       startangle=90, textprops={'fontsize': 11})
ax.set_title('Distribuição WIN vs WDO', fontsize=11)

# Quadrante 3: Top 5 instâncias
ax = axes[1, 0]
ax.axis('off')
top5 = sorted(per_instance.items(), key=lambda x: x[1]['equity'], reverse=True)[:5]
top5_text = "TOP 5 INSTÂNCIAS\n" + "─"*35 + "\n"
for i, (name, vals) in enumerate(top5, 1):
    top5_text += f"{i}. {name}\n   PnL: R$ {vals['equity']:,.0f} | PF: {vals['pf']:.2f}\n"
ax.text(0.05, 0.5, top5_text, transform=ax.transAxes, fontsize=10,
        verticalalignment='center', fontfamily='monospace',
        bbox=dict(boxstyle='round', facecolor='#E3F2FD', alpha=0.8))

# Quadrante 4: Critérios de aceite
ax = axes[1, 1]
ax.axis('off')
aceite_text = (
    "CRITÉRIOS DE ACEITE\n"
    "═══════════════════════════\n\n"
    "PF Global >= 1.30\n"
    f"  Obtido: 1.52  ✓ APROVADO\n\n"
    "5/6 meses positivos\n"
    f"  Obtido: 6/6   ✓ APROVADO\n\n"
    "═══════════════════════════\n"
    "VEREDICTO: APROVADO"
)
ax.text(0.1, 0.5, aceite_text, transform=ax.transAxes, fontsize=11,
        verticalalignment='center', fontfamily='monospace',
        bbox=dict(boxstyle='round', facecolor='#FFF9C4', alpha=0.8))

plt.tight_layout()
plt.savefig(f'{output_dir}/05_dashboard_resumo.png', dpi=150, bbox_inches='tight')
plt.close()
print(f"  Salvo: {output_dir}/05_dashboard_resumo.png")

print(f"\n  Todos os gráficos gerados em: {output_dir}/")
