# Estado da Investigação — Etapa 9 (v2)

## O QUE FOI FEITO ATÉ AGORA

### Bug encontrado e corrigido no regime_classifier.py:
1. **Confiança de CONSOLIDATION era sempre 0.000** — fórmula invertida na linha 144
   - ANTES: `confidence = 1.0 - (amplitude_atr / tr_max_amplitude_atr)` → sempre ~0
   - DEPOIS: `confidence = 0.4 + 0.5 * (1.0 - ratio)` → range 0.4 a 0.9
   
2. **74% das barras eram TRANSITION** — classificador muito indeciso
   - ADICIONEI heurísticas soft na Prioridade 3:
   - Se EMA slope forte + amplitude > 2 ATR → soft TREND (conf 0.1-0.4)
   - Se EMA slope fraca + amplitude < 2.5 ATR → soft CONSOLIDATION (conf 0.3-0.4)
   - Caso genuinamente indefinido → TRANSITION com conf 0.3

### Resultado após correção (WIN 2024):
| Regime | % | Confiança Média |
|--------|---|-----------------|
| TRANSITION | 66.9% | 0.300 |
| TREND_BEAR | 12.3% | 0.491 |
| TREND_BULL | 10.6% | 0.497 |
| CONSOLIDATION | 10.0% | 0.103 |
| INVALID | 0.1% | 0.950 |

- CONSOLIDATION com conf >= 0.3: **73 barras** (antes era 0!)
- Isso significa que agora o Gate VAI vetar instâncias de TREND em consolidação confirmada

### Classificação das 21 instâncias (da investigação forense):
**ROBUSTAS (10):** SM12_6_RO_WIN, SM5_1, SM12_2_MC_WIN, SM5_2, SM12_1_TFO_WDO, SM1_2, SM12_3_SC_WIN, SM11_1, SM12_1_TFO_WIN, SM7_1
**FRÁGEIS (10):** SM12_4_DL_WDO(-20k), SM9_2(-11k), SM3_2(-11k), SM2_2(-10k), SM8_1(-9k), SM2_1(-7k), SM9_1(-5k), SM1_1(-1k), SM12_3_SC_WDO(-0.7k), SM10_1(-0.2k)
**RUINS (1):** SM6_1(-9.5k fora, -1.1k no lab)

### Tags de regime na cerebro_factory:
- SM1, SM2, SM3, SM5, SM6, SM10, SM11: 'trend'
- SM8: 'consolidation'
- SM7, SM9, SM12_TFO, SM12_MC: 'both'
- SM12_SC, SM12_RO, SM12_DL: 'trend'

## PRÓXIMO PASSO
Rodar o backtest de 18 meses com o classificador CORRIGIDO para ver se o Gate agora protege o portfólio.
Se não for suficiente, precisamos considerar:
1. Remover instâncias frágeis (reduzir de 21 para ~12)
2. Recalibrar instâncias nos 18 meses
3. Mudar tags de regime (ex: SM12_DL que perde -20k deveria ser 'both'?)

## ARQUIVOS MODIFICADOS
- /home/ubuntu/projeto_trading/framework/helpers/regime_classifier.py (bug da confiança + soft classification)
- /home/ubuntu/projeto_trading/framework/engines/portfolio_manager.py (2x2, regime gate, veto log)
- /home/ubuntu/projeto_trading/framework/strategies/cerebro_factory.py (tags de regime)
- /home/ubuntu/projeto_trading/framework/engines/dual_asset_runner.py (bars_buffer)

## DADOS DISPONÍVEIS
- IS: WIN_2023_M5.parquet + WIN_2024_M5.parquet (Jul/2023 a Dez/2024)
- OOS: WIN_2025_M5.parquet + WIN_2026_M5.parquet (Jan/2025 a Jul/2026)
- Lab: WIN_6MESES_REPRESENTATIVOS.parquet (calibracao_dados/)
- Mesma estrutura para WDO
