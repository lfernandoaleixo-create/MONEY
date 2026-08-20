# Etapa 6 — Descoberta: Supressão de Trades pelo PM

## Dados Críticos

- Total trades individuais (sem PM): **975**
- Total trades no portfólio (com PM): **771**
- Trades suprimidos: **204 (20,9%)**
- PnL soma individual: **R$ 133.029,58**
- PnL portfólio integrado: **R$ 88.028,56**
- Diferença: **R$ -45.001,02**

## Instâncias Mais Afetadas

| Instância | Ind. | Port. | Suprimidos | %Suprim | ΔPnL |
|-----------|------|-------|------------|---------|------|
| SM12_1_TFO_WIN | 21 | 4 | 17 | 81% | -R$ 6.082 |
| SM12_1_TFO_WDO | 15 | 4 | 11 | 73% | -R$ 4.836 |
| SM12_2_MC_WIN | 193 | 128 | 65 | 34% | -R$ 8.090 |
| SM12_6_RO_WIN | 158 | 131 | 27 | 17% | -R$ 6.012 |
| SM12_4_DL_WDO | 74 | 66 | 8 | 11% | -R$ 7.008 |
| SM12_3_SC_WDO | 21 | 18 | 3 | 14% | -R$ 5.416 |

## Interpretação

A supressão é **ESPERADA e CORRETA**. O PM limita a 1 posição WIN + 1 WDO simultânea. Quando múltiplas instâncias dão sinal na mesma barra, apenas 1 é aprovada.

**MAS**: A soma individual (R$ 133k) é TEÓRICA — assume que todas as instâncias operam independentemente, o que na prática é impossível (capital limitado, margem limitada, risco acumulado).

O PM está fazendo exatamente o que deve: proteger contra exposição excessiva. O custo de R$ 45k é o preço da gestão de risco.

## Instâncias SEM supressão (100% executadas)
- SM2_2_TDB_TREND_WDO: 13 trades
- SM9_2_BREAKOUT_MODE_WDO: 30 trades

## Instâncias com supressão mínima (<10%)
- SM1_1_CLASSICA_TREND_WIN: 5,7%
- SM1_2_CLASSICA_TREND_WDO: 6,9%
- SM3_2_MOMENTUM_VOLTADINHA_WDO: 6,7%
- SM5_1_SEGUNDA_BARRA_WIN: 7,9%
- SM5_2_SEGUNDA_BARRA_WDO: 6,9%
- SM8_1_RANGE_FADER_WDO: 4,4%

Estas são as instâncias "principais" (SM1-SM5, SM8) que têm prioridade no PM e quase nunca são bloqueadas.
