# Critérios EXATOS do Al Brooks para Classificação de Estados do Mercado

## Fonte: Contratos de Interface SM6, SM7, SM8, SM9, SM10, SM12

---

## O QUE O BROOKS REALMENTE DIZ (Extraído dos CIs)

### ESTADO 1: SPIKE (Rompimento Forte)
**Fonte:** CI_SM12 L16-18, CI_SM7 L16-18

```
is_spike = bars_are_strong_trend_bars(count=1_to_5) AND
           sum_of_bodies() >= 0.70 * total_range() AND
           breaks_support_resistance()
```

**Critérios programáveis:**
- 1 a 5 barras consecutivas de tendência (corpo >= 55% do range)
- A soma dos corpos dessas barras >= 70% do range total do spike
- Rompe algum suporte/resistência (high/low anterior, EMA20, etc.)
- Preço fica de UM LADO da EMA20 (não cruza)

**Confirmação adicional (SM7):**
- `consecutive_trend_bars >= 3 AND breakout_score >= 5`
- `is_price_one_side_EMA20(bars >= 10)`

---

### ESTADO 2: TIGHT CHANNEL (Canal Estreito / Small Pullback Trend)
**Fonte:** CI_SM12 L22-23, CI_SM10 L43-44

```
is_tight_channel = price_on_one_side_of_EMA20(bars=20+) OR
                   pullbacks_are_shallow(max_size=2 * avg_bar_size)
```

**Critérios programáveis:**
- Preço fica de um lado da EMA20 por 20+ barras
- OU pullbacks são rasos (profundidade <= 2x range médio das barras)
- Tendência definida (HH/HL ou LH/LL)
- NÃO cruza a EMA20 frequentemente

**Confirmação (SM10 regime_forca):**
- `is_tight_channel() AND NOT has_previous_tl_break()`
- `is_strong_trend() AND shallow_pullbacks()`

**Confirmação (SM6 regime tendência forte):**
- `bars_without_touching_ema20 >= 20 AND pullback_depth < 0.5 * avg_bar`

---

### ESTADO 3: BROAD CHANNEL (Canal Amplo / Tendência Fraca)
**Fonte:** CI_SM12 L25-27, CI_SM6 L28-29

```
is_broad_channel = price_crosses_EMA20_frequently() AND
                   pullbacks_are_deep(depth > 0.50) AND
                   respects_major_lows()
```

**Critérios programáveis:**
- Preço CRUZA a EMA20 frequentemente (mas não fica preso nela)
- Pullbacks são profundos (> 50% da perna anterior)
- Respeita os fundos/topos anteriores (HH/HL ou LH/LL ainda válidos)
- Tendência existe mas é FRACA

**Confirmação (SM6 classificador):**
- `price_crosses_ema20_recently == TRUE AND pullback_bars >= 5 AND pullback_bars <= 20`
- Regime = "TENDENCIA_FRACA_BROAD_CHANNEL"

**Diferença chave vs Tight Channel:**
- Tight: NÃO cruza EMA20, pullbacks rasos
- Broad: CRUZA EMA20, pullbacks profundos

---

### ESTADO 4: TRADING RANGE (Lateralização)
**Fonte:** CI_SM8 L16-18

```
is_TR = is_flat(EMA20) AND (bar_overlap > 0.50) AND (frequent_reversals == TRUE)
is_TTR = is_TR AND (range_height < avg_range) AND (consecutive_bars >= 3 with almost_total_overlap)
is_broad_TR = is_TR AND (range_height > 2 * avg_range) AND (swings_are_clear)
```

**Critérios programáveis para TR genérico:**
- EMA20 é FLAT (slope próximo de zero)
- Overlap entre barras > 50%
- Reversões frequentes (preço vai e volta)

**Para TTR (Tight Trading Range / Arame Farpado):**
- Range total < range médio diário
- 3+ barras com overlap quase total
- Barras pequenas (dojis)

**Para Broad TR:**
- Range total > 2x range médio
- Swings claros (vai de um extremo ao outro)

