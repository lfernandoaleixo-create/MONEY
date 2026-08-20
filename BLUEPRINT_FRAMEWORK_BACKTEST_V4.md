# BLUEPRINT DA ARQUITETURA: FRAMEWORK DE BACKTEST (V4 DEFINITIVA)

> **Autor:** Manus AI
> **Revisor:** Fernando
> **Status:** Documento Completo — Aguardando Aprovação
> **Data:** 19/07/2026

Este documento descreve a arquitetura exaustiva do Framework de Backtest do Projeto MONEY. Ele foi construído após a releitura integral do Diário do Projeto, Manual de Referência, Protocolo de Processamento de Dados, e extração detalhada de requisitos das 68 instâncias mapeadas (SM1 a SM12).

---

## CAPÍTULO 1: FILOSOFIA E DECISÕES DE DESIGN

### 1.1 O Paradigma Event-Driven Híbrido
Backtests quantitativos geralmente adotam uma de duas abordagens:
1. **Vectorized (Vetorizado):** Usa Pandas puro. É extremamente rápido, mas assume que as regras são estáticas e que o estado de uma barra não depende do caminho exato tomado pelas barras anteriores.
2. **Event-Driven (Orientado a Eventos):** Itera barra a barra, simulando um ambiente real de trading.

**Decisão:** O Framework utilizará o paradigma **Event-Driven Híbrido**.
**Justificativa:** Os Contratos de Interface (CIs) do Projeto MONEY contêm regras path-dependent complexas, tais como:
- *Stop-and-Reverse* (SM8, SM9, SM11): Se stopar, virar a mão.
- *OCO Bilateral* (SM9): Duas ordens simultâneas, uma cancela a outra.
- *Trailing Stop Progressivo* (SM7): Stop move em degraus (+80pts, +500pts).
- *Rearme Automático* (SM6, SM10): Ordem expira, mas premissa continua válida.

É matematicamente inviável (e propenso a *look-ahead bias*) vetorizar essas regras. A iteração será feita linha a linha sobre o DataFrame M5, injetando eventos (`on_bar`) na máquina de estados de cada instância.

### 1.2 A Regra do Pessimismo Estrutural (Heurística OHLC)
Como os dados de insumo são barras M5 (Open-High-Low-Close), o caminho exato do preço *dentro* dos 5 minutos é desconhecido. Se uma barra atinge tanto o Stop quanto o Alvo, qual ocorreu primeiro?

**Decisão:** Em caso de ambiguidade intra-barra, o engine **SEMPRE** assumirá a sequência que gera o pior resultado financeiro.
- **Para Compras (Long):** Assume-se `Open → Low → High → Close`. (O preço cai e pega o Stop antes de subir e pegar o Alvo).
- **Para Vendas (Short):** Assume-se `Open → High → Low → Close`. (O preço sobe e pega o Stop antes de cair e pegar o Alvo).

**Justificativa:** Isso garante que o backtest nunca superestime os lucros. Se a estratégia sobreviver ao pior cenário teórico, ela é robusta.

### 1.3 Separação de Responsabilidades (SoC)
A arquitetura é estritamente dividida em 5 motores isolados:
1. **Data Engine:** Fornece os dados. Não sabe nada sobre trading.
2. **Strategy Interface:** Contém a lógica de trading. Não sabe como executar ordens.
3. **Execution Engine:** Executa ordens e cobra taxas. Não sabe por que a ordem foi enviada.
4. **Portfolio Manager:** Resolve conflitos. Não sabe calcular indicadores.
5. **Metrics Engine:** Calcula PnL. Não interage com o mercado.

---

## CAPÍTULO 2: MODELO DE DADOS INTERNO

Para garantir velocidade e tipagem forte, o framework usará `dataclasses` nativas do Python.

### 2.1 Estrutura da Barra (Bar)
A representação de uma barra M5 no engine:

```python
from datetime import date, time

@dataclass
class Bar:
    date: date              # Data do pregão
    time_start: time        # Início da barra (ex: 09:00:00)
    time_end: time          # Fim da barra (ex: 09:04:59)
    open: float
    high: float
    low: float
    close: float
    volume: int             # Volume total de contratos
    trades_count: int       # Número de negócios
    financial_vol: float    # Volume financeiro
    aggressor_buy_qty: int  # Contratos agressão compra
    aggressor_sell_qty: int # Contratos agressão venda
    delta: int              # Saldo de agressão
    rlp_qty: int            # Contratos RLP
    auction_qty: int        # Contratos leilão
    vwap_bar: float         # VWAP da barra atual
    vwap_cumulative: float  # VWAP acumulada do dia
    max_single_trade: int   # Maior trade individual
    cum_delta: int          # Delta acumulado no dia
    bar_number: int         # Número sequencial (1, 2, 3...)
    empty_bar: bool         # Flag de barra vazia

    # Campos Derivados (Calculados pelo Engine)
    @property
    def is_first_bar(self) -> bool:
        return self.bar_number == 1

    @property
    def is_last_bar(self) -> bool:
        return self.time_start >= time(17, 55)
```

### 2.2 Estrutura da Ordem (Order)
Representa uma intenção de negociação:

