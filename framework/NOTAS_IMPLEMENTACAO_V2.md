# Notas de Implementação — Calibração v2

## O que já foi feito:
1. ✅ ATR_10 adicionado ao DataEngine (Wilder's smoothing, período 10)
2. ✅ Campo `atr_10` adicionado ao dataclass Indicators em core/models.py
3. ✅ Método `_calcular_stop_adaptativo(bar, indicators, mult_atr=1.0, mult_range=0.5)` adicionado à BaseStrategy
4. ✅ Método `_aplicar_trailing_be(bar, trail_trigger_mult=1.0)` adicionado à BaseStrategy
5. ✅ Snapshot v1 salvo em `calibracao_versoes/v1_grid_search_basico/`

## O que falta fazer:
1. Criar script de backtest exploratório que:
   - Usa as estratégias SM1-SM4 EXISTENTES (sem modificar o código delas)
   - Injeta o stop adaptativo SOBRESCREVENDO o stop da ordem ANTES de enviar ao ExecutionEngine
   - Aplica trailing BE automaticamente no loop do BacktestRunner
   - Isso evita modificar cada estratégia individualmente (mais limpo)
   
2. A abordagem mais limpa é criar um **wrapper/runner customizado** que:
   - Intercepta as ordens submetidas pelas estratégias
   - Recalcula o stop usando `_calcular_stop_adaptativo()`
   - Após fill, aplica trailing BE a cada barra

## Estrutura das Estratégias:
- SM1: Ordem LIMIT na zona de briga. Stop = meio da barra. Alvo = PR.
- SM2: Ordem STOP no rompimento da trendline. Stop = base da bandeira. Alvo = PR.
- SM3: Ordem MARKET no fechamento. Stop = stop_financeiro fixo. Alvo = stop × payoff_ratio.
- SM4: Ordem MARKET no fechamento. Stop = extremo da falha + 1 tick. Alvo = PR ou 2× risco.

## Decisão de Design:
Para o backtest exploratório, a abordagem mais limpa é:
- NÃO modificar as estratégias SM1-SM4 (preservar código original)
- Criar um BacktestRunnerV2 que SOBRESCREVE o stop/alvo das ordens antes de submeter ao exec_engine
- O runner intercepta a ordem, calcula stop adaptativo, e aplica trailing BE no loop

## Parâmetros do Backtest Exploratório (Fase 2 do Manual):
- mult_atr = 1.0
- mult_range = 0.5
- trail_trigger = 1.0 (breakeven quando anda 1R)
- time_stop = 20 barras
- Alvo: Sem alvo fixo (apenas trailing + time_stop)

## Dados:
- WIN: /home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet
- WDO: /home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet
- 13.824 barras por ativo

## Instâncias por Estratégia:
- SM1: 6 instâncias (SM1_1 a SM1_10, excluindo 5-8 que são emendadas)
- SM2: 4 instâncias
- SM3: 5 instâncias
- SM4: 4 instâncias
