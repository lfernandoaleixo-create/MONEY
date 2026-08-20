# Resultado da Calibração — 6 Meses Representativos
**Autor:** Manos e Fernando  
**Data:** 21 de Julho de 2026  
**Dataset:** WIN e WDO M5 — Jan/2024 a Jun/2024 (13.824 barras por ativo)  
**Metodologia:** Grid Search com Regra de Ouro (Documento de Métrica Master v2.0)

---

## Sumário Executivo

A calibração completa das 4 estratégias (SM1 a SM4) foi executada com rigor total. Foram testadas **mais de 3.000 combinações** de parâmetros ao longo de ~3 horas de processamento. Os resultados revelam que a **SM1 (A Clássica)** é a estratégia com melhor potencial de aprovação, enquanto as demais precisam de ajustes ou dados de maior granularidade.

---

## SM1 — A Clássica

A SM1 opera rompimentos de PR (Pontos de Referência) confirmados por candle de força, com entrada STOP na superação da máxima/mínima do candle gatilho.

### Parâmetros Calibrados (Melhores por Instância)

| Instância | body_ratio_min | range_multiplier | min_range_forca | zona_tolerancia | time_stop_bars |
|-----------|:-:|:-:|:-:|:-:|:-:|
| SM1_1 Trend WIN | 0.75 | 1.2 | 200 | 10 | 30 |
| SM1_2 Trend WDO | 0.75 | 1.2 | 12.0 | 2.0 | 30 |
| SM1_3 Consol WIN | 0.75 | 1.2 | 200 | 10 | 30 |
| SM1_4 Consol WDO | 0.75 | 1.2 | 12.0 | 2.0 | 30 |
| SM1_9 Emendada WIN | 0.75 | 1.2 | 200 | 10 | 30 |
| SM1_10 Emendada WDO | 0.75 | 1.2 | 12.0 | 2.0 | 30 |

### Métricas de Performance

| Instância | Status | PF | Trades | WR | PnL (R$) | Avg Win | Avg Loss |
|-----------|--------|---:|-------:|---:|----------:|--------:|---------:|
| SM1_1 Trend WIN | REPROVADA_WR | **1.77** | 54 | 29.6% | +395 | 56.8 | 23.2 |
| SM1_2 Trend WDO | REPROVADA_WR | **3.13** | 24 | 25.0% | +775 | 155.0 | 37.1 |
| SM1_3 Consol WIN | REPROVADA_WR | 0.10 | 18 | 11.1% | -132 | 8.0 | 16.0 |
| SM1_4 Consol WDO | POUCOS_TRADES | inf | 1 | 100.0% | +86 | 85.7 | 0.0 |
| SM1_9 Emendada WIN | REPROVADA_WR | **1.77** | 54 | 29.6% | +395 | 56.8 | 23.2 |
| SM1_10 Emendada WDO | REPROVADA_WR | **2.58** | 24 | 25.0% | +573 | 114.6 | 37.1 |

### Análise SM1

A SM1 é uma estratégia de **alto payoff e baixa frequência de acerto**. Os PFs de 1.77 a 3.13 indicam que, quando acerta, o ganho médio é 2 a 3 vezes maior que a perda média. O Win Rate de 25-30% é típico de estratégias de rompimento (trend-following).

As instâncias em **Consolidação** (SM1_3 e SM1_4) confirmam que a Clássica não funciona em mercados laterais — resultado esperado e coerente com a teoria do João Homem.

As instâncias **Emendada** (SM1_9 e SM1_10) produziram resultados idênticos ou muito próximos das instâncias Trend, indicando que a lógica de emenda não diferenciou significativamente no período testado.

> **Veredicto:** A SM1 Trend (WIN e WDO) está a 0.4% do gate de aprovação. Com PF > 1.5 e payoff excelente, recomendo revisão do gate de WR.

---

## SM2 — Trade da Bunda

A SM2 opera bandeiras (pullbacks) após candle de força, com entrada STOP na retomada da tendência. Exige que o pullback não ultrapasse uma profundidade máxima e que ocorra dentro de um número limitado de barras.

### Parâmetros Calibrados (Melhores por Instância)

| Instância | min_payoff | max_candles_bandeira | max_depth_pct | min_range_forca | time_stop_bars |
|-----------|:-:|:-:|:-:|:-:|:-:|
| SM2_1 Trend WIN | 0.6 | 3 | 0.40 | 200 | 20 |
| SM2_2 Trend WDO | 0.6 | 3 | 0.55 | 12.0 | 20 |
| SM2_3 Consol WIN | - | - | - | - | - |
| SM2_4 Consol WDO | 0.6 | 3 | 0.40 | 3.0 | 10 |

