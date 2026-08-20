# CONTRATO DE INTERFACE — SM12 (Spike & Channel)

**Bloco:** 2 (Al Brooks / Felippe Aranha)
**Setup-Mãe:** 12
**Total de Instâncias:** 6 (12.1 a 12.6)

Este documento traduz as regras da Especificação Técnica SM12 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## DICIONÁRIO DE TERMOS (COMPUTÁVEIS)
*Definições base usadas por todas as instâncias.*

```python
is_spike = bars_are_strong_trend_bars(count=1_to_5) AND \
           sum_of_bodies() >= 0.70 * total_range() AND \
           breaks_support_resistance()

is_micro_channel = sequence_without_violating_extremes(count=3_to_5)

is_tight_channel = price_on_one_side_of_EMA20(bars=20+) OR \
                   pullbacks_are_shallow(max_size=2 * avg_bar_size)

is_broad_channel = price_crosses_EMA20_frequently() AND \
                   pullbacks_are_deep(depth > 0.50) AND \
                   respects_major_lows()

is_overshoot = breaks_trend_channel_line_climactically()
```

---

## MÁQUINA DE ESTADOS GERAL
```python
estado_robo = "IDLE"

IF is_spike() == TRUE:
    estado_robo = "SPIKE_DETECTED"
    
IF estado_robo == "SPIKE_DETECTED":
    IF is_tight_channel():
        estado_robo = "CHANNEL_TIGHT"
    ELIF is_broad_channel():
        estado_robo = "CHANNEL_BROAD"
        
IF (estado_robo IN ["CHANNEL_TIGHT", "CHANNEL_BROAD"]) AND (count_pushes() == 3 OR is_overshoot()):
    estado_robo = "EXHAUSTION_WARNING"
```

---

## INSTÂNCIA 12.1: Trend from the Open (O Extremo) [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM12 L124-131

### 1. CLASSIFICADOR E GATILHO
```python
regime_tfo = is_spike() AND current_bar_index() <= 3 # Primeiras 1 a 3 barras do dia

# Postura agressiva (não espera pullback profundo)
tipo_ordem = MARKET OR STOP
condicao_disparo = first_H1_L1_close
```

### 2. STOP E GESTÃO
```python
# Stop Camada 1 (Spike)
IF spike_is_very_long():
    stop_inicial = mid_point_of_spike()
ELSE:
    stop_inicial = origin_of_spike()

# Gestão Agressiva
IF new_major_low_confirmed():
    mover_stop(new_major_low)
```

---

## INSTÂNCIA 12.2: Micro Canal de Ignição [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM12 L133-140

### 1. CLASSIFICADOR E GATILHO
```python
regime_micro_ignition = is_trading_range_breakout() AND is_micro_channel(count=4+)

tipo_ordem = STOP
condicao_disparo = first_H1_L1_after_ignition + 1_tick

# Veto estrito
IF operando_contra_micro_canal():
    abortar_entrada()
```

---

## INSTÂNCIA 12.3: Spike and Channel Padrão [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM12 L142-149

### 1. CLASSIFICADOR E VETOS
```python
regime_padrao = estado_robo IN ["CHANNEL_TIGHT", "CHANNEL_BROAD"]

vetos = [
    is_dirty_channel(amplitude < 300_pts_WIN),                     # Veto 3: Canal Sujo
    estado_robo == "EXHAUSTION_WARNING",                           # Veto 4: Three Pushes
    strong_breakout_of_major_trendline(),                          # Veto 5: TL Break
    is_tight_trading_range_on_EMA(dojis=3+),                       # Veto 6: TTR
    is_give_up_bar(largest_bar_late_in_trend),                     # Veto 7: Exaustão
    is_first_reversal_in_tight_channel(),                          # Veto 8: 1ª Reversão Tight
    is_late_breakout(),                                            # Veto 9: Breakout Late
    is_horizontal_channel(),                                       # Veto 10: Vira TR
    is_lunch_time() OR is_end_of_day()                             # Veto 11: Horário
]

IF ANY(vetos) == TRUE:
    abortar_entrada()
```

