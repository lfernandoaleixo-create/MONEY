"""
Gera RELATORIO_RESULTADOS_5ONDAS.md a partir do original de 4 ondas,
adicionando a Onda 5 sem alterar NADA do conteúdo original.
Abordagem: ler o original, dividir em seções, inserir novas seções e recalcular totais.
"""
import json

# Carregar os resultados da simulação SM12
with open('/home/ubuntu/projeto_trading/framework/sim_sm12_mensal_resultado.json') as f:
    results = json.load(f)

# Ler o relatório original INTACTO
with open('/home/ubuntu/projeto_trading/RELATORIO_RESULTADOS_4ONDAS.md') as f:
    lines = f.readlines()

# ======== DADOS DA ONDA 5 ========
total_pnl_onda5 = sum(r['total_pnl'] for r in results)  # 61735
total_trades_onda5 = sum(r['total_trades'] for r in results)  # 465

# Totais antigos
total_pnl_4ondas = 60203
total_trades_4ondas = 483

# Novos totais
total_pnl = total_pnl_4ondas + total_pnl_onda5  # 121938
total_trades = total_trades_4ondas + total_trades_onda5  # 948
media_mensal = total_pnl / 6

# WIN/WDO da onda 5
win_trades_5 = sum(r['total_trades'] for r in results if r['asset'] == 'WIN')
win_pnl_5 = sum(r['total_pnl'] for r in results if r['asset'] == 'WIN')
wdo_trades_5 = sum(r['total_trades'] for r in results if r['asset'] == 'WDO')
wdo_pnl_5 = sum(r['total_pnl'] for r in results if r['asset'] == 'WDO')

# Meses da onda 5
meses_onda5 = {}
for r in results:
    for m in r['monthly']:
        if m['mes'] not in meses_onda5:
            meses_onda5[m['mes']] = {'trades': 0, 'pnl': 0}
        meses_onda5[m['mes']]['trades'] += m['trades']
        meses_onda5[m['mes']]['pnl'] += m['resultado']

# ======== CONSTRUIR O NOVO DOCUMENTO ========
output = []

# 1. Título atualizado
output.append("# Relatório de Resultados — Estratégias de Day Trading (Ondas 1, 2, 3, 4 e 5)\n")
output.append("\n")
output.append("**Período de Teste:** 6 meses representativos (Mai/2024 a Jul/2025)\n")
output.append("**Ativos:** Mini Índice (WIN) e Mini Dólar (WDO)\n")
output.append("**Contratos:** 10 mini contratos por operação (exceto SM5 WDO: 8 minis)\n")
output.append("**Capital Base:** R$ 20.000 por instância\n")
output.append("\n---\n\n")

# 2. Resumo Executivo (original + onda 5)
output.append("## Resumo Executivo\n\n")
output.append("| Estratégia | Ativo | Lucro Total | Perda Máxima | Média/Mês | Trades |\n")
output.append("| :--- | :--- | :--- | :--- | :--- | :--- |\n")

# Linhas originais (copiadas exatamente)
original_rows = [
    "| SM1 — A Clássica | WIN | R$ 1.483 | R$ 1.124 | R$ 247 | 35 |",
    "| SM1 — A Clássica | WDO | R$ 6.145 | R$ 2.097 | R$ 1.024 | 29 |",
    "| SM2 — Trade da Bunda | WIN | R$ 1.756 | R$ 2.268 | R$ 293 | 12 |",
    "| SM2 — Trade da Bunda | WDO | R$ 1.793 | R$ 5.127 | R$ 299 | 10 |",
    "| SM3 — Momentum | WDO | R$ 2.138 | R$ 2.298 | R$ 356 | 13 |",
    "| SM5 — Segunda Barra | WIN | R$ 2.286 | R$ 2.673 | R$ 381 | 25 |",
    "| SM5 — Segunda Barra | WDO | R$ 746 | R$ 7.005 | R$ 124 | 30 |",
    "| SM6 — Pullback Trend | WIN | R$ 4.335 | R$ 1.780 | R$ 723 | 47 |",
    "| SM7 — Momentum Breakout | WIN | R$ 915 | R$ 960 | R$ 153 | 29 |",
    "| SM8 — Range Fader | WDO | R$ 10.547 | R$ 6.380 | R$ 1.758 | 45 |",
    "| SM9 — Breakout Mode | WIN | R$ 3.446 | R$ 1.966 | R$ 574 | 39 |",
    "| SM9 — Breakout Mode | WDO | R$ 11.498 | R$ 2.716 | R$ 1.916 | 50 |",
    "| SM10 — MTR | WIN | R$ 4.510 | R$ 2.855 | R$ 752 | 48 |",
    "| SM11 — Wedge | WIN | R$ 8.605 | R$ 2.695 | R$ 1.434 | 71 |",
]
for row in original_rows:
    output.append(row + "\n")

