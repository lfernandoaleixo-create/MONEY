# CONTRATO DE INTERFACE — SM2 (Trade da Bunda - TDB)

**Bloco:** 1 (João Homem / Execução)
**Setup-Mãe:** 2
**Total de Instâncias:** 6 (2.1 a 2.6)

Este documento traduz as regras da Apostila SM2 em pseudo-código padronizado e executável.
O método utilizado garante exaustão total (verificação cruzada via Checklist de Auditoria).

---

## DICIONÁRIO DE TERMOS (COMPUTÁVEIS)
*Definições base usadas por todas as instâncias.*

```python
# Herança da SM1 (Clássica)
from SM1 import is_candle_forca, lista_PR, zona_de_briga, alvo_padrao

# A Bandeira (Linha de Correção)
is_bandeira = count_recuo_candles() >= 2 AND \
              forms_trendline_against_main_move() AND \
              NOT_violates(50_percent_of_candle_forca)

base_da_bandeira = extreme_point_of_recuo_candles()
linha_de_correcao = trendline_of_recuo_candles()
```

---

## MÁQUINA DE ESTADOS GERAL E CLASSIFICADOR
```python
estado_robo = "IDLE"

regime_invalido = is_extreme_volatility() OR is_perfect_broad_channel()

IF regime_invalido == TRUE:
    status = DESLIGADO
ELIF is_candle_forca() AND (SM1_is_vetoed_by_risk() OR is_regime_desconfianca()):
    status = LIGADO
    estado_robo = "ARMED_TDB"
```

---

## INSTÂNCIAS 2.1 e 2.2: TDB de Tendência [WIN/WDO]

**Ativo:** WIN e WDO
**Timeframe:** 5 minutos
**Etiqueta Fonte:** `[FONTE]` — Apostila SM2

### 1. GATILHO E VETOS
```python
IF estado_robo == "ARMED_TDB" AND is_bandeira():
    
    # Vetos (Aborto no disparo)
    vetos = [
        recuo_is_too_deep(),                                       # Veto 1: Exaustão / Movimento Esticado
        is_time_between("09:55", "10:15"),                         # Veto 2: Horário Abertura Ações
        count_recuo_candles() > PARAM_MAX_CANDLES_BANDEIRA,        # Veto 3: Demorou demais (Cérebro define máx)
        projected_payoff() < PARAM_MIN_PAYOFF                      # Veto 4: Payoff Colapsado (Timing)
    ]
    
    IF ANY(vetos) == TRUE:
        estado_robo = "ABORTED"
        abortar_entrada()
    
    # Gatilho TDB
    tipo_ordem = STOP # ou MARKET no rompimento
    condicao_disparo = breakout_of(linha_de_correcao, direction=main_move)
    
    IF ordem_executada == TRUE:
        estado_robo = "POSITIONED"
```

### 2. STOP E ALVO
```python
stop_inicial = base_da_bandeira # Invalidação da estrutura, NÃO usa os 50% da Clássica

alvo_padrao = next_PR_in_direction_of_trade # O MESMO alvo da Clássica
```

### 3. GESTÃO E SIZING
```python
sizing = LOTE_CHEIO_100_PERCENT # Não divide 30/20/50

# Regra de Payoff
PARAM_MIN_PAYOFF = 1.0 # TDB aceita 1:1 devido à alta probabilidade

# Saída
IF price_touches_zone(alvo_padrao):
    encerrar_trade(GAIN)
    estado_robo = "FINISHED"
```

---

## INSTÂNCIAS 2.3 e 2.4: TDB de Consolidação [WIN/WDO]

**Diferença para 2.1/2.2:**
```python
regime_ativo = is_trading_range()

# Rompimento da bandeira para buscar o alvo fixo dentro do range
alvo_padrao = next_PR_inside_range
```

---

## INSTÂNCIAS 2.5 e 2.6: TDB + Maré Macro M1 [WIN/WDO]
*Instâncias com [GATE_CEREBRO_PENDENTE]*

**Diferença para 2.1/2.2:**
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

## MODULADORES DO CÉREBRO (Gestão Dinâmica)
```python
# O Cérebro pode alterar as exigências do TDB em tempo real
PARAM_MIN_PAYOFF = CEREBRO_DEFINE(default=1.0, range=[1.0, 1.5])
PARAM_MAX_CANDLES_BANDEIRA = CEREBRO_DEFINE(default=4, range=[3, 6])
```
