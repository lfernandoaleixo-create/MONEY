# CONTRATO DE INTERFACE — SM9 (Breakout Mode / Compressão)

**Bloco:** 2 (Al Brooks / Felippe Aranha)
**Setup-Mãe:** 9
**Total de Instâncias:** 4 (9.1 a 9.4)

Este documento traduz as regras da Especificação Técnica SM9 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## INSTÂNCIA 9.1: Breakout Mode Bilateral [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM9 L143-148

### 1. MÁQUINA DE ESTADOS E CLASSIFICADOR (LIGA/DESLIGA)
*Condições que ativam o estado de compressão (BOM).*

```python
estado_robo = "IDLE"

# Filtros Macro/Diário
is_daily_in_trend = check_daily_trend(min_bars=4, direction="ANY")
is_daily_in_ttr = check_daily_ttr(dojis=True)

# Identificação do Padrão de Compressão
padrao_bom = NONE
IF is_pattern_ii() OR is_pattern_ttr(min_bars=PARAM_TTR_BARS) OR is_pattern_triangle():
    padrao_bom = "COMPRESSAO_CLASSICA"
ELIF is_opening_range(bars=10, max_pct_of_daily_avg=0.50):
    padrao_bom = "OPENING_RANGE_ESTREITO"
ELIF is_pullback(bars>=20):
    padrao_bom = "PULLBACK_LONGO_BOM" # Regra dos 20 bars
ELIF is_ledge(min_bars=3, shared_price=True):
    padrao_bom = "LEDGE"

# Condições de Suporte/Resistência (Contexto)
is_on_support_resistance = is_near(EMA20) OR is_near(VWAP) OR is_near(PREV_DAY_HIGH_LOW)
is_continuation_flag = is_after_strong_spike()

IF padrao_bom != NONE AND is_daily_in_ttr == FALSE:
    estado_robo = "WATCHING"
    
    # Sinais LIGA
    IF is_on_support_resistance == TRUE OR is_continuation_flag == TRUE OR padrao_bom == "OPENING_RANGE_ESTREITO" OR padrao_bom == "PULLBACK_LONGO_BOM" OR padrao_bom == "LEDGE":
        
        # Sinais DESLIGA (Vetos Macro)
        IF is_in_middle_third_of_larger_tr() == TRUE:
            status = DESLIGADO # Meio do caminho
        ELIF is_climatic_trend_top() == TRUE:
            status = DESLIGADO # Final Flag
        ELIF bars_in_compression > 30:
            status = DESLIGADO # Triângulo prolongado
        ELSE:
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
    is_location_bad(context="MIDDLE_OF_LARGER_TR"),            # Veto 1: Barb Wire
    is_room_to_left_insufficient(projected_rr < 1.0),          # Veto 2: Espaço até próxima S/R < 1:1
    is_follow_through_bad(is_doji=True OR closes_against=True),# Veto 3: Follow-Through ruim
    is_2nd_leg_trap(leg=2, context="ESTABLISHED_TR"),          # Veto 4: 2nd Leg Trap
    is_exhaustion_gap(bars_in_trend > 20),                     # Veto 5: Exaustão
    is_bull_channel_upside_breakout(),                         # Veto 6: Rompimento de alta em Bull Channel (75% falha)
    is_bad_looking_pattern(asymmetric=True),                   # Veto 7: Estética ruim
    is_vacuum_effect(giant_bar=True, hits_support=True, no_follow_through=True), # Veto 8: Vácuo
    is_pattern_too_small(amplitude < 500_points),              # Veto 9: TTR < 500 pts no WIN
    is_final_flag(pattern="TRIANGLE_OR_II", bars_in_trend > 20),# Veto 10: Final Flag
    is_bad_origin(consecutive_strong_bars=4, far_from_ema=True)# Veto 11: Origem Ruim
]

IF ANY(vetos) == TRUE:
    estado_robo = "ABORTED"
    abortar_entrada()
```

### 3. GATILHO DE ENTRADA (MODOS DE OPERAÇÃO)
*Como a ordem é disparada.*

