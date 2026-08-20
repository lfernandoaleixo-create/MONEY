# CONTRATO DE INTERFACE — SM5 (Segunda Barra)

**Bloco:** 1 (João Homem / Execução)
**Setup-Mãe:** 5
**Total de Instâncias:** 4 (5.1 a 5.4)

Este documento traduz as regras da Apostila SM5 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## DICIONÁRIO DE TERMOS (COMPUTÁVEIS)
*Definições base usadas por todas as instâncias.*

```python
# Herança
from SM1 import lista_PR, is_candle_forca

def is_barra_abertura(candle):
    # Apenas o primeiro candle de 5 minutos do dia (ex: 09:00 - 09:05)
    return candle.time == "09:05"

def is_barra_grande_e_com_volume(candle):
    # Tamanho >= 150% da média recente e volume financeiro validado
    tamanho_ok = candle.amplitude >= (average_amplitude(last_5_days_open) * PARAM_TAMANHO_MIN_ABERTURA)
    volume_ok = candle.volume_financeiro >= PARAM_VOLUME_MINIMO_ABERTURA
    return tamanho_ok AND volume_ok

def is_barra_indecisa(candle):
    # Corpo pequeno e dois pavios grandes
    return candle.body_size < (candle.amplitude * 0.3) AND candle.has_both_wicks()
```

---

## MÁQUINA DE ESTADOS GERAL E CLASSIFICADOR
```python
estado_robo = "IDLE"

IF NOT is_horario_abertura():
    status = DESLIGADO
    
ELIF is_barra_abertura(current_candle_em_formacao):
    # Avaliação contínua durante a primeira barra
    IF is_barra_grande_e_com_volume(current_candle_em_formacao):
        status = LIGADO
        estado_robo = "ARMED_SEGUNDA_BARRA"
```

---

## INSTÂNCIAS 5.1 e 5.2: Segunda Barra Pura [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos (com escape para 15m)
**Etiqueta Fonte:** `[FONTE]` — Apostila SM5

### 1. GATILHO E VETOS
```python
IF estado_robo == "ARMED_SEGUNDA_BARRA":
    
    barra_1 = current_candle_em_formacao (ou closed_candle)
    
    # Escalonamento para 15min
    IF barra_1.is_closed AND is_barra_indecisa(barra_1):
        aguardar_fechamento_15min()
        barra_1 = candle_15min
    
    # Vetos (Aborto no disparo)
    vetos = [
        NOT is_barra_grande_e_com_volume(barra_1),         # Veto 1 e 5: Vazia ou pequena
        is_espinha_de_peixe(barra_1, barra_2),             # Veto 4: Rabos opostos
        is_megabarra(barra_1),                             # Veto 5: Gigante que estraga payoff
        is_noticia_abertura(),                             # Veto 6: Notícia 09:00
        projected_payoff(barra_1) < PARAM_MIN_PAYOFF       # Veto 2: Alvo colado
    ]
    
    IF ANY(vetos) == TRUE:
        estado_robo = "ABORTED"
        abortar_entrada()
        
    # Gatilho Precoce (Último minuto da Barra 1)
    IF is_last_minute(barra_1) AND is_candle_forca(barra_1):
        tipo_ordem = MARKET
        condicao_disparo = tempo_restante < 60_segundos
        
    # Gatilho Padrão (Abertura da Barra 2)
    ELIF barra_1.is_closed AND NOT is_presa_no_pavio(barra_2, barra_1):
        tipo_ordem = MARKET
        condicao_disparo = abertura_da_barra_2
        
    IF ordem_executada == TRUE:
        estado_robo = "POSITIONED"
```

### 2. STOP E ALVO
```python
# Ponto de Defesa (VWAP ou 50%)
meia_barra = barra_1.open + (barra_1.amplitude / 2)
vwap = vwap_da_barra_1

stop_base = vwap IF is_closer_to_entry(vwap) ELSE meia_barra

# Encurtamento por PR
PR_protecao = find_closest_PR_behind_entry()
stop_tecnico = PR_protecao IF PR_protecao_is_valid() ELSE stop_base

# Limite Financeiro
IF calculate_risk(stop_tecnico) > PARAM_MAX_FINANCEIRO:
    abortar_entrada()

# Alvos
alvo_padrao = next_PR_in_direction_of_trade
```

### 3. GESTÃO E SIZING
```python
# Divisão de Lotes (Opcional pelo Cérebro)
IF PARAM_USAR_DIVISAO_LOTES == TRUE:
    sizing = [
        (30%, na_abertura_barra_2),
        (20%, no_meio_do_caminho),
        (50%, na_ultima_fronteira_50_pct)
    ]
ELSE:
    sizing = LOTE_BASE_UNICO

# Regra de Saída (0x0)
IF price_touches(alvo_padrao):
    IF NOT price_breaks(alvo_padrao):
        mover_stop(0x0) # Nunca deixar voltar ao vermelho

IF trade_is_closed():
    estado_robo = "FINISHED"
```

---

## INSTÂNCIAS 5.3 e 5.4: Segunda Barra + Gap Macro M1 [WIN/WDO]
*Instâncias com [GATE_CEREBRO_PENDENTE] - Dependem de leitura Macro*

**Diferença para 5.1/5.2:**
```python
# Gatilho exige concordância com o pré-mercado (Hanna)
IF is_WIN():
    gap_macro = EWZ_pre_market_direction()
IF is_WDO():
    gap_macro = DXY_pre_market_direction()

# Só entra se a força da Barra 1 estiver alinhada com o Macro
IF direction(barra_1) != gap_macro:
    abortar_entrada()
```

---

## MODULADORES DO CÉREBRO (Gestão Dinâmica)
```python
# O Cérebro calibra os parâmetros de abertura
PARAM_TAMANHO_MIN_ABERTURA = CEREBRO_DEFINE(default=1.5) # 150% da média
PARAM_VOLUME_MINIMO_ABERTURA = CEREBRO_DEFINE(default=4_000_000_000) # Ex: 4 Bi (WIN)
PARAM_USAR_DIVISAO_LOTES = CEREBRO_DEFINE(default=TRUE)
```
