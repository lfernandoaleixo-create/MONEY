# Estado Atual — Onda 2 (SM6 + SM7) — 31/07/2026

## Contexto
- Fernando pediu para recalibrar SM6 e SM7 pois a versão anterior gerava poucos trades
- Diagnóstico identificou: filtros excessivamente restritivos
- Implementação corrigida (v3) agora gera volume adequado

## Resultados Parciais da Calibração SM6 (v2 com lógica corrigida)
- WIN: 188 trades com params default, PF=0.86, WR=28% (muitos sinais mas baixa qualidade)
- Melhor WIN encontrado: PF=1.12, 195 trades, WR=27.7% (t=3, px=1.0, lg=1, rr=4.0)
- WDO: melhor PF=0.83 (negativo em todas as configs)

## Correção v3 Aplicada
- Exigir que pullback TOQUE/CRUZE a EMA20 (não apenas proximidade)
- Barra de sinal: corpo >= 45%, range >= 0.4 ATR
- Barra de sinal deve fechar ALÉM da EMA20 (confirmação retomada)
- Esses filtros devem reduzir trades mas aumentar WR significativamente

## Calibração em Andamento
- Script: calibracao_onda2_final.py (PID 101093)
- SM6: 576 combos por ativo
- SM7: 144 combos por ativo
- Total: 1440 backtests (4 workers, ~6s cada = ~6 min por bloco de 576)
- Estimativa: ~25 min total

## BacktestRunner Config Correta
```python
runner_config = {
    'parquet_path': 'calibracao_dados/{ASSET}_6MESES_REPRESENTATIVOS.parquet',
    'asset': Asset.WIN,  # ou Asset.WDO
    'strategies': [strategy_instance],
    'verbose': False,
}
```

## Resultado retornado pelo runner
- total_trades, profit_factor, win_rate, equity_final, max_drawdown

## Gate de Aprovação
- PF >= 1.30
- Trades >= 25 (em 6 meses)

## Próximos Passos
1. Esperar calibração terminar
2. Se SM6/SM7 aprovarem: simulação definitiva (10 minis)
3. Gerar dossiês finais
4. Entregar ao Fernando
