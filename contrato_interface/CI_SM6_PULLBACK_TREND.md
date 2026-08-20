# CONTRATO DE INTERFACE — SM6 (Pullback Trend Trader)

**Bloco:** 2 (Al Brooks / Felippe Aranha)
**Setup-Mãe:** 6
**Total de Instâncias:** 7 (6.1 a 6.7)

Este documento traduz as regras qualitativas da Especificação Técnica SM6 em pseudo-código padronizado e executável para o motor de backtest.

---

## INSTÂNCIA 6.1: H2/L2 Clássico [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — apostila SM6 L193-194; dossiê L128

### 1. CLASSIFICADOR (LIGA/DESLIGA)
*Condição macro e micro que autoriza a instância a operar.*

```python
# Pseudo-código de Classificação (Inclui EMA220 e Estados)
estado_robo = "IDLE"

IF price_position_vs_EMA220 == "TRENDING": # Filtro Macro H1 (EMA220 no M5)
    estado_robo = "WATCHING"
    
    IF price_crosses_ema20_recently == TRUE AND pullback_bars >= 5 AND pullback_bars <= 20:
        regime = "TENDENCIA_FRACA_BROAD_CHANNEL"
        status = LIGADO
        estado_robo = "ARMED"
    ELSE:
        status = DESLIGADO
ELSE:
    status = DESLIGADO
```

### 2. VETOS (CONDIÇÕES DE ABORTO)
*Filtros exaustivos que impedem a entrada mesmo se o classificador estiver LIGADO.*

```python
# Pseudo-código de Vetos (Exaustivo: 14 regras)
vetos = [
    is_tight_trading_range(bars>=3, overlapping=True),     # Veto 1: TTR na EMA
    is_wrong_setup_for_trend(setup="L2", trend="BULL"),    # Veto 2: L2 em Bull não é short
    is_wrong_setup_for_trend(setup="H2", trend="BEAR"),    # Veto 2: H2 em Bear não é long
    is_endless_pullback(bars_in_tight_channel > 20),       # Veto 3: Probabilidade caiu pra 50%
    is_pullback_too_deep(retracement > 0.66),              # Veto 4: Recuo profundo > 2/3
    is_pullback_too_long(bars > 30),                       # Veto 4: Recuo demorado > 30 barras
    is_climax_distance(distance_to_ema20 > PARAM_CLIMAX),  # Veto 5: Longe demais da média
    is_largest_bar_of_last_20(signal_bar),                 # Veto 5: Barra de sinal é clímax
    is_final_flag(bars_in_trend > 20, is_tight_flag=True), # Veto 6: Bandeira tardia
    is_trend_structure_broken(lower_high=True, trend_line_broken=True), # Veto 7: Transição HH->LH
    is_bad_follow_through(pullback_overlaps_breakout=True),# Veto 8: Stairs / range behavior
    is_2nd_leg_trap(leg2_reverses_instead_of_breaking=True),# Veto 9: Armadilha de 2ª perna
    is_anticipating_bottom(signal_bar_closed=False),       # Veto 10: Reversão cedo demais
    is_inertia_against_trade(regime="RANGE", setup="BREAKOUT"), # Veto 11: 80% falham
    is_lunch_time(time_between(PARAM_ALMOCO_INICIO, PARAM_ALMOCO_FIM)), # Veto 12: Horário proibido
    is_news_event(time_to_news < 5_mins),                  # Veto 13: Relatório macro
    is_equation_negative(would_enter_market_now=False)     # Veto 14: Teste "Se estivesse zerado"
]
IF ANY(vetos) == TRUE:
    estado_robo = "ABORTED"
    abortar_entrada()
```

### 3. GATILHO DE ENTRADA
*Como e onde a ordem é disparada.*

```python
# Pseudo-código de Gatilho
tipo_ordem = STOP
IF setup == "H2_LONG":
    condicao_disparo = signal_bar.high + 1_tick
ELIF setup == "L2_SHORT":
    condicao_disparo = signal_bar.low - 1_tick

momento_arme = FECHAMENTO_SIGNAL_BAR
validade_ordem = PARAM_EXPIRACAO_BARRAS # (Calibrar: 1, 2 ou 3 barras)
```

### 4. STOP LOSS (CAMADAS)
*Onde fica o stop inicial e quais as regras de ajuste dinâmico.*

