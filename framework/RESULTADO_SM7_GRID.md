# SM7 Reescrita — Resultado do Grid Search

## APROVADA! PF=1.37, 30 trades, WR=36.7%

### Melhor Configuração (equilíbrio PF + volume)
- min_consolidation_bars = 8
- max_consolidation_atr = 1.5
- min_overlap_pct = 0.45
- min_body_ratio = 0.55 (ou 0.60 — mesmo resultado)
- max_tail_contra = 0.22
- min_range_atr = 0.8
- must_break_range = True
- entry_mode = market
- stop_atr_mult = 1.0
- target_rr = 2.0
- rubber_band_mult = 3.0
- veto_climax = True

### Observações
1. 12 combinações aprovadas (PF >= 1.30)
2. min_body_ratio não faz diferença entre 0.55 e 0.60 (mesmo resultado)
3. min_consolidation_bars = 8 é o sweet spot (5 gera ruído, 12 poucos sinais)
4. max_consolidation_atr = 1.5 é melhor que 2.0 (compressão mais apertada = melhor breakout)
5. stop_atr = 1.0 com target_rr = 2.0 é o melhor equilíbrio
6. 30 trades em 6 meses = ~5/mês = adequado para momentum breakout

### Projeção 10 minis
- Net com 1 mini: R$ 129 em 6 meses
- Net com 10 minis: R$ 1.290 em 6 meses
- Combinado SM6+SM7: ~R$ 5.110 (10 minis, 6 meses)