```python
# Instância 9.1 é Modo Bilateral (OCO)
IF PARAM_ENTRY_MODE == "BILATERAL_OCO":
    tipo_ordem = OCO_STOP
    condicao_compra = pattern_high + 1_tick
    condicao_venda = pattern_low - 1_tick
    
    IF ordem_compra_executada == TRUE:
        cancelar(ordem_venda)
        direcao_trade = "LONG"
    ELIF ordem_venda_executada == TRUE:
        cancelar(ordem_compra)
        direcao_trade = "SHORT"

# Modos Alternativos (Calibráveis pelo Cérebro)
ELIF PARAM_ENTRY_MODE == "BREAKOUT_PULLBACK":
    # Ignora 1ª barra, espera pullback de 1-3 barras que não vaze o rompimento
    aguardar_pullback(max_bars=3)
    IF pullback_holds_breakout_point == TRUE:
        tipo_ordem = STOP
        condicao_disparo = pullback_extreme + 1_tick (a favor do rompimento)

ELIF PARAM_ENTRY_MODE == "BUY_SELL_THE_CLOSE":
    IF is_largest_bar_of_last_20() AND has_no_tail() AND closes_on_extreme():
        tipo_ordem = MARKET
        condicao_disparo = FECHAMENTO_BARRA_IGNICAO

ELIF PARAM_ENTRY_MODE == "FRONT_RUNNING":
    IF is_pattern_iii() OR is_micro_double_bottom_top():
        IF is_near_compression_boundary():
            tipo_ordem = STOP
            condicao_disparo = pattern_extreme + 1_tick # Antecipa o rompimento formal

validade_ordem = PARAM_EXPIRACAO_BARRAS
```

### 4. STOP LOSS (CAMADAS)
*Onde fica o stop inicial e regras de reversão.*

```python
IF PARAM_STOP_MODE == "CAMADA_1_ESTRUTURAL":
    stop_inicial = pattern_extreme_opposite + 1_tick # Extremo oposto da compressão
ELIF PARAM_STOP_MODE == "CAMADA_2_APERTADO":
    stop_inicial = breakout_bar_extreme_opposite + 1_tick # Extremo oposto da barra de ignição

# Stop de Tempo (Camada 3)
IF bars_since_entry >= 3 AND bars_since_entry <= 5:
    IF is_market_lateral() AND target_1_not_hit == TRUE:
        estado_robo = "FINISHED"
        sair_a_mercado() # Expansão falhou

# Double Stop (Reversão - Breakout Follows Trap)
IF stop_inicial_atingido_rapidamente == TRUE AND PARAM_ENABLE_REVERSAL == TRUE:
    reverter_posicao()
    lote = lote * 2 # Dobra o lote na reversão
```

### 5. ALVOS E SCALE OUT
*Onde o lucro é realizado.*

```python
alvo_primario_mm = measured_move(pattern_height) # 1x a altura da compressão
alvo_secundario_swing = measured_move(previous_leg_height) # Leg 1 = Leg 2

IF padrao_bom == "OPENING_RANGE_ESTREITO":
    alvo_abertura = 2 * pattern_height
    alvo_primario = alvo_abertura

IF is_follow_through_weak() == TRUE:
    realizar_lucro_total(alvo_primario)
ELSE:
    scale_out = [
        (PARAM_PARCIAL_PCT_LOTE, alvo_primario), # 50% a 80%
        (RESTANTE_LOTE, alvo_secundario_swing)
    ]
```

### 6. GESTÃO E SIZING
*Regras de condução do trade.*

```python
# Sizing
risco_percentual = PARAM_RISCO_PCT # 1% a 2%
sizing_formula = "lote = risco_$ / (pattern_height_ticks * valor_tick_WIN)"

# No Modo Bilateral OCO, o risco financeiro é dobrado (duas ordens armadas)
IF PARAM_ENTRY_MODE == "BILATERAL_OCO":
    lote = lote / 2 # Reduz pela metade em cada perna

# Condução (Cenários)
IF is_perfect_breakout() == TRUE: # Cenário A
    trailing_stop = MOVER_ABAIXO_ULTIMO_HIGHER_LOW # Estrutural
ELIF is_weak_breakout() == TRUE: # Cenário B
    mover_stop(breakout_bar_extreme_opposite) OR sair_a_mercado(0)
ELIF is_deep_pullback() == TRUE: # Cenário C
    IF stop_not_hit == TRUE:
        manter_posicao()
        reduzir_alvo(previous_extreme) # Transição para canal amplo

# Regras Específicas
IF give_up_bars_count >= 3:
    manter_alvo_longo() # Confirmação máxima

IF is_aranha_abort_rule(small_bars_favor=3_to_5, big_bar_against=1):
    sair_a_mercado()

IF is_limit_order_traders_making_money() == TRUE:
    sair_a_mercado() # Transição de regime de volta para TR

IF padrao_bom == "OPENING_RANGE_ESTREITO":
    # Regra 80/50 da Abertura
    aguentar_pullback_minor_reversal(bars=5_to_10) # Não panic exit

IF trade_is_closed() == TRUE:
    estado_robo = "FINISHED"
```

