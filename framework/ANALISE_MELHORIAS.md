# Análise de Melhorias de Calibração — SM6 e SM7

## Resultados Resumidos

### SM6 — Melhorias que Funcionaram

| Cenário | PF | WR | Trades | Net | Melhoria vs Baseline |
|:---|:---:|:---:|:---:|:---:|:---|
| BASELINE | 1.54 | 32.7% | 49 | 382 | — |
| **HORA 9h30-16h30** | **1.66** | 34.0% | 47 | **434** | +7.8% PF, +13.6% Net |
| HORA MANHÃ | 1.87 | 30.8% | 26 | 264 | +21% PF mas -50% trades |
| COMBO HORA+TRAIL | 1.66 | 34.0% | 47 | 434 | Trailing não adicionou nada |
| COMBO HORA+VOL | 1.66 | 34.0% | 47 | 434 | Vol não adicionou nada |

**Conclusão SM6:** O filtro de horário 9h30-16h30 é a ÚNICA melhoria que funciona de verdade. Elimina 2 trades ruins (47 vs 49) e sobe o PF de 1.54 para 1.66. O trailing progressivo, bar-by-bar e filtro de volatilidade NÃO adicionam valor sobre o baseline.

### SM7 — Melhorias que Funcionaram

| Cenário | PF | WR | Trades | Net | Melhoria vs Baseline |
|:---|:---:|:---:|:---:|:---:|:---|
| BASELINE | 1.37 | 36.7% | 30 | 129 | — |
| **HORA TARDE (14-16h30)** | **1.53** | 40.0% | 15 | 96 | +11.7% PF mas -50% trades |
| TRAIL BAR-BY-BAR | 1.38 | 40.0% | 30 | 133 | Marginal (+3%) |
| TARGET 3.0 | 1.41 | 26.7% | 30 | 146 | +3% PF, +13% Net |

**Conclusão SM7:** A SM7 funciona melhor à TARDE (14h-16h30) — os breakouts de consolidação da manhã são mais falsos. Porém, isso corta os trades pela metade (15 vs 30). O target 3.0 é marginalmente melhor que 2.0.

## Decisão Final

### SM6: Adotar filtro de horário 9h30-16h30
- PF sobe de 1.54 → 1.66
- Trades mantidos (47 vs 49 — perda mínima)
- Net sobe de R$382 → R$434 (por mini)

### SM7: Manter baseline (PF=1.37, 30 trades)
- A melhoria de horário (tarde) corta demais os trades
- Target 3.0 é marginal e reduz WR
- O baseline já é sólido com 30 trades

## Projeção Final (10 minis, 6 meses)
- SM6 otimizada: R$ 4.340
- SM7 baseline: R$ 1.290
- **TOTAL: R$ 5.630** (vs R$ 5.105 anterior = +10.3%)