```python
# Pseudo-código de Stop (Exaustivo: 3 Camadas + Ajustes)
IF PARAM_STOP_MODE == "CAMADA_1_PA":
    stop_inicial = signal_bar.low - 1_tick (long) / signal_bar.high + 1_tick (short)
ELIF PARAM_STOP_MODE == "CAMADA_2_ESTRUTURAL":
    stop_inicial = major_higher_low - 1_tick (long) / major_lower_high + 1_tick (short)
ELIF PARAM_STOP_MODE == "CAMADA_3_MONEY_MANAGEMENT":
    stop_inicial = entry_price - (pullback_amplitude * 0.70) # 70% da amplitude do pullback

# Aperto dinâmico pós-entrada
IF entry_bar.is_closed() == TRUE:
    IF entry_bar.is_strong_trend_bar_in_direction() == TRUE:
        mover_stop(entry_bar.low - 1_tick) # Aperta stop (long)
    ELIF entry_bar.is_doji() == TRUE:
        manter_stop_original() # Não aperta se for doji
```

### 5. ALVOS E SCALE OUT
*Onde o lucro é realizado (parcial e total).*

```python
# Pseudo-código de Alvo
alvo_mm = measured_move(leg1_height) # C + (B-A)
alvo_magneto = get_nearest_daily_magnet()
alvo_primario = min(alvo_mm, alvo_magneto) # O que for mais próximo

payoff_projetado = (alvo_primario - preco_entrada) / (preco_entrada - stop_inicial)
IF payoff_projetado < 2.0:
    abortar_entrada() # Veto de R:R mínimo (Seção 4 da spec)

scale_out = [
    (0.50_lote, entrada + (2 * risco_inicial)),
    (0.25_lote, entrada + (3 * risco_inicial)),
    (0.25_lote, "RUNNER_ATE_REVERSAO_OU_FIM_DIA")
]
```

### 6. GESTÃO E SIZING
*Regras de condução do trade (trailing, breakeven) e tamanho da posição.*

```python
# Pseudo-código de Gestão (Exaustivo)
sizing_formula = "lote = risco_$ / (distancia_stop_ticks * valor_tick_WIN)"
risco_percentual = PARAM_RISCO_PCT # 0.1% a 0.5%

# Regras de condução
IF alvo_1_atingido == TRUE:
    mover_stop(preco_entrada) # Breakeven

IF new_swing_high_formed == TRUE:
    mover_stop(last_higher_low - 1_tick) # Trailing estrutural

IF stop_testado_uma_vez == TRUE AND preco_volta_a_favor == TRUE:
    mover_stop(preco_entrada) # Regra do 2º teste

IF is_regime_changed_to_trading_range() == TRUE:
    sair_no_fechamento_trend_bar_a_favor(near_top=True) # Mudança de regime

IF is_runner_active() == TRUE AND bars_since_entry < 10 AND legs_in_direction < 2:
    ignorar_sinais_fracos_de_reversao() # Regra TBTL (Ten Bars Two Legs)

IF is_alvo_curto(alvo_primario) == TRUE:
    lote = aplicar_lote_clonado(lote_original) # Aumentar lote para manter risco financeiro

IF is_continuity_slow(urgency=False, small_bars=True) == TRUE:
    rebaixar_para_scalp_e_realizar() # Rebaixar swing->scalp

IF breakout_test_fails_twice() == TRUE:
    sair_a_mercado() # Deixa vir contra 1x, não 2x

IF trade_is_closed() == TRUE:
    estado_robo = "FINISHED"

# Gestão Avançada (Scale in e Truque de Risco)
IF is_first_hour_of_day() == TRUE AND trade_is_in_profit == TRUE:
    adicionar_lote_addon(size=PARAM_ADDON_SIZE)
    gerir_addon_como_scalp()

IF preco_cai_para_fundo_duplo() == TRUE AND contexto == "FORCA":
    # Truque de risco: dobra posição no fundo, puxa stop pra cima
    dobrar_posicao()
    mover_stop_para_reduzir_risco_metade()

# Regras de Portfólio (Conflitos e Correlação)
IF is_already_short_WDO() == TRUE:
    # Correlação WINxWDO: não alavancar duplo
    reduzir_lote_WIN_ou_vetar()

IF signal_SM6_and_SM7_simultaneous == TRUE:
    IF regime == "SPIKE_FORTE":
        priorizar_SM7()
    ELIF regime == "BROAD_CHANNEL":
        priorizar_SM6()

### 7. PARÂMETROS OTIMIZÁVEIS
*Variáveis que o backtest/Cérebro poderá calibrar.*

| Parâmetro | Tipo | Range Sugerido | Descrição |
|-----------|------|----------------|-----------|
| `PARAM_EXPIRACAO_BARRAS` | int | `[1, 3, 1]` | Quantas barras a ordem stop fica na pedra |
| `PARAM_STOP_MODE` | string | `["CAMADA_1", "CAMADA_2"]` | Tipo de stop a usar |
| `PARAM_RISCO_PCT` | float | `[0.1, 0.5, 0.1]` | Risco em % do capital por trade |
| `PARAM_PROFUNDIDADE_MAX` | float | `[0.50, 0.75, 0.05]` | Retração máxima aceita para o pullback |

---

## INSTÂNCIA 6.2: H2/L2 Clássico [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — apostila SM6 L195

*(Idêntica à 6.1, apenas com adequação de ativo)*

### 1-6. REGRAS
```python
# Herda 100% da lógica da Instância 6.1
# Diferença exclusiva:
valor_tick_WDO = 5.00 # (R$ 10,00 por ponto, tick = 0.5)
```

### 7. PARÂMETROS OTIMIZÁVEIS
*(Idênticos à 6.1)*

---

## INSTÂNCIA 6.3: H1/L1 em Tendência Forte [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — apostila SM6 L196-197; curso 14E

### 1. CLASSIFICADOR (LIGA/DESLIGA)
```python
IF bars_without_touching_ema20 >= 20 AND pullback_depth < 0.5_avg_bar:
    regime = "TENDENCIA_FORTE_SMALL_PULLBACK"
    status = LIGADO
