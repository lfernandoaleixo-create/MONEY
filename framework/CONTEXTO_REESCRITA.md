# Contexto para Reescrita SM6 e SM7

## BacktestRunner Config Correta
```python
runner_config = {
    'parquet_path': 'calibracao_dados/{ASSET}_6MESES_REPRESENTATIVOS.parquet',
    'asset': Asset.WIN,  # ou Asset.WDO
    'strategies': [strategy_instance],
    'verbose': False,
}
result = runner.run()
# Campos: total_trades, profit_factor, win_rate, equity_final, max_drawdown
```

## Execution Engine — Heurística Pessimista
- Se stop E target são atingidos na mesma barra → ASSUME STOP PRIMEIRO (pessimista)
- Slippage: 1 tick contra na entrada STOP, 1 tick contra no stop
- Proteção 1 barra: ordens STOP/LIMIT recém-preenchidas não são checadas na mesma barra

## Dados Disponíveis em Bar
- bar_date, time_start, time_end, open, high, low, close, volume
- delta, cum_delta, aggressor_buy_qty, aggressor_sell_qty
- Propriedades: body_size, range_size, is_bullish, is_bearish, upper_wick, lower_wick

## Dados Disponíveis em Indicators
- ema_20, ema_220, atr_14, warmup_complete (warmup = 220 barras)

## Helpers Disponíveis
- regime_classifier.classify_regime(bars, indicators) → RegimeResult
  - Regimes: CONSOLIDATION, TREND_BULL, TREND_BEAR, TRANSITION, INVALID
  - Retorna: regime, confidence, trend_direction, amplitude_atr, ema_slope, bars_in_regime
- pattern_detection.is_candle_forca(bar, recent_ranges, prs_list, ...)
- pattern_detection.is_trading_range(bars, atr, min_bars, max_amplitude_atr, min_overlap_pct)
- pattern_detection.is_broad_channel(bars, ema20, atr, min_bars, max_distance_atr)

## CI SM6 — Pontos Chave
1. Classificador: EMA220 trending + price_crosses_ema20_recently + pullback 5-20 barras
2. Regime: TENDENCIA_FRACA_BROAD_CHANNEL
3. Vetos: TTR na EMA, pullback > 2/3, pullback > 30 barras, clímax, final flag, etc.
4. Gatilho: STOP em signal_bar.high + 1 tick (long) / signal_bar.low - 1 tick (short)
5. Stop: Camada 1 (PA), Camada 2 (estrutural), Camada 3 (money management)
6. Alvo: measured_move(leg1_height) com R:R mínimo 2:1
7. Gestão: trailing estrutural (last higher low), breakeven após alvo 1

## CI SM7 — Pontos Chave
1. Regimes: tendência forte (10+ barras um lado), breakout de compressão (TTR>=20), gap spike
2. Barra de ignição: body >= 0.70 * amplitude, tail_against <= 0.15, breakout_score 0-8
3. Vetos: clímax, rubber band, final flag, falha FT, lateral, barb wire
4. Entrada: Modo 1 (market no fechamento), Modo 2 (stop), Modo 3 (pullback)
5. Stop: Camada 2 estrutural (abaixo do spike inteiro)
6. Alvo: measured_move(spike), 2x risco, scale out
7. Gestão: trailing bar-by-bar em spike, trailing estrutural em canal

## Problema Identificado
- SM6: WR ~25-30% com qualquer config → entrada aleatória
- SM7: WR ~34% com melhor config → edge fraco
- Causa: classificador de tendência fraco (apenas "barras de um lado da EMA20")
- Solução: usar regime_classifier + swing structure (HH/HL para bull, LH/LL para bear)

## Melhor Resultado SM7 Até Agora
- stop=0.8ATR, target=1.5:1 → PF=1.10, 339 trades, WR=35.7%, Net=+R$345

## Gate de Aprovação
- PF >= 1.30, Trades >= 25 (em 6 meses)
