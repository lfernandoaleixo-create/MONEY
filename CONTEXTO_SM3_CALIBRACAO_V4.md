# Contexto SM3 — Calibração v4 Definitiva

## Dados Disponíveis (IS = 6 meses representativos)
- WIN: /home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet
- WDO: /home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet

## Resultados SM3 v3 (referência)
- Voltadinha WIN: PF=1.79, 11 trades, WR=36.4% (limiar=3.5, volt_pct=0.2, stop=200, ts=8)
- Voltadinha WDO: PF=2.78, 12 trades, WR=50.0% (limiar=4.0, volt_pct=0.1, stop=10.0, ts=12)
- Susto WIN: PF=0.85, 102 trades (REPROVADA)
- Susto WDO: NÃO TESTADA

## Problema Central
- Limiar alto (3.5-4.0) → PF excelente mas trades < 15
- Limiar baixo (1.5-2.0) → trades suficientes mas PF < 1.0
- Precisa encontrar o sweet spot ou usar FILTROS para melhorar qualidade com limiar mais baixo

## Parâmetros SM3 Disponíveis (sm3_momentum.py)
- limiar_assimetria: float (default 1.5) — multiplicador da média de ranges
- max_voltadinha_pct: float (default 0.2) — máximo retração para voltadinha
- stop_financeiro: float (WIN=335, WDO=10) — stop fixo em pontos/R$
- entry_type: 'voltadinha' ou 'susto'
- lotes_clonados: bool
- allowed_directions: [1, -1] ou [1] ou [-1]
- time_stop_bars: int — barras até cancelar ordem
- max_daily_trades: int

## Filtros NÃO Implementados mas Disponíveis no Engine
- classify_regime() → MarketRegime.TREND_BULL/BEAR/CONSOLIDATION/TRANSITION
- Hora do dia (bar.time_end)
- Rompimento de PR (já implementado: _check_rompimento_pr)

## Abordagem v4 — Esgotar Todas as Possibilidades
1. Grid de limiares: [2.0, 2.5, 3.0, 3.5, 4.0]
2. Grid de volt_pct: [0.1, 0.15, 0.2, 0.3, 0.4, 0.5]
3. Filtro de regime: [None, TREND_only, NOT_CONSOLIDATION]
4. Filtro de hora: [None, 09:15-16:00, 09:30-15:30]
5. Stop adaptativo: mult_atr=[0.5, 1.0, 1.5, 2.0], mult_range=[0.3, 0.5, 0.7]
6. Trailing: [0.8, 1.0, 1.5, 2.0]
7. Instâncias: Voltadinha WIN, Voltadinha WDO, Susto WDO

## Gate de Qualidade
- PF >= 1.30
- WR >= 30%
- Trades >= 15

## Interface do BacktestRunner
```python
config = {
    'parquet_path': str,
    'asset': Asset,
    'strategies': [instance],
    'verbose': False,
}
runner = BacktestRunner(config)
result = runner.run()
# result keys: total_trades, profit_factor, win_rate, equity_final, max_drawdown
```

## Script de Calibração v3 (referência)
- /home/ubuntu/projeto_trading/framework/calibracao_sm3_v3_entrada_inteligente.py
- Usa multiprocessing Pool com 4 workers
- Fase 1: calibra entrada, Fase 2: calibra saída (stop adaptativo)
- Stop adaptativo: calcula ref_price a partir de strategy._candle_assimetrico.close
  (porque SM3 usa MARKET order com price=0)
