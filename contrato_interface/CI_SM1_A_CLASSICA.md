# CONTRATO DE INTERFACE — SM1 (A Clássica)

**Bloco:** 1 (João Homem / Execução)
**Setup-Mãe:** 1
**Total de Instâncias:** 10 (1.1 a 1.10)

Este documento traduz as regras da Apostila SM1 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## DICIONÁRIO DE TERMOS (COMPUTÁVEIS)
*Definições base usadas por todas as instâncias.*

```python
# Ponto de Referência (PR)
lista_PR = [VWAP_Mensal, SMA200, Ajuste, VWAP_Semanal, VWAP_Diaria, EMA21, Ponto_Pivo, Max_Min_Close_Anterior, Gap_Abertura]
zona_de_briga = PR +/- (25_pts_WIN OR 2_pts_WDO)

# Candle de Força (Start)
is_candle_forca = (body_size >= 0.70 * total_range) AND \
                  (total_range >= 1.50 * max_range_last_5_bars) AND \
                  (total_range >= (150_pts_WIN OR 7_pts_WDO)) AND \
                  (crosses_and_closes_beyond(lista_PR))

# Movimento Total (Para Gaps)
IF is_first_bar_with_gap():
    movimento_total = gap_size + bar_size
ELSE:
    movimento_total = bar_size
    
meio_da_barra = start_of_movement + (0.50 * movimento_total)
```

---

## MÁQUINA DE ESTADOS GERAL E CLASSIFICADOR
```python
estado_robo = "IDLE"

regime_tendencia = is_broad_channel()
regime_consolidacao = is_trading_range()

regime_invalido = is_continuous_violent_spike() OR is_micro_consolidation()

IF regime_invalido == TRUE:
    status = DESLIGADO
ELIF (regime_tendencia == TRUE OR regime_consolidacao == TRUE) AND is_candle_forca():
    status = LIGADO
    estado_robo = "ARMED"
```

---

## INSTÂNCIAS 1.1 e 1.2: Clássica de Tendência [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Apostila SM1

### 1. GATILHO E VETOS
```python
IF estado_robo == "ARMED":
    # Vetos (Aborto no disparo)
    vetos = [
        distance(PR, meio_da_barra) > MAX_RISCO_CONTA,             # Veto 1: Barra Absurda / Risco longo
        is_exhaustion_candle(),                                    # Veto 2: Movimento Esticado
        has_strong_rejection_tail(),                               # Veto 3: Devolução Imediata
        is_early_morning() AND is_against_steep_VWAP(),            # Veto 4: VWAP inclinada contra
        is_news_event_candle(),                                    # Veto 5: Notícias (Payroll)
        is_time_between("09:55", "10:15") OR is_time_between("10:25", "10:35"), # Veto 6: Horário
        price_violates(meio_da_barra) BEFORE touching(zona_de_briga), # Veto 7: Recuo profundo demais antes da ordem
        is_WIN() AND SP500_is_trending() AND WIN_forms_double_top() # Veto 8: Correlação quebrada
    ]
    
    IF ANY(vetos) == TRUE:
        estado_robo = "ABORTED"
        abortar_entrada()
    
    # Gatilho Padrão
    tipo_ordem = LIMIT
    condicao_disparo = zona_de_briga
    
    IF ordem_executada == TRUE:
        estado_robo = "POSITIONED"
```

### 2. STOP E ALVO
```python
stop_inicial = meio_da_barra # 50% do movimento/barra

alvo_padrao = next_PR_in_direction_of_trade # Zona de briga do próximo PR
```

### 3. GESTÃO E SIZING
```python
sizing = LOTE_TOTAL_NA_ZONA_DE_BRIGA

# Regra "Foi no alvo, sai"
IF price_touches_zone(alvo_padrao):
    encerrar_trade(GAIN)
    estado_robo = "FINISHED"

# Regra "Panguou"
IF price_touched_zone(alvo_padrao) AND NOT_EXITED AND price_returns_to(entry_price):
    encerrar_trade(BREAKEVEN)
    
# Trailing Stop por PR
IF price_closes_beyond(intermediary_PR):
    mover_stop(intermediary_PR)
```

---

## INSTÂNCIAS 1.3 e 1.4: Clássica de Consolidação [WIN/WDO]

**Diferença para 1.1/1.2:**
```python
regime_ativo = regime_consolidacao

# Rompimento de extremidade para dentro do range
alvo_padrao = next_PR_inside_range # Alvo fixo mais curto
```

---

## INSTÂNCIAS 1.5 e 1.6: Clássica + Maré Macro M1 [WIN/WDO]
*Instâncias com [GATE_CEREBRO_PENDENTE]*

**Diferença para 1.1/1.2:**
```python
# Filtro Macro (Cérebro)
IF is_WIN():
    gate_macro = EWZ_is_aligned() AND SP500_is_aligned()
IF is_WDO():
    gate_macro = DXY_is_aligned() AND Juros_are_aligned()
    
IF gate_macro == FALSE:
    abortar_entrada()
```

---

## INSTÂNCIAS 1.7 e 1.8: Clássica + Absorção F1 [WIN/WDO]
*Instâncias com [GATE_CEREBRO_PENDENTE]*

**Diferença para 1.1/1.2:**
```python
# Filtro Fluxo (Cérebro)
gate_fluxo = passive_absorption_defending(zona_de_briga)

IF gate_fluxo == FALSE:
    abortar_entrada() # Mercado "liso" sem defesa
```

---

## INSTÂNCIAS 1.9 e 1.10: Clássica Emendada [WIN/WDO]

**Diferença para 1.1/1.2:**
```python
# Encadear trades
IF estado_robo == "POSITIONED" AND next_bar_is_candle_forca():
    # A Emendada
    adicionar_lote()
    renovar_alvo(next_PR_after_new_candle)
    mover_stop(meio_da_nova_barra) # Mantém risco de apenas 1 trade
```

---

## VARIAÇÕES DE GESTÃO AVANÇADA (Opcionais via Cérebro)

### A. Geometria 30/20/50 (Divisão de Lotes)
```python
IF CEREBRO_ATIVA_GEOMETRIA == TRUE:
    ordem_1 = (0.30 * lote, MARKET_at_close_of_candle_forca)
    ordem_2 = (0.20 * lote, LIMIT_at_midpoint_between_close_and_PR)
    ordem_3 = (0.50 * lote, LIMIT_at_zona_de_briga)
    
    # Regra "Pegou as 3 Ordens"
    IF ordem_3_executada == TRUE:
        alvo_padrao = high_of_candle_forca # Alvo encurta para o topo da barra, não esticar
```

### B. A Clonada
```python
IF ordem_3_nao_executada AND price_returns_and_breaks_high_of_candle_forca():
    tipo_ordem = STOP
    condicao_disparo = high_of_candle_forca + 1_tick
    lote = lote_clonado_para_manter_risco_financeiro
    stop_inicial = stop_financeiro_encurtado
```

### C. A Renegada
```python
IF trader_renega_entrada_na_zona_de_briga():
    estado_robo = "WATCHING"
    IF price_rejects_50_percent() AND breaks_high_of_candle_forca():
        tipo_ordem = STOP
        condicao_disparo = high_of_candle_forca + 1_tick
        lote = LOTE_TOTAL
```

### D. Moduladores do Cérebro
```python
IF VIX_is_high():
    lote = 0.50 * lote

zona_de_briga = PR +/- (ATR_multiplier) # Alargar/estreitar via volatilidade
```
