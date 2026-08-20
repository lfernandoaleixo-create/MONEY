import json
import re

# Carregar os resultados da simulação
with open('/home/ubuntu/projeto_trading/framework/sim_sm12_mensal_resultado.json') as f:
    results = json.load(f)

# Ler o relatório original
with open('/home/ubuntu/projeto_trading/RELATORIO_RESULTADOS_4ONDAS.md') as f:
    content = f.read()

# Atualizar título
content = content.replace("Ondas 1, 2, 3 e 4", "Ondas 1, 2, 3, 4 e 5")

# 1. Atualizar a tabela de Resumo Executivo
# Encontrar o final da tabela
match = re.search(r'\| SM11 — Wedge \| WIN \| R\$ 8\.605 \| R\$ 2\.695 \| R\$ 1\.434 \| 71 \|\n', content)
if match:
    insert_pos = match.end()
    
    # Gerar linhas da Onda 5
    lines = []
    for r in results:
        # Calcular média/mês
        media = r['total_pnl'] / 6
        lines.append(f"| {r['name']} | {r['asset']} | R$ {r['total_pnl']:,.0f} | R$ {r['max_dd']:,.0f} | R$ {media:,.0f} | {r['total_trades']} |\n".replace(',', '.'))
    
    new_rows = "".join(lines)
    
    # Calcular novos totais
    total_pnl_4ondas = 60203
    total_trades_4ondas = 483
    
    total_pnl_onda5 = sum(r['total_pnl'] for r in results)
    total_trades_onda5 = sum(r['total_trades'] for r in results)
    
    total_pnl = total_pnl_4ondas + total_pnl_onda5
    total_trades = total_trades_4ondas + total_trades_onda5
    media_mensal = total_pnl / 6
    
    # Substituir a linha de total
    old_total = "| **TOTAL PORTFÓLIO** | **—** | **R$ 60.203** | **—** | **R$ 10.034** | **483** |\n"
    new_total = f"| **TOTAL PORTFÓLIO** | **—** | **R$ {total_pnl:,.0f}** | **—** | **R$ {media_mensal:,.0f}** | **{total_trades}** |\n".replace(',', '.')
    
    content = content[:insert_pos] + new_rows + content[insert_pos:]
    content = content.replace(old_total, new_total)

# 2. Adicionar os detalhes mês a mês da Onda 5
# Encontrar onde inserir (antes de "## Portfólio Combinado — Visão Geral")
match = re.search(r'## Portfólio Combinado — Visão Geral', content)
if match:
    insert_pos = match.start()
    
    sections = []
    for r in results:
        section = f"### {r['name']} (Mini {'Índice' if r['asset'] == 'WIN' else 'Dólar'} / {r['asset']})\n"
        section += f"Operação com {r['lot_size']} mini contratos.\n\n"
        section += "| Mês | Trades | Resultado | Acertos |\n"
        section += "| :--- | :--- | :--- | :--- |\n"
        
        for m in r['monthly']:
            section += f"| {m['mes']} | {m['trades']} | R$ {m['resultado']:+,.0f} | {m['acertos']:.0f}% |\n".replace(',', '.')
            
        section += f"| **Total** | **{r['total_trades']}** | **R$ {r['total_pnl']:+,.0f}** | **{r['total_wr']:.0f}%** |\n\n".replace(',', '.')
        section += f"Perda máxima no período: R$ {r['max_dd']:,.0f}\n\n---\n\n".replace(',', '.')
        
        sections.append(section)
        
    content = content[:insert_pos] + "".join(sections) + content[insert_pos:]

# 3. Atualizar Visão Geral e Mês a Mês
content = content.replace("R$ 60.203", f"R$ {total_pnl:,.0f}".replace(',', '.'))
content = content.replace("R$ 10.034", f"R$ {media_mensal:,.0f}".replace(',', '.'))
content = content.replace("R$ 120.406", f"R$ {total_pnl*2:,.0f}".replace(',', '.'))
content = content.replace("483", f"{total_trades}")
content = content.replace("81", f"{total_trades//6}")
content = content.replace("14", f"{14 + len(results)}")

# Mês a mês combinado
meses_4ondas = {
    'Mai/2024': {'trades': 61, 'pnl': 2024},
    'Ago/2024': {'trades': 90, 'pnl': 21227},
    'Out/2024': {'trades': 86, 'pnl': 15673},
    'Dez/2024': {'trades': 83, 'pnl': 13348},
    'Fev/2025': {'trades': 92, 'pnl': 16123},
    'Jul/2025': {'trades': 93, 'pnl': -4183},
}

# Somar onda 5
for r in results:
    for m in r['monthly']:
        meses_4ondas[m['mes']]['trades'] += m['trades']
        meses_4ondas[m['mes']]['pnl'] += m['resultado']

