# Estado Atual — Onda 3 (SM8 + SM9)

## O que foi feito:
1. SM8 implementada (sm8_range_fader.py) — 4 instâncias (8.1 WIN/WDO, 8.2 WIN/WDO com gate)
2. SM9 implementada (sm9_breakout_mode.py) — 4 instâncias (9.1 WIN/WDO, 9.3/9.4 com gate macro)
3. Testes smoke passam (instanciação OK)
4. Diagnóstico de volume: SM8=0 trades, SM9=4 trades (INSUFICIENTE)
5. Diagnóstico identificou:
   - SM8: `Indicators.is_trading_range` é True em apenas 12 de 13.824 barras (0.1%)
   - SM9: `compression_max_range_atr=1.0` muito restritivo (165k rejeições)
6. SM8 corrigida com detecção própria de TR (is_flat + overlap + reversals + amplitude)
7. SM9 precisa relaxar parâmetros de compressão

## Correções aplicadas:
- SM8: _detect_trading_range() próprio substituiu Indicators.is_trading_range
- SM8: Removeu filtro de localização por terço (era redundante — breakout já está no extremo)
- SM8: Corrigido _aplicar_trailing_be(bar, self.trail_be_trigger) — assinatura correta
- SM9: Corrigido _aplicar_trailing_be(bar, self.trail_be_trigger) — mesma correção

## Próximos passos:
1. Testar SM8 corrigida para ver se gera volume
2. Relaxar SM9 (compression_max_range_atr → 1.5-2.0, min_compression_pts → 200)
3. Calibrar ambas com grid search
4. Simulação definitiva e dossiês

## Interfaces do Framework:
- BacktestRunner config: {'parquet_path': str, 'asset': Asset, 'strategies': [strategy_instance]}
- DataEngine.iterate_bars() → yields (bar, indicators, is_day_start, is_day_end)
- _aplicar_trailing_be(bar, trail_trigger_mult: float) — NÃO passa indicators
- Parquet WIN: /home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet
- Parquet WDO: /home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet
- Order: instance_id, direction, order_type, qty, price, stop_loss, take_profit, bars_valid, oco_link_id
- submit_order(order) — submete ordem
- close_position(reason=ExitReason.TIME_STOP) — fecha posição
- cancel_pending_orders() — cancela ordens pendentes
- self.state = State.IDLE / ARMED / POSITIONED / FINISHED
- self.position — posição atual (None se não posicionado)
- self.can_trade() — verifica se pode operar
- self.get_bars_since_entry() — barras desde a entrada