```python
class OrderType(Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT" # Ativa no stop, preenche no limite (evita slippage extremo em gap)

class OrderStatus(Enum):
    PENDING = "PENDING"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"

@dataclass
class Order:
    id: str                 # UUID único
    instance_id: str        # Ex: "SM1_1_WIN"
    direction: int          # 1 (Compra) ou -1 (Venda)
    order_type: OrderType
    qty: int                # Número de contratos
    price: float            # Gatilho (para LIMIT/STOP). 0.0 para MARKET.
    limit_price: float      # Preço limite (usado apenas se tipo for STOP_LIMIT)
    stop_loss: float        # Stop loss inicial (hard stop)
    take_profit: float      # Alvo inicial
    bars_valid: int         # Expira em N barras (0 = GTC)
    status: OrderStatus = OrderStatus.PENDING
    oco_link_id: str = None # ID da ordem oposta (para cancelamento mútuo)
```

### 2.3 Estrutura da Posição (Position)
Representa um trade ativo no mercado:

```python
@dataclass
class Position:
    instance_id: str
    direction: int
    qty: int
    entry_price: float
    entry_time: time
    stop_loss: float
    take_profit: float
    unrealized_pnl: float = 0.0
```

### 2.4 Estrutura do Trade (Trade)
Representa uma posição executada e encerrada (ou parcial):

```python
@dataclass
class Trade:
    instance_id: str
    direction: int
    entry_time: int
    entry_price: float
    exit_time: int
    exit_price: float
    qty: int
    gross_pnl: float        # (exit - entry) * direction * tick_value
    net_pnl: float          # gross_pnl - comissions - slippage
    exit_reason: str        # "STOP", "TARGET", "TIME_STOP", "REVERSAL"
```

---

## CAPÍTULO 3: FLUXO DE EXECUÇÃO BARRA A BARRA

O coração do Event-Driven Híbrido é o loop principal. A cada nova barra, a seguinte sequência **exata** ocorre:

1. **Atualização do Data Engine:**
   - O Data Engine lê a próxima linha do Parquet e instancia o objeto `Bar`.
   - Indicadores dinâmicos (EMA, ATR, etc.) são atualizados com o `close` da barra.

2. **Resolução de Ordens Pendentes (Execution Engine):**
   - O Execution Engine avalia todas as ordens `PENDING` (LIMIT e STOP) contra a nova `Bar`.
   - Se o preço cruzou o gatilho, a ordem vira `FILLED`. O `Trade` é aberto.
   - O slippage é aplicado imediatamente ao `entry_price`.
   - Se havia uma ordem `OCO_STOP` linkada, ela vira `CANCELLED`.
   - Ordens que atingiram o limite de `bars_valid` viram `EXPIRED`.

3. **Gestão de Posições Abertas (Execution Engine):**
   - O Execution Engine avalia as posições ativas contra a `Bar`.
   - Verifica se o `stop_loss` foi atingido (usando a heurística OHLC).
   - Verifica se o `take_profit` foi atingido.
   - Se atingido, o `Trade` é fechado, PnL calculado e enviado ao Metrics Engine.

4. **Injeção de Eventos nas Instâncias (Strategy Interface):**
   - Para cada instância ativa, o método `on_bar(bar)` é chamado.
   - A instância avalia seus classificadores, vetos e gatilhos.
   - Se a instância decide entrar, ela emite uma nova `Order`.
   - Se a instância decide ajustar stop, ela emite um comando de `update_stop()`.

5. **Arbitragem (Portfolio Manager):**
   - Todas as novas `Orders` geradas no passo 4 são enviadas ao Portfolio Manager.
   - O PM avalia conflitos (ex: SM6 quer comprar, SM7 quer vender).
   - O PM aprova, reduz lote ou rejeita as ordens.
   - Ordens aprovadas entram na fila `PENDING` para a próxima barra.

---

## CAPÍTULO 4: API DA ESTRATÉGIA (BaseStrategy)

Todas as 68 instâncias herdarão da classe abstrata `BaseStrategy`. Isso garante que o engine consiga orquestrá-las sem conhecer a lógica interna de cada uma.

### 4.1 Assinatura da Classe

```python
class BaseStrategy(ABC):
    def __init__(self, config: dict):
        self.instance_id = config['id']
        self.asset = config['asset']        # "WIN" ou "WDO"
        self.state = State.IDLE
        self.position = None                # Objeto Position atual
        self.parameters = config['params']  # Knobs moduláveis
        
    @abstractmethod
    def on_bar(self, bar: Bar, indicators: dict):
        """
        Lógica principal. Chamada a cada nova barra.
        Deve atualizar self.state e emitir ordens via self.submit_order().
        """
        pass
        
    def submit_order(self, order: Order):
        """Envia ordem para o Portfolio Manager."""
        pass
        
    def update_stop(self, new_stop: float):
        """Atualiza o stop loss da posição ativa (Trailing)."""
        pass
        
    def close_position(self, reason: str):
        """Envia ordem a mercado para fechar a posição atual."""
        pass
```

### 4.2 Máquina de Estados Padrão
A `BaseStrategy` implementa os estados básicos, mas as subclasses podem estendê-los:
- `IDLE`: Aguardando setup.
- `ARMED`: Padrão detectado, ordem pendente enviada.
- `POSITIONED`: Ordem preenchida, trade ativo.
- `FINISHED`: Trade encerrado (volta para IDLE na próxima barra).

