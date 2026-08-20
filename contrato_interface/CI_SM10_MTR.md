# CONTRATO DE INTERFACE — SM10 (Major Trend Reversal - MTR)

**Bloco:** 2 (Al Brooks / Felippe Aranha)
**Setup-Mãe:** 10
**Total de Instâncias:** 6 (10.1 a 10.6)

Este documento traduz as regras da Especificação Técnica SM10 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## DICIONÁRIO DE TERMOS (COMPUTÁVEIS)
*Definições base usadas por todas as instâncias.*

```python
is_trend_exhausted = is_clear_trend() AND (is_climax() OR is_wedge() OR is_parabolic())
is_tl_break = breaks_trendline() AND crosses(EMA20) AND has_gap_bars(>= 1) AND multiple_trend_bars()
is_test_of_extreme = tests_previous_extreme() # HL, LL, LH, HH
is_signal_bar_strong = closes_in_direction_of_reversal(>= 33%) AND NOT is_doji()
is_minor_reversal = total_pattern_bars < 10 OR NOT is_tl_break
```

---

## INSTÂNCIA 10.1: MTR Puro [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM10 L132-139

### 1. MÁQUINA DE ESTADOS E CLASSIFICADOR (LIGA/DESLIGA)
*Condições que ativam o estado de MTR.*

```python
estado_robo = "IDLE"

# Regimes LIGA
regime_exaustao = is_trend_exhausted
regime_transicao = is_tl_break
regime_abertura = is_opening_gap() AND fails_test_of_yesterday_extreme()

# Regimes DESLIGA
regime_forca = is_tight_channel() AND NOT has_previous_tl_break()
regime_stair_steps = is_strong_trend() AND shallow_pullbacks()
regime_minor = is_minor_reversal

IF regime_forca == TRUE OR regime_stair_steps == TRUE OR regime_minor == TRUE:
    status = DESLIGADO
    estado_robo = "IDLE"
ELIF regime_exaustao == TRUE:
    status = LIGADO
    estado_robo = "TREND_EXHAUSTED"
ELIF regime_transicao == TRUE:
    status = LIGADO
    estado_robo = "TL_BREAK_CONFIRMED"
    IF is_test_of_extreme == TRUE:
        estado_robo = "TEST_IN_PROGRESS"
ELIF regime_abertura == TRUE:
    status = LIGADO
    estado_robo = "TEST_IN_PROGRESS"
ELSE:
    status = DESLIGADO
```

### 2. VETOS (CONDIÇÕES DE ABORTO NO DISPARO)
*Filtros exaustivos que cancelam o trade.*

```python
vetos = [
    is_tight_channel() AND NOT has_previous_tl_break(),                    # Veto 1: Tight Channel (1ª tentativa)
    NOT is_signal_bar_strong,                                                # Veto 2: Signal Bar Fraca
    projected_target_2_1 > next_major_support_resistance,                    # Veto 3: R:R Inadequado
    is_first_touch_of_EMA20_after_strong_trend(),                            # Veto 4: 1º Toque na EMA20
    is_wedge() AND NOT has_previous_tl_break(),                              # Veto 5: Wedge sem TL Break
    signal_bar_overlaps_previous_bar(>= 0.75),                               # Veto 6: Sobreposição > 75%
    time_remaining_in_session() < PARAM_FIM_DIA_MINUTOS,                     # Veto 7: Fim do Dia (< 30-60 min)
    initial_move_size >= average_day_range(),                                # Veto 8: Range do Dia já atingido
    legs_do_not_overlap(),                                                   # Veto 9: Gaps entre Legs
    is_profit_taking_only(weak_bars_against_trend),                          # Veto 10: Realização vs Reversão
    total_pattern_bars < 10                                                  # Veto 11: Padrão Curto (< 10 barras)
]

IF ANY(vetos) == TRUE:
    estado_robo = "ABORTED"
    abortar_entrada()
```

### 3. GATILHO DE ENTRADA E LOCALIZAÇÃO
*Como a ordem é disparada.*

```python
IF estado_robo == "TEST_IN_PROGRESS" AND is_signal_bar_strong == TRUE:
    estado_robo = "ARMED"
    
    IF PARAM_ENTRY_MODE == "CLASSIC":
        # Modo Padrão
        tipo_ordem = STOP
        condicao_disparo = signal_bar_extreme + 1_tick
    ELIF PARAM_ENTRY_MODE == "SECOND_ENTRY":
        # Modo Confirmação (High 2 / Low 2)
        tipo_ordem = STOP
        condicao_disparo = second_entry_extreme + 1_tick
    ELIF PARAM_ENTRY_MODE == "ADVANCED" AND has_double_confluence():
        # Modo Avançado
        tipo_ordem = LIMIT
        condicao_disparo = beyond_previous_bars
        
    validade_ordem = 1_BARRA
    
    IF ordem_expirou == TRUE AND premissa_mantida == TRUE:
        rearmar_na_proxima_signal_bar()

    IF ordem_executada == TRUE:
        estado_robo = "POSITIONED"
```

