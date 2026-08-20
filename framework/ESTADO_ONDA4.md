# Estado da Onda 4 — SM10 + SM11

## Implementação
- SM10 MTR: Implementado em `/home/ubuntu/projeto_trading/framework/strategies/sm10_mtr.py`
- SM11 Wedge: Implementado em `/home/ubuntu/projeto_trading/framework/strategies/sm11_wedge.py`
- Ambos compilam sem erros e geram trades adequados

## Diagnóstico de Volume (defaults)
- SM10 WIN: 36 trades, PF=0.76
- SM10 WDO: 39 trades, PF=0.52
- SM11 WIN: 97 trades, PF=1.53 (já positivo!)
- SM11 WDO: 92 trades, PF=0.87

## Calibração em Andamento
Script: `/home/ubuntu/projeto_trading/framework/calibracao_onda4.py`
PID: 115463 (rodando há ~35 min)

### SM10 WIN — CONCLUÍDO
- 648 combinações testadas em 1127s
- **13 aprovados** (PF>=1.30, trades>=25)
- **MELHOR: PF=1.64, Trades=48, WR=0.4%, Equity=R$451 (1 mini)**
- Params: min_regime_confidence=0.3, climax_atr_mult=2.0, max_bars_after_exhaustion=20, test_proximity_atr=1.5, stop_atr_mult=1.0, target_rr=2.0, trail_trigger_mult=1.0

### SM10 WDO — EM ANDAMENTO
- 648 combinações, ~18 min estimados

### SM11 WIN — PENDENTE
- 972 combinações, ~24 min estimados
- Default já dá PF=1.53 com 97 trades — muito promissor

### SM11 WDO — PENDENTE
- 972 combinações, ~24 min estimados

## Próximos Passos
1. Esperar calibração terminar
2. Testar melhorias (filtro horário, trailing, etc.) nas instâncias aprovadas
3. Simulação definitiva (10 minis) e dossiês

## Caminhos Importantes
- Parquet WIN: `/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet`
- Parquet WDO: `/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet`
- Log: `/home/ubuntu/projeto_trading/framework/calibracao_onda4.log`
- Resultado JSON: `/home/ubuntu/projeto_trading/framework/calibracao_onda4_resultado.json`

## Interface do BacktestRunner
```python
runner = BacktestRunner({
    'parquet_path': parquet_path,
    'asset': asset_enum,  # Asset.WIN ou Asset.WDO
    'strategies': [instance],
})
result = runner.run()
# result keys: total_trades, profit_factor, win_rate, equity_final, max_drawdown
```
