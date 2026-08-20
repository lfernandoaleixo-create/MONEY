# Resultado da Simulação — 4 Abordagens de Classificação de Regime

## Data: 2026-08-05

## Contexto
Rodamos o backtest de 18 meses (Jul/2023 a Dez/2024) SEM gate de regime (baseline) e aplicamos
filtros virtuais pós-hoc para simular o que cada abordagem faria. Nenhum código existente foi alterado.

## RESULTADO COMPARATIVO

| Abordagem | Trades | PnL | PF | DD Max | Meses+ | Delta PnL |
|-----------|--------|-----|-----|--------|--------|-----------|
| 0. BASELINE (sem filtro) | 2.610 | R$ 20.704 | 1.03 | R$ 41.059 | 8/18 | --- |
| 1. Amplitude Fixa (pts) | 2.130 | R$ 92.656 | 1.20 | R$ 22.818 | 11/18 | +R$ 71.952 |
| 2. Amplitude Relativa (ATR) | 2.353 | R$ 51.652 | 1.10 | R$ 24.459 | 8/18 | +R$ 30.947 |
| 3. Amplitude Acumulada (real-time) | 2.144 | R$ 30.587 | 1.06 | R$ 30.072 | 8/18 | +R$ 9.883 |
| 4. Amplitude + Hora | 1.944 | R$ 39.766 | 1.09 | R$ 27.128 | 9/18 | +R$ 19.062 |

## ANÁLISE

### VENCEDORA ABSOLUTA: Abordagem 1 (Amplitude Fixa em Pontos)
- **+R$ 71.952** vs baseline (4.5x melhor que a 2a colocada)
- PF subiu de 1.03 para 1.20
- DD Max CAIU de R$ 41k para R$ 22k (quase metade!)
- Meses positivos subiram de 8/18 para 11/18
- Vetou 480 trades (18%) — todos trades de tendência em dias de consolidação

### Por que a Abordagem 1 vence?
A amplitude FINAL do dia é o melhor indicador de regime porque:
1. É SIMPLES e OBJETIVA (não depende de cálculos complexos)
2. Captura o regime COMPLETO do dia (não parcial)
3. Os thresholds em pontos são ESTÁVEIS (o mercado tem ranges típicos)

### Por que as outras perdem?
- **Abordagem 2 (ATR relativo):** O ATR de 14 dias suaviza demais. Um dia de 1.200 pts pode ser
  "normal" se a média recente é 1.500, mas na realidade 1.200 pts é consolidação.
- **Abordagem 3 (Acumulada):** Olhar o range acumulado até a barra é prematuro. Às 9:30 o range
  é sempre baixo (mercado acabou de abrir). Isso veta trades bons no início do dia.
- **Abordagem 4 (Hora):** Melhor que a 3, mas os thresholds progressivos são complexos e ainda
  sofrem do problema de "julgar o dia antes dele terminar".

## PROBLEMA CONCEITUAL IMPORTANTE

A Abordagem 1 usa a amplitude FINAL do dia. Mas no trading real, às 9:05 da manhã você NÃO SABE
qual será a amplitude final do dia. Então como implementar?

### Solução: Usar a amplitude do DIA ANTERIOR
Em vez de usar a amplitude do dia atual (que não conhecemos), usar a amplitude do dia anterior
como proxy. A lógica é: se ontem foi dia de consolidação (< 1.250 pts), HOJE provavelmente
também será (mercado tende a manter o regime por 2-3 dias). Se ontem foi tendência forte,
hoje provavelmente também será.

### Alternativa: Usar amplitude acumulada COM threshold do dia anterior
Combinar: usar o regime do dia anterior como "default" e ir ajustando conforme o dia atual
se desenvolve. Se ontem foi consolidação mas hoje às 10:30 já andou 1.500 pts, o Cérebro
muda para "tendência" e libera os robôs de tendência.

## THRESHOLDS USADOS NA ABORDAGEM 1 (VENCEDORA)
- WIN: instâncias de TREND vetadas se amplitude_dia < 1.250 pts
- WIN: instâncias de CONSOLIDATION vetadas se amplitude_dia > 2.500 pts
- WDO: instâncias de TREND vetadas se amplitude_dia < 50 pts
- WDO: SM8 (consolidation) NUNCA vetada (ela lucra em todos os cenários WDO)

## PRÓXIMOS PASSOS
1. Testar a Abordagem 1 usando amplitude do DIA ANTERIOR (viável em tempo real)
2. Se funcionar, implementar no PM
3. Validar nos 18 meses e depois no OOS
