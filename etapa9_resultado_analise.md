# Etapa 9 — Resultado REPROVADO — Análise Necessária

## Resultado Global (Jul/2023 a Dez/2024 — 18 meses)
- Trades: 2.557
- PF: 1.04 (REPROVADO — meta era >= 1.30)
- PnL: R$ 21.050 (muito abaixo dos R$ 120k dos 6 meses representativos)
- DD Max: R$ 42.483 (201% do lucro — catastrófico)
- Meses positivos: 8/18 (44% — meta era >= 60%)
- Retorno/Risco: 0.5x

## Resultado por Período
### 2023 (Jul-Dez): NEGATIVO
- PF: 0.95 | PnL: -R$ 9.648 | 3/6 meses positivos
- 830 trades

### 2024 (Jan-Dez): FRACO
- PF: 1.08 | PnL: R$ 30.698 | 5/12 meses positivos
- 1.727 trades

## Comparação com Laboratório (6 meses representativos)
- Laboratório: PF 1.62, R$ 120.257, 6/6 meses positivos
- IS 18 meses: PF 1.04, R$ 21.050, 8/18 meses positivos

## DIAGNÓSTICO PRELIMINAR
A diferença é BRUTAL. Os 6 meses representativos (Mai/2024, Ago/2024, Out/2024, Dez/2024, Fev/2025, Jul/2025) eram os MELHORES meses. Quando expandimos para 18 meses completos, o Cérebro mostra que:

1. **Overfitting confirmado?** As strategies foram calibradas nos 6 meses representativos. Nos outros 12 meses, elas perdem dinheiro.
2. **Instâncias problemáticas:**
   - SM6_1_PULLBACK_TREND_WIN: -R$ 10.665 (153 trades, WR 20%)
   - SM3_2_MOMENTUM_VOLTADINHA_WDO: -R$ 11.372 (41 trades, WR 24%)
   - SM12_4_DL_WDO: -R$ 15.298 (178 trades, WR 26%)
   - SM2_2_TDB_TREND_WDO: -R$ 8.597 (36 trades, WR 28%)
   - SM2_1_TDB_TREND_WIN: -R$ 5.655 (41 trades, WR 29%)
   - SM9_2_BREAKOUT_MODE_WDO: -R$ 8.039 (15 trades, WR 13%)

3. **Instâncias que funcionam em qualquer período:**
   - SM12_6_RO_WIN: +R$ 18.777 (483 trades)
   - SM12_2_MC_WIN: +R$ 9.880 (511 trades)
   - SM8_1_RANGE_FADER_WDO: +R$ 7.315 (95 trades)

## PRÓXIMOS PASSOS
- Investigar se o problema é overfitting ou se os parâmetros precisam de ajuste
- Verificar se os 6 meses representativos realmente representam o mercado
- Considerar remover instâncias que perdem em 18 meses
- Recalibrar com dados mais amplos