Estados estendidos disponíveis para subclasses:
- `COUNTING` (SM11): Conta pushes progressivamente (1→2→3) antes de armar.
- `SPIKE_DETECTED` → `CHANNEL_TIGHT` → `CHANNEL_BROAD` (SM12): Ciclo de vida do canal.
- `TREND_EXHAUSTED` → `TL_BREAK_CONFIRMED` → `TEST_IN_PROGRESS` (SM10): Fases da reversão.

### 4.3 Métodos Auxiliares (Helpers)
Além do `on_bar()` abstrato, a `BaseStrategy` oferece métodos concretos que as instâncias podem chamar:

```python
class BaseStrategy(ABC):
    # ... (init e on_bar conforme 4.1) ...

    # === CALLBACKS (chamados pelo Engine, podem ser sobrescritos) ===
    def on_order_filled(self, order: Order, fill_price: float):
        """Chamado quando uma ordem pendente é preenchida."""
        self.state = State.POSITIONED

    def on_order_expired(self, order: Order):
        """Chamado quando uma ordem expira (bars_valid atingido).
        Subclasses podem implementar REARME AUTOMÁTICO aqui."""
        self.state = State.IDLE

    def on_position_closed(self, trade: Trade):
        """Chamado quando a posição é encerrada (stop, alvo, time_stop).
        Subclasses podem implementar REENTRADA ou STOP-AND-REVERSE aqui."""
        self.state = State.FINISHED

    def on_day_start(self, date: int):
        """Chamado na primeira barra de cada dia. Reset de contadores diários."""
        self._bars_since_entry = 0
        self._daily_trades = 0

    def on_day_end(self, date: int):
        """Chamado na última barra do dia. Força encerramento de posições abertas."""
        if self.position is not None:
            self.close_position(reason="END_OF_DAY")

    # === QUERIES (somente leitura) ===
    def get_bars_since_entry(self) -> int:
        """Retorna quantas barras se passaram desde a entrada. Usado para TIME_STOP."""
        return self._bars_since_entry

    def get_daily_pnl(self) -> float:
        """Retorna o PnL líquido acumulado no dia atual. Usado para travas disciplinares."""
        return self._daily_pnl

    def get_position_unrealized_pnl(self, current_price: float) -> float:
        """Retorna o PnL não-realizado da posição aberta."""
        if self.position is None:
            return 0.0
        return (current_price - self.position.entry_price) * self.position.direction

    def get_max_adverse_excursion(self) -> float:
        """Retorna o pior ponto atingido contra a posição (MAE).
        Usado para detectar 'invalidação rápida' (SM7)."""
        return self._mae

    def get_max_favorable_excursion(self) -> float:
        """Retorna o melhor ponto atingido a favor da posição (MFE).
        Usado para trailing stops progressivos."""
        return self._mfe

    # === AÇÕES (modificam estado) ===
    def submit_order(self, order: Order):
        """Envia ordem para o Portfolio Manager. Retorna True se aceita."""
        pass

    def update_stop(self, new_stop: float):
        """Atualiza o stop loss da posição ativa (Trailing).
        O engine NUNCA permite mover o stop para longe da entrada (só aperta)."""
        pass

    def update_target(self, new_target: float):
        """Atualiza o alvo da posição ativa (ex: rebaixar swing→scalp)."""
        pass

    def close_partial(self, qty: int, reason: str):
        """Fecha uma parcela da posição (Scale-Out).
        O engine recalcula o stop médio para o lote remanescente."""
        pass

    def add_to_position(self, qty: int, price: float):
        """Adiciona lote à posição existente (Scale-In).
        O engine recalcula preço médio e stop médio."""
        pass

    def close_position(self, reason: str):
        """Envia ordem a mercado para fechar a posição atual inteira."""
        pass

    def reverse_position(self, new_qty: int):
        """STOP-AND-REVERSE: Fecha a posição atual e abre na direção oposta.
        Usado por SM8, SM9, SM11 (Failed Wedge)."""
        pass
```

### 4.4 O Contrato de Comunicação (Strategy ↔ Engine)
A instância NUNCA acessa o mercado diretamente. Toda comunicação passa pelo engine:

| Direção | Método | Quem Chama | Quando |
|---------|--------|-----------|--------|
| Engine → Strategy | `on_bar()` | Engine | A cada barra |
| Engine → Strategy | `on_order_filled()` | Engine | Quando ordem preenchida |
| Engine → Strategy | `on_order_expired()` | Engine | Quando ordem expira |
| Engine → Strategy | `on_position_closed()` | Engine | Quando posição encerrada |
| Engine → Strategy | `on_day_start()` | Engine | Primeira barra do dia |
| Engine → Strategy | `on_day_end()` | Engine | Última barra do dia |
| Strategy → Engine | `submit_order()` | Strategy | Quando quer entrar |
| Strategy → Engine | `update_stop()` | Strategy | Trailing stop |
| Strategy → Engine | `close_partial()` | Strategy | Scale-out |
| Strategy → Engine | `add_to_position()` | Strategy | Scale-in |
| Strategy → Engine | `reverse_position()` | Strategy | Stop-and-Reverse |


