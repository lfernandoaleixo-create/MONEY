# CONTRATO DE INTERFACE — SM7 (Momentum / Breakout Trader)

**Bloco:** 2 (Al Brooks / Felippe Aranha)
**Setup-Mãe:** 7
**Total de Instâncias:** 6 (7.1 a 7.6)

Este documento traduz as regras da Especificação Técnica SM7 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## DICIONÁRIO DE TERMOS (COMPUTÁVEIS)
*Definições base usadas por todas as instâncias.*

```python
is_breakout_bar = (body >= 0.70 * amplitude) AND (tail_against <= 0.15) AND (breaks_level(previous_high, EMA20, TR_top) OR displaces(>= 1 * ATR(14), from=EMA20))
has_follow_through = (next_bar.direction == breakout_bar.direction) AND (NOT is_doji(next_bar)) AND (next_bar.close >= breakout_bar.midpoint)
breakout_score = calculate_score(0_to_8_points) # 1:big body, 2:close on extreme, 3:gap, 4:breaks S/R, 5:FT, 6:unfilled gap, 7:open beyond close, 8:no overlap
spike_size_pts = abs(first_bar_open - last_bar_close)
bars_since_breakout = count_bars(since=end_of_spike)
```

---

## INSTÂNCIA 7.1: Buy/Sell The Close — Tendência Forte [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos (cai para M2 se ATR > 2x normal)
**Etiqueta Fonte:** `[FONTE]` — Spec SM7 L146-158

### 1. MÁQUINA DE ESTADOS E CLASSIFICADOR (LIGA/DESLIGA)
*Condições que ativam o estado de Momentum.*

```python
estado_robo = "IDLE"

# Regimes
regime_1 = is_price_one_side_EMA20(bars>=10) AND has_moving_average_gaps() # Tendência Forte
regime_2 = is_ttr(bars>=20) AND is_breakout_bar AND breakout_score >= 5 # Breakout de Compressão
regime_3 = is_opening_gap(> ATR(14)) AND consecutive_trend_bars(>=2, body>=0.50) # Gap Spike Abertura
regime_4 = crosses_EMA20_occasionally() AND pullbacks_deep(> 0.50) # Tendência Fraca
regime_lateral = crosses_EMA20_repeatedly() AND horizontal_MA()
regime_pos_climax = is_climax(largest_trend_bar_after_20_bars) AND bars_since_breakout >= 20

IF regime_lateral == TRUE OR regime_pos_climax == TRUE:
    status = DESLIGADO
    estado_robo = "IDLE"
ELIF regime_1 == TRUE OR regime_2 == TRUE OR regime_3 == TRUE OR regime_4 == TRUE:
    estado_robo = "WATCHING"
    
    # Gatilho Específico da Instância 7.1 (Regime 1)
    IF regime_1 == TRUE:
        IF consecutive_trend_bars >= 3 AND breakout_score >= 5:
            status = LIGADO
            estado_robo = "ARMED"
        ELSE:
            status = DESLIGADO
ELSE:
    status = DESLIGADO
```

### 2. VETOS (CONDIÇÕES DE ABORTO NO DISPARO)
*Filtros exaustivos que cancelam o trade no momento do rompimento.*

```python
vetos = [
    is_climax(largest_trend_bar_after_20_bars),                                # Veto 1: Clímax/Exaustão
    is_far_from_EMA20(distance > 2 * ATR(14)) AND NOT is_opening_gap(),        # Veto 2: Rubber Band
    is_final_flag(micro_pause_1_to_5_bars, after_trend_bars >= 20),            # Veto 3: Final Flag
    has_follow_through == FALSE,                                               # Veto 4: Falha de FT
    is_2nd_leg_trap(strong_bo_inside_established_TR),                          # Veto 5: 2nd Leg Trap
    is_barb_wire(ttr_with_overlap, small_bodies, prominent_tails),             # Veto 6: Arame Farpado
    regime_lateral == TRUE,                                                    # Veto 7: 80% em Range
    breakout_score < 4 AND NOT regime_1,                                       # Veto 8: Contexto Ruim + Barra Fraca
    pullback_depth > 0.50 * spike_size_pts AND high_overlap,                   # Veto 9: BO Fraco -> Range
    is_triangle_late(after_trend_bars >= 20),                                  # Veto 10: Triângulo Tardio
    hits_wall_of_SR_without_room(),                                            # Veto 11: Rompimento contra S/R
    time_is_after(15:00),                                                      # Veto 12: Horário Proibido
    bars_since_breakout > 20 AND NOT has_new_extreme()                         # Veto 13: Decaimento Temporal
]

IF ANY(vetos) == TRUE:
    estado_robo = "ABORTED"
    abortar_entrada()
```

