# Dados da Matriz de Permissão Brooks V4 — Referência para Codificação

## Classificador V4 — Critérios (baseados na EMA20)

### Estados:
1. SPIKE: soma corpos 5 barras >= 65% range total, rompe S/R
2. TIGHT_CHANNEL: 10+ barras de um lado da EMA20, pullbacks rasos
3. PULLBACK: retração 30-70% da perna anterior, contexto de tendência
4. BROAD_CHANNEL: cruza EMA20 frequentemente, pullbacks profundos
5. BROAD_TR: range > 2.5 ATR, swings claros, sem direção
6. TTR: EMA flat (slope < 0.1 ATR), overlap > 60% em 5 barras, corpos pequenos (<40% range)
7. EXAUSTÃO: barra gigante (>3 ATR) no final de tendência longa (20+ barras)

### Thresholds separados WIN vs WDO:
- WIN: min_range_forca=150pts, tick=5
- WDO: min_range_forca=7pts, tick=0.5

## Distribuição V4 Validada:
- TIGHT_CHANNEL: WIN 22.5%, WDO 19.7%
- BROAD_CHANNEL: WIN 20.7%, WDO 19.8%
- PULLBACK: WIN 13.6%, WDO 15.1%
- BROAD_TR: WIN 10.5%, WDO 10.1%
- TTR: WIN 7.0%, WDO 7.6%
- SPIKE: WIN 2.1%, WDO 3.5%
- TRANSIÇÃO: WIN 23.5%, WDO 24.0%

## Matriz de Permissão (instância x estado = PERMITIR ou VETAR)

Baseada no diagnóstico de 2.610 trades:

| Instância | SPIKE | TTR | TIGHT_CH | PULLBACK | BROAD_CH | BROAD_TR | TRANSICAO |
|---|---|---|---|---|---|---|---|
| SM1_1_WIN | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| SM1_2_WDO | ✅ | ❌ | ✅ | ✅ | ❌ | ✅ | ✅ |
| SM2_1_WIN | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| SM2_2_WDO | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| SM3_2_WDO | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| SM5_1_WIN | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| SM5_2_WDO | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| SM6_1_WIN | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| SM7_1_WIN | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |
| SM8_1_WDO | ❌ | ✅ | ❌ | ❌ | ✅ | ✅ | ✅ |
| SM9_1_WIN | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| SM9_2_WDO | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| SM10_1_WIN | ✅ | ❌ | ✅ | ✅ | ❌ | ✅ | ❌ |
| SM11_1_WIN | ✅ | ❌ | ✅ | ✅ | ❌ | ✅ | ✅ |
| SM12_1_TFO_WIN | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ |
| SM12_1_TFO_WDO | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| SM12_2_MC_WIN | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |
| SM12_3_SC_WIN | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |
| SM12_3_SC_WDO | ✅ | ❌ | ✅ | ✅ | ❌ | ✅ | ✅ |
| SM12_4_DL_WDO | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| SM12_6_RO_WIN | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |

Critério para PERMITIR: PnL > 0 E (count >= 5 OU estado é SPIKE)
Critério para VETAR: PnL < 0 com amostra >= 5 trades naquele estado

## Resultado esperado com Matriz:
- PnL: R$ 20.704 → R$ 119.940
- PF: 1.034 → 1.438
- WR: 29.7% → 35.3%
- Meses positivos: 15/18
- Trades vetados: 1.335 de 2.610 (51%)
