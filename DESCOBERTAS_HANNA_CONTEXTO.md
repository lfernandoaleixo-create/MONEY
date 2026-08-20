# Descobertas sobre Hanna, Contexto e Regime no Projeto

## O que é "Hanna" no contexto deste projeto

Após vasculhar exaustivamente TODOS os arquivos do projeto, encontrei as seguintes referências:

### 1. Hanna NÃO é um módulo de software separado — é uma CAMADA CONCEITUAL

A "Hanna" (grafada como "Hanna" nos CIs) refere-se à **camada de análise macro e de fluxo** que complementa a leitura gráfica (Brooks). Ela aparece em dois contextos:

#### a) Filtro Macro (EWZ, DXY, SP500, Juros)
- **CI_SM5:** "Gatilho exige concordância com o pré-mercado (Hanna)" → `EWZ_pre_market_direction()` e `DXY_pre_market_direction()`
- **CI_SM6 (inst 6.5/6.6):** "H2/L2 + Filtro Macro Hanna a Favor" → `macro_hanna_direction == TRADE_DIRECTION`
- **CI_SM9 (inst 9.3/9.4):** "Direcional Macro" → `macro_direction == "BULLISH"/"BEARISH"`

#### b) Filtro de Fluxo (Absorção, Book, Times & Trades)
- **CI_SM8 (inst 8.3/8.4):** "Herda lógica base da 8.1 WIN, mas exige Filtro de Fluxo (Camada Hanna)"
- **CI_SM10 (inst 10.5/10.6):** "Herda lógica base da 10.1 WIN, mas exige Filtro de Fluxo (Camada Hanna)"

### 2. Status no Projeto: [GATE_CEREBRO_PENDENTE]

TODAS as instâncias que usam "Hanna" estão marcadas com `[GATE_CEREBRO_PENDENTE]` nos CIs. Isso significa que:
- Foram planejadas para a **Onda 5** do cronograma de implementação
- Dependem de dados externos (Yahoo Finance para EWZ/DXY/SP500) ou de dados de book (T&T)
- **NÃO estão implementadas** nas 21 instâncias aprovadas do Cérebro atual

### 3. Classificação das Instâncias (do MANUAL_IMPLEMENTACAO)

| Cor | Significado | Instâncias |
|---|---|---|
| 🟢 VERDE | Implementável com M5 | 44 instâncias (incluindo as 21 aprovadas) |
| 🟡 AMARELO | Precisa de dados macro (Hanna) | 12 instâncias (Onda 5) |
| 🔴 VERMELHO | Precisa de book/absorção (Hanna Fluxo) | 10 instâncias (Onda 7 — adiadas) |

### 4. O que o macro_gate.py deveria fazer (planejado, NÃO implementado)

Do MANUAL_IMPLEMENTACAO_INSTANCIAS_COMPLETO.md:
```
helpers/macro_gate.py (~80 linhas)
- check_ewz_aligned(timestamp, direction) → bool
- check_dxy_aligned(timestamp, direction) → bool
- check_sp500_aligned(timestamp, direction) → bool
- check_juros_aligned(timestamp, direction) → bool
```

### 5. Onde o Al Brooks entra

O Al Brooks (via Felippe Aranha) é a **base teórica** de TODAS as estratégias SM6-SM12. Especificamente:
- **Classificação de regime:** Trend (Broad Channel, Small Pullback, Spike), Range (TTR, Broad TR), Transition
- **Leitura de contexto gráfico:** Always In, Breakout Mode, Trading Range, Wedge, Spike & Channel
- **Regras de saída:** Mudança de regime, regra Aranha (3-5 barras pequenas + 1 grande contra)

O `regime_classifier.py` JÁ EXISTE e implementa essa lógica (classify_regime → TREND_BULL, TREND_BEAR, CONSOLIDATION, TRANSITION, INVALID).

### 6. Resumo: O que JÁ está no Cérebro vs O que FALTA

**JÁ IMPLEMENTADO (nas 21 instâncias aprovadas):**
- Classificador de regime (regime_classifier.py) — usado internamente por cada estratégia
- Cada estratégia SM6-SM12 tem seu próprio classificador LIGA/DESLIGA baseado em regime
- O DualAssetRunner sincroniza WIN+WDO barra a barra
- O Portfolio Manager resolve conflitos entre instâncias

**NÃO IMPLEMENTADO (Onda 5 — 12 instâncias AMARELAS):**
- macro_gate.py (EWZ, DXY, SP500, Juros)
- Instâncias 1.5/1.6, 2.5/2.6, 5.3/5.4, 6.5/6.6, 9.3/9.4, 10.3/10.4
- Dados externos via Yahoo Finance

**NÃO IMPLEMENTÁVEL (Onda 7 — 10 instâncias VERMELHAS):**
- Filtro de absorção/book (Camada Hanna de Fluxo)
- Instâncias 1.7/1.8, 4.3/4.4, 8.3/8.4, 10.5/10.6
- Requer dados de Times & Trades / Level 2

### 7. Conclusão

A "Hanna" no projeto é:
1. **Macro Gate** = filtro que verifica se EWZ/DXY/SP500/Juros estão alinhados com a direção do trade
2. **Fluxo Gate** = filtro que verifica absorção institucional no book de ofertas

Ambos são GATES (portões) que BLOQUEIAM ou LIBERAM instâncias específicas. Não são um "módulo de análise de contexto global" separado — são filtros adicionais que certas instâncias exigem para operar.

O material do Al Brooks sobre contexto e regime JÁ ESTÁ incorporado no Cérebro através do `regime_classifier.py` e dos classificadores LIGA/DESLIGA de cada estratégia SM6-SM12.
