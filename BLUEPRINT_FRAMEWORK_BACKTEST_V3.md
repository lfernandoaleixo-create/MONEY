# BLUEPRINT DA ARQUITETURA: FRAMEWORK DE BACKTEST (V3 DEFINITIVA)

## 1. VISÃO GERAL E FILOSOFIA DE DESIGN

O Framework de Backtest é o motor que executará as **68 instâncias** (12 Setups-Mãe) contra os dados M5 do WIN e WDO (162.108 barras, 3 anos). Após uma revisão exaustiva de todos os 12 Contratos de Interface (CIs) e do Protocolo de Processamento de Dados, a arquitetura foi redesenhada para suportar a extrema complexidade exigida.

### 1.1 Paradigma: Event-Driven Híbrido
O backtest *vectorized* (pandas puro) é matematicamente incapaz de lidar com as regras dinâmicas dos CIs. A arquitetura escolhida é o **Event-Driven Híbrido**:
1. **Iteração Barra a Barra:** O motor principal itera sobre o DataFrame M5, injetando uma barra por vez no "mundo" da instância.
2. **Máquina de Estados Isolada:** Cada instância possui seu próprio estado (`IDLE`, `ARMED`, `POSITIONED`, etc.) e reage à barra recebida.
3. **Resolução Intra-Barra (Heurística OHLC):** Como não temos dados tick-by-tick, o motor usa a sequência Open → (High/Low) → Close para simular o caminho do preço dentro da barra de 5 minutos, assumindo sempre o pior cenário (pessimismo estrutural) em caso de ambiguidade.

---

## 2. O PROBLEMA DA AMBIGUIDADE INTRA-BARRA (OHLC)

Em dados M5, se uma barra possui `High = 100` e `Low = 50`, e o nosso Stop está no `60` e o Alvo no `90`, qual foi atingido primeiro?

**A Regra do Pessimismo Estrutural:**
O engine assumirá **SEMPRE o cenário que gera prejuízo** ou que reduz o lucro.
- Se a ordem é de Compra, assume-se a sequência `Open → Low → High → Close`. (Pega o stop antes do alvo).
- Se a ordem é de Venda, assume-se a sequência `Open → High → Low → Close`. (Pega o stop antes do alvo).

### 2.1 Limitações Declaradas (Não-Testáveis em M5)
Após cruzar os CIs com os dados disponíveis, as seguintes regras são **impossíveis de testar perfeitamente em M5** e exigirão adaptação ou serão marcadas como limitações do estudo:
1. **SM3 (Momentum - Voltadinha):** Opera dentro da barra (Tick-by-Tick). O engine usará a heurística OHLC para inferir a voltadinha, mas a precisão será reduzida.
2. **SM5 (Gatilho Precoce):** Opera no último minuto da barra 1. O engine simulará isso assumindo a entrada no `Close` da barra 1.
3. **Filtros Macro/Fluxo:** Regras que exigem leitura de Book/Times&Trades (absorção) ou dados macro não contidos no Parquet (EWZ, DXY, DI1F) ficarão desativadas na primeira rodada até que os dados sejam injetados externamente.

---

## 3. ARQUITETURA DOS MOTORES

O framework será dividido em 5 módulos interconectados.

### 3.1 Data Engine (Gestão de Dados)
Responsável por carregar, limpar e servir os dados.
- **Insumo:** Arquivos `.parquet` processados via `parser_tick_to_m5.py`.
- **Agregação Dinâmica:** Capacidade de gerar barras M15 on-the-fly (Requisito SM5).
- **Indicadores Dinâmicos:** Cálculo em tempo de execução de EMA20, VWAP, ATR, Bollinger, Volume Profile. (Conforme seção 9 do Protocolo).
- **Sincronização WIN/WDO:** Capacidade de iterar dois ativos simultaneamente para checagem de correlação.

### 3.2 Strategy Interface (O Contrato Base)
Uma classe Python abstrata (`BaseStrategy`) que todas as 68 instâncias herdarão.
- `on_bar(bar)`: Método principal chamado a cada nova barra.
- `calculate_sizing(risk, stop_distance)`: Fórmula de lote dinâmico.
- `get_state()`: Retorna o estado atual da máquina de estados.

### 3.3 Execution Engine (O Simulador da B3)
Responsável por preencher as ordens, aplicar custos e slippage.
- **Tipos de Ordem Suportados:**
  - `MARKET`: Executada na abertura da próxima barra.
  - `LIMIT`: Executada se o preço cruzar ou tocar o limite. Sem slippage.
  - `STOP`: Executada se o preço cruzar o stop. **Com slippage**.
  - `OCO_STOP` (Requisito SM9): Duas ordens simultâneas. Executa uma, cancela a outra.
