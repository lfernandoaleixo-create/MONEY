# Descobertas: Análise WIN vs WDO — Dinâmicas Distintas

## Dados Analisados
- WIN: 36.750 janelas de 10 barras em 375 dias
- WDO: 36.750 janelas de 10 barras em 375 dias
- Período: Jul/2023 a Dez/2024

## Diferenças Chave WIN vs WDO

| Métrica | WIN | WDO | Diferença |
|:---|:---|:---|:---|
| Amplitude (ATR) | 3.079 | 3.047 | -1.1% |
| Overlap % | 0.807 | 0.837 | **+3.6%** |
| Slope (abs) | 1.127 | 1.095 | -2.9% |
| Trend Bar % | 0.366 | 0.351 | -3.9% |
| Consecutividade | 0.439 | 0.416 | -5.2% |
| Trend Structure | 0.611 | 0.562 | **-8.0%** |

**Conclusão:** WDO é mais lateral (overlap 3.6% maior, trend structure 8% menor).

## Comportamento por Hora (WIN)

| Hora | Amplitude | Overlap | Slope | TrendBar% | Consec |
|:---|:---|:---|:---|:---|:---|
| 9h | 3.686 | 0.797 | 1.335 | 0.382 | 0.45 |
| 10h | 3.271 | 0.802 | 1.250 | 0.370 | 0.44 |
| 11h | 3.093 | 0.813 | 1.138 | 0.362 | 0.45 |
| 12h | 3.069 | 0.819 | 1.119 | 0.356 | 0.41 |
| 13h | 2.942 | 0.836 | 1.047 | 0.358 | 0.42 |
| 14h | 3.017 | 0.838 | 1.105 | 0.355 | 0.43 |
| 15h | 3.065 | 0.849 | 1.062 | 0.353 | 0.43 |
| 16h | 2.944 | 0.868 | 0.993 | 0.334 | 0.36 |
| 17h | 2.867 | 0.874 | 1.004 | 0.318 | 0.38 |

**Conclusão:** Primeira hora é mais direcional (slope 1.335 vs 0.993 às 16h). Final do dia é mais lateral (overlap 0.874 vs 0.797 às 9h).

## Transições Intraday (WIN, janela 5 barras)

Top transições:
1. TENDENCIA_MODERADA → TRANSICAO (3.528x)
2. TRANSICAO → TENDENCIA_MODERADA (3.171x)
3. TRANSICAO → TIGHT_TR (3.134x)
4. TIGHT_TR → TRANSICAO (2.673x)
5. TENDENCIA_FORTE → TENDENCIA_MODERADA (1.130x)

**Conclusão:** O mercado alterna CONSTANTEMENTE entre estados. A duração média em cada estado é de apenas 1-2 barras (5-10 min). Isso confirma que janela de 20 barras é LONGA DEMAIS.

## Transições Intraday (WDO, janela 5 barras)

Diferenças vs WIN:
- WDO tem mais transições TIGHT_TR → CONSOLIDACAO (359x) e CONSOLIDACAO → TIGHT_TR (322x)
- WDO tem mais CONSOLIDACAO no geral (520 transições para vs 0 no WIN)
- WDO tem MENOS spikes (menos transições SPIKE → TENDENCIA_FORTE)

## Implicações para o Classificador V3

1. **Janela de 5 barras (25 min)** é a janela ideal para capturar o estado atual
2. **Janela de 15 barras (75 min)** serve como contexto/confirmação
3. **Thresholds SEPARADOS** para WIN e WDO são obrigatórios
4. **TRANSIÇÃO é um estado legítimo** (não é "default bucket")
5. **7 estados** em vez de 6: SPIKE, TENDENCIA_FORTE, PULLBACK, TIGHT_TR, CONSOLIDACAO, BROAD_TR, TRANSICAO
6. **A hora do dia importa** — os thresholds podem ser ajustados por período
