# CONTRATO DE INTERFACE — SM3 (Momentum)

**Bloco:** 1 (João Homem / Execução)
**Setup-Mãe:** 3
**Total de Instâncias:** 5 (3.1 a 3.5)

Este documento traduz as regras da Apostila SM3 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## DICIONÁRIO DE TERMOS (COMPUTÁVEIS)
*Definições base usadas por todas as instâncias.*

```python
# Herança da SM1 (Clássica)
from SM1 import lista_PR, rompimento_de_PR

# Regras do Momentum
def is_assimetrico(candle):
    # Quebra de padrão de tamanho em relação aos candles recentes
    return candle.amplitude > (average_amplitude(last_10_candles) * PARAM_LIMIAR_ASSIMETRIA)

def is_voltadinha_valida(candle, direcao_rompimento):
    # Recuo microestrutural (pavio) dentro da barra
    pavio = candle.top_wick if direcao_rompimento == DOWN else candle.bottom_wick
    return pavio <= (candle.amplitude * PARAM_MAX_VOLTADINHA_PCT)

def is_movimento_climatico(candle):
    # Filtro de notícias/anomalias (ex: Payroll)
    return candle.amplitude > PARAM_MAX_AMPLITUDE_CLIMATICA

def score_4_tiques(candle):
    score = 0
    if is_assimetrico(candle): score += 1
    if rompimento_de_PR(candle): score += 1
    if candle.fechamento_forte(): score += 1 # Apenas avaliável no Gatilho 2
    if candle.preenchimento_solido(): score += 1
    return score
```

---

## MÁQUINA DE ESTADOS GERAL E CLASSIFICADOR
```python
estado_robo = "IDLE"

regime_invalido = is_movimento_climatico(current_candle)

IF regime_invalido == TRUE:
    status = DESLIGADO
ELIF is_assimetrico(current_candle_em_formacao):
    status = LIGADO
    estado_robo = "ARMED_MOMENTUM"
```

---

## INSTÂNCIAS 3.1 e 3.2: Momentum Reteste (Voltadinha) [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos (mas opera intra-barra)
**Etiqueta Fonte:** `[FONTE]` — Apostila SM3

### 1. GATILHO E VETOS
```python
IF estado_robo == "ARMED_MOMENTUM":
    
    # Avaliação intra-barra (Tick-by-Tick)
    rompeu_PR = rompimento_de_PR(current_candle_em_formacao)
    fez_voltadinha = price_retraced_and_resumed()
    
    # Vetos (Aborto no disparo)
    vetos = [
        NOT is_assimetrico(current_candle_em_formacao),          # Veto 1: Perdeu assimetria
        is_movimento_climatico(current_candle_em_formacao),      # Veto 2: Climático/Notícia
        NOT rompeu_PR,                                           # Veto 3: Falta de rompimento
        NOT is_voltadinha_valida(current_candle_em_formacao)     # Voltadinha muito profunda
    ]
    
    IF ANY(vetos) == TRUE:
        estado_robo = "ABORTED"
        abortar_entrada()
    
    # Gatilho 1: A Voltadinha
    IF rompeu_PR AND fez_voltadinha:
        tipo_ordem = MARKET # Entra na retomada da força
        condicao_disparo = preco_atual > (ponto_da_voltadinha + offset)
        
        IF ordem_executada == TRUE:
            estado_robo = "POSITIONED"
```

### 2. STOP E ALVO
```python
# Risco de Lote (Stop Financeiro Fixo)
stop_inicial = preco_entrada - PARAM_STOP_FINANCEIRO_PONTOS # NÃO usa PR técnico

# Não há alvo técnico pré-definido. Alvo é matemático (2:1).
alvo_final = preco_entrada + (PARAM_STOP_FINANCEIRO_PONTOS * 2)
```

### 3. GESTÃO E SIZING
```python
# Sizing calculado para bater com a perda máxima financeira
sizing = calculate_lote_for_fixed_risk(PARAM_STOP_FINANCEIRO_PONTOS)

# Regra do Risco Primeiro (1:1)
alvo_parcial_1_1 = preco_entrada + PARAM_STOP_FINANCEIRO_PONTOS

IF price_touches(alvo_parcial_1_1):
    executar_parcial(50%) # ou mover stop para breakeven
    
IF price_touches(alvo_final):
    encerrar_trade(GAIN)
    estado_robo = "FINISHED"
```

---

## INSTÂNCIAS 3.3 e 3.4: Momentum Fechamento (Susto) [WIN/WDO]

**Diferença para 3.1/3.2:**
```python
# O gatilho ocorre no FECHAMENTO da barra, não no meio dela
IF barra_fechou() AND is_assimetrico(closed_candle):
    
    # Exige os 4 Tiques completos (já que a barra fechou)
    IF score_4_tiques(closed_candle) >= 3:
        tipo_ordem = MARKET
        condicao_disparo = no_fechamento_da_barra
        
        IF ordem_executada == TRUE:
            estado_robo = "POSITIONED"
```

---

## INSTÂNCIA 3.5: Momentum + Lotes Clonados [WIN/WDO]
*Instância avançada com tática de continuidade*

**Diferença para 3.3/3.4:**
```python
# Se entrou no fechamento (Susto) e a próxima barra continua forte
IF estado_robo == "POSITIONED" AND next_candle_is_strong_in_favor():
    # Adiciona posição extra (Lotes Clonados)
    adicionar_lote_clonado(sizing)
    # Move stop do lote original para proteger a posição combinada
    ajustar_stop_medio()
```

---

## MODULADORES DO CÉREBRO (Gestão Dinâmica)
```python
# O Cérebro calibra os parâmetros microestruturais
PARAM_LIMIAR_ASSIMETRIA = CEREBRO_DEFINE(default=2.0)
PARAM_STOP_FINANCEIRO_PONTOS = CEREBRO_DEFINE(default=150) # Exemplo WIN
PARAM_MAX_VOLTADINHA_PCT = CEREBRO_DEFINE(default=0.30) # 30% da amplitude
PARAM_MAX_AMPLITUDE_CLIMATICA = CEREBRO_DEFINE(default=1000) # Exemplo WIN
```
