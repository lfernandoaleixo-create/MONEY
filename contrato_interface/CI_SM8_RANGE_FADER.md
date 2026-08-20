# CONTRATO DE INTERFACE — SM8 (Range Fader / Failed Breakout)

**Bloco:** 2 (Al Brooks / Felippe Aranha)
**Setup-Mãe:** 8
**Total de Instâncias:** 4 (8.1 a 8.2)

Este documento traduz as regras da Especificação Técnica SM8 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## DICIONÁRIO DE TERMOS (COMPUTÁVEIS)
*Definições base usadas por todas as instâncias.*

```python
is_TR = is_flat(EMA20) AND (bar_overlap > 0.50) AND (frequent_reversals == TRUE)
is_TTR = is_TR AND (range_height < avg_range) AND (consecutive_bars >= 3 with almost_total_overlap)
is_broad_TR = is_TR AND (range_height > 2 * avg_range) AND (swings_are_clear)
failed_breakout = breaks_extreme(range_high_or_low) AND immediate_reversal_bar()
actual_risk = abs(entry_price - deepest_pullback_before_profit)
```

---

## INSTÂNCIA 8.1: Failed Breakout Puro [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM8 L125-132

### 1. MÁQUINA DE ESTADOS E CLASSIFICADOR (LIGA/DESLIGA)
*Condições que ativam o estado de Range Fader.*

```python
estado_robo = "IDLE"

# Regimes LIGA
regime_TR = is_TR
regime_sinais_precoces = is_doji(bar_1) OR (reversals_in_first_hour >= 4) OR bad_follow_through()
regime_broad_TR = is_broad_TR
regime_TTR = is_TTR

# Regimes DESLIGA
regime_tendencia = consecutive_large_trend_bars() AND (bar_overlap < 0.20) AND open_gaps()
regime_breakout = consecutive_bars(>=3, close_on_extreme) AND breaks(TR_boundary)
regime_small_pullback = shallow_pullbacks() AND unfilled_gaps()

IF regime_tendencia == TRUE OR regime_breakout == TRUE OR regime_small_pullback == TRUE:
    status = DESLIGADO
    estado_robo = "IDLE"
ELIF regime_TR == TRUE OR regime_sinais_precoces == TRUE OR regime_broad_TR == TRUE OR regime_TTR == TRUE:
    status = LIGADO
    estado_robo = "ARMED"
ELSE:
    status = DESLIGADO
```

### 2. VETOS (CONDIÇÕES DE ABORTO NO DISPARO)
*Filtros exaustivos que cancelam o trade.*

```python
vetos = [
    regime_tendencia == TRUE,                                                # Veto 1: Tendência Forte
    is_microchannel(bars >= 5, no_pullbacks),                                # Veto 2: Microcanal (não fade 1ª reversão)
    is_in_middle_third(current_price, range_high, range_low),                # Veto 3: Meio do Range
    is_barb_wire() AND PARAM_ENTRY_MODE == "STOP",                           # Veto 4: Arame Farpado (veto para STOP)
    time_is_after(17:15),                                                    # Veto 5: Fim de Dia (últimos 30-45 min)
    regime_small_pullback == TRUE,                                           # Veto 6: Small Pullback Trend
    is_2nd_leg_trap(strong_second_leg_looks_like_BO),                        # Veto 7: 2nd Leg Trap
    is_climax(exceptional_bar_after_20_bars),                                # Veto 8: Give-up Bar / Clímax
    regime_breakout == TRUE AND is_TTR,                                      # Veto 9: Breakout Forte de TTR
    is_tight_channel() OR is_sloping_TTR(),                                  # Veto 10: Canal Estreito / TTR Inclinado
    time_between(12:00, 13:00) OR (time_after(13:00) AND NOT immediate_FT)   # Veto 11: Horário Proibido / Almoço
]

IF ANY(vetos) == TRUE:
    estado_robo = "ABORTED"
    abortar_entrada()
```

### 3. GATILHO DE ENTRADA E LOCALIZAÇÃO
*Como a ordem é disparada.*

```python
# Regra de Localização (Obrigatória)
IF is_in_upper_third(current_price) AND is_bear_signal():
    permitir_venda = TRUE
IF is_in_lower_third(current_price) AND is_bull_signal():
    permitir_compra = TRUE

# Gatilho e Modos
IF failed_breakout == TRUE:
    IF is_second_entry(micro_DT_or_DB):
        aumentar_probabilidade() # Priorizar Second Entry
        
    IF regime_TTR == TRUE:
        # TTR permite APENAS Limit Orders
        PARAM_ENTRY_MODE = "LIMIT"
        tipo_ordem = LIMIT
        condicao_disparo = exact_breakout_point
        validade_ordem = 1_BARRA
    ELSE:
        # Padrão para TR e Broad TR
        PARAM_ENTRY_MODE = "STOP"
        tipo_ordem = STOP
        condicao_disparo = failure_bar_extreme + 1_tick
        validade_ordem = 2_BARRAS

    IF condicao_disparo_atingida == TRUE:
        estado_robo = "TRIGGERED"
    IF ordem_executada == TRUE:
        estado_robo = "POSITIONED"
```