## CAPÍTULO 5: EXECUTION ENGINE (SIMULADOR DA B3)

O Execution Engine é responsável por preencher as ordens com o máximo de realismo possível, aplicando custos operacionais e penalidades por slippage.

### 5.1 Regras de Preenchimento (Fill Rules)
O preenchimento depende do tipo de ordem e da relação entre o preço gatilho e o OHLC da barra atual.

| Tipo de Ordem | Condição de Preenchimento | Preço de Execução (Slippage aplicado) |
|---------------|---------------------------|---------------------------------------|
| **MARKET** | Executa sempre na abertura da próxima barra. | `Open` ± Slippage |
| **LIMIT (Compra)** | Executa se `Low <= Preço Limite`. | `Preço Limite` (Sem slippage) |
| **LIMIT (Venda)** | Executa se `High >= Preço Limite`. | `Preço Limite` (Sem slippage) |
| **STOP (Compra)** | Executa se `High >= Preço Stop`. | `Preço Stop` + Slippage |
| **STOP (Venda)** | Executa se `Low <= Preço Stop`. | `Preço Stop` - Slippage |

### 5.2 Slippage e Custos (Exemplo Numérico)
O projeto definiu um slippage pessimista de 1 tick para todas as ordens que cruzam o book (Market e Stop).

**Valores de Contrato:**
- **WIN (Mini Índice):** 1 tick = 5 pontos = R$ 1,00 por contrato. Custo RT (Emolumentos + Corretagem) = R$ 0,50.
- **WDO (Mini Dólar):** 1 tick = 0,5 pontos = R$ 5,00 por contrato. Custo RT (Emolumentos + Corretagem) = R$ 2,40.

**Exemplo de Trade (WIN):**
- Compra STOP no 120.000 (10 contratos).
- Alvo LIMIT no 120.500.
- **Execução Real:** A compra sofre slippage de 1 tick (+5 pts). Preço de entrada = 120.005.
- **Saída Real:** A venda é LIMIT, não sofre slippage. Preço de saída = 120.500.
- **Gross PnL:** (120.500 - 120.005) = 495 pontos × R$ 0,20/pt × 10 contratos = R$ 990,00.
- **Custos:** R$ 0,50 × 10 contratos = R$ 5,00.
- **Net PnL:** R$ 990,00 - R$ 5,00 = **R$ 985,00**.

### 5.3 Tratamento de Gaps de Abertura
Se uma ordem STOP estava pendente de um dia para o outro (ou em um leilão intraday), e a abertura da nova barra salta o preço do stop (Gap):
- O Execution Engine preencherá a ordem no **Preço de Abertura (Open)** da nova barra, acrescido do slippage padrão.
- Se a ordem for STOP_LIMIT e o Open estiver além do `limit_price`, a ordem **não é preenchida** e permanece pendente (ou é cancelada, dependendo da regra da instância).

### 5.4 Tratamento de Lotes Clonados (Múltiplos Alvos)
Várias instâncias do João Homem (SM1-SM5) dividem a posição em lotes com alvos diferentes (ex: Scalp e Swing).
O engine trata isso de forma transparente:
1. A instância submete **duas ordens separadas** na mesma barra (ex: Ordem 1 = 5 contratos com alvo 100pts; Ordem 2 = 5 contratos com alvo 500pts).
2. O Execution Engine trata como trades independentes.
3. Se o stop for movido (Trailing), a instância deve iterar sobre suas posições abertas e chamar `update_stop()` para ambas.

### 5.5 A Mecânica OCO (One-Cancels-the-Other)
Requisito essencial para a SM9 (Breakout Mode). O engine armazena duas ordens com o mesmo `oco_link_id`.
Quando a barra atualiza, o engine verifica ambas:
- Se o `High` ativa a ordem de Compra, a ordem de Venda é imediatamente marcada como `CANCELLED`.
- O inverso é verdadeiro.

---

## CAPÍTULO 6: PORTFOLIO MANAGER (O ÁRBITRO)

Com 68 instâncias rodando simultaneamente sobre os mesmos dados, o Portfolio Manager (PM) é o árbitro que previne alavancagem suicida e resolve conflitos lógicos.

### 6.1 Regras de Precedência (Conflitos Lógicos)
O PM avalia as ordens submetidas no mesmo milissegundo (mesma barra) e aplica regras estritas:

1. **SM10 (MTR) vs SM12 (Spike & Channel):**
   - Se SM12 quer operar a favor da tendência (overshoot fade) e SM10 quer operar a reversão majoritária, o PM **aprova SM10 e bloqueia SM12**. A exaustão macro tem precedência sobre a continuação micro.
2. **SM6 (Pullback) vs SM7 (Momentum):**
   - Se o gatilho é um spike vertical com volume, PM **aprova SM7 e bloqueia SM6**.
   - Se o gatilho é um pullback profundo em canal amplo, PM **aprova SM6 e bloqueia SM7**.
3. **SM11 (Wedge) vs SM8 (Range Fader):**
   - Se o rompimento falso ocorre em um extremo de consolidação com padrão de cunha, PM **aprova SM11 e bloqueia SM8**.

### 6.2 Tabela Completa de Regras de Precedência
Abaixo estão TODAS as regras de conflito extraídas dos 12 CIs:

