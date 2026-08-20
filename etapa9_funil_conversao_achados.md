# Funil de Conversão — Toques em Zonas → Trades (Jan-Jun/2025, até 12:00)

## O FUNIL COMPLETO:
| Etapa | Total | /dia | % anterior |
|-------|-------|------|-----------|
| Barras totais | 4.392 | 36.0 | 100% |
| NA ZONA (S ou R) | 3.023 | 24.8 | 68.8% |
| + Peso zona >= 1.5 | 2.319 | 19.0 | 76.7% |
| **+ Volume <= 1.5x** | **623** | **5.1** | **26.9%** ← GARGALO PRINCIPAL |
| + Delta confirma (500) | 272 | 2.2 | 43.7% |
| + RR >= 1.0 | 161 | 1.3 | 59.2% |
| + Cooldown/Max OK | 137 | 1.1 | 85.1% |

## VETADOS POR FILTRO (% dos toques):
1. **VOLUME ALTO: 1.696 (56.1%)** ← MAIOR GARGALO!
2. Peso zona: 704 (23.3%)
3. Delta não confirma: 351 (11.6%)
4. RR baixo: 111 (3.7%)
5. Cooldown: 24 (0.8%)

## CONCLUSÃO CRÍTICA:
O filtro de VOLUME está vetando 56% de TODOS os toques em zona!
De 2.319 toques em zonas fortes, apenas 623 passam o filtro de volume (26.9%).
Isso é o GARGALO PRINCIPAL da frequência.

O filtro de volume exige volume <= 1.5x a mediana. Mas no WDO de manhã,
o volume é NATURALMENTE alto (é o horário de maior liquidez). Então o filtro
está vetando sinais bons porque o volume de manhã é alto por natureza.

## POSSÍVEIS SOLUÇÕES:
1. Aumentar o threshold de volume de 1.5x para 2.0x ou 2.5x
2. Usar mediana da MANHÃ (não do dia inteiro) como referência
3. Remover o filtro de volume completamente e confiar apenas no delta
4. Substituir por filtro de "volume relativo à hora" (normalizar por horário)

## IMPACTO ESTIMADO:
Se aumentarmos volume para 2.5x:
- Passariam ~1.200 toques (em vez de 623)
- Com delta 43.7%: ~524 sinais
- Com RR 59.2%: ~310 sinais
- Com cooldown 85.1%: ~264 trades = 2.16/dia (dobra!)
