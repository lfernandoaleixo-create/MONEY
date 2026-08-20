# Análise de Melhorias — Onda 4

## SM10 WIN (Baseline: PF=1.64, 48 trades, Equity=R$451)

| Cenário | PF | Trades | Equity | Veredicto |
|---|---|---|---|---|
| Baseline | 1.64 | 48 | R$ 451 | Referência |
| Hora 9h30-16h30 | ERRO | — | — | Filtro horário não implementado na SM10 |
| Target 1.5:1 | 1.64 | 47 | R$ 422 | Praticamente igual (MaxDD menor: 153 vs 285) |
| Target 2.5:1 | 1.42 | 48 | R$ 295 | Piorou |
| Target 3.0:1 | 1.61 | 48 | R$ 429 | Marginal |
| Trail 1.5 | 1.34 | 48 | R$ 289 | Piorou |
| Stop 1.5 ATR | 1.18 | 48 | R$ 188 | Piorou muito |

**DECISÃO SM10:** Manter baseline (PF=1.64, target 2.0:1, stop 1.0 ATR). 
Alternativa: target 1.5:1 tem MaxDD 45% menor (153 vs 285) com equity similar.

## SM11 WIN (Baseline: PF=1.67, 71 trades, Equity=R$754.50)

| Cenário | PF | Trades | Equity | Veredicto |
|---|---|---|---|---|
| Baseline | 1.67 | 71 | R$ 754.50 | Referência |
| Hora 9h30-16h30 | ERRO | — | — | Filtro horário não implementado na SM11 |
| Target 2.0:1 | 1.54 | 71 | R$ 612.50 | Piorou |
| **Target 3.0:1** | **1.76** | 71 | **R$ 860.50** | **MELHOR! +14% equity** |
| Trail 1.5 | 1.47 | 71 | R$ 661.50 | Piorou |
| Stop 1.0 ATR | 1.67 | 71 | R$ 754.50 | Igual (stop_beyond_extreme domina) |
| Stop 1.2 ATR | 1.67 | 71 | R$ 754.50 | Igual |

**DECISÃO SM11:** Adotar **target 3.0:1** (PF=1.76, equity=R$860.50, +14% vs baseline).
O stop_beyond_extreme já domina o stop_atr_mult, então variações de stop não afetam.

## Resumo de Decisões

- **SM10 WIN:** Manter baseline (PF=1.64, 48 trades)
- **SM11 WIN:** Adotar target 3.0:1 (PF=1.76, 71 trades)

## Nota sobre Filtro de Horário
O filtro de horário deu erro porque as estratégias SM10/SM11 não implementam o parâmetro
time_start/time_end. Como os resultados sem filtro já são excelentes, não vale implementar.