| # | Conflito | Regra | Fonte |
|---|----------|-------|-------|
| 1 | SM10 vs SM12 | SM10 (MTR) tem precedência sobre SM12 (exaustão de canal) | CI_SM10, CI_SM12 |
| 2 | SM6 vs SM7 (spike) | SM7 tem precedência se gatilho é spike vertical com volume | CI_SM6, CI_SM7 |
| 3 | SM6 vs SM7 (canal) | SM6 tem precedência se contexto é broad channel com pullback | CI_SM6, CI_SM7 |
| 4 | SM11 vs SM8 | SM11 tem precedência se padrão de cunha em extremo de TR | CI_SM11 |
| 5 | SM11 vs SM9 | SM9 em tendência, SM11 em TR (não conflitam se contexto diferente) | CI_SM11 |
| 6 | SM8 vs SM9 | SM9 tem precedência se origem do padrão é boa; senão SM8 | CI_SM9 |
| 7 | SM8 vs SM4 | Vetar exposição dupla (mesmo trade — falso rompimento em extremo) | CI_SM8 |
| 8 | SM8 vs SM7 | Executar a que acionar gatilho primeiro (FIFO temporal) | CI_SM8 |
| 9 | SM7 → SM12 | Handoff: SM7 opera spike, SM12 assume canal (sequência, não conflito) | CI_SM7, CI_SM12 |
| 10 | SM12 vs SM7 (overshoot) | SM12 tem precedência em overshoot; SM7 em ignição com volume | CI_SM12 |
| 11 | SM11 + SM10 | Confluência máxima (wedge + MTR) — ambos aprovados, lote somado | CI_SM11 |
| 12 | SM7 → SM9 | Sequenciais (spike→compressão) — sem conflito | CI_SM9 |

### 6.3 Gestão de Risco e Correlação (WIN x WDO)

| Regra | Descrição | Fonte |
|-------|-----------|-------|
| Conflito Intra-Ativo | Máximo de 1 posição por ativo. Se SM1_WIN e SM6_WIN querem comprar simultaneamente, a de menor número (SM1) entra, SM6 é bloqueada. | Regra de Portfólio |
| Bloqueio de Alavancagem Dupla | Se PM recebe ordens na mesma direção macro para WIN e WDO simultâneo, reduz lote de ambas pela metade | CI_SM6, SM7, SM9 |
| Trava Disciplinar SM4 | Se SM1 E SM4 tomaram stop no mesmo dia, SM4 é bloqueada até meia-noite | CI_SM4 |
| Limite de Trades Diários | Instâncias com limite (ex: max_daily_trades=2) são bloqueadas após atingir a cota | CIs Bloco 1 |
| Limite de Exposição Total | Máximo de 2 posições abertas simultaneamente (1 WIN + 1 WDO) | Regra de Portfólio |
| Lote Reduzido OCO | SM9 no modo bilateral: lote = 50% do normal (risco bilateral) | CI_SM9 |
| Scalps Permitidos Duplos | SM8 (scalps curtos) pode operar WIN e WDO simultaneamente | CI_SM8 |

### 6.4 O Mecanismo de Handoff (SM7 → SM12)
Quando a SM7 detecta que o spike se transformou em canal (>20 barras sem novo extremo), ela não fecha a posição — ela **transfere a gestão** para a SM12. Na prática:
1. SM7 emite um evento `handoff_to("SM12", position)`.
2. O PM transfere o objeto `Position` da SM7 para a SM12.
3. SM12 assume o trailing stop e os alvos de canal.
4. SM7 volta para `IDLE`.

---

## CAPÍTULO 7: INDICADORES E WARM-UP

Os Parquets M5 fornecem os dados brutos de preço, volume e agressão. Os indicadores derivados devem ser calculados on-the-fly pelo Data Engine.

### 7.1 Período de Aquecimento (Warm-Up)
Para que uma EMA200 seja válida, o engine precisa processar 200 barras antes de permitir que qualquer instância opere.
- **WIN/WDO (M5):** 1 dia tem 108 barras. Um warm-up de 200 barras consome quase 2 dias completos.
- **Decisão:** O engine iniciará a leitura do Parquet 2 dias antes do período de teste oficial (ex: lê a partir de 28/06/2023 para iniciar os trades em 01/07/2023).

### 7.2 Catálogo de Indicadores Dinâmicos
O Data Engine calculará a cada barra os seguintes indicadores, com as fórmulas exatas:

#### 7.2.1 Médias Móveis Exponenciais (EMA)
**Fórmula:** `EMA_t = Close_t * k + EMA_(t-1) * (1 - k)`, onde `k = 2 / (N + 1)`.

| Indicador | Período (N) | Multiplicador (k) | Warm-Up Mínimo | Usado por |
|-----------|:-----------:|:-----------------:|:-------------:|:---------:|
| EMA(9) | 9 | 0.2000 | 9 barras | SM12 |
| EMA(20) | 20 | 0.0952 | 20 barras | SM6, SM7, SM8, SM10, SM12 |
| EMA(21) | 21 | 0.0909 | 21 barras | SM1 |
| EMA(220) | 220 | 0.0090 | 220 barras (~2 dias) | SM6 (filtro H1) |

