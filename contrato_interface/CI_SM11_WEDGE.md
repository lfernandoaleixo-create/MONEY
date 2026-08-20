# CONTRATO DE INTERFACE — SM11 (Wedge / Cunha)

**Bloco:** 2 (Al Brooks / Felippe Aranha)
**Setup-Mãe:** 11
**Total de Instâncias:** 6 (11.1 a 11.6)

Este documento traduz as regras da Especificação Técnica SM11 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## DICIONÁRIO DE TERMOS (COMPUTÁVEIS)
*Definições base usadas por todas as instâncias.*

```python
is_three_pushes = count_pushes() == 3
is_overlap = bars_overlap_significantly() # Pernas se sobrepõem
is_wedge = is_three_pushes AND is_overlap
is_parabolic_wedge = is_wedge AND (distance(P2, P3) < distance(P1, P2)) AND overshoot_TCL()
is_nested_wedge = is_wedge AND push_3_is_micro_wedge()
is_triangle_wedge = count_pushes() >= 5 AND is_converging()
```

---

## INSTÂNCIA 11.1: Wedge Flag [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM11 L136-143

### 1. MÁQUINA DE ESTADOS E CLASSIFICADOR (LIGA/DESLIGA)
```python
estado_robo = "IDLE"

# Regimes LIGA
regime_flag = is_strong_trend() AND NOT has_previous_tl_break() AND is_wedge_against_trend()
regime_lateralidade = is_trading_range() AND is_wedge_at_extremes()
regime_dueling_lines = is_wedge_pullback() AND ends_at_higher_TF_trendline()

# Regimes DESLIGA
regime_tight = NOT is_overlap # Canal Estreito
regime_trend_day = is_strong_trend_day_since_open() # Veta reversões, mas permite flags a favor

IF regime_tight == TRUE:
    status = DESLIGADO
    estado_robo = "IDLE"
ELIF regime_flag == TRUE OR regime_lateralidade == TRUE OR regime_dueling_lines == TRUE:
    status = LIGADO
    estado_robo = "COUNTING"
    IF count_pushes() == 3:
        estado_robo = "WATCHING"
ELSE:
    status = DESLIGADO
```

### 2. VETOS (CONDIÇÕES DE ABORTO NO DISPARO)
```python
vetos = [
    NOT is_overlap,                                                # Veto 1: Tight Channel
    is_asymmetric_pushes(),                                        # Veto 4: Assimetria
    is_strong_breakout_inside_wedge(),                             # Veto 8: Breakout Interno (reinicia contagem)
    is_always_in_against_trade()                                   # Veto 11: Always In Contra
]

IF ANY(vetos) == TRUE:
    estado_robo = "ABORTED"
    abortar_entrada()
```

### 3. GATILHO DE ENTRADA E LOCALIZAÇÃO
```python
IF estado_robo == "WATCHING" AND signal_bar_formed() == TRUE:
    estado_robo = "ARMED"
    
    # Modo Flag
    tipo_ordem = STOP
    condicao_disparo = signal_bar_extreme + 1_tick # A favor da tendência principal
    validade_ordem = 1_BARRA
    
    IF ordem_executada == TRUE:
        estado_robo = "POSITIONED"
```

### 4. STOP LOSS E ALVOS
```python
# Stop (Camada 1)
stop_inicial = absolute_extreme_of_push_3 + 1_tick

# Alvos (Flag)
IF projected_RR < 1.0:
    abortar_entrada() # R:R Mínimo

alvo_1_scale_out = return_to_trend_extreme_before_wedge()
alvo_2_swing = measured_move(wedge_height OR previous_leg)

scale_out = [
    (0.50 * lote, alvo_1_scale_out),
    (0.50 * lote, alvo_2_swing)
]
```

### 5. GESTÃO E SIZING
```python
# Sizing
risco_percentual = PARAM_RISCO_PCT # 1% a 2%
sizing_formula = "lote = risco_$ / (ticks_ate_stop * valor_tick)"

# Condução (Flag = Hold leniente)
IF price_breaks_previous_trend_extreme() == TRUE:
    mover_stop(entry_price) # BE

# Saída por Wedge a favor
IF forms_wedge_in_profit_direction() == TRUE:
    realizar_lucros_no_push_3()
    estado_robo = "FINISHED"
```

---

## INSTÂNCIA 11.2: Wedge Reversal [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM11 L145-152

