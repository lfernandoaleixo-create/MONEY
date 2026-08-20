# Notas de Implementação — Trailing Stop e Time Stop Calibráveis

## Estado Atual (antes da implementação)

### BaseStrategy (base_strategy.py)
- `time_stop_bars` já existe como parâmetro (config['time_stop_bars'])
- `_check_time_stop()` já existe (linhas 502-511) — retorna True se bars_since_entry >= time_stop_bars
- `_bars_since_entry` é incrementado por `_tick_bars_since_entry()` (linha 471)
- `update_stop(new_stop)` já existe (linhas 311-336) — delega ao engine
- NÃO existe trailing automático — cada estratégia precisaria chamar update_stop() manualmente

### ExecutionEngine (execution_engine.py)
- `update_position_stop(instance_id, new_stop)` já existe (linhas 207-231) — só aperta
- `_check_position_exit(pos, bar)` verifica stop_loss e take_profit (linhas 385-420)
- NÃO verifica time_stop (isso é feito no BacktestRunner)
- Proteção de 1 barra já implementada (linhas 131-153)

### BacktestRunner (backtest_runner.py)
- Linhas 164-171: após process_bar(), chama _tick_bars_since_entry(), _update_excursions(), e _check_time_stop()
- Se _check_time_stop() retorna True, fecha a posição via engine

## O que preciso implementar

### 1. Trailing Stop Automático (na BaseStrategy)
- Adicionar parâmetro `trailing_trigger_r` no config (valores: 0=OFF, 1.0, 1.5, 2.0)
- Quando trailing_trigger_r > 0 e posição está aberta:
  - Calcular risco_inicial = abs(entry_price - stop_loss_original)
  - Se MFE >= risco_inicial * trailing_trigger_r:
    - Mover stop para breakeven (entry_price)
- Isso deve ser verificado A CADA BARRA quando posicionado
- Melhor lugar: no BacktestRunner, após _update_excursions() e antes de _check_time_stop()

### 2. Time Stop Variável
- Já existe! Basta passar `time_stop_bars` no config com valores diferentes (10, 15, 20, 30)
- O BacktestRunner já verifica e fecha

## Decisão de Design

O trailing será implementado no BacktestRunner (não na BaseStrategy) para ser UNIVERSAL:
- Todas as estratégias se beneficiam automaticamente
- Não preciso modificar SM1, SM2, SM3, SM4 individualmente
- O parâmetro vem do config da instância

## Campos necessários no Position
- `original_stop_loss`: preciso guardar o stop original para calcular o risco (1R)
- Atualmente Position só tem `stop_loss` que é mutável

## Plano de Implementação
1. Adicionar `original_stop_loss` no Position (models.py)
2. Setar original_stop_loss no momento do fill (execution_engine.py)
3. Implementar _apply_trailing() no BacktestRunner
4. Chamar _apply_trailing() após _update_excursions() e antes de _check_time_stop()
5. O time_stop já funciona — só preciso garantir que o grid search passa valores variáveis

## Parâmetros no Grid (conforme Documento de Métrica Master)
- trailing_trigger_r: [0, 1.0, 1.5, 2.0] (4 valores)
- time_stop_bars: [10, 15, 20, 30] (4 valores)
