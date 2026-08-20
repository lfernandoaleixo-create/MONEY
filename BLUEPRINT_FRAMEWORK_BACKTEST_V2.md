# BLUEPRINT TÉCNICO EXAUSTIVO: FRAMEWORK DE BACKTEST — PROJETO MONEY

**Autor:** Manus AI
**Data:** 18/07/2026
**Status:** Para Aprovação do Fernando
**Objetivo:** Especificação arquitetural rigorosa do Motor de Backtest (Etapa 3), incluindo decisões de design, custos reais B3, edge cases, limitações matemáticas e cronograma de Sprints.

---

## 1. FUNDAMENTOS ARQUITETURAIS (A DECISÃO DE DESIGN)

### 1.1. O Dilema: Vectorized vs Event-Driven
O backtesting quantitativo possui dois paradigmas principais:
- **Vectorized (Lote via Pandas):** Processa o dataset inteiro de uma vez usando matrizes. É extremamente rápido, mas estruturalmente incapaz de lidar com lógicas "path-dependent" (ex: trailing stops dinâmicos, parciais em níveis de preço, reentradas). Além disso, é notório por introduzir *Look-Ahead Bias* (espiar o futuro acidentalmente) [1].
- **Event-Driven (Orientado a Eventos):** Simula o mercado cronologicamente, injetando uma barra por vez em uma fila (Queue) e processando as ordens como uma corretora real. É mais lento, mas garante realismo absoluto e previne o Look-Ahead Bias [1] [2].

### 1.2. A Decisão para o Projeto MONEY
Devido à extrema complexidade da gestão de posição dos 12 Contratos de Interface (CIs) — que incluem *scale-out* em 3 níveis (SM6), *trailing stops* em pivôs estruturais, regra "Panguou" (SM1), lotes clonados e *breakevens* dinâmicos —, **o paradigma Vectorized é matematicamente inviável**.

O Framework será **Event-Driven Híbrido**.
- **Híbrido porque:** O cálculo de indicadores (EMA20, SMA200, ATR, VWAP) será pré-calculado de forma vetorizada no momento do carregamento dos Parquets (Data Engine), poupando CPU.
- **Event-Driven porque:** O loop de simulação iterará linha por linha, alimentando as instâncias de trading (Strategy Interface) e o simulador da bolsa (Execution Engine) sequencialmente.

---

## 2. COMPONENTES DO MOTOR (A FÁBRICA DE CLASSES)

O framework será dividido em 5 motores independentes (desacoplados) para facilitar testes unitários e manutenção.

### 2.1. Data Engine (Motor de Dados)
Responsável por carregar, higienizar e injetar os dados no loop.
- **Entrada:** Arquivos Parquet (ex: `WIN_2024_M5.parquet` com 27.108 barras e 21 colunas).
- **Pré-Processamento:**
  - Cálculo vetorizado de médias móveis (EMA20, EMA220, SMA200).
  - Cálculo do ATR (Average True Range) de 10 e 20 períodos.
  - Injeção de Pontos de Referência (PRs) dinâmicos: Fechamento, Máxima e Mínima do dia anterior (`shift(1)` agrupado por data).
  - Cálculo do Gap de Abertura (diferença entre o fechamento de D-1 e a abertura de D).
- **Tratamento de Feriados:** Barras vazias (`empty_bar=True`) serão mantidas para preservar o fluxo temporal, mas ignoradas pelos cálculos de médias para não achatar os indicadores.

### 2.2. Strategy Interface (O Contrato Base)
Para que o motor consiga rodar 68 instâncias diferentes sem "saber" o que cada uma faz, todas herdarão da classe abstrata `BaseStrategy`. Esta classe impõe os métodos que cada CI deve implementar obrigatoriamente.

```python
class BaseStrategy:
    def __init__(self, params):
        self.params = params
        self.state = "IDLE"      # IDLE, ARMED, POSITIONED, FINISHED
        self.position = None     # Objeto Position (lotes, preço médio, stop, alvos)
        
    def check_classifier(self, bar, indicators):
        # Lógica da Seção 1 dos CIs (LIGA/DESLIGA)
        raise NotImplementedError
        
    def check_vetos(self, bar, indicators):
        # Lógica da Seção 2 dos CIs (Filtros de Aborto)
        raise NotImplementedError
        
    def calculate_triggers(self, bar, indicators):
        # Retorna: OrderType (LIMIT, STOP, MARKET), Price, ExpirationBars
        raise NotImplementedError
        
    def manage_position(self, bar, position):
        # Lógica de Trailing Stop, Parciais (Scale Out) e Breakeven
        raise NotImplementedError
```

### 2.3. Execution Engine (Simulador da B3)
Este motor recebe ordens (OrderEvent) da Strategy Interface e as processa contra a barra atual do Data Engine, emitindo FillEvents (Execuções).

**Regras de Preenchimento (Fill Logic):**
- **Ordem Market (A Mercado):** Preenchida no preço de abertura (`open`) da barra *seguinte* à emissão da ordem. Slippage aplicado.
- **Ordem Limit (Limitada):** Preenchida no preço limite estipulado, APENAS se a mínima da barra (para compra) for igual ou inferior ao limite, ou a máxima (para venda) for igual ou superior. Zero slippage.
- **Ordem Stop (Gatilho):** Preenchida no preço de gatilho, APENAS se o preço cruzar o gatilho durante a barra. Slippage aplicado.

