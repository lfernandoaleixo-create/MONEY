# Configurações Oficiais que Geraram o Relatório Aprovado

Fonte: `/home/ubuntu/ondas_originais/onda1/projeto_trading/framework/relatorio_mensal_final.py`

**MÉTODO:** Backtest CONTÍNUO (run_and_split) — roda 6 meses completos de uma vez e separa trades por mês de ocorrência. NÃO é mês a mês com reset.

## ONDA 1 (SM1-SM5)

### SM1 WIN — A Clássica
```python
{
    'id': 'SM1_WIN', 'asset': Asset.WIN, 'lot_size': 10,
    'max_daily_trades': 3, 'time_stop_bars': 25,
    'allowed_directions': [1, -1],
    'params': {'body_ratio_min': 0.65, 'range_multiplier': 2.0, 'regime_filter': None},
    'stop': {'mult_atr': 0.3, 'mult_range': 0.3},
    'trailing': {'trigger_r': 1.0},
}
```

### SM1 WDO — A Clássica
```python
{
    'id': 'SM1_WDO', 'asset': Asset.WDO, 'lot_size': 10,
    'max_daily_trades': 3, 'time_stop_bars': 25,
    'allowed_directions': [1, -1],
    'params': {'body_ratio_min': 0.70, 'range_multiplier': 2.0, 'regime_filter': None},
    'stop': {'mult_atr': 0.3, 'mult_range': 0.3},
    'trailing': {'trigger_r': 1.0},
}
```

### SM2 WIN — Trade da Bunda
```python
{
    'id': 'SM2_WIN', 'asset': Asset.WIN, 'lot_size': 10,
    'max_daily_trades': 3, 'time_stop_bars': 25,
    'allowed_directions': [1, -1],
    'params': {'max_candles_bandeira': 8, 'max_depth_pct': 0.65},
    'stop': {'mult_atr': 1.0, 'mult_range': 0.5},
    'trailing': {'trigger_r': 1.5},
}
```

### SM2 WDO — Trade da Bunda
```python
{
    'id': 'SM2_WDO', 'asset': Asset.WDO, 'lot_size': 10,
    'max_daily_trades': 3, 'time_stop_bars': 25,
    'allowed_directions': [1, -1],
    'params': {'max_candles_bandeira': 4, 'max_depth_pct': 0.75},
    'stop': {'mult_atr': 0.6, 'mult_range': 0.7},
    'trailing': {'trigger_r': 1.0},
}
```

### SM3 WDO — Momentum
```python
{
    'id': 'SM3_WDO', 'asset': Asset.WDO, 'lot_size': 10,
    'max_daily_trades': 2, 'time_stop_bars': 25,
    'allowed_directions': [1, -1],
    'params': {'limiar_assimetria': 4.0, 'volatility_pct': 0.40, 'stop_financeiro': 10.0},
}
```

### SM5 WIN — Segunda Barra (COM BOOST)
```python
{
    'id': 'SM5_WIN', 'asset': Asset.WIN, 'lot_size': 10,
    'max_daily_trades': 3, 'time_stop_bars': 12,
    'allowed_directions': [1, -1],
    'params': {
        'tamanho_min_mult': 0.8, 'body_ratio_min': 0.40,
        'stop_meia_barra_pct': 0.40, 'min_payoff_ratio': 1.2,
        'boost_enabled': True, 'boost_lot_size': 20,
        'boost_body_ratio_min': 0.50, 'boost_stop_max_pct': 0.60, 'boost_payoff_min': 1.5,
    },
}
```

### SM5 WDO — Segunda Barra (SEM BOOST, 8 minis)
```python
{
    'id': 'SM5_WDO', 'asset': Asset.WDO, 'lot_size': 8,
    'max_daily_trades': 3, 'time_stop_bars': 12,
    'allowed_directions': [1, -1],
    'params': {
        'tamanho_min_mult': 0.8, 'body_ratio_min': 0.30,
        'stop_meia_barra_pct': 0.60, 'min_payoff_ratio': 1.5,
        'boost_enabled': False,
    },
}
```

