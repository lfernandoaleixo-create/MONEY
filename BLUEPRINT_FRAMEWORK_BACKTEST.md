# BLUEPRINT TÉCNICO: FRAMEWORK DE BACKTEST — PROJETO MONEY

**Autor:** Manus AI
**Data:** 18/07/2026
**Objetivo:** Especificação técnica da Etapa 3 — Arquitetura do Motor de Backtest para o Projeto MONEY.

---

## 1. VISÃO GERAL DA ARQUITETURA

O Framework de Backtest do Projeto MONEY é um motor de simulação *event-driven* (orientado a eventos) adaptado para processamento em lote (vectorized/iterative) de barras M5. Ele foi projetado para ler os dados Parquet gerados na Etapa 1 e simular as 68 instâncias de trading definidas na Etapa 2.

O framework será construído em **Python 3.12** utilizando `pandas` e `pyarrow` para máxima performance de I/O, com uma arquitetura modular dividida em 5 componentes principais:

1. **Data Engine (Motor de Dados):** Carrega e gerencia os Parquets.
2. **Execution Engine (Motor de Execução):** Simula a bolsa (ordens, preenchimento, slippage, custos).
3. **Strategy Interface (Contrato de Instância):** A classe base que todas as 68 instâncias herdam.
4. **State Machine (Gestor de Estado):** Controla o ciclo de vida do trade (IDLE → ARMED → POSITIONED → FINISHED).
5. **Metrics Engine (Motor de Relatórios):** Calcula PnL, Drawdown, Sharpe, Win Rate e gera a curva de equity.

---

## 2. COMPONENTES DO SISTEMA

### 2.1. Data Engine
Responsável por carregar os arquivos Parquet (WIN e WDO de 2023 a 2026) e fornecer um iterador eficiente.
- **Input:** Arquivos `.parquet` contendo 21 colunas (OHLCV, delta, vwap, etc.).
- **Processamento:** 
  - Pré-cálculo de indicadores técnicos base (médias, ATR) necessários para todas as instâncias para evitar recálculo a cada barra.
  - Injeção de "Pontos de Referência" (PR) estáticos (máxima/mínima do dia anterior, ajuste, fechamento).
- **Output:** Um gerador que entrega o estado atual do mercado (a barra atual + histórico recente) para o Execution Engine.

### 2.2. Strategy Interface (O "Plugin" das Instâncias)
Cada uma das 68 instâncias será uma classe Python que herda de `BaseStrategy`. Esta classe impõe o cumprimento do Contrato de Interface (Etapa 2).

```python
class BaseStrategy:
    def __init__(self, params):
        self.params = params
        self.state = "IDLE"
        self.position = None
        
    def check_classifier(self, market_data):
        # Retorna LIGADO ou DESLIGADO
        pass
        
    def check_vetos(self, market_data):
        # Retorna True se houver veto
        pass
        
    def calculate_triggers(self, market_data):
        # Retorna o preço de gatilho e tipo de ordem
        pass
        
    def calculate_stops_and_targets(self, entry_price, market_data):
        # Retorna dicionário com stop_loss e take_profit
        pass
        
    def manage_position(self, market_data, position):
        # Lógica de trailing stop, breakeven, parciais
        pass
```

### 2.3. Execution Engine (O Simulador da B3)
Este é o coração do backtest. Ele recebe as ordens das instâncias e simula a execução com base nas regras do mercado real.

- **Regras de Preenchimento (Fill Logic):**
  - *Ordem Limit:* Preenchida se o preço cruzar o limite.
  - *Ordem Stop:* Preenchida se o preço cruzar o gatilho.
  - *Ordem Market:* Preenchida no preço de abertura da barra seguinte.
  - *Intra-barra (Tick-by-Tick proxy):* Como os dados são M5, o motor usa a sequência OHLC (Open → High → Low → Close para barras de alta, e Open → Low → High → Close para barras de baixa) para determinar se o stop foi atingido antes do alvo dentro da mesma barra.
- **Slippage (Deslizamento):** 
  - 1 tick de slippage padrão em ordens Stop e Market.
  - 0 slippage em ordens Limit.
- **Custos (Corretagem e Emolumentos):**
  - WIN: R$ 0,25 por minicontrato (ida e volta).
  - WDO: R$ 1,20 por minicontrato (ida e volta).
  - *Nota:* Os valores exatos serão parametrizáveis.

