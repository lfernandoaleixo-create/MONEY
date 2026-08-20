# Relatório de Calibração IS — SM1_3_CLASSICA_RANGE_WIN

**Ativo:** WIN
**Status:** CONDICIONAL_IS
**Grid:** 400 combinações testadas
**Densidade:** 54.5% do grid com PF > 1.0

## Parâmetros

| Parâmetro | Default | Calibrado | Robusto? | Densidade |
|-----------|:-------:|:---------:|:--------:|:---------:|
| body_ratio_min | 0.7 | 0.9 | Sim | 50% |
| range_multiplier | 1.5 | 2.0 | Sim | 60% |
| min_range_forca | 150 | 130 | Sim | 100% |
| zona_tolerancia | 25 | 15 | Sim | 100% |

## Métricas In-Sample (Jul/2023 — Dez/2024)

| Métrica | Baseline | Calibrado | Melhoria |
|---------|:--------:|:---------:|:--------:|
| Profit Factor | 0.90 | 1.41 | +56.9% |
| Trades | 148 | 23 | — |
| Win Rate | — | 34.8% | — |
| Max Drawdown | — | R$ 100.81 | — |
| Sharpe Ratio | — | 2.10 | — |
| PnL Líquido | — | R$ 88.64 | — |

## Decisão: **CONDICIONAL_IS**

Instância condicional — revisar critérios falhados.