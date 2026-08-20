# Análise dos CIs — Onda 3 (SM8 + SM9)

## SM8 — Range Fader / Failed Breakout
- **Conceito:** Operar CONTRA falsos rompimentos em Trading Ranges
- **Instâncias:** 4 (8.1 WIN, 8.1 WDO, 8.2 WIN, 8.2 WDO)
- **Nota:** 8.2 (Absorção) depende de filtro de fluxo institucional [GATE_CEREBRO_PENDENTE] — NÃO implementável agora
- **Implementável:** 8.1 WIN e 8.1 WDO (Failed Breakout Puro)

### Lógica Core SM8:
1. Classificar regime como Trading Range (barras com overlap > 50%, reversões frequentes)
2. Esperar rompimento falso (preço rompe extremo do range e reverte imediatamente)
3. Entrar na direção oposta ao rompimento (fade)
4. Localização: só vender no terço superior, só comprar no terço inferior
5. Stop: extremo da barra de falha + 1 tick
6. Alvo: 1:1 (scalp) ou meio do range (runner)
7. Tempo máximo: 5 barras (scalp)

### Parâmetros Calibráveis SM8:
- Detecção de TR: overlap mínimo, barras mínimas, range height
- Failed breakout: quantas barras para confirmar a falha
- Entry mode: STOP (padrão) ou LIMIT (em TTR)
- Stop: técnico (extremo da falha) ou wide (measured move)
- Alvo: 1:1 ou meio do range
- Tempo máximo: 3-5 barras

---

## SM9 — Breakout Mode / Compressão
- **Conceito:** Operar rompimentos de zonas de compressão (ii, TTR, triângulos, opening range)
- **Instâncias:** 4 (9.1 WIN bilateral, 9.2 WDO bilateral, 9.3 WIN direcional macro, 9.4 WDO direcional macro)
- **Nota:** 9.3 e 9.4 dependem de filtro macro [GATE_CEREBRO_PENDENTE] — NÃO implementável agora
- **Implementável:** 9.1 WIN e 9.2 WDO (Bilateral OCO)

### Lógica Core SM9:
1. Identificar padrão de compressão (ii, TTR, triângulo, opening range estreito, ledge)
2. Armar ordens OCO (compra acima + venda abaixo da compressão)
3. Primeira ordem executada cancela a outra
4. Stop: extremo oposto da compressão (estrutural) ou extremo oposto da barra de ignição (apertado)
5. Alvo: measured move (1x altura da compressão)
6. Tempo máximo: 3-5 barras (se não expandir, sair)

### Parâmetros Calibráveis SM9:
- Detecção de compressão: min_bars, max_range_pct, padrão (ii/TTR/triângulo)
- Entry mode: BILATERAL_OCO, BREAKOUT_PULLBACK, BUY_SELL_THE_CLOSE, FRONT_RUNNING
- Stop mode: ESTRUTURAL (extremo oposto) ou APERTADO (barra de ignição)
- TTR_BARS: mínimo de barras para validar TTR (5-15)
- Expiração: 1-5 barras
- Parcial: 50-80% no alvo primário

---

## Decisão de Implementação:
- **SM8:** Implementar instância 8.1 (Failed Breakout Puro) para WIN e WDO
- **SM9:** Implementar instância 9.1/9.2 (Bilateral OCO) para WIN e WDO
- **Excluir:** 8.2 (absorção) e 9.3/9.4 (direcional macro) — dependem de gates não disponíveis

## Processo (idêntico Onda 2):
1. Implementar SM8 (código + factory)
2. Implementar SM9 (código + factory)
3. Testes smoke
4. Diagnóstico de volume de sinais (evitar o erro da Onda 2 de poucos trades)
5. Calibrar SM8 WIN + WDO
6. Calibrar SM9 WIN + WDO
7. Testar melhorias (filtro horário)
8. Simulação definitiva (10 minis)
9. Dossiês e relatório
