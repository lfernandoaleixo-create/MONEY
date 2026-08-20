# Estado da Onda 5 — SM12 Spike & Channel

## Status Atual
- **Bloco A CALIBRADO** — 5 de 6 instâncias aprovadas
- **Bloco B** — a implementar (12.2 Micro Canal, 12.4 Dueling Lines, 12.5 Fade Overshoot)

## Resultados Bloco A (calibração concluída)

| Instância | Status | Aprovados | Melhor PF | Trades | Eq (1 mini) |
|---|---|---|---|---|---|
| SM12.1 TFO WIN | APROVADO | 324/432 (75%) | 1.80 | 21 | R$ 444 |
| SM12.1 TFO WDO | APROVADO | 36/432 (8%) | 1.66 | 15 | R$ 464 |
| SM12.3 SC WIN | APROVADO | 70/864 (8%) | 2.55 | 24 | R$ 629 |
| SM12.3 SC WDO | APROVADO | 52/864 (6%) | 2.60 | 21 | R$ 1.210 |
| SM12.6 RO WIN | APROVADO | 3/648 (0.5%) | 1.35 | 136 | R$ 966 |
| SM12.6 RO WDO | Reprovado | 0/648 | — | — | — |

## Melhores Parâmetros (para simulação definitiva)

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

## Bloco B — O que implementar

### SM12.2 Micro Canal de Ignição
- Breakout de TR + micro canal (4+ barras sem violar extremos)
- Entrada: STOP em H1/L1 + 1 tick após ignição
- Veto: operar contra o micro canal

### SM12.4 Dueling Lines (Wedge Flag)
- Pullback em forma de wedge dentro do canal principal
- Entrada: STOP no breakout na direção da tendência principal
- Veto: breakout contra a tendência principal

### SM12.5 Fade the Overshoot
- Scalp contra o overshoot do canal (barra climática que rompe a channel line)
- Entrada: LIMIT no close da barra de overshoot
- Alvo: EMA20 (scalp curto)
- Veto: RR projetado < 1.0

## Arquivos Relevantes
- strategies/sm12_spike_channel.py — código principal
- calibracao_sm12_bloco_a.py — script de calibração
- calibracao_sm12_bloco_a_resultado.json — resultados detalhados
- calibracao_sm12_bloco_a.log — log completo
- DIAGNOSTICO_SM12_VOLUME.md — análise de volume
- RESULTADO_CALIBRACAO_SM12_BLOCO_A.md — resumo dos resultados

## Parquets
- WIN: /home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet
- WDO: /home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet

## Próximos Passos
1. Implementar Bloco B (12.2, 12.4, 12.5) no mesmo arquivo sm12_spike_channel.py
2. Testes smoke + diagnóstico de volume
3. Calibrar Bloco B
4. Testar melhorias em TODAS as instâncias aprovadas (Bloco A + B)
5. Simulação definitiva (10 minis)
6. Dossiê e entrega
