# Resultados Parciais — Calibração SM1

## SM1.1 Clássica Trend WIN — APROVADA_IS
- Baseline PF: 0.91 (147 trades)
- Calibrado PF: **1.34** (152 trades, WR=29.6%, PnL=+R$438)
- Parâmetros: body_ratio_min=0.80, range_multiplier=1.20, min_range=150, zona_tol=20
- Platô claro: 100% do Top 10 usa body_ratio=0.80 e range_mult=1.20
- Densidade: 37.8% do grid com PF > 1.0

## SM1.2 Clássica Trend WDO — REPROVADA_IS
- Baseline PF: 0.84 (165 trades)
- Calibrado PF: **0.89** (194 trades, WR=24.2%, PnL=-R$401)
- Melhor do grid: PF=1.03 (insuficiente, gate é 1.30)
- Densidade: 4.5% (muito baixa — sem edge no WDO Trend)
- **Conclusão:** A Clássica Trend NÃO funciona no WDO no período IS.
  Isso faz sentido: o WDO tem dinâmica diferente do WIN (menos momentum).

## SM1.3 Clássica Range WIN — CONDICIONAL_IS
- Baseline PF: 0.90 (148 trades)
- Calibrado PF: **1.41** (23 trades, WR=34.8%, PnL=+R$89)
- Parâmetros: body_ratio_min=0.90, range_multiplier=2.0, min_range=130, zona_tol=15
- Platô claro: Top 3 todos usam body_ratio=0.90 e range_mult=2.0
- Densidade: 54.5%
- **PROBLEMA:** Apenas 23 trades (mínimo é 30). CONDICIONAL por amostra insuficiente.
  O PF é excelente mas precisa de mais dados para confirmar.

## SM1.4 Clássica Range WDO — EM ANDAMENTO
- Workers iniciaram às 23:57

## Pendentes: SM1.5, SM1.6

## Resumo até agora:
| Instância | Status | PF Calibrado | Trades | Nota |
|-----------|--------|:------------:|:------:|------|
| SM1.1 WIN Trend | APROVADA_IS | 1.34 | 152 | Platô robusto |
| SM1.2 WDO Trend | REPROVADA_IS | 0.89 | 194 | Sem edge |
| SM1.3 WIN Range | CONDICIONAL_IS | 1.41 | 23 | PF bom mas poucos trades |
| SM1.4 WDO Range | Em andamento | — | — | |
| SM1.5 WIN Emendada | Pendente | — | — | |
| SM1.6 WDO Emendada | Pendente | — | — | |