### 3. GATILHO DE ENTRADA (MODOS DE OPERAÇÃO)
*Como a ordem é disparada.*

```python
# Instância 7.1 é Modo 1 (Buy/Sell The Close)
PARAM_ENTRY_MODE = "MODO_1_A_MERCADO"

IF PARAM_ENTRY_MODE == "MODO_1_A_MERCADO":
    tipo_ordem = MARKET
    condicao_disparo = FECHAMENTO_BARRA_IGNICAO
    validade_ordem = INSTANTANEA
    
    IF ordem_executada == TRUE:
        estado_robo = "POSITIONED"

# Modos Alternativos (Para outras instâncias)
ELIF PARAM_ENTRY_MODE == "MODO_2_STOP":
    tipo_ordem = STOP
    condicao_disparo = signal_bar_extreme + 1_tick
    validade_ordem = 1_BARRA

ELIF PARAM_ENTRY_MODE == "MODO_3_PULLBACK":
    aguardar_pullback(max_bars=2)
    tipo_ordem = STOP
    condicao_disparo = pullback_bar_extreme + 1_tick
    validade_ordem = 1_BARRA
```

### 4. STOP LOSS (CAMADAS)
*Onde fica o stop inicial e regras de invalidação.*

```python
# Modo 1 usa Camada 2 (Estrutural) por padrão, pois entrada no fechamento exige stop mais largo
PARAM_STOP_MODE = "CAMADA_2_ESTRUTURAL"

IF PARAM_STOP_MODE == "CAMADA_1_PADRAO":
    stop_inicial = breakout_bar_extreme_opposite + 1_tick
ELIF PARAM_STOP_MODE == "CAMADA_2_ESTRUTURAL":
    stop_inicial = entire_spike_extreme_opposite + 1_tick # Abaixo do rompimento de 2 barras
ELIF PARAM_STOP_MODE == "CAMADA_HALF_BAR":
    stop_inicial = breakout_bar.midpoint # Para barras gigantes

stop_emergencia_WIN = 300_points
stop_inicial = min_distance(stop_inicial, entry_price - stop_emergencia_WIN) # Camada 3

# Aperto Dinâmico
IF entry_bar.closes_strong_in_direction() == TRUE:
    mover_stop(entry_bar_extreme_opposite + 1_tick)

# Invalidação Rápida
IF next_bar.is_strong_reversal(body_against >= 0.70, closes_on_extreme) == TRUE:
    sair_a_mercado() # Abortar sem esperar stop
```

### 5. ALVOS E SCALE OUT
*Onde o lucro é realizado.*

```python
alvo_1_mm_spike = measured_move(spike_size_pts)
alvo_2_mm_range = measured_move(range_height)
alvo_3_2x_risk = 2 * abs(entry_price - stop_inicial)

IF regime_4 == TRUE: # Tendência Fraca vira SCALP
    alvo_scalp_WIN = max(100_points, 1 * ATR(14) / 2)
    realizar_lucro_total(alvo_scalp_WIN)
ELSE:
    # Scale Out Padrão
    scale_out = [
        (0.50 * lote, alvo_3_2x_risk), # 50% a 2x o stop
        (0.25 * lote, min(3 * abs(entry_price - stop_inicial), alvo_1_mm_spike)), # 25% a 3x stop ou Alvo 1
        (0.25 * lote, SINAL_CONTRARIO_OU_FIM_DO_DIA) # Runner
    ]

IF projected_RR(alvo_1_mm_spike, stop_inicial) < 1.0:
    abortar_trade() # R:R mínimo >= 1:1
```

### 6. GESTÃO E SIZING
*Regras de condução do trade.*

