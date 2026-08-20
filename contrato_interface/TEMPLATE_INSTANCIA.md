# TEMPLATE RÍGIDO — CONTRATO DE INTERFACE

Este template define a estrutura padronizada para as 63 instâncias do Projeto MONEY.
Toda instância deve seguir EXATAMENTE este formato, garantindo que o motor de backtest consuma todas de forma uniforme.

---

## INSTÂNCIA [ID]: [Nome da Instância]

**Ativo:** [WIN / WDO]
**Timeframe:** [X minutos]
**Etiqueta Fonte:** [FONTE / FONTE → CALIBRAR / PROPOSTA A CALIBRAR] + [Referência Exata]

### 1. CLASSIFICADOR (LIGA/DESLIGA)
*Condição macro e micro que autoriza a instância a operar.*

```python
# Pseudo-código de Classificação
IF [Condição 1] AND [Condição 2]:
    status = LIGADO
    [GATE_CEREBRO_PENDENTE] # (Se aplicável: filtro macro pendente de implementação)
ELSE:
    status = DESLIGADO
```

### 2. VETOS (CONDIÇÕES DE ABORTO)
*Filtros que impedem a entrada mesmo se o classificador estiver LIGADO.*

```python
# Pseudo-código de Vetos
vetos = [
    [Veto 1: Ex - Horário proibido (09h55 - 10h15)],
    [Veto 2: Ex - Notícia iminente],
    [Veto 3: Ex - Payoff projetado < mínimo aceitável],
    [Veto N: Ex - Contexto específico (ex: Tight Trading Range)]
]
IF ANY(vetos) == TRUE:
    abortar_entrada()
```

### 3. GATILHO DE ENTRADA
*Como e onde a ordem é disparada.*

```python
# Pseudo-código de Gatilho
tipo_ordem = [STOP / LIMIT / MARKET / OCO]
condicao_disparo = [Ex: 1 tick acima da máxima da signal bar]
momento_arme = [Ex: Ao fechamento da signal bar / Intra-barra]
validade_ordem = [Ex: 3 barras / Fim do dia]
```

### 4. STOP LOSS (CAMADAS)
*Onde fica o stop inicial e quais as regras de ajuste (se houver).*

```python
# Pseudo-código de Stop
camada_default = [Ex: Camada 1 (PA)]
stop_inicial = [Ex: 1 tick abaixo da mínima da signal bar]
ajuste_pos_entrada = [Ex: Se entry bar fechar forte, mover para mínima da entry bar]
limite_financeiro = [Ex: 250 a 450 pontos (WIN)]
```

### 5. ALVOS E SCALE OUT
*Onde o lucro é realizado (parcial e total).*

```python
# Pseudo-código de Alvo
alvo_primario = [Ex: Measured Move (leg1=leg2)]
alvo_secundario = [Ex: Magneto mais próximo / Fim do dia]
scale_out = [Ex: 50% no alvo 1, 25% no alvo 2, 25% runner]
payoff_minimo = [Ex: R:R >= 2:1]
```

### 6. GESTÃO E SIZING
*Regras de condução do trade (trailing, breakeven) e tamanho da posição.*

```python
# Pseudo-código de Gestão
sizing_formula = "lote = risco_$ / (distancia_stop_ticks * valor_tick)"
risco_percentual = [Ex: 0.1% a 0.5% do capital]
breakeven = [Ex: Mover para entrada após alvo 1]
trailing_stop = [Ex: Mover para 1 tick abaixo do último higher low]
aborto_tempo = [Ex: Sair a mercado se 3-5 barras sem continuidade]
```

### 7. PARÂMETROS OTIMIZÁVEIS
*Variáveis que o backtest/Cérebro poderá calibrar (knobs).*

| Parâmetro | Tipo | Range Sugerido | Descrição |
|-----------|------|----------------|-----------|
| `[nome_param_1]` | [int/float] | `[min, max, step]` | O que ele controla |
| `[nome_param_N]` | [int/float] | `[min, max, step]` | O que ele controla |

---
