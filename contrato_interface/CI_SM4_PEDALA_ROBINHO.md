# CONTRATO DE INTERFACE — SM4 (Pedala Robinho)

**Bloco:** 1 (João Homem / Execução)
**Setup-Mãe:** 4
**Total de Instâncias:** 4 (4.1 a 4.4)

Este documento traduz as regras da Apostila SM4 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## DICIONÁRIO DE TERMOS (COMPUTÁVEIS)
*Definições base usadas por todas as instâncias.*

```python
# Herança da SM1 (Clássica)
from SM1 import lista_PR, is_candle_forca, is_vetoed_by_risk

def is_barra_10Q(candle):
    # A Isca: extremamente assimétrica e cheia
    return is_candle_forca(candle) AND \
           candle.amplitude > (average_amplitude(last_10) * PARAM_LIMIAR_ASSIMETRIA_ISCA) AND \
           candle.has_small_wicks()

def is_descredenciamento(candles_falha, barra_10q):
    # Engolfo da força: mercado reverte e perde a região de defesa da 10Q
    fechamento_atual = candles_falha[-1].close
    if barra_10q.direction == UP:
        return fechamento_atual < barra_10q.open # Engolfou a alta
    else:
        return fechamento_atual > barra_10q.open # Engolfou a baixa

def is_falso_rompimento(barra_10q, pr_rompido):
    # A barra isca rompeu o PR, mas o mercado devolveu
    return price_crossed(barra_10q, pr_rompido)
```

---

## MÁQUINA DE ESTADOS GERAL E CLASSIFICADOR
```python
estado_robo = "IDLE"

regime_invalido = is_abertura_mercado() OR is_movimento_climatico_noticia()

IF regime_invalido == TRUE:
    status = DESLIGADO
ELIF is_extremo_de_range() AND is_barra_10Q(last_candle):
    status = LIGADO
    estado_robo = "ARMED_PEDALA"
```

---

## INSTÂNCIAS 4.1 e 4.2: Pedala Robinho em Range [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Apostila SM4

### 1. GATILHO E VETOS
```python
IF estado_robo == "ARMED_PEDALA":
    
    # Avalia a falha (1 a 3 candles após a 10Q)
    barra_10q = last_candle
    houve_falha = is_descredenciamento(current_candles, barra_10q)
    
    # Vetos (Aborto no disparo)
    vetos = [
        is_espinha_de_peixe(current_context),             # Veto 1: Chop/Meio de range
        NOT is_barra_10Q(barra_10q),                      # Veto 2: Isca fraca
        is_volatilidade_extrema(),                        # Veto 3: Mercado errático
        is_movimento_climatico_noticia(),                 # Veto 4: Notícia
        trava_disciplinar_acionada()                      # Veto 5: Tomou stop na Clássica E no Pedala hoje
    ]
    
    IF ANY(vetos) == TRUE:
        estado_robo = "ABORTED"
        abortar_entrada()
    
    # Gatilho: Descredenciamento confirmado
    IF houve_falha AND is_falso_rompimento(barra_10q, PR_atual):
        tipo_ordem = MARKET
        condicao_disparo = fechamento_do_candle_de_falha
        
        IF ordem_executada == TRUE:
            estado_robo = "POSITIONED"
```

### 2. STOP E ALVO
```python
# Ponto de Defesa Técnico (Extremo do Falso Rompimento)
extremo_falha = highest_high_of_trap se VENDIDO else lowest_low_of_trap
stop_tecnico = extremo_falha + (1 * TICK_SIZE) # NÃO usa 50%

# Limite de Risco
IF calculate_risk(stop_tecnico) > PARAM_MAX_FINANCEIRO:
    abortar_entrada()

# Alvo Técnico
alvo_padrao = next_PR_in_direction_of_trade # Geralmente o extremo oposto do range
```

### 3. GESTÃO E SIZING
```python
# Sizing: Critério de Kelly (Mão Máxima)
sizing = LOTE_MAXIMO_PERMITIDO # Stop é muito curto, permite alavancagem

# Regras de Payoff e Gestão
PARAM_MIN_PAYOFF = 1.0
PARAM_TARGET_PAYOFF = 2.0

# Proibição de Breakeven precoce
bloqueio_0x0 = TRUE # Só libera após deslocamento significativo

IF price_touches(alvo_padrao):
    encerrar_trade(GAIN)
    estado_robo = "FINISHED"
```

---

## INSTÂNCIAS 4.3 e 4.4: Pedala Robinho + Absorção F1 [WIN/WDO]
*Instâncias com [GATE_CEREBRO_PENDENTE] - Dependem de leitura de fluxo*

**Diferença para 4.1/4.2:**
```python
# Gatilho exige confirmação do fluxo (Book/Times & Trades)
absorcao_confirmada = detect_iceberg_order() OR divergencia_agressao_deslocamento()

IF estado_robo == "ARMED_PEDALA" AND absorcao_confirmada:
    # Segue a mesma lógica de entrada, mas com altíssima probabilidade
    # devido à defesa passiva institucional detectada
    tipo_ordem = MARKET
    ...
```

---

## MODULADORES DO CÉREBRO (Gestão Dinâmica)
```python
# O Cérebro calibra os parâmetros da armadilha
PARAM_LIMIAR_ASSIMETRIA_ISCA = CEREBRO_DEFINE(default=2.5) # Ex: 2.5x a média
PARAM_DISTANCIA_STOP_TICKS = CEREBRO_DEFINE(default=1) # 1 tick além do pavio
```
