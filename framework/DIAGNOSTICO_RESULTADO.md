# Diagnóstico de Sinais — Resultado

## SM6 — Pullback Trend
**O pipeline simplificado gera 1.446 signal bars em 128 dias (11.4/dia).**
Isso é MUITO mais do que os 19 trades que a implementação atual gera.

**GARGALOS IDENTIFICADOS:**
1. **Detecção de pullback na implementação real** — A lógica exige que `bar.close < bar.open AND bar.low <= ema20 * 1.005` (barra bearish que toca EMA20). Isso é muito restritivo. O CI diz apenas "price_crosses_ema20_recently" — ou seja, preço se APROXIMA da EMA20, não necessariamente toca.
2. **Contagem de pernas** — A implementação incrementa `pullback_legs_count` a cada novo low, o que pode contar 5+ pernas em um pullback normal. Deveria usar pivôs reais (swing high/low).
3. **Exigência macro+micro consistência** — Se EMA220 diz bull mas EMA20 mostra 5/10 barras acima (não 6), retorna 0. Muito rígido.
4. **Veto TTR (3 barras overlapping EMA20)** — Pullbacks SEMPRE passam pela EMA20, então 3 barras overlapping é o NORMAL em um pullback válido. Esse veto está matando sinais legítimos.
5. **Veto Clímax (barra de sinal é a maior das últimas 20)** — Em tendência forte, as barras de sinal COSTUMAM ser grandes. Esse veto está eliminando os melhores sinais.

## SM7 — Momentum Breakout
**Com filtros relaxados: 175 sinais em 128 dias (1.4/dia), projetando ~88 trades.**
A implementação real gera apenas 10. Diferença de 8.8x.

**GARGALOS IDENTIFICADOS:**
1. **min_breakout_score = 5 é muito alto** — O score usa critérios como "gap" (ponto 3), "open beyond previous high" (ponto 7), "no overlap" (ponto 8) que são RARÍSSIMOS em M5. Score 3-4 já é bom.
2. **min_bars_one_side = 10 é muito alto** — 10 barras = 50 minutos sem cruzar EMA20. Isso elimina muitos momentums válidos. O CI diz "bars>=10" como REGIME, mas na prática 5-7 já indica tendência.
3. **min_body_ratio = 0.75 é muito alto** — Corpo de 75% do range elimina muitas barras de momentum válidas. 0.55-0.65 é mais realista.
4. **Pavio contra <= 15% é muito restritivo** — Isso exige barras quase perfeitas. 25% já é uma barra forte.
5. **Veto Rubber Band (2x ATR)** — Em momentum, o preço NATURALMENTE se afasta da EMA20. Esse veto mata exatamente os sinais que a SM7 deveria capturar.

## PLANO DE CORREÇÃO
1. SM6: Relaxar detecção de pullback (proximidade EMA20, não toque obrigatório), remover veto TTR na EMA, relaxar veto clímax
2. SM7: Reduzir min_breakout_score para 3, min_bars_one_side para 5, min_body_ratio para 0.55, pavio contra para 0.25, rubber band para 3x ATR
3. Recalibrar ambas com os novos ranges