ELSE:
    status = DESLIGADO
```

### 2. VETOS (CONDIÇÕES DE ABORTO)
```python
# Herda vetos da 6.1, adiciona:
IF pullback_legs > 1:
    abortar_entrada() # H1 só opera 1 perna de recuo
```

### 3. GATILHO DE ENTRADA
```python
tipo_ordem = STOP
condicao_disparo = signal_bar.high + 1_tick # (long H1)
momento_arme = FECHAMENTO_SIGNAL_BAR
```

### 4-6. STOP, ALVO E GESTÃO
```python
# Herda lógica da 6.1
# Observação: stop da Camada 1 tende a ser muito curto aqui, Cérebro pode forçar Camada 2
```

### 7. PARÂMETROS OTIMIZÁVEIS
*(Idênticos à 6.1)*

---

## INSTÂNCIA 6.4: H1/L1 em Tendência Forte [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — apostila SM6 L197

*(Idêntica à 6.3, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 6.3
valor_tick_WDO = 5.00
```

---

## INSTÂNCIA 6.5: H2/L2 + Filtro Macro Hanna a Favor [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[PROPOSTA A CALIBRAR]` — Arquitetura do Cérebro

### 1. CLASSIFICADOR (LIGA/DESLIGA)
```python
IF price_crosses_ema20_recently == TRUE AND pullback_bars >= 5:
    IF macro_hanna_direction == TRADE_DIRECTION:
        [GATE_CEREBRO_PENDENTE] # (Filtro Macro a ser implementado na Etapa 5)
        regime = "TENDENCIA_FRACA_MACRO_ALINHADO"
        status = LIGADO
    ELSE:
        status = DESLIGADO
ELSE:
    status = DESLIGADO
```

### 2-6. VETOS, GATILHO, STOP, ALVO E GESTÃO
```python
# Herda 100% da lógica da Instância 6.1
# Alvo runner tende a ter maior probabilidade de sucesso devido ao alinhamento macro
```

### 7. PARÂMETROS OTIMIZÁVEIS
*(Idênticos à 6.1)*

---

## INSTÂNCIA 6.6: H2/L2 + Filtro Macro Hanna a Favor [WDO]

**Ativo:** WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[PROPOSTA A CALIBRAR]`

*(Idêntica à 6.5, apenas com adequação de ativo)*

```python
# Herda 100% da lógica da Instância 6.5
valor_tick_WDO = 5.00
```

---

## INSTÂNCIA 6.7: H3/L3 Wedge Bull/Bear Flag [WIN]

**Ativo:** WIN
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — curso 09C

### 1. CLASSIFICADOR (LIGA/DESLIGA)
```python
IF is_trend_defined() == TRUE AND pullback_pushes == 3 AND is_wedge_shape() == TRUE:
    regime = "PULLBACK_WEDGE_FLAG"
    status = LIGADO
ELSE:
    status = DESLIGADO
```

### 2. VETOS (CONDIÇÕES DE ABORTO)
```python
# Herda vetos da 6.1, adiciona:
IF bars_in_tight_channel > 20:
    abortar_entrada() # Endless pullback, Wedge perdeu validade (50/50)
```

### 3. GATILHO DE ENTRADA
```python
tipo_ordem = STOP
condicao_disparo = signal_bar_3rd_push.high + 1_tick # (long H3)
momento_arme = FECHAMENTO_SIGNAL_BAR
```

### 4-6. STOP, ALVO E GESTÃO
```python
# Herda lógica da 6.1
alvo_primario = measured_move(leg1_from_wedge_bottom)
```

### 7. PARÂMETROS OTIMIZÁVEIS
*(Idênticos à 6.1)*