**Edge Case:** No primeiro dia do Parquet, a EMA será inicializada com a SMA (média aritmética) das primeiras N barras. A partir daí, usa a fórmula recursiva.

#### 7.2.2 Average True Range (ATR)
**Fórmula:**
1. `True Range = max(High - Low, |High - Close_anterior|, |Low - Close_anterior|)`
2. `ATR_t = ATR_(t-1) * (N-1)/N + TR_t * 1/N` (Wilder’s smoothing, N=14)

**Warm-Up:** 14 barras. O primeiro ATR é a média aritmética dos primeiros 14 True Ranges.
**Usado por:** TODAS as instâncias (dimensionamento de lote), SM7 (detecção de volatilidade atípica).

#### 7.2.3 Bollinger Bands
**Fórmula:**
- `Middle = SMA(20)`
- `Upper = Middle + 2 * StdDev(20)`
- `Lower = Middle - 2 * StdDev(20)`

**Warm-Up:** 20 barras.
**Usado por:** SM8 (detecção de range e extremos).

#### 7.2.4 Volume Profile (Intraday)
**Fórmula:** Distribuição de volume por nível de preço, discretizado em buckets de 1 tick.
- `POC (Point of Control)` = nível de preço com maior volume acumulado no dia.
- `Value Area` = faixa que contém 70% do volume total.

**Recalculado:** A cada barra (acumulativo no dia). Reset no início de cada dia.
**Usado por:** SM8 (localização no range), SM9 (identificação de compressão).

#### 7.2.5 Terços do Range
**Fórmula:**
- `Range_High = max(High) das últimas N barras` (N = parâmetro da instância, default 20)
- `Range_Low = min(Low) das últimas N barras`
- `Terço Superior = Range_High - (Range_High - Range_Low) / 3`
- `Terço Inferior = Range_Low + (Range_High - Range_Low) / 3`

**Ativado:** Somente quando o classificador detecta `is_trading_range() == True`.
**Definição Formal de Trading Range:**
O classificador retorna True se:
1. A amplitude total das últimas N barras (`Range_High - Range_Low`) for menor que `2 × ATR(14)`.
2. E NENHUMA das últimas N barras tiver fechado acima ou abaixo de `1.5 × ATR(14)` em relação à `EMA(20)`.
**Usado por:** SM8 (permissão de fade só nos extremos).

#### 7.2.6 Measured Move (Projeção Geométrica)
**Fórmula:** `Alvo = Ponto_de_Rompimento + Amplitude_da_Perna_Anterior`
- Para SM6: `Alvo = Pullback_Low + (Swing_High - Swing_Low)`
- Para SM7: `Alvo = Breakout_Level + Spike_Size`
- Para SM9: `Alvo = Breakout_Level + Pattern_Height`

**Calculado:** Sob demanda pela instância (não é indicador contínuo).

#### 7.2.7 Pontos de Referência (PRs) — Bloco 1
Específicos do João Homem (SM1-SM5):
- `VWAP Diária`: Fornecida diretamente pelo Parquet (`vwap_cumulative`).
- `VWAP Semanal`: Calculada pelo Data Engine mantendo um buffer de volume e preço dos últimos 5 pregões.
- `VWAP Mensal`: Calculada mantendo um buffer dos últimos 22 pregões.
- `Ajuste do dia anterior`: Close da última barra do dia anterior.
- `Máxima/Mínima do dia anterior`: Max(High) e Min(Low) do dia anterior.
- `Ponto Pivô`: `(High + Low + Close) / 3` do dia anterior.

**Calculado:** No `on_day_start()`, usando os buffers mantidos pelo Data Engine.

#### 7.2.8 Tratamento de Dias com Horário Reduzido
O Data Engine não assume 108 barras fixas por dia. Ele processa as barras iterativamente. O encerramento do dia (`on_day_end`) é acionado quando:
- O campo `time_start` for `>= 17:55` (pregão normal).
- OU a data da próxima linha lida no Parquet for diferente da data atual (detecta fechamento antecipado).


## CAPÍTULO 8: LIMITAÇÕES HONESTAS DO MODELO M5

Por mais sofisticado que o engine seja, a ausência de dados *tick-by-tick* puros no momento da execução (para economizar memória) impõe limites físicos ao que pode ser simulado.

### 8.1 A "Voltadinha" (SM3 Momentum)
A instância SM3.1 opera no momento exato em que o preço recua uma fração dentro de uma barra de força em formação.
- **O problema:** Em M5, só vemos a barra fechada. Não sabemos se o recuo aconteceu no minuto 1 ou no minuto 4.
- **A Solução Adotada:** Se a barra fechou forte, mas teve um pavio inferior (ou superior para venda) que atinge o nível da "voltadinha", o engine assumirá que o trade foi ativado. Contudo, a precisão do PnL desta instância específica terá uma margem de erro estimada de 15%.

### 8.2 O "Último Minuto" (SM5 Segunda Barra)
A instância SM5 entra a mercado no último minuto da primeira barra do dia se ela estiver indecisa.
- **O problema:** Não temos resolução de M1 para isolar o minuto 4.
- **A Solução Adotada:** O engine simulará a entrada no `Close` da barra 1. A diferença de preço entre o minuto 4 e o minuto 5 será absorvida como variância do mercado.

