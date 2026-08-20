# Análise da Calibração SM6 — Problema Identificado

## Resultados
- WIN: Melhor PF = 1.12, 195 trades, WR = 27.7%
- WDO: Melhor PF = 0.83 (negativo em todas as configurações)

## Diagnóstico
O problema é claro: **Win Rate muito baixo (27-32%)**.

Para um sistema com target_rr = 3:1, o breakeven WR é 25%. Estamos marginalmente acima.
Para target_rr = 2:1, o breakeven WR é 33%. Estamos ABAIXO.

Isso significa que a **qualidade da entrada** está ruim. A estratégia está entrando em muitos sinais ruins.

## Causa Raiz
A lógica atual de pullback é MUITO permissiva:
- `ema20_proximity_atr = 1.0` significa que qualquer barra dentro de 1 ATR da EMA20 inicia pullback
- Com `min_pullback_bars = 2-3`, praticamente qualquer oscilação vira "pullback"
- A barra de sinal exige apenas corpo >= 35% e fechar na metade a favor

O resultado: 188-316 trades em 6 meses (1.5-2.5/dia), mas a maioria são entradas em ruído.

## Solução
1. **Exigir que o pullback TOQUE ou CRUZE a EMA20** (não apenas proximidade)
2. **Aumentar min_pullback_bars para 3-5** (pullback precisa de tempo)
3. **Adicionar filtro de qualidade na barra de sinal**: corpo > 50%, range > 0.5 ATR
4. **Adicionar filtro de contexto**: a tendência deve ser FORTE (slope da EMA20 > threshold)
5. **Testar com max_daily_trades = 2** (forçar seletividade)

## Expectativa
Com esses filtros, devemos ter:
- 50-100 trades em 6 meses (0.4-0.8/dia)
- WR > 40%
- PF > 1.5