- **Validade (Expiration):** Ordens pendentes que expiram em $N$ barras (Requisito SM6, SM8, SM9, SM11).
- **Slippage:** 1 tick penalizado em TODAS as ordens Market e Stop. (WIN = 5 pts, WDO = 0.5 pts).
- **Custos (Emolumentos + Corretagem):**
  - WIN: R$ 0,50 por contrato (round-trip).
  - WDO: R$ 2,40 por contrato (round-trip).

### 3.4 Portfolio Manager (O Árbitro)
Responsável por gerenciar a exposição global e resolver conflitos entre instâncias (Requisito transversal).
- **Precedência:** Se SM10 (MTR) e SM12 (Spike) dão sinal simultâneo, o Portfolio Manager aprova SM10 e bloqueia SM12.
- **Correlação:** Bloqueia alavancagem direcional dupla em WIN e WDO simultaneamente.
- **Trava Disciplinar:** Desliga SM4 se SM1 e SM4 tomarem stop no mesmo dia.

### 3.5 Metrics Engine (Relatórios)
Responsável por consolidar os resultados.
- **Métricas:** PnL Líquido, Win Rate, Payoff, Profit Factor, Maximum Drawdown, Sharpe Ratio.
- **Curva de Equity:** Geração de gráfico interativo por instância e global.

---

## 4. REQUISITOS TÉCNICOS EXAUSTIVOS (Extraídos dos 12 CIs)

Para garantir completude absoluta, o engine DEVE suportar os seguintes mecanismos encontrados nos CIs:

### 4.1 Máquinas de Estado Complexas
Além do básico (`IDLE`, `ARMED`, `POSITIONED`), o engine suportará estados transitórios:
- `COUNTING`: Conta eventos (ex: 3 pushes do SM11) antes de armar.
- Fases de Tendência: `SPIKE_DETECTED` → `CHANNEL_TIGHT` → `CHANNEL_BROAD` (SM12).
- Fases de Reversão: `TREND_EXHAUSTED` → `TL_BREAK` → `TEST` (SM10).

### 4.2 Mecanismos de Gestão de Ordem e Posição
- **Rearme Automático (SM6, SM10):** Se uma ordem Stop expira, mas a premissa macro se mantém, a ordem é recolocada na próxima signal bar.
- **Stop-and-Reverse / Double Stop (SM8, SM9, SM11):** Fechar a posição perdedora e abrir imediatamente na direção oposta, possivelmente dobrando o lote.
- **Reentrada após Saída 0x0 (SM10):** Permitir novo trade se a saída anterior foi por lateralização.
- **Scale-In (SM6, SM7, SM8, SM12):** Adicionar lotes a uma posição já aberta, recalculando preço médio e stop médio.
- **Scale-Out Múltiplo:** Saídas parciais (ex: 30/20/50 na SM1; 50/25/25 na SM7).
- **Time Stop (SM8, SM9, SM12):** Fechar posição se $N$ barras se passarem sem atingir o alvo (Scalps curtos).
- **Stop de Emergência Absoluto (SM7):** Hard cap financeiro que sobrescreve qualquer stop técnico.
- **Regra da Invalidação Rápida (SM7):** Sair a mercado *antes* de bater no stop se a barra seguinte for uma reversão climática contra a posição.

### 4.3 Requisitos de Localização e Geometria
- **Terços do Range (SM8):** Cálculo dinâmico do terço superior/inferior/médio de uma consolidação.
- **Measured Moves (SM6, SM7, SM9):** Projeção de alvos baseada na amplitude de pernas anteriores ou consolidações.

---

## 5. CRONOGRAMA DE IMPLEMENTAÇÃO (PRÓXIMOS PASSOS)

Com este Blueprint aprovado, a codificação seguirá a seguinte ordem estrita:

1. **Sprint 1:** `data_engine.py` e `execution_engine.py` (Base).
2. **Sprint 2:** `strategy_base.py` e `portfolio_manager.py` (Interface e Árbitro).
3. **Sprint 3:** `metrics_engine.py` (Relatórios).
4. **Sprint 4:** Implementação da SM1 (A Clássica) como Prova de Conceito (PoC).
5. **Sprint 5:** Backtest da SM1 e validação dos números.

*Fim do Documento.*