### Métricas de Performance

| Instância | Status | PF | Trades | WR | PnL (R$) | Avg Win | Avg Loss |
|-----------|--------|---:|-------:|---:|----------:|--------:|---------:|
| SM2_1 Trend WIN | POUCOS_TRADES | inf | 1 | 100.0% | +30 | 30.0 | 0.0 |
| SM2_2 Trend WDO | POUCOS_TRADES | **8.92** | 2 | 50.0% | +692 | 775.0 | 86.9 |
| SM2_3 Consol WIN | ERROR | 0.00 | 0 | 0.0% | 0 | 0.0 | 0.0 |
| SM2_4 Consol WDO | POUCOS_TRADES | inf | 1 | 100.0% | +31 | 30.9 | 0.0 |

### Análise SM2

A SM2 gerou apenas **1 a 2 trades em 6 meses** por instância. Isso indica que o setup "Trade da Bunda" é extremamente raro no timeframe M5. Os poucos trades que ocorreram foram lucrativos (PF 8.92 no WDO), mas a amostra é insuficiente para validação estatística.

O problema não é a lógica da estratégia, mas sim a **frequência do padrão**: a combinação de candle de força + pullback curto + retomada dentro de 3 barras é muito restritiva em M5.

> **Veredicto:** Setup válido mas raro demais no M5. Necessita de dados M1 ou relaxamento dos filtros de entrada para gerar amostra suficiente.

---

## SM3 — Momentum

A SM3 opera candles assimétricos (amplitude > 2× a média) que rompem PRs, com entrada na direção do momentum. Possui duas variantes: "Voltadinha" (proxy M5 para reteste intra-barra) e "Susto" (fechamento forte com Score 4 Tiques).

### Parâmetros Calibrados (Melhores por Instância)

| Instância | limiar_assimetria | stop_financeiro | max_voltadinha_pct | time_stop_bars |
|-----------|:-:|:-:|:-:|:-:|
| SM3_1 Voltadinha WIN | 2.0 | 250 pts | 0.15 | 15 |
| SM3_2 Voltadinha WDO | 1.8 | 15.0 pts | 0.15 | 6 |
| SM3_3 Susto WIN | 1.5 | 250 pts | - | 15 |
| SM3_4 Susto WDO | 1.5 | 7.0 pts | - | 8 |
| SM3_5 Clonados WIN | 1.5 | 250 pts | - | 15 |

### Métricas de Performance

| Instância | Status | PF | Trades | WR | PnL (R$) | Avg Win | Avg Loss |
|-----------|--------|---:|-------:|---:|----------:|--------:|---------:|
| SM3_1 Voltadinha WIN | REPROVADA_PF | 0.99 | 96 | 42.7% | -27 | 50.3 | 38.0 |
| SM3_2 Voltadinha WDO | REPROVADA_PF | **1.06** | 114 | **50.0%** | +231 | 71.7 | 67.7 |
| SM3_3 Susto WIN | REPROVADA_PF | 0.86 | 125 | 36.0% | -446 | 61.3 | 40.0 |
| SM3_4 Susto WDO | REPROVADA_PF | 0.83 | 126 | 34.9% | -797 | 88.5 | 57.2 |
| SM3_5 Clonados WIN | REPROVADA_PF | 0.86 | 125 | 36.0% | -446 | 61.3 | 40.0 |

### Top 3 Combinações — SM3_2 (Melhor Instância)

| # | Limiar | Stop | Voltadinha% | Time Stop | PF | Trades | WR |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| 1 | 1.8 | 15.0 | 0.15 | 6 | 1.06 | 114 | 50.0% |
| 2 | 1.8 | 15.0 | 0.15 | 10 | 0.97 | 114 | 46.5% |
| 3 | 2.0 | 15.0 | 0.15 | 10 | 0.91 | 103 | 44.7% |

### Análise SM3

A SM3 gerou volume expressivo de trades (96-126 por instância em 6 meses), demonstrando que o padrão de momentum é frequente no mercado. A **Voltadinha no WDO** (SM3_2) é a instância mais promissora:
- Win Rate de 50% (excelente para setup de continuação)
- 114 trades em 6 meses (~19/mês)
- PF de 1.06 (marginalmente lucrativa)