### 4. STOP LOSS (CAMADAS)
*Onde fica o stop inicial e regras de invalidação.*

```python
IF PARAM_ENTRY_MODE == "STOP":
    PARAM_STOP_MODE = "CAMADA_1_TECNICO"
    stop_inicial = absolute_extreme_of_failure_bar + 1_tick
    
ELIF PARAM_ENTRY_MODE == "LIMIT" AND using_scale_in == TRUE:
    PARAM_STOP_MODE = "CAMADA_2_WIDE"
    stop_inicial = extreme + measured_move(false_breakout_size)

# Invalidação por Tempo/Energia (Camada 3)
IF consecutive_dojis(>= 3) AND NOT moved_away_from_entry():
    sair_a_mercado(0) # Sair no 0x0
    
# Contingência: Fade Falhou
IF price_resumes_beyond(absolute_extreme_of_failure_bar):
    reverter_posicao(direction=breakout) # BO Pullback entry
```

### 5. ALVOS E SCALE OUT
*Onde o lucro é realizado.*

```python
# Alvos
alvo_primario_scalp = max(actual_risk, avg_bar_size) # 1:1
alvo_magnetico = middle_of_range OR EMA20 OR center_of_previous_TTR
alvo_extremo_oposto = opposite_third_of_range # Para lote residual em Broad TR

# Saída Antecipada
IF hesitation_before_target(shadow_against OR doji):
    realizar_lucro_mercado()

# R:R Máximo
IF projected_RR > 2.0:
    limitar_alvo(2.0 * risk) # Nunca alongar swing em TR

# Scale Out
scale_out = [
    (0.70 * lote, alvo_primario_scalp), # 50-70% no Scalp 1:1
    (0.30 * lote, alvo_magnetico OR alvo_extremo_oposto) # Runner
]
```

### 6. GESTÃO E SIZING
*Regras de condução do trade.*

```python
# Sizing
risco_percentual = PARAM_RISCO_PCT # 1% a 2%
sizing_formula = "lote = risco_$ / (ticks_ate_stop * valor_tick_WIN)"

# Condução
IF scale_out_1_hit == TRUE:
    mover_stop(entry_price) # Breakeven imediato

IF runner_is_active AND forms_microchannel_against():
    sair_a_mercado() # Zerar lote restante

# Tempo Máximo
IF bars_since_entry >= 5 AND NOT reached_target():
    sair_a_mercado() # Scalps devem durar < 5 barras

# Anulação de Premissa
IF forms_outside_bar() OR forms_doji():
    mover_stop(entry_price) # Sair no 0x0

# Scale-in (Avançado - Opcional)
IF PARAM_USE_SCALE_IN == TRUE:
    adicionar_lote(entry_price - 2_points)
    ajustar_alvo(midpoint_of_entries) # Sair BE no midpoint

IF trade_is_closed() == TRUE:
    estado_robo = "FINISHED"
```

### 7. REGRAS DE PORTFÓLIO E CONFLITOS
*Interação com outras instâncias.*

```python
# Complementaridade SM7
IF signal_SM8_and_SM7_conflict == TRUE:
    # SM7 opera o BO, SM8 opera a falha. Executar a que acionar o gatilho primeiro.
    pass

# Conflito SM4
IF signal_SM8_and_SM4_1_simultaneous == TRUE:
    abortar_duplicacao() # É o mesmo trade, Cérebro veta exposição dupla

# Correlação WINxWDO
IF TR_simultaneous_in_WIN_and_WDO == TRUE:
    permitir_ambos() # Scalps curtos sofrem menos impacto macro
```

---

## INSTÂNCIA 8.1: Failed Breakout Puro [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM8 L134-141

*(Idêntica à 8.1 WIN, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 8.1 WIN
valor_tick_WDO = 10.00
# Regra Exclusiva: TTR atua como ímã mais forte no WDO. Stop deve respeitar rigorosamente a máxima/mínima do falso rompimento.
PARAM_STOP_MODE = "CAMADA_1_TECNICO_RIGOROSO"
```

---

## INSTÂNCIA 8.2: Failed Breakout + Absorção [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM8 L143-150

### 1. CLASSIFICADOR E GATILHO
```python
# Herda lógica base da 8.1 WIN, mas exige Filtro de Fluxo (Camada Hanna)
IF regime_TR == TRUE AND filtro_fluxo_F1 == LIGADO:
    # Gatilho: Rompimento bate em iceberg/lote passivo institucional. Agressão seca.
    IF [GATE_CEREBRO_PENDENTE] absorcao_institucional_confirmada == TRUE:
        # Regra Exclusiva: Absorção permite antecipar entrada com ordem LIMIT no nível de defesa
        PARAM_ENTRY_MODE = "LIMIT_ANTECIPADO"
        tipo_ordem = LIMIT
        condicao_disparo = nivel_de_defesa_institucional
```

---

## INSTÂNCIA 8.2: Failed Breakout + Absorção [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM8 L152-159

*(Idêntica à 8.2 WIN, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 8.2 WIN
valor_tick_WDO = 10.00
# Regra Exclusiva: No dólar, rejeição por lote escondido é menos frequente, mas absorção direcional valida a falha de forma contundente.
```