# Substituir a tabela Mês a Mês
old_table = """| Mês | Trades | Resultado Total |
| :--- | :--- | :--- |
| Mai/2024 | 61 | R$ +2.024 |
| Ago/2024 | 90 | R$ +21.227 |
| Out/2024 | 86 | R$ +15.673 |
| Dez/2024 | 83 | R$ +13.348 |
| Fev/2025 | 92 | R$ +16.123 |
| Jul/2025 | 93 | R$ -4.183 |
| **Total** | **483** | **R$ +60.203** |"""

new_table = "| Mês | Trades | Resultado Total |\n| :--- | :--- | :--- |\n"
for mes, data in meses_4ondas.items():
    new_table += f"| {mes} | {data['trades']} | R$ {data['pnl']:+,.0f} |\n".replace(',', '.')
new_table += f"| **Total** | **{total_trades}** | **R$ +{total_pnl:,.0f}** |".replace(',', '.')

content = content.replace(old_table, new_table)

# 4. Atualizar Composição por Onda
old_onda_table = """| Onda | Estratégias | Instâncias | Trades | Net (6m) | % do Total |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Onda 1 | SM1, SM2, SM3, SM5 | 7 | 154 | R$ 16.347 | 27% |
| Onda 2 | SM6, SM7 | 2 | 76 | R$ 5.250 | 9% |
| Onda 3 | SM8, SM9 | 3 | 134 | R$ 25.491 | 42% |
| Onda 4 | SM10, SM11 | 2 | 119 | R$ 13.115 | 22% |
| **Total** | **9 estratégias** | **14** | **483** | **R$ 60.203** | **100%** |"""

new_onda_table = f"""| Onda | Estratégias | Instâncias | Trades | Net (6m) | % do Total |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Onda 1 | SM1, SM2, SM3, SM5 | 7 | 154 | R$ 16.347 | {16347/total_pnl*100:.0f}% |
| Onda 2 | SM6, SM7 | 2 | 76 | R$ 5.250 | {5250/total_pnl*100:.0f}% |
| Onda 3 | SM8, SM9 | 3 | 134 | R$ 25.491 | {25491/total_pnl*100:.0f}% |
| Onda 4 | SM10, SM11 | 2 | 119 | R$ 13.115 | {13115/total_pnl*100:.0f}% |
| Onda 5 | SM12 | {len(results)} | {total_trades_onda5} | R$ {total_pnl_onda5:,.0f} | {total_pnl_onda5/total_pnl*100:.0f}% |
| **Total** | **10 estratégias** | **{14 + len(results)}** | **{total_trades}** | **R$ {total_pnl:,.0f}** | **100%** |""".replace(',', '.')

content = content.replace(old_onda_table, new_onda_table)

# 5. Atualizar Composição por Ativo
win_trades_5 = sum(r['total_trades'] for r in results if r['asset'] == 'WIN')
win_pnl_5 = sum(r['total_pnl'] for r in results if r['asset'] == 'WIN')
wdo_trades_5 = sum(r['total_trades'] for r in results if r['asset'] == 'WDO')
wdo_pnl_5 = sum(r['total_pnl'] for r in results if r['asset'] == 'WDO')

total_win_trades = 306 + win_trades_5
total_win_pnl = 27336 + win_pnl_5
total_wdo_trades = 177 + wdo_trades_5
total_wdo_pnl = 32867 + wdo_pnl_5

old_ativo_table = """| Ativo | Instâncias | Trades | Net (6m) | % do Total |
| :--- | :--- | :--- | :--- | :--- |
| WIN | 8 | 306 | R$ 27.336 | 45% |
| WDO | 6 | 177 | R$ 32.867 | 55% |
| **Total** | **14** | **483** | **R$ 60.203** | **100%** |"""

new_ativo_table = f"""| Ativo | Instâncias | Trades | Net (6m) | % do Total |
| :--- | :--- | :--- | :--- | :--- |
| WIN | {8 + sum(1 for r in results if r['asset'] == 'WIN')} | {total_win_trades} | R$ {total_win_pnl:,.0f} | {total_win_pnl/total_pnl*100:.0f}% |
| WDO | {6 + sum(1 for r in results if r['asset'] == 'WDO')} | {total_wdo_trades} | R$ {total_wdo_pnl:,.0f} | {total_wdo_pnl/total_pnl*100:.0f}% |
| **Total** | **{14 + len(results)}** | **{total_trades}** | **R$ {total_pnl:,.0f}** | **100%** |""".replace(',', '.')

content = content.replace(old_ativo_table, new_ativo_table)

# 6. Atualizar data e autores
content = content.replace("Documento gerado em 02/08/2026.", "Documento gerado em 03/08/2026.\n**Autores:** Manos e Fernando")

# Escrever o novo relatório
with open('/home/ubuntu/projeto_trading/RELATORIO_RESULTADOS_5ONDAS.md', 'w') as f:
    f.write(content)

print("Relatório atualizado com sucesso!")
