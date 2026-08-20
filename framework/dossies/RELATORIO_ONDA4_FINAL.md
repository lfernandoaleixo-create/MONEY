# Relatório Final — Onda 4 (SM10 MTR + SM11 Wedge)

**Autores:** Manos e Fernando
**Data:** 02/08/2026
**Período de Backtest:** 6 Meses Representativos (13.824 barras M5 por ativo)
**Ativos:** WIN (Índice) e WDO (Dólar)

---

## 1. Resumo Executivo

Concluímos a calibração final das duas estratégias da **Onda 4** — SM10 (Major Trend Reversal) e SM11 (Wedge / 3 Pushes) — com resultados sólidos no WIN.

A **SM10** opera a **reversão de tendência principal (MTR):** detecta exaustão de tendência (clímax + trendline break), espera o teste do extremo falhar, e entra na reversão com stop além do extremo. Após calibração, o baseline (PF=1.64, 48 trades) já é o melhor resultado — nenhuma melhoria adicional superou.

A **SM11** opera o **wedge / 3 pushes:** detecta padrões de 3 impulsos com momentum decrescente (diminishing returns), identifica a barra de reversão no 3º push, e entra na direção oposta. Após teste de melhorias, o **target 3.0:1** elevou o PF de 1.67 para **1.76** com 71 trades — o maior volume de trades por instância do projeto.

Ambas funcionaram exclusivamente no **WIN** — o WDO não apresentou edge para operações de reversão de tendência neste período.

---

## 2. Resultados Finais por Estratégia

### SM10 — Major Trend Reversal (MTR)
A SM10 captura reversões de tendência principal. O trader espera a tendência exaurir (clímax + TL break), o mercado testar o extremo e falhar, e entra na reversão com stop além do extremo.

| Instância | Profit Factor | Trades | Win Rate | Stop | Alvo | Melhoria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **WIN (Aprovado)** | **1.64** | 48 | 35.4% | 1.0 ATR | 2.0× Risco | Nenhuma (baseline) |
| WDO (Reprovado) | 1.00 | 61 | 34.4% | — | — | — |

*Nota: O WR de 35.4% é compensado pelo payoff de 2:1. A SM10 funciona no WIN porque o índice tem tendências mais definidas com exaustões claras (clímax de volume). O WDO não apresentou edge — reversões no dólar são menos previsíveis.*

### SM11 — Wedge (3 Pushes Reversal)
A SM11 captura reversões em padrões de 3 impulsos com momentum decrescente. O padrão clássico de "wedge" indica exaustão gradual da tendência.

| Instância | Profit Factor | Trades | Win Rate | Stop | Alvo | Melhoria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **WIN (Aprovado)** | **1.76** | 71 | 32.4% | Estrutural (extremo do wedge) | 3.0× Risco | Target 3.0:1 |
| WDO (Reprovado) | 1.03 | 103 | — | — | — | — |

*Nota: A SM11 é ultra-robusta — 315 de 972 combinações (32%) passaram no gate de PF>=1.30. Isso indica que o edge é estável independente dos parâmetros. O target 3.0:1 é ótimo porque wedges geram movimentos de reversão amplos.*

---

## 3. Melhorias Testadas

Foram testadas **18 variações** (9 por instância aprovada) cobrindo 4 frentes:

| Frente | SM10 WIN | SM11 WIN |
| :--- | :--- | :--- |
| **Filtro de Horário** | Não implementado (baseline já excelente) | Não implementado |
| **Target** | 1.5:1 = igual; 2.5:1 e 3.0:1 = piores | **3.0:1 melhorou +14%** |
| **Trail** | 1.5 piorou (-18%) | 1.5 piorou (-12%) |
| **Stop** | 1.5 ATR piorou (-28%) | 1.0/1.2 ATR = sem efeito |

**Conclusão:** A SM10 já estava otimizada no baseline. A SM11 se beneficiou do target 3.0:1 porque wedges geram reversões amplas — o alvo maior captura mais do movimento sem perder WR.

---

## 4. Projeção de Portfólio (10 Minis, 6 Meses)

| Estratégia | Ativo | Trades | Net | MaxDD | PF |
| :--- | :--- | :--- | :--- | :--- | :--- |
| SM10 MTR | WIN | 48 | R$ 4.510 | R$ 2.855 | 1.64 |
| SM11 Wedge | WIN | 71 | R$ 8.605 | R$ 2.695 | 1.76 |
| **TOTAL Onda 4** | — | **119** | **R$ 13.115** | — | — |

**Retorno:** 9,4% sobre R$ 140k em 6 meses (~18,7% a.a.)
**Frequência:** ~20 trades/mês (volume adequado)

---

## 5. Comparativo com Ondas Anteriores

| Onda | Estratégias | Trades | Net (6m, 10 minis) | Retorno |
| :--- | :--- | :--- | :--- | :--- |
| Onda 1 | SM1, SM2, SM3, SM5 | 154 | R$ 16.348 | 11,7% |
| Onda 2 | SM6, SM7 | 77 | R$ 5.625 | 4,0% |
| Onda 3 | SM8, SM9 | 134 | R$ 25.492 | 18,2% |
| **Onda 4** | **SM10, SM11** | **119** | **R$ 13.115** | **9,4%** |
| **TOTAL ACUMULADO** | **9 estratégias** | **484** | **R$ 60.580** | **43,3%** |

---

## 6. Conclusões e Próximos Passos

1. **A SM11 Wedge é a instância com maior volume de trades do projeto:** 71 trades em 6 meses (~12/mês) com PF=1.76 — combina frequência e qualidade.
2. **315/972 combinações aprovadas na SM11** — o edge é extremamente robusto e estável, independente dos parâmetros. Isso é o melhor indicador de que a estratégia funciona de verdade.
3. **A SM10 MTR é seletiva mas eficaz:** 48 trades com PF=1.64 — captura reversões de tendência principal com precisão.
4. **WDO não funciona para reversão de tendência:** Nem SM10 nem SM11 encontraram edge no dólar. Isso confirma que o WDO é melhor para operações de range (SM8) e compressão (SM9).
5. **Portfólio acumulado (9 estratégias):** 484 trades em 6 meses (~81/mês), R$ 60.580 de resultado — **43,3% sobre R$ 140k.**

**Composição por ativo:**
- WIN: SM1, SM2, SM3, SM5, SM6, SM7, SM9, SM10, SM11 (9 instâncias)
- WDO: SM8, SM9 (2 instâncias)

**Recomendação:** O portfólio está altamente diversificado com 9 estratégias gerando 81 trades/mês. A validação OOS é o próximo passo natural antes de ir para conta real.
