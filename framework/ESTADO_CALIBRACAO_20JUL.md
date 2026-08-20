# Estado da Calibração — 20 Jul 2026 (Madrugada)

## O que já foi feito HOJE

### 1. Dataset de 6 meses representativos — PRONTO
- Arquivo: `/home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet`
- Arquivo: `/home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet`
- Meses: Dez/2024, Ago/2024, Fev/2025, Out/2024, Mai/2024, Jul/2025
- WIN: 14.148 barras | WDO: 14.256 barras

### 2. Trailing Stop Automático — IMPLEMENTADO
- `original_stop_loss` adicionado ao Position (models.py)
- `original_stop_loss` setado no fill (execution_engine.py)
- `_apply_trailing()` implementado no BacktestRunner (backtest_runner.py)
- Parâmetro: `strategy.parameters['trailing_trigger_r']` (0=off, 1.0, 1.5, 2.0)
- Lógica: quando MFE >= trailing_trigger_r × risco_1R → move stop para breakeven

### 3. Time Stop — JÁ EXISTIA
- `time_stop_bars` no config da strategy já funciona
- BacktestRunner já verifica `_check_time_stop()` e fecha posição
- Basta passar valores diferentes no grid (10, 15, 20, 30)

### 4. Testes — 187 PASSANDO
- Todas as mudanças não quebraram nenhum teste existente

## O que FALTA fazer

### Fase 3: Adaptar grid_search_engine para incluir saída
- O grid_search_engine atual (calibracao_sm1_batch.py) só varia parâmetros de entrada
- Preciso criar um novo script que varia ENTRADA + SAÍDA juntos
- Parâmetros de saída: trailing_trigger_r=[0, 1.0, 1.5, 2.0], time_stop_bars=[10, 15, 20, 30]
- Esses parâmetros vão no config['params'] da instância

### Fase 4: Rodar SM1 (6 instâncias) no dataset de 6 meses
- Instâncias: SM1.1-SM1.6 (Trend WIN, Trend WDO, Range WIN, Range WDO, Emendada WIN, Emendada WDO)
- Grid: entrada (240 combos) × saída (16 combos) = 3.840 por instância
- MAS com 2 etapas: fixar melhor entrada → variar saída = muito mais rápido
- Estimativa: ~30 min por instância com dataset reduzido (14k barras vs 40k)

### Fase 5-7: SM2, SM3, SM4
- SM2: 4 instâncias (2.1-2.4, excluindo 2.5/2.6 que precisam de gate_macro)
- SM3: 5 instâncias (3.1-3.5)
- SM4: 4 instâncias (4.1-4.4, mas 4.3/4.4 bloqueadas por gate_absorcao)

## Documento de Métrica Master v2.0 — Regras
- PF >= 1.40 + WR >= 30% + Trades >= 15 → PRIORIDADE ALTA
- PF >= 1.30 + WR >= 30% + Trades >= 15 → PRIORIDADE NORMAL
- Abaixo → REPROVADA
- Regra do Platô: Top 10 deve ter >= 60% com mesmo valor no parâmetro dominante
- SEMPRE reler o Documento de Métrica Master antes de cada execução

## Resultados anteriores da SM1 (18 meses IS, SEM trailing)
- SM1.1 Trend WIN: PF=1.34, 152 trades, WR=29.6% → APROVADA
- SM1.2 Trend WDO: PF=0.89 → Reprovada (mas sem trailing!)
- SM1.3 Range WIN: PF=1.41, 23 trades → Condicional (poucos trades)
- SM1.4 Range WDO: PF=1.05 → Reprovada (mas sem trailing!)
- SM1.5 Emendada WIN: PF=1.33, 157 trades → APROVADA
- SM1.6 Emendada WDO: PF=1.02 → Reprovada (mas sem trailing!)

## Próximo passo imediato
Criar script de calibração que:
1. Usa dataset de 6 meses representativos
2. Varia ENTRADA + SAÍDA (trailing + time_stop)
3. Roda para SM1.1-SM1.6
4. Aplica Gate de Qualidade do Documento de Métrica Master v2.0
