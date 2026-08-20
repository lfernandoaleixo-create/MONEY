# Contexto para Implementação SM10 e SM11 — Onda 4

## Arquitetura Base (base_strategy.py)
- `__init__(config)`: config tem 'id', 'asset', 'params', 'max_daily_trades', 'time_stop_bars', 'allowed_directions', 'lot_size', 'description'
- `self.parameters = config.get('params', {})` — parâmetros calibráveis
- `self.state: State` — IDLE, ARMED, POSITIONED, FINISHED + estendidos (TREND_EXHAUSTED, TL_BREAK_CONFIRMED, TEST_IN_PROGRESS, COUNTING)
- `on_bar(bar, indicators)` — método abstrato principal
- `submit_order(order)` — submete ordem, transita para ARMED
- `update_stop(new_stop)` — trailing (só aperta)
- `update_target(new_target)` — muda alvo
- `close_position(reason)` — fecha tudo
- `close_partial(qty, reason)` — scale-out
- `can_trade()` — verifica bloqueio, warmup, max_daily_trades
- `on_position_closed(trade)` — callback, transita para FINISHED
- `on_day_start(date)` — reset diário, FINISHED→IDLE
- `_aplicar_trailing_be(bar, trail_trigger_mult)` — move stop para BE quando MFE >= trigger*risco

## Indicators Disponíveis
- ema_9, ema_20, ema_21, ema_220, sma_200
- atr_14, atr_10
- bollinger_upper, bollinger_middle, bollinger_lower
- poc, value_area_high, value_area_low
- is_trading_range, range_high, range_low, terco_superior, terco_inferior
- daily_ref: DailyReference (prev_close, prev_high, prev_low, pivot, open_day)
- warmup_complete: bool

## Bar Disponível
- open, high, low, close, volume, bar_date, time_start
- body_size, range_size, is_bullish, is_bearish, upper_wick, lower_wick
- bar_number, empty_bar

## Helpers Disponíveis
- `is_three_pushes(bars, direction, min_overlap_pct)` → bool (3 pivôs progressivos, último push menor)
- `is_tl_break(bar, trendline_level, direction, recent_bars, ema20, min_close_beyond_pct, atr, require_ema_cross, require_gap_bar, require_trend_bars)` → bool
- `is_failed_breakout(...)` → FailedBreakoutResult
- `is_candle_forca(...)` → CandleForceResult
- `is_trading_range(bars, atr, min_bars, max_amplitude_atr, min_overlap_pct)` → bool
- `is_broad_channel(bars, ema20, atr, min_bars, max_distance_atr)` → bool
- `classify_regime(bars, indicators, ...)` → RegimeResult (regime, confidence, trend_direction, amplitude_atr, ema_slope, bars_in_regime)
- `_find_pivots(bars, direction)` → List[Dict] com 'index' e 'price'

## SM10 MTR — Lógica a Implementar
1. **Detecção de exaustão:** Tendência clara + (clímax OU wedge OU parabólica)
   - Tendência clara = regime TREND_BULL ou TREND_BEAR com confidence >= threshold
   - Clímax = barra muito grande (>2x ATR) no final da tendência
   - Wedge = is_three_pushes() na direção da tendência
2. **TL Break:** is_tl_break() com require_ema_cross=True (close cruza EMA20)
3. **Teste do extremo:** Preço retesta a região do extremo anterior (HL, LL, LH, HH)
4. **Signal bar:** Barra forte na direção da reversão (corpo >= 33% do range, não doji)
5. **Entrada:** Stop order 1 tick além da signal bar, validade 1 barra
6. **Stop:** Extremo da signal bar + margem
7. **Alvo:** 2:1 R/R mínimo, ou measured move da primeira perna
8. **Vetos:** Tight channel sem TL break, signal bar fraca, R:R < 2:1, 1º toque EMA20, horário

## SM11 Wedge — Lógica a Implementar
1. **Detecção de 3 pushes:** is_three_pushes() com overlap entre pernas
2. **Classificação:** Flag (a favor da tendência) vs Reversal (contra a tendência com TL break)
3. **Signal bar no push 3:** Barra que reverte no extremo do 3º push
4. **Entrada:** Stop order 1 tick além da signal bar (contra a wedge)
5. **Stop:** Extremo do push 3 + 1 tick
6. **Alvo Flag:** Retorno ao extremo antes da wedge
7. **Alvo Reversal:** Measured move (altura da wedge)
8. **Vetos:** Tight channel (sem overlap), assimetria de pushes, always-in contra

## Padrão de Implementação (seguir SM4/SM6/SM8)
- Classe base (SM10Base / SM11Base) herda BaseStrategy
- Buffer de barras (20-40 barras)
- Máquina de estados: IDLE → detecta contexto → ARMED → signal bar → submete ordem → POSITIONED → gestão
- Factory function: create_sm10_instances() / create_sm11_instances()
- Parâmetros calibráveis no __init__ via self.parameters

## Dados de Calibração
- WIN: calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet
- WDO: calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet
- BacktestRunner: `BacktestRunner({'parquet_path': path, 'asset': asset, 'strategies': [strategy]}).run()`
- Resultado: dict com 'trades' (list), 'equity_final', 'max_drawdown', 'profit_factor', 'win_rate', 'total_trades'

## Gates de Aprovação
- PF >= 1.30
- Trades >= 30 (volume mínimo)
- Se trades >= 15 com PF >= 1.50, pode aprovar com gate relaxado