### 2. GATILHOS (POR FASE)
```python
IF estado_robo == "CHANNEL_TIGHT":
    tipo_ordem = STOP
    condicao_disparo = H1_L1_signal_bar + 1_tick
    validade_ordem = PARAM_EXPIRACAO # 1 a 3 barras
    
ELIF estado_robo == "CHANNEL_BROAD":
    tipo_ordem = LIMIT
    condicao_disparo = H2_L2_at_EMA20_or_Trendline
```

### 3. STOPS (POR FASE)
```python
IF estado_robo == "CHANNEL_TIGHT":
    stop_inicial = last_minor_low() - 1_tick # Camada 2
    
ELIF estado_robo == "CHANNEL_BROAD":
    stop_inicial = last_major_low() - 1_tick # Camada 3
```

### 4. ALVOS E GESTÃO
```python
alvo_final = measured_move(1.0 * spike_size, from=gap)

IF estado_robo == "CHANNEL_TIGHT":
    # Hold Leniente
    scale_out = (0.50 * lote, previous_extreme)
    IF renews_extreme():
        mover_stop(entry_price) # BE
        
ELIF estado_robo == "CHANNEL_BROAD":
    # Scale In
    ordem_1 = (0.30 * lote, LIMIT_at_EMA20)
    ordem_2 = (0.70 * lote, LIMIT_at_Trendline)
    alvo_ordem_1 = breakeven_price_of_ordem_2
    
IF channel_becomes_TR():
    sair_no_fechamento_perto_do_topo()
```

---

## INSTÂNCIA 12.4: Dueling Lines (Wedge Flag) [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM12 L151-158

### 1. CLASSIFICADOR E GATILHO
```python
regime_dueling = is_pullback_channel() AND is_wedge_shape()

tipo_ordem = STOP
condicao_disparo = breakout_in_direction_of_main_trend

IF breakout_against_main_trend():
    abortar_operacao()
```

---

## INSTÂNCIA 12.5: Fade the Overshoot [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM12 L160-167

### 1. CLASSIFICADOR E GATILHO
```python
regime_fade = is_overshoot()

tipo_ordem = LIMIT
condicao_disparo = close_of_climactic_overshoot_bar

# Vetos Específicos
IF is_perfect_reversal_bar_at_top_of_tight_channel():
    abortar_entrada() # Veto 2: Armadilha do Topo
```

### 2. ALVOS E GESTÃO (SCALP)
```python
IF projected_RR < 1.0:
    abortar_entrada()

alvo_final = EMA20

IF bars_since_entry >= 3 AND NOT is_reversing():
    sair_a_mercado(breakeven_or_small_loss)
```

---

## INSTÂNCIA 12.6: Retorno à Origem [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM12 L169-176

### 1. CLASSIFICADOR E GATILHO
```python
regime_retorno = strong_breakout_of_major_trendline() AND confirmed_reversal()

tipo_ordem = STOP
condicao_disparo = first_pullback_signal_bar + 1_tick

alvo_magnetico = origin_of_channel() # Mínima do 1º pullback do canal original
```

---

## REGRAS DE PORTFÓLIO E CONFLITOS (Comum a todas)
```python
# Correlação WINxWDO
IF SM12_simultaneous_in_WIN_and_WDO == TRUE:
    limitar_exposicao_direcional()

# Complementaridade SM7
IF SM7_active():
    SM7_operates_Spike()
    SM12_takes_over_for_Channel()

# Conflito SM10 (MTR)
IF estado_robo == "EXHAUSTION_WARNING" AND SM10_signals_reversal():
    SM10_tem_precedencia()

# Conflito SM7 (Fade vs Breakout)
IF SM12_Fade_conflicts_with_SM7_Breakout():
    IF is_overshoot():
        SM12_tem_precedencia()
    ELIF is_real_ignition_with_volume():
        SM7_tem_precedencia()
```