**Custos Operacionais Reais (B3 2024-2026) [3] [4]:**
- **WIN (Mini Índice):** Emolumentos + Taxa de Registro = ~R$ 0,25 por contrato/perna. Custo *Round-Trip* = **R$ 0,50 por contrato**.
- **WDO (Mini Dólar):** Emolumentos + Taxa de Registro = ~R$ 1,20 por contrato/perna. Custo *Round-Trip* = **R$ 2,40 por contrato**.
- **Corretagem:** Assumida R$ 0,00 (padrão de mercado para RLP/Day Trade).

**Slippage (Deslizamento):**
- Será aplicado 1 tick de slippage padrão (5 pontos no WIN = R$ 1,00; 0,5 pontos no WDO = R$ 5,00) em todas as ordens Market e Stop.

### 2.4. State Machine (Gestor de Estado)
Controla a sanidade do fluxo. Uma instância não pode enviar ordem de compra se estiver `POSITIONED`. O fluxo estrito é:
`IDLE` → (Classificador) → `ARMED` → (Gatilho) → `POSITIONED` → (Stop/Alvo/Fim do Dia) → `FINISHED` → (Reset) → `IDLE`.

### 2.5. Metrics Engine (Motor de Relatórios)
Ao final do loop sobre as 162.108 barras, o motor processa o `TradeLog` (lista de todos os FillEvents) e calcula [5] [6]:
- **Gross PnL / Net PnL:** Lucro bruto e líquido (após custos).
- **Maximum Drawdown:** Pior queda percentual e financeira do pico ao vale.
- **Sharpe Ratio Anualizado:** `(Retorno Médio - RiskFree) / Desvio Padrão * sqrt(252)`.
- **Win Rate & Payoff:** Taxa de acerto e razão Média de Ganho / Média de Perda.
- **Expectância Matemática:** O valor esperado por trade.

---

## 3. EDGE CASES E LIMITAÇÕES MATEMÁTICAS (A REALIDADE)

### 3.1. A Ambiguidade Intra-Barra (O "Falso Positivo")
**O Problema:** Como estamos usando dados M5 (OHLC), se uma instância estiver posicionada com Stop em 130.000 e Alvo em 130.500, e a barra atual tiver Mínima de 129.900 e Máxima de 130.600, o preço cruzou AMBOS os limites dentro dos mesmos 5 minutos. O backtest tradicional não sabe quem foi atingido primeiro, podendo gerar lucros fictícios [7].

**A Solução (Heurística OHLC Estrita):**
O Execution Engine inferirá a trajetória do preço baseada na relação Open/Close da barra:
- **Se Barra de Alta (Close > Open):** O caminho assumido é `Open → Low → High → Close`.
  - Se o Stop estiver abaixo do Open, ele é atingido *antes* do Alvo (que estaria acima). O trade registra Loss.
- **Se Barra de Baixa (Close < Open):** O caminho assumido é `Open → High → Low → Close`.
  - Se o Stop estiver acima do Open, ele é atingido *antes* do Alvo. O trade registra Loss.
- **Se ambos (Stop e Alvo) estiverem no mesmo lado do Open:** O motor adota o *Worst-Case Scenario* (Pior Cenário) e executa o Stop primeiro. Isso garante que o backtest seja pessimista e nunca superestime os lucros.

### 3.2. A Regra do Fim do Dia (Time Stop)
O day trade na B3 exige zeragem. O motor forçará a liquidação a mercado (Market Order) de qualquer posição aberta às **17:50** (penúltima barra do dia), independente de alvos ou stops técnicos.

### 3.3. Ordens Pendentes (Expirations)
Instâncias como a SM6 (Pullback Trend) deixam ordens Stop pendentes nos topos/fundos. O Execution Engine implementará um `bars_valid` (validade em barras). Se a ordem não for preenchida em X barras (definido pelo CI), ela é cancelada e a instância volta para `IDLE`.

---

## 4. CRONOGRAMA DE DESENVOLVIMENTO (SPRINTS)

A codificação da Etapa 3 será dividida em 3 Sprints:

**Sprint 1: O Esqueleto (Data & Execution)**
- Implementar `data_engine.py` (leitura de Parquet e pré-cálculo de PRs/EMA/ATR).
- Implementar `execution_engine.py` (simulador de ordens, heurística OHLC, custos B3).

**Sprint 2: A Inteligência (Strategy & Metrics)**
- Implementar `base_strategy.py` (a classe mãe).
- Implementar `metrics_engine.py` (cálculo de Drawdown, Sharpe, Win Rate).

**Sprint 3: A Prova de Fogo (SM1)**
- Codificar a Instância 1.1 (A Clássica de Tendência WIN) herdando de `BaseStrategy`.
- Rodar o backtest completo de 2024 para o WIN.
- Extrair o relatório de métricas para validar se a "física" do motor está perfeita (slippage cobrado, stops respeitados, heurística OHLC funcionando).

---

## REFERÊNCIAS
[1] Interactive Brokers Quant News. "A Practical Breakdown of Vector-Based vs. Event-Based Backtesting."
[2] Kimutai, Tim. "How I Built an Event-Driven Backtesting Engine in Python." Medium, 2025.
[3] B3 S.A. "Tarifas de Dólar dos Estados Unidos - Futuros de Dólar."
[4] Santander Corretora. "O que são emolumentos, taxa de registro e liquidação?"
[5] Investopedia. "Sharpe Ratio: Definition, Formula, and Examples."
[6] QuantStart. "Sharpe Ratio for Algorithmic Trading Performance Measurement."
[7] SSRN Paper #6240638. "When Backtests Guess: How Trading Platforms Silently Inject Bias."
