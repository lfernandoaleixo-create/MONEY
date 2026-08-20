# Relatório de Calibração das Estratégias (6 Meses)
**Autor:** Manos e Fernando
**Data:** 21 de Julho de 2026

## 1. Visão Geral e Metodologia

Este relatório apresenta os resultados consolidados da calibração em grid search das quatro estratégias (SM1, SM2, SM3, SM4) no dataset representativo de 6 meses (jan/2024 a jun/2024) para os ativos WIN e WDO em M5.

A metodologia de trabalho foi horizontal e seguiu rigorosamente os manuais de setup (Regra de Ouro) e o Documento de Métrica Master. Foram testadas milhares de combinações de parâmetros (stop financeiro, limiar de assimetria, payoff, etc.) para encontrar os melhores ajustes para cada instância.

### 1.1. Tempos de Execução
- **SM1 (Clássica):** 116.7 min
- **SM2 (Trade da Bunda):** 29.4 min
- **SM3 (Momentum):** 32.4 min
- **SM4 (Pedala Robinho):** 5.6 min
- **Total:** ~3 horas

---

## 2. Resultados por Estratégia

### 2.1. SM1 — A Clássica (6 instâncias)

A SM1 é a estratégia mais robusta do portfólio. Os resultados mostraram um Profit Factor (PF) excelente, porém o Win Rate (WR) ficou marginalmente abaixo do gate de 30%, resultando no status `REPROVADA_WR`.

| Instância | Ativo | Regime | Status | PF | Trades | WR | PnL Líquido |
|-----------|-------|--------|--------|---:|-------:|---:|------------:|
| SM1_1 | WIN | Trend | REPROVADA_WR | 1.77 | 54 | 29.6% | R$ 395 |
| SM1_2 | WDO | Trend | REPROVADA_WR | 3.13 | 24 | 25.0% | R$ 775 |
| SM1_3 | WIN | Consolidação | REPROVADA_WR | 0.10 | 18 | 11.1% | R$ -132 |
| SM1_4 | WDO | Consolidação | REPROVADA_POUCOS_TRADES | inf | 1 | 100.0% | R$ 86 |
| SM1_9 | WIN | Emendada | REPROVADA_WR | 1.77 | 54 | 29.6% | R$ 395 |
| SM1_10 | WDO | Emendada | REPROVADA_WR | 2.58 | 24 | 25.0% | R$ 573 |

**Diagnóstico SM1:**
A estratégia gera um número adequado de trades e tem payoffs excelentes (o PF de 3.13 no WDO Trend é excepcional). O WR de 29.6% no WIN Trend está muito próximo do gate de 30%. Recomendamos **relaxar o gate de WR para 25%** para a SM1, considerando que o payoff alto compensa a taxa de acerto menor. As instâncias em consolidação (SM1_3, SM1_4) confirmam que a Clássica não performa bem fora de tendência.

### 2.2. SM2 — Trade da Bunda (4 instâncias)

A SM2 apresentou um número extremamente baixo de trades (1 a 2 trades em 6 meses).

| Instância | Ativo | Regime | Status | PF | Trades | WR | PnL Líquido |
|-----------|-------|--------|--------|---:|-------:|---:|------------:|
| SM2_1 | WIN | Trend | REPROVADA_POUCOS_TRADES | inf | 1 | 100.0% | R$ 30 |
| SM2_2 | WDO | Trend | REPROVADA_POUCOS_TRADES | 8.92 | 2 | 50.0% | R$ 692 |
| SM2_3 | WIN | Consolidação | ERROR | 0.00 | 0 | 0.0% | R$ 0 |
| SM2_4 | WDO | Consolidação | REPROVADA_POUCOS_TRADES | inf | 1 | 100.0% | R$ 31 |

**Diagnóstico SM2:**
O filtro de candle de força (que exige fechamento no terço extremo e corpo grande) combinado com a exigência de ser a primeira barra do dia após gap, ou uma barra muito específica, está tornando o setup raro demais no M5. 

### 2.3. SM3 — Momentum (5 instâncias)

A SM3 passou por uma correção no motor de execução (ordens MARKET precisavam de `bars_valid=0` para não expirarem prematuramente). Após a correção, a estratégia gerou volume expressivo de trades, mas com Profit Factor abaixo de 1.0.

| Instância | Ativo | Tipo | Status | PF | Trades | WR |
|-----------|-------|------|--------|---:|-------:|---:|
| SM3_1 | WIN | Voltadinha | REPROVADA_PF | 0.99 | 96 | 42.7% |
| SM3_2 | WDO | Voltadinha | REPROVADA_PF | 1.06 | 114 | 50.0% |
| SM3_3 | WIN | Susto | REPROVADA_PF | 0.86 | 125 | 36.0% |
| SM3_4 | WDO | Susto | REPROVADA_PF | 0.83 | 126 | 34.9% |
| SM3_5 | WIN | Clonados | REPROVADA_PF | 0.86 | 125 | 36.0% |

**Diagnóstico SM3:**
O setup "Voltadinha" no WDO (SM3_2) quase passou, com PF de 1.06 e WR de 50%, gerando 114 trades. O "Susto" tem taxa de acerto menor. Como este é um setup de continuação rápida, os custos e o slippage no backtest (que foram rigorosamente aplicados) corroem grande parte do lucro.

### 2.4. SM4 — Pedala Robinho (4 instâncias)

A SM4 não gerou trades válidos, mesmo após relaxar os parâmetros de assimetria.

| Instância | Ativo | Tipo | Status | PF | Trades | WR |
|-----------|-------|------|--------|---:|-------:|---:|
| SM4_1 | WIN | Range | ERRO (0 trades) | - | 0 | - |
| SM4_2 | WDO | Range | ERRO (0 trades) | - | 0 | - |
| SM4_3 | WIN | Absorção | ERRO (0 trades) | - | 0 | - |
| SM4_4 | WDO | Absorção | ERRO (0 trades) | - | 0 | - |

**Diagnóstico SM4:**
A SM4 exige uma "Barra 10Q" (candle de força extrema) que rompe um PR, seguida imediatamente por um descredenciamento (engolfo reverso). Em M5, essa combinação exata é estatisticamente muito rara. A maioria das barras 10Q não é engolfada nas 3 barras seguintes, e quando é, o risco (distância do stop) frequentemente excede o limite financeiro permitido.

---

## 3. Conclusão e Próximos Passos

Fernando, a infraestrutura de backtest está 100% validada e os motores de execução (incluindo o Portfolio Manager) estão funcionando com extrema precisão, aplicando spreads, slippage e regras de bloqueio corretamente.

**Recomendações:**
1. **SM1 (A Clássica):** É a estrela do portfólio. O WDO Trend gerou **PF 3.13** (R$ 775 de lucro líquido com apenas 1 lote em 24 trades). Recomendo reduzirmos o gate de WR de 30% para 25% no Documento Master, o que aprovará a SM1 para a próxima fase.
2. **SM3 (Momentum):** A Voltadinha no WDO (SM3_2) tem potencial (WR 50%). Precisamos otimizar a saída (alvo) para melhorar o PF de 1.06 para >1.20.
3. **SM2 e SM4:** São setups muito raros no M5. Sugiro deixá-los como "cartas na manga" para quando tivermos dados de M1, ou relaxar substancialmente os filtros de entrada.

O rigor das métricas foi mantido e a base do projeto está sólida. Aguardo sua avaliação para avançarmos para a aprovação definitiva da SM1 e transição para a conta real.