## ONDA 2 (SM6-SM7)

Fonte: `/home/ubuntu/ondas_originais/onda2/onda2_zip/04_resultados_simulacoes/simulacao_onda2_final.py`

### SM6 WIN — Pullback Trend
```python
{
    'id': 'SM6_WIN', 'asset': Asset.WIN, 'lot_size': 10,
    'max_daily_trades': 4, 'time_stop_bars': 20,
    'allowed_directions': [1, -1],
    'params': {
        'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
        'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.80,
        'require_ema_touch': True, 'ema_proximity_atr': 0.5,
        'signal_min_body_pct': 0.45, 'signal_min_range_atr': 0.25,
        'stop_atr_mult': 1.0, 'target_rr': 2.0, 'use_measured_move': True,
        'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
    },
}
```

### SM7 WIN — Momentum Breakout
```python
{
    'id': 'SM7_WIN', 'asset': Asset.WIN, 'lot_size': 10,
    'max_daily_trades': 4, 'time_stop_bars': 15,
    'allowed_directions': [1, -1],
    'params': {
        'min_consolidation_bars': 8, 'max_consolidation_atr': 1.5,
        'min_overlap_pct': 0.45, 'min_body_ratio': 0.55,
        'max_tail_contra': 0.22, 'min_range_atr': 0.8,
        'must_break_range': True, 'entry_mode': 'market',
        'stop_atr_mult': 1.0, 'target_rr': 2.0, 'use_measured_move': True,
        'trail_trigger_mult': 1.0, 'rubber_band_mult': 3.0, 'veto_climax': True,
    },
}
```

## ONDA 3 (SM8-SM9)

Fonte: `/home/ubuntu/ondas_originais/onda3/04_resultados_simulacoes/simulacao_onda3_final.py`

### SM8 WDO — Range Fader
```python
{
    'id': 'SM8_WDO_FINAL', 'asset': Asset.WDO, 'lot_size': 10,
    'max_daily_trades': 3, 'time_stop_bars': 8,
    'allowed_directions': [1, -1],
    'params': {
        'stop_buffer_atr': 0.2, 'target_mode': 'rr', 'max_rr': 3.0,
        'trail_be_trigger': 0.5, 'expiracao_barras': 2, 'gate_absorcao': False,
        'tr_min_bars': 6, 'tr_max_amplitude_atr': 2.5, 'max_bars_to_fail': 2,
        'min_breakout_pct': 0.2, 'min_body_pct': 0.4, 'target_rr': 2.0, 'time_stop_bars': 8,
    },
}
```

### SM9 WIN — Breakout Mode
```python
{
    'id': 'SM9_WIN_FINAL', 'asset': Asset.WIN, 'lot_size': 10,
    'max_daily_trades': 3, 'time_stop_bars': 7,
    'allowed_directions': [1, -1],
    'params': {
        'compression_max_bars': 20, 'entry_mode': 'bilateral_oco',
        'entry_buffer_ticks': 1, 'expiracao_barras': 5, 'stop_buffer_atr': 0.1,
        'target_mode': 'measured_move', 'target_rr': 2.0, 'trail_be_trigger': 1.0,
        'gate_macro': False, 'compression_min_bars': 5, 'compression_max_range_atr': 1.2,
        'compression_min_overlap': 0.6, 'target_mm_mult': 1.0, 'time_stop_bars': 7,
        'stop_mode': 'estrutural',
    },
}
```

### SM9 WDO — Breakout Mode
```python
{
    'id': 'SM9_WDO_FINAL', 'asset': Asset.WDO, 'lot_size': 10,
    'max_daily_trades': 3, 'time_stop_bars': 4,
    'allowed_directions': [1, -1],
    'params': {
        'compression_max_bars': 20, 'entry_mode': 'bilateral_oco',
        'entry_buffer_ticks': 1, 'expiracao_barras': 5, 'stop_buffer_atr': 0.1,
        'target_mode': 'measured_move', 'target_rr': 2.0, 'trail_be_trigger': 1.0,
        'gate_macro': False, 'compression_min_bars': 5, 'compression_max_range_atr': 1.2,
        'compression_min_overlap': 0.4, 'target_mm_mult': 2.0, 'time_stop_bars': 4,
        'stop_mode': 'estrutural',
        'time_start': dtime(9, 30), 'time_end': dtime(16, 30),
    },
}
```

