# Contexto para Calibração Final SM1 e SM3

## Metodologia (replicar exatamente o que fez na SM2 v2)
- Fase 1: Grid de ENTRADA com stop default → encontrar top 3 combinações de sinal
- Fase 2: Top 3 entrada × Grid de SAÍDA (mult_atr, mult_range, trail_trigger) → melhor stop adaptativo
- trailing_trigger_r DEVE ser passado em config['params'] da strategy (NÃO no runner_config)
- O stop adaptativo é aplicado via monkey-patch no submit_order usando _calcular_stop_adaptativo()
- O _calcular_stop_adaptativo() já existe na BaseStrategy e usa: max(atr_10 * mult_atr, range_barra * mult_range)

## SM1 (A Clássica) — Parâmetros Calibráveis de Entrada
- body_ratio_min: ratio mínimo corpo/range do candle de força (default: 0.70)
- min_range_forca: tamanho mínimo do candle (WIN: 150 pts, WDO: 7.0 pts)
- range_multiplier: candle deve ser X vezes maior que média das últimas 5 (default: 1.50)
- time_stop_bars: barras máximas posicionado (default: 20)
- Instâncias: 6 ativas (Trend WIN, Trend WDO, Consol WIN, Consol WDO, Emendada WIN, Emendada WDO)
- ACHADO v2 exploratório: SM1 precisa de STOP CURTO (mult_atr=0.5)

## SM3 (Momentum) — Parâmetros Calibráveis de Entrada
- limiar_assimetria: quão assimétrico o candle deve ser (default varia)
- body_ratio_min: ratio corpo/range
- max_amplitude_climatica: filtro de amplitude
- Instâncias: 5 (Voltadinha WIN, Voltadinha WDO, Susto WIN, Susto WDO, Susto Emendada WIN)
- ACHADO v2 exploratório: SM3 precisa de STOP LARGO (mult_atr=1.5)
- Bug corrigido: bars_valid mudado de 1 para 0 em ordens MARKET

## Grid de Saída (mesmo para todas)
- GRID_MULT_ATR = [0.4, 0.6, 0.8, 1.0]  (SM1 foca no baixo)
- GRID_MULT_ATR_SM3 = [1.0, 1.2, 1.5, 2.0]  (SM3 foca no alto)
- GRID_MULT_RANGE = [0.3, 0.5, 0.7]
- GRID_TRAIL_TRIGGER = [1.0, 1.5, 2.0]

## Arquivos Importantes
- Script SM2 v2 (modelo): /home/ubuntu/projeto_trading/framework/calibracao_sm2_v2.py
- Parquets: calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet e WDO_6MESES_REPRESENTATIVOS.parquet
- BaseStrategy._calcular_stop_adaptativo(): já implementado
- BacktestRunner._apply_trailing(): usa strategy.parameters['trailing_trigger_r']
- DataEngine: atr_10 já implementado em Indicators

## Resultados SM2 (já aprovados)
- WIN Trend: PF=2.74, 13 trades, WR=76.9% | candles=8, depth=0.65, mult_atr=1.0, mult_range=0.5, trail=1.5
- WDO Trend: PF=1.70, 13 trades, WR=46.2% | candles=4, depth=0.75, mult_atr=0.6, mult_range=0.7, trail=1.0

## Estado Atual (21/07/2026 23:41 UTC)
- Script master rodando: /home/ubuntu/projeto_trading/framework/run_sm1_sm3_v2.sh
- Log: /home/ubuntu/projeto_trading/framework/run_sm1_sm3_v2.log
- PID master: 64636
- Sequência: SM1 v2 final → SM3 v2 final
- Scripts: calibracao_sm1_v2_final.py e calibracao_sm3_v2_final.py
- Output dirs: calibracao_resultados_sm1_v2/ e calibracao_resultados_sm3_v2/
- Estimativa total: ~87 min (conclusão ~01:10 UTC)
- SM1 grid Fase1: body_ratio[0.55,0.65,0.70,0.80] × range_mult[1.2,1.5,1.8,2.0] × time_stop[12,16,20,25] = 64 combos
- SM1 grid Fase2: mult_atr[0.3,0.4,0.5,0.6] × mult_range[0.3,0.5,0.7] × trail[1.0,1.5,2.0] = 36 combos × top3
- SM3 grid Fase1: limiar[1.5,2.0,2.5,3.0] × voltadinha_pct[0.20,0.30,0.40,0.50] × time_stop[8,10,14,18] = 64 combos
- SM3 grid Fase2: mult_atr[1.0,1.2,1.5,2.0] × mult_range[0.3,0.5,0.7] × trail[1.0,1.5,2.0] = 36 combos × top3
- SM3 Fase2 remove take_profit fixo (order.take_profit=0) para trailing gerenciar
- SM1 usa _candle_forca_bar para o stop adaptativo
- SM3 usa _candle_assimetrico para o stop adaptativo
- SM4 em espera (incompatível com M5)
