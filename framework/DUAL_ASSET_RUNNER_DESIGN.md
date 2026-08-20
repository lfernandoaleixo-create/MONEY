# DualAssetRunner — Design Técnico

## Análise da Arquitetura Atual (BacktestRunner)

### Fluxo por Barra (sequência EXATA):
1. DataEngine atualiza Bar + Indicadores
2. ExecutionEngine resolve ordens pendentes (fills, stops, alvos)
3. Callbacks para strategies (on_order_filled, on_position_closed)
4. Strategies recebem on_bar() e emitem novas ordens
5. PortfolioManager avalia as novas ordens
6. Ordens aprovadas entram na fila PENDING para a próxima barra

### Limitação Atual:
- O BacktestRunner aceita APENAS UM asset por vez (config['asset'])
- Cria UM DataEngine, UM ExecutionEngine
- O PortfolioManager já suporta WIN+WDO (tem state.win_positions e wdo_positions)
- Mas como só recebe ordens de um ativo por vez, nunca arbitra entre WIN e WDO

### PortfolioManager — Regras de Precedência Implementadas:
- Fase 1: Filtros individuais (bloqueio, limite diário, já posicionado)
- Fase 2: Precedência (SM1>SM2>...>SM12 com exceções: SM10>SM12, SM11>SM8, SM9>SM8)
- Fase 3: Redução por correlação WIN×WDO (fator 0.5)
- Fase 4: Limite de exposição (max 1 WIN + 1 WDO = 2 total)

### O que o DualAssetRunner precisa fazer:
1. Carregar DOIS DataEngines (WIN + WDO) com seus respectivos parquets
2. SINCRONIZAR as barras por timestamp (mesma barra = mesmo horário)
3. Criar DOIS ExecutionEngines (um para cada ativo)
4. Manter UM ÚNICO PortfolioManager (que arbitra entre WIN e WDO)
5. A cada barra sincronizada:
   a. Processar fills/closes em AMBOS os ExecutionEngines
   b. Chamar on_bar() em TODAS as strategies (WIN e WDO)
   c. Coletar TODAS as ordens de TODAS as instâncias
   d. Submeter ao PM que avalia TODAS juntas (arbitragem real)
   e. Submeter aprovadas ao ExecutionEngine correto

### Desafio Técnico Principal:
- Os parquets WIN e WDO podem ter barras em timestamps ligeiramente diferentes
- Solução: usar merge_asof ou iterar por timestamp, processando ambos quando disponíveis
- Na prática, como são M5 do mesmo pregão, os timestamps devem ser idênticos

### Parâmetros da cerebro_factory:
- 12 instâncias WIN: SM1.1, SM2.1, SM5.1, SM6.1, SM7.1, SM9.1, SM10.1, SM11.1, SM12.1_WIN, SM12.3_WIN, SM12.6_WIN, SM12.2_MC_WIN
- 9 instâncias WDO: SM1.2, SM2.2, SM3.2, SM5.2, SM8.1, SM9.2, SM12.1_WDO, SM12.3_WDO, SM12.4_DL_WDO
