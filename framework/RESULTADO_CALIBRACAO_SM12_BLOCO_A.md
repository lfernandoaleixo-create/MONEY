# Resultado Calibração SM12 Bloco A

## Resumo

| Instância | Status | Aprovados | Melhor PF | Trades | Eq (1 mini) |
|---|---|---|---|---|---|
| SM12.1 TFO WIN | **APROVADO** | 324/432 (75%) | 1.80 | 21 | R$ 444 |
| SM12.1 TFO WDO | **APROVADO** | 36/432 (8%) | 1.66 | 15 | R$ 464 |
| SM12.3 SC WIN | **APROVADO** | 70/864 (8%) | 2.55 | 24 | R$ 629 |
| SM12.3 SC WDO | **APROVADO** | 52/864 (6%) | 2.60 | 21 | R$ 1.210 |
| SM12.6 RO WIN | **APROVADO** | 3/648 (0.5%) | 1.35 | 136 | R$ 966 |
| SM12.6 RO WDO | Reprovado | 0/648 | — | — | — |

## Melhores Parâmetros

### SM12.1 TFO WIN (PF=1.80, 21 trades)
- spike_max_bar_index: 5
- spike_body_pct: 0.50
- spike_min_range_atr: 0.5
- stop_atr_mult: 0.8
- target_rr: 2.5
- time_stop_bars: 20

### SM12.1 TFO WDO (PF=1.66, 15 trades)
- spike_max_bar_index: 5
- spike_body_pct: 0.50
- spike_min_range_atr: 0.5
- stop_atr_mult: 0.8
- target_rr: 1.5
- time_stop_bars: 15

### SM12.3 SC WIN (PF=2.55, 24 trades)
- spike_min_bars: 3
- spike_body_pct: 0.45
- spike_min_range_atr: 0.7
- spike_same_dir_pct: 0.75
- channel_min_bars: 6
- pullback_max_depth_atr: 1.5
- stop_atr_mult: 1.2
- target_rr: 2.5

### SM12.3 SC WDO (PF=2.60, 21 trades)
- spike_min_bars: 2
- spike_body_pct: 0.55
- spike_min_range_atr: 0.5
- spike_same_dir_pct: 0.75
- channel_min_bars: 8
- pullback_max_depth_atr: 1.5
- stop_atr_mult: 1.2
- target_rr: 2.5

### SM12.6 RO WIN (PF=1.35, 136 trades)
- channel_min_bars: 10
- channel_ema_side_pct: 0.55
- max_bars_for_signal: 5
- stop_atr_mult: 1.2
- target_rr: 2.5
- time_stop_bars: 20

## Análise

- **SM12.1 TFO** é ultra-robusta (75% das combinações aprovam no WIN). Edge forte na abertura.
- **SM12.3 SC** tem o melhor PF do projeto inteiro (2.55 WIN, 2.60 WDO). Edge excepcional.
- **SM12.6 RO WIN** aprovada marginalmente (PF=1.35) mas com volume alto (136 trades). Potencial para melhorar com filtros.
- **SM12.6 RO WDO** reprovada — reversão de canal não funciona no dólar.

## Próximos Passos

1. Implementar Bloco B (12.2, 12.4, 12.5)
2. Testar melhorias em TODAS as aprovadas
3. Simulação definitiva