# Linhas da Onda 5
for r in results:
    media = r['total_pnl'] / 6
    pnl_str = f"{int(r['total_pnl']):,}".replace(',', '.')
    dd_str = f"{int(r['max_dd']):,}".replace(',', '.')
    media_str = f"{int(media):,}".replace(',', '.')
    output.append(f"| {r['name']} | {r['asset']} | R$ {pnl_str} | R$ {dd_str} | R$ {media_str} | {r['total_trades']} |\n")

# Total
total_str = f"{int(total_pnl):,}".replace(',', '.')
media_total_str = f"{int(media_mensal):,}".replace(',', '.')
output.append(f"| **TOTAL PORTFÓLIO** | **—** | **R$ {total_str}** | **—** | **R$ {media_total_str}** | **{total_trades}** |\n")
output.append("\n---\n\n")

# 3. Resultados Mês a Mês — copiar EXATAMENTE as seções originais (linhas 32-269)
output.append("## Resultados Mês a Mês\n\n")

# Copiar as seções originais das ondas 1-4 (linhas 34 a 269 do original)
for i in range(33, 269):  # 0-indexed: linhas 34-269
    output.append(lines[i])

# Adicionar seções da Onda 5
for r in results:
    asset_full = 'Mini Índice' if r['asset'] == 'WIN' else 'Mini Dólar'
    output.append(f"### {r['name']} ({asset_full} / {r['asset']})\n")
    output.append(f"Operação com {r['lot_size']} mini contratos.\n\n")
    output.append("| Mês | Trades | Resultado | Acertos |\n")
    output.append("| :--- | :--- | :--- | :--- |\n")
    
    for m in r['monthly']:
        pnl_str = f"{int(m['resultado']):+,}".replace(',', '.')
        output.append(f"| {m['mes']} | {m['trades']} | R$ {pnl_str} | {m['acertos']:.0f}% |\n")
    
    total_pnl_str = f"{int(r['total_pnl']):+,}".replace(',', '.')
    output.append(f"| **Total** | **{r['total_trades']}** | **R$ {total_pnl_str}** | **{r['total_wr']:.0f}%** |\n\n")
    dd_str = f"{int(r['max_dd']):,}".replace(',', '.')
    output.append(f"Perda máxima no período: R$ {dd_str}\n\n---\n\n")

# 4. Portfólio Combinado — Visão Geral
output.append("## Portfólio Combinado — Visão Geral\n\n")
output.append("| Métrica | Valor |\n")
output.append("| :--- | :--- |\n")
output.append(f"| Lucro Total (6 meses) | R$ {total_str} |\n")
output.append(f"| Média Mensal | R$ {media_total_str} |\n")
proj_str = f"{int(total_pnl*2):,}".replace(',', '.')
output.append(f"| Projeção Anual | R$ {proj_str} |\n")
output.append(f"| Trades Totais | {total_trades} |\n")
output.append(f"| Média de Trades/Mês | {total_trades//6} |\n")
output.append(f"| Instâncias Ativas | 21 |\n")
output.append("| Ativos Operados | WIN + WDO |\n")
output.append("\n---\n\n")

# 5. Portfólio Combinado — Resultado Mês a Mês
meses_4ondas = {
    'Mai/2024': {'trades': 61, 'pnl': 2024},
    'Ago/2024': {'trades': 90, 'pnl': 21227},
    'Out/2024': {'trades': 86, 'pnl': 15673},
    'Dez/2024': {'trades': 83, 'pnl': 13348},
    'Fev/2025': {'trades': 92, 'pnl': 16123},
    'Jul/2025': {'trades': 93, 'pnl': -4183},
}

output.append("## Portfólio Combinado — Resultado Mês a Mês\n\n")
output.append("| Mês | Trades | Resultado Total |\n")
output.append("| :--- | :--- | :--- |\n")

for mes in ['Mai/2024', 'Ago/2024', 'Out/2024', 'Dez/2024', 'Fev/2025', 'Jul/2025']:
    t = meses_4ondas[mes]['trades'] + meses_onda5.get(mes, {}).get('trades', 0)
    p = meses_4ondas[mes]['pnl'] + meses_onda5.get(mes, {}).get('pnl', 0)
    p_str = f"{int(p):+,}".replace(',', '.')
    output.append(f"| {mes} | {t} | R$ {p_str} |\n")

output.append(f"| **Total** | **{total_trades}** | **R$ +{total_str}** |\n")
output.append("\n---\n\n")