### 4. STOP LOSS (CAMADAS)
*Onde fica o stop inicial.*

```python
# Default é Camada 2
PARAM_STOP_MODE = "CAMADA_2_ESTRUTURAL"

IF PARAM_STOP_MODE == "CAMADA_1_TECNICO":
    stop_inicial = absolute_extreme_of_MTR + 1_tick
ELIF PARAM_STOP_MODE == "CAMADA_2_ESTRUTURAL":
    stop_inicial = signal_bar_extreme + margin_ticks
ELIF PARAM_STOP_MODE == "CAMADA_3_EMERGENCIA":
    stop_inicial = entry_price - fixed_financial_stop
```

### 5. ALVOS E SCALE OUT
*Onde o lucro é realizado.*

```python
# R:R Mínimo Obrigatório
IF projected_RR < 2.0:
    abortar_entrada() # Regra de Ouro

alvo_1_scale_out = MIN(entry_price + actual_risk, tl_break_extreme) # 1:1 ou TL Break
alvo_2_swing = entry_price + (2 * actual_risk) OR measured_move(first_leg)
alvo_3_extensao = open_of_day OR prior_major_swing OR full_pattern_projection

scale_out = [
    (0.50 * lote, alvo_1_scale_out), # Realiza 50%
    (0.50 * lote, alvo_2_swing OR alvo_3_extensao) # Runner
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
    mover_stop(entry_price) # Breakeven

IF entry_bar_closes_strong_in_direction() == TRUE:
    hold_position() # Aguentar correções

# Trailing Stop
IF new_trend_confirmed == TRUE:
    mover_stop(beyond_last_major_pivot) # Atrás de Major HL/LH

# Abortos
IF is_lateralizing_post_entry(>= PARAM_BARRAS_LATERAIS):
    sair_a_mercado(0) # Sair no 0x0 (arrastado)
    IF premissa_mantida == TRUE:
        permitir_reentrada()

IF forms_strong_flag_against_position() == TRUE:
    sair_a_mercado() # Falha forte

# Scale-in
permitir_scale_in = FALSE # MTR é baixa probabilidade

IF trade_is_closed() == TRUE:
    estado_robo = "FINISHED"
```

### 7. REGRAS DE PORTFÓLIO E CONFLITOS
*Interação com outras instâncias.*

```python
# Correlação WINxWDO
IF MTR_simultaneous_in_WIN_and_WDO == TRUE:
    limitar_exposicao_direcional()

# Conflito SM12 (Spike & Channel)
IF signal_SM10_and_SM12_simultaneous == TRUE:
    SM10_tem_precedencia() # MTR sobrepõe exaustão de canal

# Complementaridade
# SM7 opera o TL Break. SM10 opera o Teste do Extremo.
# SM8 opera falhas em TR. SM10 opera quando TR vira Final Flag.
```

---

## INSTÂNCIA 10.2: MTR Puro [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM10 L141-145

*(Idêntica à 10.1 WIN, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 10.1 WIN
valor_tick_WDO = 10.00
# Diferença WDO: Parâmetros de TL Break podem ser mais rígidos (menos ruído)
```

---

## INSTÂNCIA 10.3: MTR + Macro Divergente [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM10 L147-154

### 1. CLASSIFICADOR E GATILHO
```python
# Herda lógica base da 10.1 WIN, mas exige Filtro Macro (Camada João)
IF is_test_of_extreme == TRUE:
    IF [GATE_CEREBRO_PENDENTE] macro_divergence_confirmed == TRUE:
        # Macro (Juros, EWZ, DXY) inverteu no dia, validando a MTR
        estado_robo = "ARMED"
    ELSE:
        estado_robo = "ABORTED" # VETADA se macro não confirmar
```

---

## INSTÂNCIA 10.4: MTR + Macro Divergente [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM10 L156-160

*(Idêntica à 10.3 WIN, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 10.3 WIN
valor_tick_WDO = 10.00
```

---

## INSTÂNCIA 10.5: MTR + Exaustão/Absorção [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM10 L162-169

### 1. CLASSIFICADOR E GATILHO
```python
# Herda lógica base da 10.1 WIN, mas exige Filtro de Fluxo (Camada Hanna)
IF is_test_of_extreme == TRUE:
    IF [GATE_CEREBRO_PENDENTE] tape_reading_exhaustion_absorption == TRUE:
        # Fita confirma exaustão a favor da tendência antiga + absorção
        estado_robo = "ARMED"
        # Permite antecipação devido à altíssima probabilidade
        PARAM_ENTRY_MODE = "ADVANCED"
        tipo_ordem = LIMIT
    ELSE:
        estado_robo = "ABORTED"
```

---

## INSTÂNCIA 10.6: MTR + Exaustão/Absorção [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM10 L171-175

*(Idêntica à 10.5 WIN, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 10.5 WIN
valor_tick_WDO = 10.00
```