### 8.3 Leitura de Absorção (Fluxo Institucional)
Várias instâncias (SM1, SM4, SM10) usam um [GATE_CEREBRO_PENDENTE] para ler absorção passiva no book de ofertas ou ordens iceberg no Times & Trades.
- **O problema:** O Parquet M5 só possui `aggressor_buy_qty` e `aggressor_sell_qty`. Não temos a profundidade do book.
- **A Solução Adotada:** Este filtro específico ficará DESLIGADO na primeira rodada de backtest. Será avaliado posteriormente se o `delta` extremo na barra pode servir como proxy para absorção.

---

## CAPÍTULO 9: INTEGRAÇÃO DE DADOS EXTERNOS (MACRO)

Os CIs definem filtros que dependem de ativos externos. Como o Parquet só contém WIN e WDO, o Data Engine precisa de um injetor de dados.

### 9.1 Os Ativos Necessários
1. **EWZ (iShares MSCI Brazil ETF):** Proxy para o fluxo estrangeiro. Usado na SM1 e SM5.
2. **DXY (U.S. Dollar Index):** Proxy para a força global do dólar. Usado na SM1 e SM5.
3. **DI1F (Juros Futuros):** Contexto macroeconômico.
4. **S&P 500 Futures:** Filtro de correlação.

### 9.2 O Mecanismo de Injeção
Antes de iniciar o backtest, um script auxiliar (`fetch_macro_data.py`) fará o download das séries temporais diárias (ou intradiárias, se disponíveis via API gratuita) desses ativos via Yahoo Finance.
O Data Engine lerá esse CSV secundário e, a cada início de dia (09:00), atualizará um dicionário `MacroContext` que será passado para a `BaseStrategy` na função `on_bar`.

*Nota: Se a resolução for diária (fechamento anterior), o filtro será estático para o dia inteiro.*

---

## CAPÍTULO 10: VALIDAÇÃO E AUDITORIA DO ENGINE

Como garantir que o motor de backtest não tem bugs e que os resultados não são ilusórios?

### 10.1 Unit Tests (Testes Unitários)
O código do framework será acompanhado de uma suíte de testes rígida usando `pytest`. Cada módulo terá seu próprio arquivo de testes:

| # | Teste | Módulo | O que Verifica |
|---|-------|--------|----------------|
| 1 | test_slippage_stop | Execution Engine | Ordem STOP penalizada em 1 tick |
| 2 | test_slippage_market | Execution Engine | Ordem MARKET penalizada em 1 tick |
| 3 | test_limit_no_slippage | Execution Engine | Ordem LIMIT sem penalidade |
| 4 | test_oco_cancel | Execution Engine | Ordem oposta cancelada ao preencher uma |
| 5 | test_ohlc_pessimism_long | Execution Engine | Long: stop atingido antes do alvo em ambiguidade |
| 6 | test_ohlc_pessimism_short | Execution Engine | Short: stop atingido antes do alvo em ambiguidade |
| 7 | test_order_expiration | Execution Engine | Ordem expira após N barras |
| 8 | test_cost_win | Execution Engine | Custo RT = R$ 0,50 por contrato WIN |
| 9 | test_cost_wdo | Execution Engine | Custo RT = R$ 2,40 por contrato WDO |
| 10 | test_trailing_only_tightens | Strategy Base | Stop só pode apertar, nunca afrouxar |
| 11 | test_scale_out_recalculates | Strategy Base | Parcial recalcula lote remanescente |
| 12 | test_scale_in_recalculates | Strategy Base | Adição recalcula preço médio |
| 13 | test_end_of_day_close | Strategy Base | Posição aberta é fechada na última barra |
| 14 | test_pm_blocks_duplicate | Portfolio Manager | PM bloqueia exposição dupla SM8 vs SM4 |
| 15 | test_pm_precedence_sm10 | Portfolio Manager | SM10 tem precedência sobre SM12 |
| 16 | test_pm_trava_sm4 | Portfolio Manager | SM4 bloqueada após SM1+SM4 perderem no dia |
| 17 | test_ema_warmup | Data Engine | EMA só é válida após N barras |
| 18 | test_atr_formula | Data Engine | ATR confere com cálculo manual |
| 19 | test_handoff_sm7_sm12 | Portfolio Manager | Posição transferida corretamente |
| 20 | test_reverse_position | Strategy Base | Stop-and-Reverse fecha e abre oposto |

### 10.2 Smoke Test por Instância
Antes de rodar o backtest completo, cada instância passará por um **smoke test** de 5 dias (540 barras):
1. Rodar a instância contra 5 dias aleatórios de dados reais.
2. Verificar que ela não crashou (sem exceções).
3. Verificar que ela gerou pelo menos 1 trade (se não gerou, revisar o classificador).
4. Verificar que o PnL não é absurdo (ex: > R$ 100.000 em 5 dias = bug).
5. Verificar que o estado final é IDLE (não ficou preso em ARMED ou POSITIONED).

### 10.3 Walk-Forward Analysis (WFA)
Para evitar *curve-fitting* (superotimização dos parâmetros), o backtest não será rodado nos 3 anos de uma vez.

| Período | Uso | Duração |
|--------|-----|:-------:|
| Jul/2023 — Dez/2024 | **In-Sample** (calibração de parâmetros) | 18 meses |
| Jan/2025 — Jul/2026 | **Out-of-Sample** (validação cega) | 18 meses |

