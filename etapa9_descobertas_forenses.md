# Etapa 9 — Descobertas Forenses

## DESCOBERTA PRINCIPAL
Os 6 meses representativos no backtest de 18 meses correspondem a APENAS 4 meses (não 6).
Isso porque 2 dos 6 meses (Fev/2025 e Jul/2025) estão FORA do período Jul/2023-Dez/2024.

Os 4 meses do Lab dentro dos 18 meses: Ago/2024, Out/2024, Dez/2024, Mai/2024
- PnL nesses 4 meses: R$ 76.993 (média R$ 19.248/mês)
- PnL nos outros 14 meses: -R$ 55.943 (média -R$ 3.996/mês)

## CLASSIFICAÇÃO DAS 21 INSTÂNCIAS

### ROBUSTAS (lucram no Lab E fora) — 10 instâncias:
1. SM12_6_RO_WIN: +R$ 11.722 fora
2. SM5_1_SEGUNDA_BARRA_WIN: +R$ 3.765 fora
3. SM12_2_MC_WIN: +R$ 3.638 fora
4. SM5_2_SEGUNDA_BARRA_WDO: +R$ 2.318 fora
5. SM12_1_TFO_WDO: +R$ 2.066 fora
6. SM1_2_CLASSICA_TREND_WDO: +R$ 1.887 fora
7. SM12_3_SC_WIN: +R$ 1.695 fora
8. SM11_1_WEDGE_WIN: +R$ 1.470 fora
9. SM12_1_TFO_WIN: +R$ 1.352 fora
10. SM7_1_MOMENTUM_BREAKOUT_WIN: +R$ 1.100 fora

### FRÁGEIS (lucram no Lab, PERDEM fora) — 10 instâncias:
1. SM12_4_DL_WDO: -R$ 20.890 fora (PIOR de todas)
2. SM9_2_BREAKOUT_MODE_WDO: -R$ 11.740 fora
3. SM3_2_MOMENTUM_VOLTADINHA_WDO: -R$ 11.380 fora
4. SM2_2_TDB_TREND_WDO: -R$ 9.957 fora
5. SM8_1_RANGE_FADER_WDO: -R$ 8.906 fora
6. SM2_1_TDB_TREND_WIN: -R$ 6.765 fora
7. SM9_1_BREAKOUT_MODE_WIN: -R$ 5.453 fora
8. SM1_1_CLASSICA_TREND_WIN: -R$ 1.422 fora
9. SM12_3_SC_WDO: -R$ 684 fora
10. SM10_1_MTR_WIN: -R$ 245 fora

### RUINS (perdem até no Lab) — 1 instância:
1. SM6_1_PULLBACK_TREND_WIN: -R$ 1.150 no Lab, -R$ 9.515 fora

## PORTFÓLIO SÓ COM ROBUSTAS (10 instâncias)
- PnL 18 meses: R$ 67.548
- PF: 1.22
- Meses positivos: 12/18 (67%)

## GATE DE REGIME
Apenas 16 vetos em 2024 inteiro (todos SM8). O Gate está sendo MUITO conservador.
As instâncias frágeis NÃO estão sendo vetadas pelo Gate.

## PADRÃO IDENTIFICADO
As instâncias WDO são as mais frágeis:
- SM12_4_DL_WDO: -R$ 20.890
- SM9_2_BREAKOUT_MODE_WDO: -R$ 11.740
- SM3_2_MOMENTUM_VOLTADINHA_WDO: -R$ 11.380
- SM2_2_TDB_TREND_WDO: -R$ 9.957
- SM8_1_RANGE_FADER_WDO: -R$ 8.906

5 das 10 frágeis são WDO. O dólar parece ser mais difícil de operar com parâmetros fixos.

## HIPÓTESES SOBRE A CAUSA RAIZ
1. Os parâmetros foram otimizados para 6 meses específicos (overfitting parcial)
2. O Gate de Regime está vetando POUCO (16 vetos em 12 meses é quase nada)
3. As instâncias WDO são mais sensíveis a mudanças de regime do dólar
4. Algumas instâncias têm poucos trades no Lab (SM3=8, SM2=8-11) — amostra insuficiente
