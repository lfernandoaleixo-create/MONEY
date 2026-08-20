# Estado da Calibração SM2 v2 — Stop Adaptativo + Trailing BE

## Resultados da Primeira Rodada (trailing NÃO estava sendo aplicado)

### SM2_1 TDB Trend WIN
- **Melhor Fase 1:** PF=1.32, 13 trades, WR=61.5% | candles=8, depth=0.65, payoff=0.5, bars=3
- **Melhor Fase 2:** PF=2.74, 13 trades, WR=76.9% | mult_atr=1.0, mult_range=0.5
  - AvgWin=R$49, AvgLoss=R$60, Payoff=0.82:1
  - PnL estimado: R$311 (10W × R$49 - 3L × R$60)
  - NOTA: O trailing NÃO estava sendo aplicado (trail_trigger era passado no runner_config, mas o BacktestRunner lê de strategy.parameters['trailing_trigger_r'])

### SM2_2 TDB Trend WDO
- **Melhor Fase 1:** PF=1.21, 13 trades, WR=38.5% | candles=4, depth=0.75, payoff=0.5, bars=3
- **Melhor Fase 2:** PF=1.70, 13 trades, WR=46.2% | mult_atr=0.6, mult_range=0.7
  - AvgWin=R$195, AvgLoss=R$98, Payoff=1.98:1
  - PnL estimado: R$480 (6W × R$195 - 7L × R$98)

### SM2_3 TDB Consol WIN — 0 trades (regime consolidação não gera candles de força suficientes)
### SM2_4 TDB Consol WDO — 0 trades (idem)

## Bug Corrigido
- O `trailing_trigger_r` precisa ser passado em `config['params']` da strategy, NÃO no `runner_config`
- O BacktestRunner lê de `strategy.parameters.get('trailing_trigger_r', 0)` (linha 405 do backtest_runner.py)
- Script corrigido e pronto para re-rodar

## Próximo Passo
- Re-rodar calibração SM2 v2 com trailing corretamente aplicado
- Esperar que o trailing melhore os resultados (protege no zero quando anda a favor)

## Parâmetros Ótimos Identificados (sem trailing)
- **WIN Trend:** candles=8, depth=0.65, payoff=0.5, mult_atr=1.0, mult_range=0.5
- **WDO Trend:** candles=4, depth=0.75, payoff=0.5, mult_atr=0.6, mult_range=0.7

## Observações Importantes
- SM2 em Consolidação não gera trades suficientes (< 5 em 6 meses)
- O WDO prefere stop curto (mult_atr=0.6) e range alto (mult_range=0.7) — confirma a tese do Fernando
- O WIN prefere stop médio (mult_atr=1.0) e range padrão (mult_range=0.5)
- A bandeira do WIN precisa de mais tempo (8 candles) enquanto o WDO forma mais rápido (4 candles)
