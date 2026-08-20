# Resultado Calibração Onda 3

## Resumo

| Estratégia | Ativo | Aprovados | Melhor PF | Trades | Status |
|---|---|---|---|---|---|
| SM8 Range Fader | WIN | 0 / 972 | — | — | **REPROVADO** |
| SM8 Range Fader | WDO | 3 / 972 | 1.36 | 45 | **APROVADO** (marginal) |
| SM9 Breakout Mode | WIN | 6 / 648 | 1.64 | 39 | **APROVADO** |
| SM9 Breakout Mode | WDO | 60 / 648 | 1.94 | 51 | **APROVADO** (excelente) |

## Melhores Parâmetros

### SM8 WDO (PF=1.36, 45 trades)
- tr_min_bars: 6
- tr_max_amplitude_atr: 2.5
- max_bars_to_fail: 2
- min_breakout_pct: 0.20
- min_body_pct: 0.40
- target_rr: 2.0
- time_stop_bars: 8

### SM9 WIN (PF=1.64, 39 trades)
- compression_min_bars: 5
- compression_max_range_atr: 1.2
- compression_min_overlap: 0.60
- target_mm_mult: 1.0
- time_stop_bars: 7
- stop_mode: estrutural

### SM9 WDO (PF=1.94, 51 trades)
- compression_min_bars: 5
- compression_max_range_atr: 1.2
- compression_min_overlap: 0.40
- target_mm_mult: 2.0
- time_stop_bars: 4
- stop_mode: estrutural