```python
# Sizing
risco_percentual = PARAM_RISCO_PCT # 0.5%
sizing_formula = "lote = risco_$ / (ticks_ate_stop * valor_tick_WIN)"

IF PARAM_ENTRY_MODE == "MODO_1_A_MERCADO":
    lote = lote * 0.50 # Comprar pequeno (stop longo)

IF ticks_ate_stop > 2 * avg_stop_ticks:
    lote = lote / 2 # Dia atípico

# Condução (Trailing)
IF is_in_vertical_spike() == TRUE:
    trailing_stop = previous_bar_extreme_opposite + 1_tick # Bar-by-bar
ELIF is_transitioning_to_channel() == TRUE:
    trailing_stop = last_swing_extreme_opposite + 1_tick # Abaixo do último higher low

# Trailing Progressivo (Degraus)
IF scale_out_1_hit == TRUE:
    mover_stop(entry_price) # Breakeven (anti-BE prematuro: só após alvo 1)
IF profit >= 80_points:
    mover_stop(entry_price + 80_points)
IF profit >= 500_points:
    mover_stop(entry_price + 500_points)

# Regras Específicas
IF pushes_in_direction >= 3:
    apertar_stop(previous_bar_extreme_opposite) # 3 Pushes

IF is_market_lateral(bars > 20) == TRUE:
    sair_no_proximo_fechamento_a_favor() # Premissa morreu

# Scale In
IF new_trend_bar_in_direction() == TRUE:
    adicionar_lote()
    ajustar_stop_medio()
    IF next_bar_disappoints() == TRUE:
        sair_da_adicao_no_BE()

IF trade_is_closed() == TRUE:
    estado_robo = "FINISHED"
```

### 7. REGRAS DE PORTFÓLIO E CONFLITOS
*Interação com outras instâncias.*

```python
IF is_already_armed_WDO_SM7_SAME_DIRECTION() == TRUE:
    abortar_entrada() # Correlação WINxWDO: não permitir mesma direção

IF signal_SM7_and_SM6_conflict == TRUE:
    IF pullback_depth > 0.50 AND touches_EMA20:
        # SM6 entra, SM7 mantém runner. Lotes independentes se exposição ok.
        pass

IF signal_SM7_evolves_to_SM12 == TRUE:
    # Handoff: se canal longo estabelecido, transfere gestão para SM12
    pass
```

---

## INSTÂNCIA 7.2: Buy/Sell The Close — Tendência Forte [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM7 L160-169

*(Idêntica à 7.1, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 7.1
valor_tick_WDO = 10.00
stop_emergencia_WDO = 15_points
alvo_scalp_WDO = max(5_points, 1 * ATR(14) / 2)
melhor_janela_horario = 09:00 TO 11:00
```

---

## INSTÂNCIA 7.3: Breakout de Range/Compressão [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM7 L171-182

### 1. CLASSIFICADOR E GATILHO
```python
# Herda lógica base, mas foca no Regime 2
IF regime_2 == TRUE: # TTR >= 20 barras + BO Score >= 5
    PARAM_ENTRY_MODE = "MODO_2_STOP"
    tipo_ordem = STOP
    condicao_disparo = breakout_bar_extreme + 1_tick
    validade_ordem = 1_BARRA

PARAM_STOP_MODE = "CAMADA_1_PADRAO" # Stop curto porque compressão gera barras menores
alvo_primario = alvo_2_mm_range
IF range_height ≈ 0.50 * daily_avg_range:
    alvo_primario = 2 * range_height
```

---

## INSTÂNCIA 7.4: Breakout de Range/Compressão [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM7 L184-193

*(Idêntica à 7.3, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 7.3
valor_tick_WDO = 10.00
stop_emergencia_WDO = 15_points
```

---

## INSTÂNCIA 7.5: Gap Spike and Channel — Abertura [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM7 L195-206

### 1. CLASSIFICADOR E GATILHO
```python
# Herda lógica base, mas foca no Regime 3
IF regime_3 == TRUE: # Gap > ATR(14) + 2 barras na mesma direção
    PARAM_ENTRY_MODE = "MODO_1_OU_2" # Configurável
    IF PARAM_ENTRY_MODE == "MODO_1_A_MERCADO":
        condicao_disparo = FECHAMENTO_2A_BARRA
    ELSE:
        condicao_disparo = 2a_barra_extreme + 1_tick

PARAM_STOP_MODE = "CAMADA_2_ESTRUTURAL" # Abaixo do gap / mínima da 1ª barra
alvo_primario = alvo_1_mm_spike
runner_exit = LATERALIZACAO_POS_SPIKE # ~1h após abertura
```

---

## INSTÂNCIA 7.6: Breakout Pullback — 1ª Pausa [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM7 L208-219

### 1. CLASSIFICADOR E GATILHO
```python
# Herda lógica base
IF is_breakout_pullback(max_bars=3, max_depth=0.50_spike) == TRUE:
    IF NOT touches_EMA20: # Se tocar EMA20, é SM6, não SM7
        PARAM_ENTRY_MODE = "MODO_3_PULLBACK"
        tipo_ordem = STOP
        condicao_disparo = pullback_bar_extreme + 1_tick
        validade_ordem = 1_BARRA

PARAM_STOP_MODE = "CAMADA_1_PADRAO" # Abaixo da mínima do pullback
scale_out_1 = (0.50 * lote, alvo_3_2x_risk)
```