### 1. CLASSIFICADOR E GATILHO
```python
# Regime LIGA: Reversão
regime_reversao = has_previous_tl_break() AND is_wedge_with_trend()

# Vetos Adicionais para Reversão
vetos_reversao = [
    NOT has_previous_tl_break(),                                   # Veto 2: Sem TL Break
    is_strong_trend_day_since_open(),                              # Veto 3: Trend Day Forte
    no_evidence_of_weakness_prior_to_wedge(),                      # Veto 5: Sem Fraqueza
    total_pattern_bars < 20,                                       # Veto 7: Tamanho Insuficiente
    legs_against_reversal_are_strong_bars(),                       # Veto 9: Barras Fortes Contra
    is_WIN() AND current_time() > 13:00                            # Veto 10: Horário WIN
]

# Gatilho
# Preferência por 2ª entrada
tipo_ordem = STOP
condicao_disparo = second_entry_signal_bar_extreme + 1_tick # Contra a Wedge
```

### 2. STOP E ALVOS
```python
stop_inicial = absolute_extreme_of_push_3 + 1_tick

# Alvos (Reversal)
IF projected_RR < 2.0:
    abortar_entrada() # R:R Mínimo

alvo_1_scale_out = start_of_channel_push_1()
alvo_2_swing = tbtl_target() # 10 barras, 2 pernas
```

### 3. GESTÃO
```python
IF alvo_1_atingido == TRUE:
    mover_stop(entry_price)

# Trailing
IF new_pivots_formed() == TRUE:
    mover_stop(behind_new_pivots)

# Gestão Agressiva (Reversal deve acelerar)
IF entry_bar_closes_against_trade() OR is_doji():
    sair_antecipadamente(BE_or_small_loss)
    
esperar_duas_pernas_de_correcao()
```

---

## INSTÂNCIA 11.3: Parabolic Wedge [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM11 L154-161

### 1. CLASSIFICADOR E GATILHO
```python
regime_parabolic = is_parabolic_wedge()

# Gatilho Avançado (Opcional LIMIT na TCL)
IF PARAM_ENTRY_MODE == "ADVANCED":
    tipo_ordem = LIMIT
    condicao_disparo = TCL_line
ELSE:
    tipo_ordem = STOP
    condicao_disparo = signal_bar_after_overshoot + 1_tick
```

### 2. GESTÃO ESPECÍFICA
```python
alvo = base_of_parabola()

# Give-up bars
IF bars_since_entry >= 3 AND NOT has_give_up_bars():
    abortar_trade() # Desfecho deve ser rápido
```

---

## INSTÂNCIA 11.4: Nested Wedge [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM11 L163-170

### 1. CLASSIFICADOR E STOP
```python
regime_nested = is_nested_wedge()

# Gatilho na micro-wedge
condicao_disparo = micro_wedge_signal_bar + 1_tick

# Stop Camada 2 (Reduzido)
stop_inicial = extreme_of_micro_wedge + 1_tick
```

---

## INSTÂNCIA 11.5: Failed Wedge [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM11 L172-179

### 1. CLASSIFICADOR E GATILHO
```python
# Ocorre quando o robô estava em 11.2 e falhou
IF estado_robo_anterior == "FAILED":
    estado_robo = "ARMED"
    
    # Stop and Reverse
    tipo_ordem = STOP
    condicao_disparo = absolute_extreme_of_wedge + 1_tick # Rompimento
    
    alvo = measured_move(wedge_height)
```

---

## INSTÂNCIA 11.6: Triangle Wedge [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM11 L181-188

### 1. CLASSIFICADOR E GATILHO
```python
regime_triangle = is_triangle_wedge()

tipo_ordem = STOP
condicao_disparo = triangle_breakout_point

IF is_final_flag_context() == TRUE:
    alvo = apex_of_triangle() # Rompimento falhará e voltará ao apex
```

---

## REGRAS DE PORTFÓLIO E CONFLITOS (Comum a todas)
```python
# Correlação WINxWDO
IF Wedge_simultaneous_in_WIN_and_WDO == TRUE:
    limitar_exposicao_direcional()

# Complementaridade SM10
IF is_MTR() AND is_wedge():
    confluencia_maxima_confirmada()

# Conflito SM8 (Range Fader)
IF is_trading_range_extreme() AND is_wedge_flag():
    SM11_tem_precedencia_para_rompimento()
```