**Confirmação (SM7 regime_lateral):**
- `crosses_EMA20_repeatedly() AND horizontal_MA()`

**Confirmação (SM8 regime_tendencia que DESLIGA o SM8):**
- `consecutive_large_trend_bars() AND (bar_overlap < 0.20) AND open_gaps()`

---

### ESTADO 5: PULLBACK (Retração dentro de Tendência)
**Fonte:** CI_SM6 L28, CI_SM12 L136-138

**Critérios programáveis:**
- CONTEXTO de tendência existe (janela maior mostra slope)
- Localmente (janela curta) o preço está VOLTANDO contra a tendência
- Profundidade do pullback: entre 30% e 66% da perna anterior
- Toca ou cruza a EMA20 (diferente de Small Pullback que não toca)

**Confirmação (SM6):**
- `pullback_bars >= 5 AND pullback_bars <= 20`
- `pullback_depth < 0.66` (senão é veto)

---

### ESTADO 6: EXAUSTÃO / CLÍMAX
**Fonte:** CI_SM10 L16, CI_SM7 L67-68, CI_SM12 L47-48

```
is_trend_exhausted = is_clear_trend() AND (is_climax() OR is_wedge() OR is_parabolic())
is_climax = largest_trend_bar_after_20_bars
```

**Critérios programáveis:**
- Tendência clara existiu antes (20+ barras)
- A MAIOR barra de tendência aparece TARDIAMENTE (após 20+ barras de tendência)
- OU 3 pushes na mesma direção (wedge)
- OU overshoot da linha de canal

**Confirmação (SM12 máquina de estados):**
- `count_pushes() == 3 OR is_overshoot()`

---

### ESTADO 7: TRANSIÇÃO (Mudança de Regime)
**Fonte:** CI_SM10 L39, L53-57

```
regime_transicao = is_tl_break
```

**Critérios programáveis:**
- Rompimento da linha de tendência (trendline break)
- Cruza EMA20 com barras de tendência
- Tem gap bars (barras que não tocam a EMA20 do lado oposto)
- Não é mais tendência, mas também não é TR ainda

---

## RESUMO: HIERARQUIA DE CLASSIFICAÇÃO (PRIORIDADE)

O Brooks classifica assim (em ordem de prioridade):

1. **SPIKE** → Está acontecendo AGORA? (1-5 barras de tendência forte, rompe S/R)
2. **TTR (Arame Farpado)** → EMA flat + overlap total + barras pequenas?
3. **TIGHT CHANNEL** → Preço de um lado da EMA20 por 20+ barras, pullbacks rasos?
4. **PULLBACK** → Contexto de tendência + retração local (5-20 barras)?
5. **BROAD CHANNEL** → Cruza EMA20 + pullbacks profundos + respeita extremos?
6. **BROAD TR** → Range grande + swings claros + sem direção?
7. **EXAUSTÃO** → Barra gigante tardia + 3 pushes + overshoot?
8. **TRANSIÇÃO** → TL break + cruzou EMA20 com força?

---

## MÉTRICAS NECESSÁRIAS (O QUE PRECISAMOS CALCULAR)

Para implementar FIELMENTE os critérios acima, precisamos de:

1. **Posição vs EMA20:** Preço está acima, abaixo, ou cruzando?
2. **Barras de um lado da EMA20:** Quantas barras consecutivas sem cruzar?
3. **Slope da EMA20:** Flat (< threshold) ou inclinada?
4. **Profundidade do pullback:** % de retração vs perna anterior
5. **Overlap entre barras:** % de pares com overlap significativo
6. **Barras de tendência:** Corpo >= 55% do range, na mesma direção
7. **Consecutividade:** Barras de tendência consecutivas
8. **Range total vs ATR:** Amplitude da janela normalizada
9. **Cruzamentos da EMA20:** Quantas vezes cruzou nas últimas N barras
10. **Maior barra da janela:** Se é tardia (após 20+ barras)
11. **Pushes:** Quantos swings na mesma direção (para wedge/exaustão)