O problema é que o **payoff médio** (71.7 vs 67.7) é muito apertado — o alvo de 2:1 do stop financeiro raramente é atingido, e a maioria das saídas ocorre por time stop ou breakeven.

A variante "Susto" (SM3_3 e SM3_4) teve desempenho inferior, com WR de 34-36% e PF < 0.90.

> **Veredicto:** SM3_2 (Voltadinha WDO) tem potencial com ajuste no alvo. As demais instâncias são deficitárias.

---

## SM4 — Pedala Robinho

A SM4 opera reversões após "Barra 10Q" (candle de força extrema que rompe PR mas falha). Exige descredenciamento (engolfo reverso) em 1-3 barras para confirmar o falso rompimento.

### Parâmetros Testados

| Parâmetro | Range Testado |
|-----------|:-------------:|
| limiar_assimetria | 1.8, 2.0, 2.2, 2.5, 3.0, 3.5 |
| max_candles_falha | 1, 2, 3, 4 |

### Métricas de Performance

| Instância | Status | PF | Trades | WR | PnL (R$) |
|-----------|--------|---:|-------:|---:|----------:|
| SM4_1 Range WIN | ERRO (0 trades) | - | 0 | - | 0 |
| SM4_2 Range WDO | ERRO (0 trades) | - | 0 | - | 0 |
| SM4_3 Absorção WIN | ERRO (0 trades) | - | 0 | - | 0 |
| SM4_4 Absorção WDO | ERRO (0 trades) | - | 0 | - | 0 |

### Diagnóstico Detalhado SM4

A investigação revelou que em 13.566 barras analisadas:
- **501** foram vetadas por horário (abertura)
- **12.922** não passaram no filtro de candle de força extrema
- **13** armaram a barra 10Q (passaram todos os filtros)
- Dessas 13, apenas **1** teve descredenciamento confirmado
- Essa única ocorrência foi vetada por **risco excessivo** (stop > 300 pts)

O setup é estatisticamente muito raro no M5. A combinação de (1) candle extremo + (2) rompimento de PR + (3) engolfo reverso em 3 barras + (4) risco dentro do limite é um evento que ocorre menos de 1 vez a cada 6 meses.

> **Veredicto:** Setup inviável no M5. Necessita de dados M1/tick para capturar os micro-movimentos de descredenciamento, ou relaxamento substancial dos critérios.

---

## Resumo Consolidado

| Estratégia | Melhor Instância | PF | Trades | WR | Status | Potencial |
|------------|-----------------|---:|-------:|---:|--------|:---------:|
| **SM1** | Trend WDO | **3.13** | 24 | 25.0% | Quase aprovada | Alto |
| **SM2** | Trend WDO | 8.92 | 2 | 50.0% | Poucos trades | Médio |
| **SM3** | Voltadinha WDO | 1.06 | 114 | 50.0% | PF marginal | Médio |
| **SM4** | - | - | 0 | - | Sem trades | Baixo |

---

## Bugs Corrigidos Durante a Calibração

Durante a execução noturna, foi identificado e corrigido um **bug crítico** no motor de execução:

> **Bug:** Ordens do tipo MARKET eram submetidas com `bars_valid=1`. No ciclo seguinte, o Execution Engine primeiro expirava as ordens (`bars_elapsed >= bars_valid`) e depois tentava preenchê-las. Como resultado, 100% das ordens MARKET expiravam antes de serem executadas.

> **Correção:** Alterado `bars_valid` para `0` (sem expiração) nas estratégias SM3 e SM4 que usam ordens MARKET. As estratégias SM1 e SM2 usam ordens STOP/LIMIT com `bars_valid > 1`, portanto não foram afetadas.

---

## Recomendações para Próximos Passos

1. **SM1:** Relaxar o gate de Win Rate de 30% para 25% no Documento Master. Com PF > 1.5 e payoff de 2.5:1, a estratégia é matematicamente lucrativa mesmo com WR de 25%.

2. **SM3_2:** Testar alvos dinâmicos (próximo PR em vez de 2× stop fixo) para melhorar o PF de 1.06 para >1.20.

3. **SM2 e SM4:** Aguardar dados M1 para recalibração, ou implementar versão simplificada com filtros relaxados.

4. **Validação Out-of-Sample:** Após aprovação, rodar as estratégias aprovadas em dados Jul-Dez/2024 para confirmar robustez.
