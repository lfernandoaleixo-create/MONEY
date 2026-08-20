# Progresso Onda 2 — SM6 + SM7

## Status: Calibração SM6 em andamento

### Implementação (CONCLUÍDA)
- **SM6** (`sm6_pullback_trend.py`): 7 instâncias, compila OK, 20/20 testes smoke
- **SM7** (`sm7_momentum_breakout.py`): 6 instâncias, compila OK, 20/20 testes smoke

### Calibração SM6 — Resultados Parciais

#### WIN (CONCLUÍDO — Fase 1 + Fase 2)
- **Fase 1**: 432 combinações testadas em 567s
- **Fase 2**: 36 combinações testadas em 49.5s
- **MELHOR RESULTADO WIN:**
  - PF = 5.09, WR = 52.6%, Trades = 19, Equity = R$ 590 (1 mini, 6 meses)
  - Parâmetros finais (Platô):
    - pullback_legs_target: 3
    - expiracao_barras: 3
    - profundidade_max_pct: 0.66
    - min_pullback_bars: 5
    - max_pullback_bars: 25
    - stop_mode: 'pa'
    - target_rr: 3.0
    - trail_trigger_mult: 1.0
    - macro_filter_enabled: True

#### WDO (EM ANDAMENTO — Fase 1 rodando, ~10 min por fase)
- 432 combinações na Fase 1
- Aguardando resultado

### BacktestRunner — Interface Correta
- Config REQUER: `parquet_path`, `asset`, `strategies`
- Retorna: `equity_final` (R$, 1 mini), `profit_factor`, `win_rate` (decimal), 
  `max_drawdown` (R$), `total_trades`, `total_wins`, `total_losses`
- **ATENÇÃO**: equity_final já está em R$ para 1 mini. Para 10 minis: multiplicar por 10.

### Gate de Qualidade (IMUTÁVEL)
- PF >= 1.30
- WR >= 30%
- Trades >= 15 (nos 6 meses IS)
- MaxDD <= 30% do capital (R$ 140.000)

### Próximos Passos
1. Concluir calibração SM6 WDO
2. Calibrar SM7 (WIN + WDO)
3. Simulação definitiva (10 minis)
4. Dossiês SM6 e SM7
