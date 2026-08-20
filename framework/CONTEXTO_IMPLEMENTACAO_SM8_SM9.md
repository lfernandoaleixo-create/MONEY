# Contexto para Implementação SM8 e SM9 — Onda 3

## INTERFACE DO FRAMEWORK (base_strategy.py)

### Construtor:
```python
def __init__(self, config: dict):
    # config keys: 'id', 'asset', 'params', 'max_daily_trades', 'time_stop_bars', 'allowed_directions', 'lot_size', 'description'
    self.instance_id = config['id']
    self.asset = config['asset']
    self.parameters = config.get('params', {})
    self.lot_size = config.get('lot_size', 1)
    self.state = State.IDLE  # IDLE → ARMED → POSITIONED → FINISHED
```

### Métodos de Ação:
- `submit_order(order: Order)` — submete ordem, transita para ARMED
- `update_stop(new_stop: float)` — trailing (só aperta)
- `update_target(new_target: float)` — ajustar alvo
- `close_partial(qty, reason)` — scale out
- `close_position(reason=ExitReason.END_OF_DAY)` — fecha tudo
- `cancel_pending_orders()` — cancela ordens pendentes
- `reverse_position()` — CUIDADO: interface incompatível com engine, NÃO USAR

### Callbacks:
- `on_order_filled(order, fill_price)` — transita para POSITIONED
- `on_order_expired(order)` — volta para IDLE
- `on_position_closed(trade)` — transita para FINISHED
- `on_day_start(date)` — reset contadores
- `on_day_end(date)` — fecha posição aberta

### Queries:
- `can_trade()` — verifica se pode operar
- `get_bars_since_entry()` — barras desde entrada
- `is_positioned()`, `is_armed()`, `is_idle()`

### Trailing BE:
```python
def _aplicar_trailing_be(self, bar, indicators):
    # Move stop para breakeven após 1R
```

## EXECUTION ENGINE — OCO

OCO NÃO é um OrderType. São duas ordens STOP com o mesmo `oco_link_id`:
```python
buy_order = Order(direction=1, order_type=OrderType.STOP, price=120100, oco_link_id="OCO_1")
sell_order = Order(direction=-1, order_type=OrderType.STOP, price=119900, oco_link_id="OCO_1")
# Quando uma preenche, a outra é cancelada automaticamente
```

## EXECUTION ENGINE — REVERSE POSITION

```python
closed_trade, new_pos = engine.reverse_position(
    instance_id="SM8_1_WIN",
    new_qty=10,
    new_direction=-1,
    bar=bar,
    new_stop=120000,
    new_target=119500,
)
```
NÃO usar base_strategy.reverse_position() — interface incompatível.

## ORDER MODEL:
```python
Order(
    instance_id="",
    direction=1,  # +1 long, -1 short
    order_type=OrderType.STOP,  # MARKET, LIMIT, STOP, STOP_LIMIT
    price=0.0,
    qty=10,
    stop_loss=0.0,
    take_profit=0.0,
    bars_valid=2,  # Expiração em barras
    oco_link_id="",  # Para OCO
)
```

## HELPERS DISPONÍVEIS:

### regime_classifier.py:
- `classify_regime(bars, indicators, ...)` → RegimeResult
- `MarketRegime.CONSOLIDATION` — Trading Range (SM8 opera aqui)
- `MarketRegime.TREND_BULL/BEAR` — Tendência (SM8 NÃO opera)
- `can_trade_range_strategy(regime_result)` → bool

### pattern_detection.py:
- `is_trading_range(bars, atr, min_bars, max_amplitude_atr, min_overlap_pct)` → bool
- `is_breakout_bar(bar, level, direction, min_body_pct, ...)` → bool
- `is_failed_breakout(breakout_bar, bars_after, direction, max_bars_to_fail)` → FailedBreakoutResult
- `is_candle_forca(bar, recent_ranges, prs_list, ...)` → CandleForceResult

## SM8 — RANGE FADER / FAILED BREAKOUT

### Conceito:
- Operar CONTRA falsos rompimentos em Trading Ranges
- Regime: CONSOLIDATION (is_trading_range = True)
- Gatilho: preço rompe extremo do range → reverte → entrada contrária
- Localização: só vender no terço superior, só comprar no terço inferior
- Stop: extremo da barra de falha + 1 tick
- Alvo: 1:1 (scalp) ou meio do range
- Tempo máximo: 5 barras

### Parâmetros Calibráveis:
- TR detection: min_bars (10-20), max_amplitude_atr (1.5-3.0), min_overlap_pct (0.50-0.70)
- Failed BO: max_bars_to_fail (1-3)
- Entry: STOP (padrão)
- Stop: extremo da falha + buffer
- Target: 1:1 ou meio do range
- Time stop: 3-8 barras

### Vetos:
- Tendência forte (regime != CONSOLIDATION)
- Meio do range (só operar nos terços extremos)
- Horário proibido (12:00-13:00)
- Fim do dia (após 17:15)
- Regime inválido

## SM9 — BREAKOUT MODE / COMPRESSÃO

### Conceito:
- Operar rompimentos de zonas de compressão
- Padrões: ii (inside-inside), TTR, triângulo, opening range estreito
- Modo bilateral: OCO (compra acima + venda abaixo)
- Stop: extremo oposto da compressão (estrutural) ou barra de ignição (apertado)
- Alvo: measured move (1x altura da compressão)
- Tempo máximo: 3-5 barras

### Parâmetros Calibráveis:
- Compressão: min_bars (5-15), max_range_pct (0.30-0.70 do ATR)
- Entry mode: BILATERAL_OCO (padrão)
- Stop mode: ESTRUTURAL (extremo oposto) ou APERTADO (barra de ignição)
- Alvo: measured_move (1x-2x altura)
- Time stop: 3-5 barras
- Expiração OCO: 3-8 barras

### Vetos:
- Meio de TR maior (sem espaço para expansão)
- Follow-through ruim (doji após breakout)
- Compressão muito pequena (< 500 pts WIN, < 10 pts WDO)
- Regime inválido

## PADRÃO DE IMPLEMENTAÇÃO (seguir SM6/SM4):

1. Classe base (SM8Base/SM9Base) herda BaseStrategy
2. __init__: parâmetros calibráveis + estado interno + buffers
3. on_bar: máquina de estados (IDLE → detectar setup, ARMED → aguardar, POSITIONED → gestão)
4. Métodos privados: _detect_range, _detect_failed_bo, _check_vetos, _arm_entry, _manage_position
5. Factory functions: create_sm8_instances() / create_sm9_instances()
6. Callbacks: on_order_expired (reset), on_position_closed (reset), on_day_start (reset)

## DADOS DISPONÍVEIS:
- WIN: calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet
- WDO: calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet
- Período: Mai/2024, Ago/2024, Out/2024, Dez/2024, Fev/2025, Jul/2025

## LIÇÕES DA ONDA 2 (EVITAR REPETIR):
1. NÃO criar filtros excessivamente restritivos — gerar volume adequado (>30 trades/6 meses)
2. Rodar diagnóstico de volume ANTES da calibração
3. Stop baseado em ATR (não fixo em pontos) — dá respiro
4. Multiprocessing com pool de 4 workers para calibração
5. Cada backtest leva ~6s — planejar grid de no máximo 500-1000 combos
6. Testar importação ANTES de rodar calibração
