# Contexto de Implementação SM12 — Spike & Channel

## CI SM12 — Resumo das 6 Instâncias

### 12.1 — Trend from the Open (TFO)
- Spike nas primeiras 1-3 barras do dia (barras fortes, soma corpos >= 70% range total, rompe S/R)
- Entrada: MARKET ou STOP no first H1/L1 close
- Stop: midpoint do spike (se muito longo) ou origin do spike
- Gestão: mover stop para new major low confirmado
- Ativo: WIN e WDO

### 12.2 — Micro Canal de Ignição
- Breakout de TR + micro canal (4+ barras sem violar extremos)
- Entrada: STOP no first H1/L1 + 1 tick
- Veto: operar contra o micro canal
- Ativo: WIN e WDO

### 12.3 — Spike and Channel Padrão (PRINCIPAL)
- Máquina de estados: SPIKE_DETECTED → CHANNEL_TIGHT ou CHANNEL_BROAD → EXHAUSTION_WARNING
- TIGHT CHANNEL: preço de um lado da EMA20 por 20+ barras OU pullbacks rasos (< 2× avg bar)
  - Entrada: STOP no H1/L1 signal bar + 1 tick
  - Stop: last minor low - 1 tick (Camada 2)
  - Alvo: measured move (1.0× spike_size)
  - Gestão: scale-out 50% no previous extreme, BE após renew extreme
- BROAD CHANNEL: cruza EMA20 frequentemente, pullbacks profundos (> 50%), respeita major lows
  - Entrada: LIMIT no H2/L2 at EMA20 ou Trendline
  - Stop: last major low - 1 tick (Camada 3)
  - Alvo: measured move (1.0× spike_size)
  - Gestão: Scale-in (30% at EMA20, 70% at TL)
- Vetos: canal sujo (<300pts WIN), 3 pushes, TL break, TTR, exaustão, 1ª reversão tight, breakout late, vira TR, horário
- Ativo: WIN e WDO

### 12.4 — Dueling Lines (Wedge Flag)
- Pullback em forma de wedge dentro do canal principal
- Entrada: STOP no breakout na direção da tendência principal
- Veto: breakout contra tendência principal
- Ativo: WIN e WDO

### 12.5 — Fade the Overshoot
- Overshoot = rompe channel line climacticamente
- Entrada: LIMIT no close da barra de overshoot climático
- Veto: barra de reversão perfeita no topo do tight channel (armadilha)
- Alvo: EMA20 (scalp)
- Saída: se 3 barras sem reverter, sair a mercado
- Ativo: WIN e WDO

### 12.6 — Retorno à Origem
- Breakout forte da TL principal + reversão confirmada
- Entrada: STOP no first pullback signal bar + 1 tick
- Alvo magnético: origin do canal (mínima do 1º pullback do canal original)
- Ativo: WIN e WDO

---

## Helpers Disponíveis

### pattern_detection.py
- `is_broad_channel(bars, indicators)` — 65% barras de um lado da EMA, distância max à EMA, amplitude > 2×ATR
- `is_three_pushes(bars, direction)` — Detecta 3 pivots com diminishing momentum
- `_find_pivots(bars)` — Encontra pivots de swing
- `is_tl_break(bars, direction)` — Detecta break de trendline

### NÃO existem helpers para:
- `is_spike` — Preciso implementar na SM12
- `is_micro_channel` — Preciso implementar na SM12
- `is_tight_channel` — Preciso implementar na SM12
- `is_overshoot` — Preciso implementar na SM12

### regime_classifier.py
- `classify_regime(bars, indicators)` → RegimeResult com .regime (TRENDING_BULL, TRENDING_BEAR, RANGING, INVALID)
- Usa EMA20, ATR, proporção de barras de um lado da EMA

---

## Interface BaseStrategy (Resumo)

```python
# Métodos de ação:
self.submit_order(order: Order)      # Submete ordem (IDLE → ARMED)
self.update_stop(new_stop: float)    # Trailing (só aperta)
self.update_target(new_target)       # Atualiza alvo
self.close_partial(qty, reason)      # Scale-out
self.add_to_position(qty, price)     # Scale-in
self.close_position(reason)          # Fecha tudo
self.reverse_position(new_qty)       # Stop-and-reverse
self.cancel_pending_orders()         # Cancela ordens
self.handoff_to(target_id)           # Transfere posição

# Trailing BE:
self._aplicar_trailing_be(bar, trail_trigger_mult=1.0)

# Stop adaptativo:
self._calcular_stop_adaptativo(bar, indicators, mult_atr=1.0, mult_range=0.5)

# Queries:
self.can_trade()                     # Verifica se pode operar
self.is_positioned()                 # Tem posição aberta
self.is_idle()                       # Aguardando setup
self.get_bars_since_entry()          # Barras desde entrada
```

## Order Dataclass
```python
Order(
    instance_id: str,
    direction: int,           # 1=long, -1=short
    order_type: OrderType,    # MARKET, LIMIT, STOP
    qty: int,
    price: float,             # Preço da ordem
    stop_loss: float,
    take_profit: float,
    bars_valid: int,          # 0=GTC, N=expira em N barras
    oco_link_id: str = "",    # Para OCO bilateral
)
```

## ContractSpecs
- WIN: tick_size=5, point_value=0.20
- WDO: tick_size=0.5, point_value=10.0

---

## Plano de Implementação — Bloco A

### Abordagem:
1. Classe SM12Base com máquina de estados geral (IDLE → SPIKE_DETECTED → CHANNEL_TIGHT/BROAD → EXHAUSTION_WARNING)
2. Instância 12.1 (TFO): Subclasse simples — detecta spike nas primeiras barras
3. Instância 12.3 (Padrão): Usa a máquina de estados completa
4. Instância 12.6 (Retorno): Detecta TL break + pullback signal bar

### Decisões de Design:
- `is_spike`: Implementar como método da SM12Base — N barras consecutivas fortes (corpo >= 70% range), soma dos ranges > 1.5 ATR, todas na mesma direção
- `is_tight_channel`: Preço de um lado da EMA20 por N barras (parametrizável) OU pullbacks rasos
- `is_broad_channel`: Reutilizar helper existente + adicionar critério de pullback profundo
- `is_overshoot`: Barra que rompe a channel line com corpo forte + fecha além dela

### Parâmetros Calibráveis (Grid):
- spike_min_bars: [2, 3, 4]
- spike_body_pct: [0.60, 0.70, 0.80]
- tight_channel_min_bars: [10, 15, 20]
- stop_atr_mult: [0.8, 1.0, 1.2]
- target_rr: [1.5, 2.0, 2.5, 3.0]
- trail_be_trigger: [0.8, 1.0, 1.5]
