# DESCOBERTA CRÍTICA — Etapa 9 Investigação Profunda

## Data: 2026-08-05

## A REVELAÇÃO

O classificador de regime mensal mostra que **TODOS os 18 meses são TENDÊNCIA ou TENDÊNCIA_FRACA no WIN**.
NENHUM mês é CONSOLIDAÇÃO no nível mensal.

### Distribuição de regimes (WIN):
- TENDENCIA: 15 meses (83%)
- TENDENCIA_FRACA: 3 meses (17%)
- CONSOLIDACAO: 0 meses (0%)

### O PROBLEMA REAL (dados chocantes):

Nos 15 meses de TENDÊNCIA:
- Instâncias TREND (que DEVERIAM lucrar): **R$ -8.369** (NEGATIVO!)
- Instâncias CONSOLIDATION (SM8): **R$ +7.286** (POSITIVO!)
- Instâncias BOTH: **R$ +12.427**

Nos 3 meses de TENDÊNCIA_FRACA:
- Instâncias TREND: **R$ +13.826** (POSITIVO!)
- Instâncias CONSOLIDATION: **R$ -568**
- Instâncias BOTH: **R$ +703**

## INTERPRETAÇÃO

1. **As instâncias de TENDÊNCIA perdem dinheiro em meses de TENDÊNCIA FORTE.**
   Isso é contra-intuitivo mas faz sentido: em tendência forte, o mercado faz
   movimentos grandes e rápidos, os stops são acionados antes do alvo, e as
   reversões intraday são violentas.

2. **As instâncias de TENDÊNCIA só lucram em TENDÊNCIA FRACA.**
   Quando o mercado tem direcionalidade moderada (não esticado), os pullbacks
   são mais previsíveis e os alvos são atingidos.

3. **A SM8 (Range Fader / CONSOLIDATION) lucra em TENDÊNCIA!**
   Isso parece absurdo mas faz sentido no intraday: em dias de tendência forte,
   há momentos de exaustão e reversão intraday que a SM8 captura.

4. **O Gate de Regime está INVERTIDO!**
   Ele deveria vetar instâncias de TREND em consolidação, mas:
   - O mercado NUNCA é consolidação no nível mensal
   - As instâncias de TREND perdem em TENDÊNCIA FORTE (não em consolidação)
   - A SM8 (consolidation) LUCRA em tendência

## A CAUSA RAIZ DO PROBLEMA

O problema NÃO é overfitting. O problema é que:

1. **O regime MENSAL ≠ regime INTRADAY.** Um mês pode ser de tendência no diário
   mas ter muitos dias de consolidação intraday. O classificador opera no M5
   (intraday) mas a análise mensal não captura isso.

2. **As instâncias que perdem (SM12_4_DL, SM3_2, SM6_1, SM2) perdem porque
   seus PARÂMETROS (stop, alvo, filtros) não são robustos o suficiente para
   sobreviver a 18 meses de mercado variado.** Elas foram calibradas para
   funcionar em condições específicas dos 6 meses do Lab.

3. **O Gate de Regime no M5 (barra a barra) está correto em conceito mas
   insuficiente em alcance.** Ele só veta quando o M5 está em consolidação
   confirmada (1.4% do tempo). Nos outros 98.6%, tudo passa.

## INSTÂNCIAS QUE PERDEM NOS 18 MESES (Bottom 5):
- SM12_4_DL_WDO: -R$ 15.224 (177 trades, WR 27%) — TREND tag
- SM3_2_MOMENTUM_VOLTADINHA_WDO: -R$ 12.446 (42 trades, WR 24%) — TREND tag
- SM6_1_PULLBACK_TREND_WIN: -R$ 10.650 (152 trades, WR 20%) — TREND tag
- SM2_2_TDB_TREND_WDO: -R$ 8.597 (36 trades, WR 28%) — TREND tag
- SM2_1_TDB_TREND_WIN: -R$ 6.445 (39 trades, WR 26%) — TREND tag

## INSTÂNCIAS QUE LUCRAM SEMPRE (Top 5):
- SM12_6_RO_WIN: +R$ 17.577 (487 trades, WR 26%) — TREND tag
- SM5_1_SEGUNDA_BARRA_WIN: +R$ 13.167 (46 trades, WR 46%) — TREND tag
- SM12_2_MC_WIN: +R$ 10.782 (512 trades, WR 33%) — BOTH tag
- SM5_2_SEGUNDA_BARRA_WDO: +R$ 8.335 (34 trades, WR 53%) — TREND tag
- SM12_3_SC_WDO: +R$ 8.106 (56 trades, WR 32%) — TREND tag

## O QUE DIFERENCIA AS QUE FUNCIONAM DAS QUE NÃO FUNCIONAM?

Instâncias robustas: SM12_6_RO (487 trades, WR 26%), SM5 (46 trades, WR 46%), SM12_2_MC (512 trades)
Instâncias frágeis: SM6_1 (152 trades, WR 20%), SM12_4_DL (177 trades, WR 27%), SM3_2 (42 trades, WR 24%)

A diferença NÃO é o tipo de setup. É a QUALIDADE do filtro de entrada:
- SM5 tem WR 46-53% → filtro muito seletivo (poucos trades mas precisos)
- SM12_6_RO e SM12_2_MC têm muitos trades mas edge consistente
- SM6_1 tem WR 20% → filtro péssimo (entra em tudo e perde na maioria)
- SM3_2 tem WR 24% → filtro fraco

## PRÓXIMO PASSO

O problema não é o Gate de Regime (ele é útil mas marginal).
O problema é que **5 instâncias têm parâmetros fracos que não sobrevivem fora do Lab.**

Opções:
1. REMOVER as 5 instâncias frágeis (SM12_4_DL, SM3_2, SM6_1, SM2_1, SM2_2)
2. RECALIBRAR essas 5 usando os 18 meses como base
3. Adicionar um FILTRO DE QUALIDADE no PM que desliga instâncias com WR < 25% rolling
