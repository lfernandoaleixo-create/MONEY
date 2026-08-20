# Resultados Completos — Calibração SM1 (6 instâncias)

Tempo total de processamento: 312.8 minutos (~5.2 horas)
Período IS: Jul/2023 a Dez/2024 (40.500 barras por ativo)
Grid: 400 combinações por instância (4 × 5 × 4 × 5)

## Tabela Resumo

| Instância | Ativo | Regime | Status | PF Calibrado | Trades | WR | PnL IS | Densidade |
|-----------|:-----:|:------:|:------:|:------------:|:------:|:--:|:------:|:---------:|
| SM1.1 Trend | WIN | Trend | **APROVADA_IS** | 1.34 | 152 | 29.6% | +R$438 | 37.8% |
| SM1.2 Trend | WDO | Trend | REPROVADA_IS | 0.89 | 194 | 24.2% | -R$401 | 4.5% |
| SM1.3 Range | WIN | Range | CONDICIONAL_IS | 1.41 | 23 | 34.8% | +R$89 | 54.5% |
| SM1.4 Range | WDO | Range | REPROVADA_IS | 1.05 | 303 | 24.8% | +R$269 | 5.5% |
| SM1.5 Emendada | WIN | Trend | **APROVADA_IS** | 1.33 | 157 | 29.3% | +R$426 | 44.8% |
| SM1.6 Emendada | WDO | Trend | REPROVADA_IS | 1.02 | 287 | 24.4% | +R$112 | 3.5% |

## Parâmetros Calibrados (instâncias aprovadas)

### SM1.1 Clássica Trend WIN
- body_ratio_min: 0.80 (Platô: 100% do Top 10)
- range_multiplier: 1.20 (Platô: 100% do Top 10)
- min_range_forca: 150 (mantido)
- zona_tolerancia: 20

### SM1.5 Clássica Emendada WIN
- body_ratio_min: 0.80 (Platô: mesmo padrão da SM1.1)
- range_multiplier: 1.20 (Platô: mesmo padrão da SM1.1)
- min_range_forca: 130
- zona_tolerancia: 15

## Análise dos Padrões

O padrão mais claro que emerge é: **A Clássica funciona no WIN mas não no WDO.**

Todas as 3 instâncias WDO (SM1.2, SM1.4, SM1.6) foram reprovadas com densidades
muito baixas (3.5% a 5.5%), indicando ausência total de edge. Isso faz sentido:
o WDO tem dinâmica diferente (menos momentum intraday, mais influência de fluxo
externo como DXY e EWZ).

As instâncias WIN que passaram (SM1.1 e SM1.5) convergem para os mesmos parâmetros
ótimos (body_ratio=0.80, range_mult=1.20), o que é um sinal fortíssimo de robustez.

A SM1.3 (Range WIN) tem PF excelente (1.41) mas poucos trades (23). Isso pode
melhorar com dados adicionais ou com ajuste do filtro de regime.

## Próximos Passos
- Rodar calibração SM2 (6 instâncias)
- Rodar calibração SM3 (5 instâncias)
- Rodar calibração SM4 (4 instâncias)