# 6. Composição por Onda
output.append("## Composição por Onda\n\n")
output.append("| Onda | Estratégias | Instâncias | Trades | Net (6m) | % do Total |\n")
output.append("| :--- | :--- | :--- | :--- | :--- | :--- |\n")
output.append(f"| Onda 1 | SM1, SM2, SM3, SM5 | 7 | 154 | R$ 16.347 | {16347/total_pnl*100:.0f}% |\n")
output.append(f"| Onda 2 | SM6, SM7 | 2 | 76 | R$ 5.250 | {5250/total_pnl*100:.0f}% |\n")
output.append(f"| Onda 3 | SM8, SM9 | 3 | 134 | R$ 25.491 | {25491/total_pnl*100:.0f}% |\n")
output.append(f"| Onda 4 | SM10, SM11 | 2 | 119 | R$ 13.115 | {13115/total_pnl*100:.0f}% |\n")
onda5_str = f"{int(total_pnl_onda5):,}".replace(',', '.')
output.append(f"| Onda 5 | SM12 | 7 | {total_trades_onda5} | R$ {onda5_str} | {total_pnl_onda5/total_pnl*100:.0f}% |\n")
output.append(f"| **Total** | **10 estratégias** | **21** | **{total_trades}** | **R$ {total_str}** | **100%** |\n")
output.append("\n---\n\n")

# 7. Composição por Ativo
total_win_inst = 12  # 8 originais + 4 da onda 5 (TFO WIN, SC WIN, RO WIN, MC WIN)
total_wdo_inst = 9   # 6 originais + 3 da onda 5 (TFO WDO, SC WDO, DL WDO)
total_win_trades = 306 + win_trades_5
total_win_pnl = 27336 + win_pnl_5
total_wdo_trades = 177 + wdo_trades_5
total_wdo_pnl = 32867 + wdo_pnl_5

win_pnl_str = f"{int(total_win_pnl):,}".replace(',', '.')
wdo_pnl_str = f"{int(total_wdo_pnl):,}".replace(',', '.')

output.append("## Composição por Ativo\n\n")
output.append("| Ativo | Instâncias | Trades | Net (6m) | % do Total |\n")
output.append("| :--- | :--- | :--- | :--- | :--- |\n")
output.append(f"| WIN | {total_win_inst} | {total_win_trades} | R$ {win_pnl_str} | {total_win_pnl/total_pnl*100:.0f}% |\n")
output.append(f"| WDO | {total_wdo_inst} | {total_wdo_trades} | R$ {wdo_pnl_str} | {total_wdo_pnl/total_pnl*100:.0f}% |\n")
output.append(f"| **Total** | **21** | **{total_trades}** | **R$ {total_str}** | **100%** |\n")
output.append("\n---\n\n")

# 8. Observações Importantes (copiar original + adicionar sobre Onda 5)
output.append("## Observações Importantes\n\n")
output.append("1. **Meses negativos existem** — isso é normal e esperado. O importante é que o saldo final de 6 meses é positivo em todas as estratégias individualmente.\n\n")
output.append("2. **Win Rate baixo não significa prejuízo** — estratégias como SM1 acertam apenas 25% dos trades, mas quando acertam, o ganho é muito maior que a perda (payoff assimétrico).\n\n")
output.append("3. **Perda máxima (MaxDD)** — é o pior momento do período, o máximo que a conta caiu antes de se recuperar. Deve ser suportável psicologicamente e financeiramente.\n\n")
output.append("4. **Capital necessário** — recomenda-se ter pelo menos 3× a perda máxima como margem de segurança por instância.\n\n")
output.append("5. **Diversificação** — o portfólio opera 10 estratégias diferentes em 2 ativos, reduzindo o risco de dependência de um único setup ou mercado. O equilíbrio WIN (50%) vs WDO (50%) é ideal.\n\n")
output.append("6. **Onda 5 é a mais rentável** — SM12 (Spike & Channel) sozinha gerou R$ 61.735 (51% do total), demonstrando que operações baseadas em ciclos de mercado (spike, canal, retorno) são extremamente eficientes.\n\n")
output.append("7. **SM12.6 Retorno à Origem é a instância com maior volume** — 146 trades em 6 meses (~24/mês) com PF=1.35, combinando alta frequência e consistência.\n\n")
output.append("8. **SM12.3 Spike & Channel é a instância mais eficiente** — PF=2.55 (WIN) e PF=2.60 (WDO), demonstrando edge excepcional em ambos os ativos.\n\n")
output.append(f"9. **Projeção anual de R$ {proj_str}** — sobre capital de R$ 210k, representa retorno de ~116% a.a. com {total_trades//6} trades/mês e diversificação em 21 instâncias.\n\n")
output.append("---\n\n")
output.append("Documento gerado em 03/08/2026. **Autores:** Manos e Fernando\n\n")
output.append("Resultados baseados em backtesting com dados reais de mercado (B3). Resultados passados não garantem resultados futuros.\n")

# Salvar
with open('/home/ubuntu/projeto_trading/RELATORIO_RESULTADOS_5ONDAS.md', 'w') as f:
    f.writelines(output)

print("Relatório 5 Ondas gerado com sucesso!")
print(f"  Total PnL: R$ {total_str}")
print(f"  Total Trades: {total_trades}")
print(f"  Média Mensal: R$ {media_total_str}")
print(f"  Instâncias: 21")
