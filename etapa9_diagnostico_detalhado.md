# Diagnóstico Individual de Instâncias — Resultados Completos
**Autor:** Manos e Fernando
**Data:** 05 de Agosto de 2026

## Resumo Executivo

| Classificação | Qtd | Instâncias |
|---|---|---|
| PROBLEMA INTERNO (perde em todos os estados) | 3 | SM2_1_WIN, SM2_2_WDO, SM3_2_WDO |
| PROBLEMA DE CONTEXTO (ganha em alguns, perde em outros) | 16 | SM1_1, SM1_2, SM6_1, SM7_1, SM8_1, SM9_1, SM9_2, SM10_1, SM11_1, SM12_1_WIN, SM12_1_WDO, SM12_2, SM12_3_WIN, SM12_3_WDO, SM12_4, SM12_6 |
| SAUDÁVEL (ganha em todos os estados) | 2 | SM5_1_WIN, SM12_1_TFO_WDO |

## Instâncias com PROBLEMA INTERNO (Prioridade Máxima)

Estas instâncias perdem dinheiro independentemente do contexto de mercado. O problema está na lógica interna (stop, alvo, filtro de entrada).

### SM2_1_TDB_TREND_WIN (Trade da Bunda - WIN)
- **Trades:** 39 | **PnL:** -R$ 6.445 | **WR:** 25.6% | **RR:** 1.21 | **PF:** 0.416
- Perde em TIGHT_CHANNEL (-R$ 2.453, WR 12%), BROAD_CHANNEL (-R$ 1.755, WR 25%), PULLBACK (-R$ 1.600, WR 33%)
- Único estado positivo: BROAD_TR (+R$ 200, WR 50%) — mas com apenas 2 trades
- **Diagnóstico:** O RR de 1.21 é baixíssimo para um WR de 25%. O stop está muito largo ou o alvo muito curto. A estratégia precisa de RR >= 2.5 para funcionar com esse WR.

### SM2_2_TDB_TREND_WDO (Trade da Bunda - WDO)
- **Trades:** 36 | **PnL:** -R$ 8.597 | **WR:** 27.8% | **RR:** 1.63 | **PF:** 0.626
- Perde em TIGHT_CHANNEL (-R$ 7.014, WR 18%), TRANSIÇÃO (-R$ 1.604, WR 22%)
- Positivo apenas em BROAD_TR (+R$ 6.944, WR 33%)
- **Diagnóstico:** Mesmo problema do WIN. O Trade da Bunda está sendo acionado em contextos de tendência (TIGHT_CHANNEL) onde ele é trucidado. Além disso, o RR de 1.63 não compensa o WR de 27.8%.

### SM3_2_MOMENTUM_VOLTADINHA_WDO (Momentum Voltadinha - WDO)
- **Trades:** 42 | **PnL:** -R$ 12.446 | **WR:** 23.8% | **RR:** 1.63 | **PF:** 0.510
- Perde em BROAD_CHANNEL (-R$ 6.450, WR 15%), PULLBACK (-R$ 3.472, WR 25%), TRANSIÇÃO (-R$ 2.700, WR 25%)
- Positivo apenas em SPIKE (+R$ 1.176, WR 100%) — mas com 1 trade
- **Diagnóstico:** PF de 0.51 é desastroso. O RR de 1.63 com WR de 23.8% é matematicamente impossível de ser lucrativo. A instância precisa de revisão completa de stop/alvo.

## Instâncias com PROBLEMA DE CONTEXTO (Matriz Resolve)

Estas instâncias são lucrativas em certos estados e perdem em outros. A Matriz de Permissão do Brooks resolve o problema sem precisar mexer na lógica interna.

### SM12_4_DL_WDO (Pior por PnL absoluto: -R$ 16.696)
- **Trades:** 180 | **WR:** 26.1% | **RR:** 2.21 | **PF:** 0.781
- Ganha em SPIKE (+R$ 7.420, WR 40%) e TIGHT_CHANNEL (+R$ 1.098, WR 30%)
- Perde em BROAD_TR (-R$ 13.578, WR 5%) e BROAD_CHANNEL (-R$ 5.440, WR 24%)
- **Solução:** Vetar em BROAD_TR e BROAD_CHANNEL. Manter em SPIKE e TIGHT_CHANNEL.

### SM6_1_PULLBACK_TREND_WIN (-R$ 10.870)
- **Trades:** 152 | **WR:** 19.7% | **RR:** 2.55 | **PF:** 0.626
- Ganha em SPIKE (+R$ 1.370, WR 25%)
- Perde em BROAD_CHANNEL (-R$ 5.055, WR 10%), TIGHT_CHANNEL (-R$ 3.655, WR 17%), PULLBACK (-R$ 2.100, WR 22%)
- **Nota:** WR de 19.7% é muito baixo mesmo com RR de 2.55. Pode ter problema misto (contexto + interno).

### SM9_1_BREAKOUT_MODE_WIN (-R$ 5.543)
- **Trades:** 85 | **WR:** 50.6% | **RR:** 0.65 | **PF:** 0.669
- Ganha em PULLBACK (+R$ 1.640, WR 74%) e SPIKE (+R$ 1.325, WR 100%)
- Perde em TIGHT_CHANNEL (-R$ 2.933, WR 48%) e BROAD_CHANNEL (-R$ 2.040, WR 44%)
- **Nota:** WR de 50.6% mas RR de 0.65! Ganha muitas vezes mas ganha pouco e perde muito. Alvo curto demais ou stop largo demais.

## Instâncias SAUDÁVEIS (Referência)

### SM5_1_SEGUNDA_BARRA_WIN (Melhor instância: +R$ 17.991)
- **Trades:** 58 | **WR:** 53.4% | **RR:** 1.76 | **PF:** 2.024
- Ganha em TODOS os estados com amostra relevante
- SPIKE (+R$ 1.595, WR 67%), TIGHT_CHANNEL (+R$ 5.805, WR 50%), PULLBACK (+R$ 276, WR 57%), BROAD_TR (+R$ 1.882, WR 57%), TRANSIÇÃO (+R$ 3.370, WR 48%)
- **Esta é a referência de como uma instância saudável se comporta.**

### SM12_1_TFO_WDO (+R$ 2.466)
- **Trades:** 16 | **WR:** 43.8% | **RR:** 1.76 | **PF:** 1.370
- Amostra pequena mas consistente

## Análise Cruzada: O que os Dados Revelam

### Padrão 1: RR insuficiente para o WR
| Instância | WR | RR | Mínimo RR necessário | Status |
|---|---|---|---|---|
| SM2_1_WIN | 25.6% | 1.21 | 2.93 | CRÍTICO |
| SM2_2_WDO | 27.8% | 1.63 | 2.60 | CRÍTICO |
| SM3_2_WDO | 23.8% | 1.63 | 3.20 | CRÍTICO |
| SM9_1_WIN | 50.6% | 0.65 | 0.98 | CRÍTICO |
| SM6_1_WIN | 19.7% | 2.55 | 4.07 | CRÍTICO |

*Fórmula: RR mínimo = (1 - WR) / WR para breakeven*

### Padrão 2: Instâncias que BRILHAM em SPIKE
Quase todas as instâncias são lucrativas em SPIKE. Isso confirma que o setup funciona — o problema é operar fora do contexto ideal.

### Padrão 3: BROAD_TR é o cemitério
SM12_4_WDO perde R$ 13.578 em BROAD_TR (WR 5%!). Operar rompimento em lateralização ampla é suicídio.