## ONDA 4 (SM10-SM11)

Fonte: `/home/ubuntu/ondas_originais/onda4/onda4_zip/04_resultados_simulacoes/simulacao_onda4_final.py`

### SM10 WIN — MTR
```python
{
    'id': 'SM10_1_MTR_WIN', 'asset': Asset.WIN, 'lot_size': 10,
    'max_daily_trades': 2, 'time_stop_bars': 25,
    'allowed_directions': [1, -1],
    'params': {
        'min_regime_confidence': 0.3, 'climax_atr_mult': 2.0,
        'max_bars_after_exhaustion': 20, 'test_proximity_atr': 1.5,
        'stop_atr_mult': 1.0, 'target_rr': 2.0, 'trail_trigger_mult': 1.0,
        'min_trend_bars': 15, 'wedge_lookback': 30,
        'require_wedge_or_climax': False, 'tl_break_margin_atr': 0.1,
        'max_bars_for_test': 20, 'test_must_hold': True,
        'signal_min_body_pct': 0.33, 'signal_min_range_atr': 0.3,
        'use_measured_move': True, 'expiracao_barras': 2,
    },
}
```

### SM11 WIN — Wedge
```python
{
    'id': 'SM11_1_WEDGE_WIN', 'asset': Asset.WIN, 'lot_size': 10,
    'max_daily_trades': 3, 'time_stop_bars': 20,
    'allowed_directions': [1, -1],
    'params': {
        'wedge_lookback': 20, 'min_wedge_bars': 6, 'min_push_size_atr': 0.5,
        'signal_min_body_pct': 0.25, 'stop_atr_mult': 0.8,
        'target_rr': 3.0, 'trail_trigger_mult': 1.0,
        'require_diminishing': True, 'signal_min_range_atr': 0.3,
        'signal_close_beyond_mid': True, 'stop_beyond_extreme': True,
        'use_measured_move': True, 'expiracao_barras': 2,
    },
}
```

## DIFERENÇAS CRÍTICAS vs cerebro_factory.py ATUAL

| Instância | Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|---|
| SM1 WIN | max_daily_trades | 3 | 2 |
| SM1 WIN | time_stop_bars | 25 | 12 |
| SM1 WIN | regime_filter | None | regime_type='trend' |
| SM1 WDO | max_daily_trades | 3 | 2 |
| SM1 WDO | time_stop_bars | 25 | 12 |
| SM2 WIN | max_daily_trades | 3 | 2 |
| SM2 WIN | time_stop_bars | 25 | 20 |
| SM2 WIN | trailing.trigger_r | 1.5 | 1.0 |
| SM2 WDO | max_daily_trades | 3 | 2 |
| SM2 WDO | time_stop_bars | 25 | 20 |
| SM3 WDO | time_stop_bars | 25 | 12 |
| SM5 WIN | max_daily_trades | 3 | 1 |
| SM5 WIN | time_stop_bars | 12 | 20 |
| SM5 WIN | boost_enabled | True (lot_size_boost=20) | sniper_enabled=True |
| SM5 WDO | max_daily_trades | 3 | 1 |
| SM5 WDO | time_stop_bars | 12 | 20 |
| SM7 WIN | time_stop_bars | 15 | 20 |
| SM11 WIN | time_stop_bars | 20 | 25 |

## MÉTODO DE EXECUÇÃO

O relatório oficial foi gerado com `BacktestRunner` rodando **CONTÍNUO** (6 meses de uma vez) e depois separando os trades por mês de ocorrência. O `sim_relatorio_completo.py` atual usa `DualAssetRunner` que também roda contínuo. A diferença está nos PARÂMETROS, não no método.

## AÇÃO NECESSÁRIA

Corrigir o `cerebro_factory.py` para usar EXATAMENTE os parâmetros oficiais acima.
