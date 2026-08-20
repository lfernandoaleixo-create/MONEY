# Análise Profunda — SM1.1 Clássica Trend WIN (Grid Completo)

## Resultado do Grid Search (400 combinações)

| Métrica | Valor |
|---------|:-----:|
| Status | REPROVADA_IS |
| Baseline PF | 0.65 |
| Melhor PF do Grid | 1.03 |
| Densidade (% com PF > 1.0) | 3% (12 de 400) |
| Tempo de execução | 62 minutos |

## Padrão Observado no Top 10

**TODOS os Top 10 têm os mesmos parâmetros:**
- `body_ratio_min = 0.80` (o mais restritivo)
- `range_multiplier = 1.20` (o mais relaxado)

Isso indica que a SM1.1 funciona "melhor" quando:
1. Exige corpo muito grande (80%) — filtra mais, mas os trades que passam são melhores
2. Aceita amplitude menor (1.2x) — gera mais sinais

**Mas mesmo o melhor cenário dá PF = 1.03** (praticamente breakeven).

## Diagnóstico

A SM1.1 no WIN não tem edge estatístico significativo no período 2023-2024.
Possíveis causas:

1. **Lógica de saída fraca:** WR = 18-25% com PF ~1.0 sugere que os trades
   vencedores não são grandes o suficiente para compensar os perdedores.
   O trailing por PR pode estar cortando lucros muito cedo.

2. **Time stop muito agressivo:** 20 barras (100 min) pode ser insuficiente
   para o WIN atingir o alvo.

3. **Regime filter pode estar permitindo trades em momentos ruins:**
   A SM1.1 opera em "trend" mas o classify_regime pode estar classificando
   incorretamente.

4. **O WIN pode não ser o melhor ativo para esta estratégia neste período.**

## Decisão

A SM1.1 WIN está **oficialmente REPROVADA no IS**. Não avança para OOS.

## Próximos Passos

1. Rodar SM1.2 (WDO Trend) — pode ter resultado diferente no WDO
2. Se WDO também falhar, investigar a lógica de saída antes de rodar SM1.3/SM1.4
3. Considerar que o time_stop_bars pode ser um parâmetro calibrável adicional