### 2.4. State Machine (Máquina de Estados)
Gerencia o fluxo lógico definido nos CIs:
1. **IDLE:** Instância inativa, aguardando setup.
2. **ARMED:** Classificador LIGADO, aguardando gatilho de entrada.
3. **POSITIONED:** Ordem executada, monitorando stops e alvos.
4. **ABORTED:** Veto acionado ou tempo limite expirado (retorna para IDLE).
5. **FINISHED:** Trade encerrado por Stop, Gain ou Tempo (retorna para IDLE).

### 2.5. Metrics Engine
Ao final da simulação, processa o log de trades (Trade Log) e gera:
- **Métricas Globais:** PnL Líquido, Gross Profit, Gross Loss.
- **Métricas de Risco:** Maximum Drawdown (R$ e %), Sharpe Ratio, Fator de Lucro (Profit Factor).
- **Métricas de Eficiência:** Win Rate (%), Payoff Médio (Média de Gain / Média de Loss), Média de barras no trade.
- **Saída:** Arquivo CSV com o Trade Log completo e um relatório em Markdown/JSON com as estatísticas consolidadas.

---

## 3. FLUXO DE EXECUÇÃO (O LOOP PRINCIPAL)

O backtest opera em um loop principal que itera sobre o DataFrame M5:

```text
PARA CADA barra no histórico de dados:
    1. Atualizar o estado do mercado (preço atual, indicadores).
    2. PARA CADA instância instanciada:
        a. Se estado == POSITIONED:
            - Execution Engine verifica se Stop ou Alvo foi atingido.
            - Se sim, encerra trade, calcula PnL, estado = FINISHED.
            - Se não, chama manage_position() para ajustar trailing stops.
        b. Se estado == ARMED:
            - Execution Engine verifica se Gatilho foi atingido.
            - Se sim, executa ordem, calcula custos, estado = POSITIONED.
            - Se não, verifica se condição de ARMED expirou (estado = IDLE).
        c. Se estado == IDLE ou FINISHED:
            - Chama check_classifier(). Se LIGADO, chama check_vetos().
            - Se não houver veto, estado = ARMED, calcula Gatilho, Stop e Alvo.
```

---

## 4. DESAFIOS TÉCNICOS E SOLUÇÕES

### 4.1. O Problema da Resolução Intra-Barra (O "Falso Positivo")
**Problema:** Em uma barra M5 grande, o preço pode atingir tanto o alvo quanto o stop. Quem foi atingido primeiro?
**Solução (Heurística OHLC):**
- Se a barra for de alta (Close > Open): Assumimos que o caminho foi Open → Low → High → Close. Se o stop estiver abaixo do Open e o alvo acima, o stop é atingido primeiro.
- Se a barra for de baixa (Close < Open): Assumimos Open → High → Low → Close.
- *Exceção:* Para instâncias como a SM3 (Momentum) que operam intra-barra, o motor permitirá a injeção de lógicas customizadas baseadas nos pavios (wicks) para inferir a sequência de preços.

### 4.2. Integração com o Cérebro (Etapa 5)
O framework foi desenhado para ser executado de duas formas:
1. **Modo Isolado (Etapa 4):** Roda 1 instância por vez, com capital infinito, para extrair a estatística bruta do setup.
2. **Modo Orquestrado (Etapa 6):** O Cérebro (Orquestrador) rodará "por cima" do loop principal, controlando o capital global, ativando/desativando instâncias com base no Filtro Macro (EWZ/DXY) e gerenciando a concorrência (ex: não entrar comprado no SM1 e vendido no SM4 ao mesmo tempo).

---

## 5. PRÓXIMOS PASSOS (CRONOGRAMA DE DESENVOLVIMENTO)

Após a aprovação deste Blueprint, a codificação seguirá a seguinte ordem:

1. **Sprint 1:** Criar `data_engine.py` e `execution_engine.py`.
2. **Sprint 2:** Criar `base_strategy.py` e `metrics_engine.py`.
3. **Sprint 3:** Implementar 1 instância de teste (ex: SM1 - A Clássica 1.1) e rodar contra 1 mês de dados (ex: WIN Jan/2024) para validar a física do simulador.
4. **Sprint 4:** Ajustes finais de slippage e custos com base na validação.
