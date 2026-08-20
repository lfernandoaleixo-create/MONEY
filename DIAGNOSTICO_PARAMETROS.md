# Diagnóstico de Parâmetros: Oficial vs Cerebro_Factory

## Resumo do Problema

As estratégias SM1-SM11 no `cerebro_factory.py` usam parâmetros **diferentes** dos scripts originais que geraram o relatório oficial. As SM12 estão perfeitas (Δ=0) porque rodam mês a mês com reset.

## Diferenças Encontradas

### SM1 WIN (Clássica)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 3 | 2 |
| time_stop_bars | 25 | 12 |
| regime_filter | None | — (usa regime_type='trend') |

### SM1 WDO (Clássica)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 3 | 2 |
| time_stop_bars | 25 | 12 |
| body_ratio_min | 0.70 | 0.70 |

### SM2 WIN (Trade da Bunda)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 3 | 2 |
| time_stop_bars | 25 | 20 |

### SM2 WDO (Trade da Bunda)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 3 | 2 |
| time_stop_bars | 25 | 20 |

### SM3 WDO (Momentum)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 2 | 2 |
| time_stop_bars | 25 | 12 |

### SM5 WIN (Segunda Barra) — MAIOR DISCREPÂNCIA
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 3 | 1 |
| time_stop_bars | 12 | 20 |
| boost_enabled | True (lot_size_boost=20) | — (usa sniper_enabled=True) |

### SM5 WDO (Segunda Barra)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 8 | 1 |
| max_daily_trades | 3 | 1 |
| time_stop_bars | 12 | 20 |

### SM6 WIN (Pullback Trend)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 4 | 4 |
| time_stop_bars | 20 | 20 |

### SM7 WIN (Momentum Breakout)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 4 | 4 |
| time_stop_bars | 15 | 20 |

### SM8 WDO (Range Fader)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 3 | 3 |
| time_stop_bars | 8 | 8 |

### SM9 WIN (Breakout Mode)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 3 | 3 |
| time_stop_bars | 7 | 7 |

### SM9 WDO (Breakout Mode)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 3 | 3 |
| time_stop_bars | 4 | 4 |

### SM10 WIN (MTR)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 2 | 2 |
| time_stop_bars | 25 | 25 |

### SM11 WIN (Wedge)
| Parâmetro | Oficial | Cerebro_Factory |
|---|---|---|
| lot_size | 10 | 1 |
| max_daily_trades | 3 | 3 |
| time_stop_bars | 20 | 25 |
| target_rr | 3.0 | 3.0 |

## Instâncias com Divergência Significativa

1. **SM1 WIN/WDO**: time_stop_bars 25→12, max_daily_trades 3→2
2. **SM2 WIN/WDO**: time_stop_bars 25→20, max_daily_trades 3→2
3. **SM3 WDO**: time_stop_bars 25→12
4. **SM5 WIN**: max_daily_trades 3→1, time_stop_bars 12→20, boost→sniper
5. **SM5 WDO**: max_daily_trades 3→1, time_stop_bars 12→20
6. **SM7 WIN**: time_stop_bars 15→20
7. **SM11 WIN**: time_stop_bars 20→25

## Nota sobre lot_size

O `lot_size=1` no cerebro_factory é intencional — o DualAssetRunner multiplica pelo número de contratos na hora de calcular o PnL financeiro. Isso NÃO é a causa das discrepâncias.

## Causa Raiz

As discrepâncias são causadas por:
1. **time_stop_bars** diferentes (afeta quando o trade é encerrado por tempo)
2. **max_daily_trades** diferentes (limita quantos trades por dia)
3. **SM5 WIN**: mudança de boost_enabled para sniper_enabled (lógica diferente)

## Ação Necessária

Corrigir o cerebro_factory.py para usar EXATAMENTE os mesmos parâmetros dos scripts oficiais das ondas.