### 7. REGRAS DE PORTFÓLIO E CONFLITOS
*Interação com outras instâncias.*

```python
IF is_already_armed_WDO_SM9() == TRUE:
    lote = lote / 2 # Correlação WINxWDO: não dobrar risco direcional

IF signal_SM7_and_SM9_sequential == TRUE:
    # Comportamento esperado: SM7 opera o spike, SM9 opera a compressão subsequente. Não há conflito direto, são sequenciais.
    pass

IF signal_SM8_and_SM9_simultaneous == TRUE:
    IF is_origin_good() == TRUE:
        priorizar_SM9()
    ELSE:
        priorizar_SM8()

IF signal_SM11_and_SM9_simultaneous == TRUE:
    IF regime == "TENDENCIA":
        priorizar_SM9()
    ELIF regime == "TRADING_RANGE":
        priorizar_SM11()
```

### 8. PARÂMETROS OTIMIZÁVEIS

| Parâmetro | Tipo | Range Sugerido | Descrição |
|-----------|------|----------------|-----------|
| `PARAM_ENTRY_MODE` | string | `["BILATERAL_OCO", "BREAKOUT_PULLBACK", "BUY_SELL_THE_CLOSE", "FRONT_RUNNING"]` | Modo de gatilho |
| `PARAM_STOP_MODE` | string | `["CAMADA_1_ESTRUTURAL", "CAMADA_2_APERTADO"]` | Tipo de stop |
| `PARAM_TTR_BARS` | int | `[5, 15, 5]` | Mínimo de barras para validar um TTR |
| `PARAM_EXPIRACAO_BARRAS` | int | `[1, 5, 1]` | Validade da ordem na pedra |
| `PARAM_ENABLE_REVERSAL` | bool | `[TRUE, FALSE]` | Habilita Double Stop (Reversão) |
| `PARAM_PARCIAL_PCT_LOTE` | float | `[0.50, 0.80, 0.10]` | % do lote a realizar no Alvo Primário |

---

## INSTÂNCIA 9.2: Breakout Mode Bilateral [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Spec SM9 L149-153

*(Idêntica à 9.1, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 9.1
valor_tick_WDO = 5.00
veto_tamanho_minimo_WDO = 10_points # (Equivalente aos 500 pts do WIN)
```

---

## INSTÂNCIA 9.3: Breakout Mode Direcional Macro [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[PROPOSTA A CALIBRAR]` — Spec SM9 L155-159

### 1. CLASSIFICADOR E GATILHO
```python
# Herda Classificador da 9.1, mas altera o Gatilho:
[GATE_CEREBRO_PENDENTE] # Filtro Macro (EWZ, Juros) a ser implementado na Etapa 5

IF macro_direction == "BULLISH":
    tipo_ordem = STOP
    condicao_disparo = pattern_high + 1_tick
    # Ignora rompimento de baixa
ELIF macro_direction == "BEARISH":
    tipo_ordem = STOP
    condicao_disparo = pattern_low - 1_tick
    # Ignora rompimento de alta

# Sizing: Como não é OCO (apenas 1 ordem), o risco não é dobrado.
# Lote = risco_$ / (pattern_height_ticks * valor_tick_WIN) # Sem dividir por 2
```

### 2-7. VETOS, STOP, ALVO, GESTÃO
*(Idênticos à 9.1)*

---

## INSTÂNCIA 9.4: Breakout Mode Direcional Macro [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[PROPOSTA A CALIBRAR]` — Spec SM9 L161-165

*(Idêntica à 9.3, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 9.3
valor_tick_WDO = 5.00
veto_tamanho_minimo_WDO = 10_points
```