**Critério de Aprovação:** Uma instância só é considerada válida se o Profit Factor no Out-of-Sample for >= 70% do Profit Factor no In-Sample. Se cair mais de 30%, há evidência de overfitting.

### 10.4 Monte Carlo Simulation
Após o backtest, os trades serão embaralhados 10.000 vezes (bootstrap) para gerar uma distribuição de drawdowns possíveis. Isso responde à pergunta: "Qual o pior drawdown que posso esperar com 95% de confiança?"

### 10.5 O Log de Rastreabilidade
Cada trade executado gerará um log detalhado contendo:
```
[2024-03-15 09:35] [SM1_1_WIN] [ENTRY] Price=120005 Reason=STOP_FILLED State={EMA21=119800, ATR=450, VWAP=119950}
[2024-03-15 10:15] [SM1_1_WIN] [EXIT] Price=120500 Reason=TARGET_1 PnL=+R$985.00
```
Se o Fernando duvidar de um trade específico, ele poderá abrir o gráfico no ProfitChart no dia exato e confrontar com o log do engine. Cada linha do log é uma prova auditável.


## CAPÍTULO 11: PERFORMANCE E ESCALABILIDADE

O projeto processará 68 instâncias sobre 162.108 barras (WIN + WDO).

### 11.1 Estimativa de Tempo de Execução
No paradigma Event-Driven, o gargalo é o loop do Python.
- 162.108 barras × 68 instâncias = ~11 milhões de avaliações `on_bar`.
- Se cada avaliação levar 0.1 milissegundos, um backtest completo levará **~18 minutos**.
- Durante a otimização (testar 10 variações de um parâmetro), o tempo salta para horas.

### 11.2 Otimizações (Cython / Numba)
Para mitigar a lentidão do Python puro, as funções matemáticas pesadas (cálculo de EMA, ATR, detecção de Pivot) serão isoladas e compiladas usando `Numba` (`@jit`). O loop principal de eventos será mantido em Python para flexibilidade.

---

## CAPÍTULO 12: FORMATO DE SAÍDA E RELATÓRIOS

O Metrics Engine será responsável por agregar os dados dos trades e gerar saídas consumíveis.

### 12.1 Saída Bruta (Raw Data)
Ao final do backtest, um arquivo `trades_log.csv` será gerado contendo cada trade executado, permitindo que o Fernando importe os dados para o Excel ou Power BI.
**Colunas:** `TradeID, InstanceID, Asset, Direction, EntryTime, EntryPrice, ExitTime, ExitPrice, Qty, GrossPnL, NetPnL, ExitReason, MaxFavorableExcursion, MaxAdverseExcursion`.

### 12.2 Relatório Consolidado (JSON e Markdown)
Um relatório executivo será gerado para cada instância, contendo as métricas-chave (conforme Parte VII do Manual de Referência):
- **Win Rate:** `%` (Alvo > 50%)
- **Expectância:** `R$` (Alvo > 0)
- **Profit Factor:** `Ratio` (Alvo > 1.5)
- **Maximum Drawdown:** `% e R$` (Alvo < 20%)
- **Sharpe Ratio:** `Ratio` (Alvo > 1.0)
- **Fração de Kelly:** `%`

### 12.3 Curva de Equity
O engine usará `matplotlib` ou `plotly` para gerar gráficos PNG/HTML da curva de capital (Equity Curve) de cada instância individualmente, e uma curva global do portfólio.

---

## CAPÍTULO 13: CRONOGRAMA DE IMPLEMENTAÇÃO (SPRINTS)

A construção do código será feita em 5 Sprints sequenciais, com testes de unidade a cada passo.

### Sprint 1: A Fundação (Data & Execution)
- Codificar `data_engine.py` (Leitor de Parquet, agregador M15, indicadores).
- Codificar `execution_engine.py` (Mecânica de ordens, OCO, slippage, heurística OHLC).
- *Entregável:* Testes unitários passando.

### Sprint 2: A Interface e o Árbitro (Strategy & Portfolio)
- Codificar `strategy_base.py` (Máquina de estados, métodos abstratos).
- Codificar `portfolio_manager.py` (Regras de precedência, bloqueio de alavancagem dupla).
- *Entregável:* Framework capaz de rodar uma estratégia "Dummy" (compra aleatória).

### Sprint 3: Relatórios (Metrics Engine)
- Codificar `metrics_engine.py` (Cálculo de Sharpe, DD, geração de CSV e gráficos).
- *Entregável:* Framework gerando relatórios completos para a estratégia Dummy.

### Sprint 4: Prova de Conceito (A Clássica)
- Codificar `sm1_a_classica.py` herdando de `BaseStrategy`.
- Traduzir o pseudo-código do CI SM1 para Python puro.
- *Entregável:* Instância SM1 pronta para rodar.

### Sprint 5: O Primeiro Backtest Real
- Rodar a SM1 contra os 3 anos de WIN e WDO.
- Validar se o PnL faz sentido e se a curva de equity está correta.
- *Entregável:* Relatório final da SM1. (A partir daqui, é só plugar as outras 67 instâncias).

---
*Fim do Documento.*
