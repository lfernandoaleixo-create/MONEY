# SM6 Reescrita — Resultado do Grid Search

## APROVADA! PF=1.54, 49 trades, WR=32.7%

### Melhor Configuração
- min_swings = 2 (HH+HL ou LH+LL)
- min_trend_bars = 8
- min_pullback_bars = 3
- max_depth_pct = 0.80
- require_ema_touch = True ou False (mesmo resultado)
- stop_atr_mult = 1.0
- target_rr = 2.0

### Observações
1. 32 combinações aprovadas (PF >= 1.30)
2. O parâmetro require_ema_touch NÃO faz diferença (Y e N dão mesmo resultado)
   → Isso indica que o pullback já está sendo detectado pela proximidade da EMA
3. stop_atr = 1.0 é claramente o melhor (0.8 e 1.2 são piores)
4. target_rr = 2.0 é o sweet spot (1.5 perde payoff, 2.5 perde WR)
5. min_swings = 2 é melhor que 3 (mais oportunidades)
6. min_trend_bars = 8 é melhor que 12 (mais oportunidades)
7. max_depth = 0.80 é melhor que 0.66 e 0.50 (permite pullbacks mais profundos)

### Projeção 10 minis
- Net com 1 mini: R$ 382 em 6 meses
- Net com 10 minis: R$ 3.820 em 6 meses
- MaxDD estimado: ~R$ 1.600 (10 minis)
