# Estado da Onda 5 — SM12 Spike & Channel — COMPLETO

## Status Atual
- **Bloco A CALIBRADO** — 5 de 6 instâncias aprovadas
- **Bloco B** — IMPLEMENTANDO AGORA (12.2 Micro Canal, 12.4 Dueling Lines, 12.5 Fade Overshoot)

## Resultados Bloco A (calibração concluída)

| Instância | Status | Aprovados | Melhor PF | Trades | Eq (1 mini) |
|---|---|---|---|---|---|
| SM12.1 TFO WIN | APROVADO | 324/432 (75%) | 1.80 | 21 | R$ 444 |
| SM12.1 TFO WDO | APROVADO | 36/432 (8%) | 1.66 | 15 | R$ 464 |
| SM12.3 SC WIN | APROVADO | 70/864 (8%) | 2.55 | 24 | R$ 629 |
| SM12.3 SC WDO | APROVADO | 52/864 (6%) | 2.60 | 21 | R$ 1.210 |
| SM12.6 RO WIN | APROVADO | 3/648 (0.5%) | 1.35 | 136 | R$ 966 |
| SM12.6 RO WDO | Reprovado | 0/648 | — | — | — |

## Melhores Parâmetros Bloco A (para simulação definitiva)

### SM12.1 TFO WIN (PF=1.80)
spike_max_bar_index=5, spike_body_pct=0.50, spike_min_range_atr=0.5, stop_atr_mult=0.8, target_rr=2.5, time_stop_bars=20, spike_min_bars=2, use_spike_midpoint_stop=True, trail_trigger_mult=1.0, expiracao_barras=2, time_start=09:05, time_end=10:30

### SM12.1 TFO WDO (PF=1.66)
spike_max_bar_index=5, spike_body_pct=0.50, spike_min_range_atr=0.5, stop_atr_mult=0.8, target_rr=1.5, time_stop_bars=15, spike_min_bars=2, use_spike_midpoint_stop=True, trail_trigger_mult=1.0, expiracao_barras=2, time_start=09:05, time_end=10:30

### SM12.3 SC WIN (PF=2.55)
spike_min_bars=3, spike_body_pct=0.45, spike_min_range_atr=0.7, spike_same_dir_pct=0.75, channel_min_bars=6, pullback_max_depth_atr=1.5, stop_atr_mult=1.2, target_rr=2.5, tight_ema_side_pct=0.65, signal_min_body_pct=0.30, signal_close_favor=True, use_measured_move=False, trail_trigger_mult=1.0, time_stop_bars=25, expiracao_barras=2, veto_three_pushes=True, max_trades_per_channel=2, time_start=09:15, time_end=16:30

### SM12.3 SC WDO (PF=2.60)
spike_min_bars=2, spike_body_pct=0.55, spike_min_range_atr=0.5, spike_same_dir_pct=0.75, channel_min_bars=8, pullback_max_depth_atr=1.5, stop_atr_mult=1.2, target_rr=2.5, tight_ema_side_pct=0.65, signal_min_body_pct=0.30, signal_close_favor=True, use_measured_move=False, trail_trigger_mult=1.0, time_stop_bars=25, expiracao_barras=2, veto_three_pushes=True, max_trades_per_channel=2, time_start=09:15, time_end=16:30

### SM12.6 RO WIN (PF=1.35)
channel_min_bars=10, channel_ema_side_pct=0.55, max_bars_for_signal=5, stop_atr_mult=1.2, target_rr=2.5, time_stop_bars=20, tl_break_ema_cross=True, max_bars_for_tl_break=20, signal_min_body_pct=0.30, use_origin_target=True, trail_trigger_mult=1.0, expiracao_barras=3, time_start=09:30, time_end=16:30

## Bloco B — O que implementar (CI SM12)

### SM12.2 Micro Canal de Ignição
- Conceito: Breakout de TR + micro canal (4+ barras sem violar extremos)
- Entrada: STOP em first H1/L1 + 1 tick após ignição
- Veto: operar contra o micro canal
- Micro canal = sequência de 4+ barras onde cada barra não viola o extremo da anterior

### SM12.4 Dueling Lines (Wedge Flag)
- Conceito: Pullback em forma de wedge dentro do canal principal
- Entrada: STOP no breakout na direção da tendência principal
- Veto: breakout contra tendência principal
- Wedge = pullback com 3 pushes convergentes (lower highs + higher lows formando triângulo)

### SM12.5 Fade the Overshoot
- Conceito: Scalp contra o overshoot do canal (barra climática que rompe a channel line)
- Entrada: LIMIT no close da barra de overshoot climático
- Alvo: EMA20 (scalp curto)
- Veto: barra de reversão perfeita no topo do tight channel (armadilha), RR < 1.0
- Saída: se 3 barras sem reverter, sair a mercado (breakeven ou small loss)

## Arquitetura do Código SM12
- Arquivo: strategies/sm12_spike_channel.py
- Classes existentes: SM12_TFO (linhas 61-286), SM12_SpikeChannel (linhas 292-648), SM12_RetornoOrigem (linhas 654-932)
- Factory: create_sm12_bloco_a_instances() (linhas 939-1097)
- Imports: BaseStrategy, Order, Position, Trade, Indicators, OrderType, State, Asset, ExitReason, ContractSpecs
- Helpers: is_three_pushes, is_tl_break, is_broad_channel
- Enums: ChannelPhase (NONE, SPIKE_DETECTED, CHANNEL_TIGHT, CHANNEL_BROAD, EXHAUSTION)
- Constantes: STOP_EMERGENCIA_WIN=400, STOP_EMERGENCIA_WDO=20, BUFFER_SIZE=60

## Padrão de Implementação (seguir SM12_SpikeChannel)
1. __init__: params.get() para todos os parâmetros calibráveis, _bars_buffer, _bar_count_today, _specs
2. on_bar: buffer append, filtro posição/armado, filtro horário, veto almoço, máquina de estados
3. Métodos de detecção: retornam bool ou int (direção)
4. _submit_entry: calcula entry, stop (ATR), target (R:R), clamp, Order()
5. _manage_position: trailing_be + time_stop
6. on_day_start: reset estado
7. on_position_closed: state = IDLE

## Parquets
- WIN: /home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet
- WDO: /home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet

## Próximos Passos
1. Implementar Bloco B (12.2, 12.4, 12.5) — ADICIONAR ao mesmo arquivo sm12_spike_channel.py
2. Criar factory create_sm12_bloco_b_instances()
3. Testes smoke + diagnóstico de volume
4. Calibrar Bloco B (WIN e WDO)
5. Testar melhorias em TODAS as instâncias aprovadas (Bloco A + B)
6. Simulação definitiva (10 minis) com TODAS as instâncias aprovadas
7. Dossiê e entrega

## Processo Rigoroso (mesmo das Ondas 1-4)
1. Implementar → 2. Testar importação → 3. Smoke test + volume → 4. Corrigir gargalos → 5. Grid search → 6. Melhorias → 7. Simulação 10 minis → 8. Dossiê/PDF
