# Etapa 8 — Resultados Completos do Backtest Integrado

## Configuração
- 21 instâncias (12 WIN + 9 WDO)
- PM + Gate de Regime ativo (confidence 0.3)
- 10 minis fixo para todas
- 6 meses representativos (Mai/2024, Ago/2024, Out/2024, Dez/2024, Fev/2025, Jul/2025)

## Métricas Globais
- Total de Trades: 763
- Wins: 265 | Losses: 498
- Win Rate: 34.7%
- **Profit Factor: 1.52**
- PnL Total: R$ 90.427,44
- Lucro Bruto: R$ 264.921,11
- Perda Bruta: R$ 174.493,67
- Média por Trade: R$ 118,52
- Max Drawdown: R$ 9.300,40
- Max Perdas Consecutivas: 16

## Por Ativo
- WIN: 527 trades, WR 34.5%, PF 1.44, PnL R$ 41.577
- WDO: 236 trades, WR 35.2%, PF 1.61, PnL R$ 48.850

## Análise Mensal (CRITÉRIO: 5/6 positivos)
- 2024-05: 109 trades, R$ 4.020 (POSITIVO)
- 2024-08: 137 trades, R$ 21.697 (POSITIVO)
- 2024-10: 134 trades, R$ 6.982 (POSITIVO)
- 2024-12: 127 trades, R$ 28.014 (POSITIVO)
- 2025-02: 125 trades, R$ 12.203 (POSITIVO)
- 2025-07: 131 trades, R$ 17.511 (POSITIVO)
- **6/6 MESES POSITIVOS**

## Análise Diária
- 126 dias operados
- 74 dias positivos (59%)
- 52 dias negativos (41%)
- Melhor dia: R$ 16.145,76
- Pior dia: R$ -3.892,00
- Média diária: R$ 717,68

## Por Instância (todas lucrativas)
| Instância | Trades | WR | PF | PnL |
|-----------|--------|----|----|-----|
| SM10_1_MTR_WIN | 38 | 28.9% | 1.19 | R$ 1.100 |
| SM11_1_WEDGE_WIN | 56 | 33.9% | 1.65 | R$ 6.975 |
| SM12_1_TFO_WDO | 13 | 46.2% | 1.19 | R$ 1.300 |
| SM12_1_TFO_WIN | 12 | 50.0% | 2.67 | R$ 4.132 |
| SM12_2_MC_WIN | 130 | 33.1% | 1.14 | R$ 3.015 |
| SM12_3_SC_WDO | 18 | 44.4% | 1.89 | R$ 6.680 |
| SM12_3_SC_WIN | 12 | 50.0% | 2.59 | R$ 3.700 |
| SM12_4_DL_WDO | 66 | 28.8% | 1.29 | R$ 7.666 |
| SM12_6_RO_WIN | 132 | 28.8% | 1.23 | R$ 6.472 |
| SM1_1_CLASSICA_TREND_WIN | 33 | 18.2% | 2.47 | R$ 1.701 |
| SM1_2_CLASSICA_TREND_WDO | 27 | 18.5% | 4.12 | R$ 6.542 |
| SM2_1_TDB_TREND_WIN | 9 | 55.6% | 1.96 | R$ 1.608 |
| SM2_2_TDB_TREND_WDO | 13 | 38.5% | 1.21 | R$ 1.955 |
| SM3_2_MOMENTUM_VOLTADINHA_WDO | 14 | 50.0% | 1.99 | R$ 5.014 |
| SM5_1_SEGUNDA_BARRA_WIN | 23 | 39.1% | 1.71 | R$ 5.992 |
| SM5_2_SEGUNDA_BARRA_WDO | 16 | 37.5% | 1.61 | R$ 4.546 |
| SM6_1_PULLBACK_TREND_WIN | 38 | 36.8% | 1.45 | R$ 2.880 |
| SM7_1_MOMENTUM_BREAKOUT_WIN | 21 | 42.9% | 1.51 | R$ 1.245 |
| SM8_1_RANGE_FADER_WDO | 38 | 36.8% | 2.18 | R$ 10.965 |
| SM9_1_BREAKOUT_MODE_WIN | 23 | 69.6% | 2.23 | R$ 2.756 |
| SM9_2_BREAKOUT_MODE_WDO | 31 | 41.9% | 1.62 | R$ 4.183 |

## Critérios de Aceite
- PF Global >= 1.30: **1.52 → APROVADO**
- 5/6 meses positivos: **6/6 → APROVADO**
- **VEREDICTO: APROVADO**
