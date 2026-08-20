# Análise Profunda — Problemas Identificados

## SM6 — Pullback Trend
- **87% das saídas são por STOP** — a entrada está ruim
- Payoff Ratio = 2.05 (bom), mas WR = 25% (péssimo)
- O target de 3:1 quase nunca é atingido (8.7% dos trades)
- Avg Win = R$46.5, Avg Loss = R$22.7 → o stop está MUITO apertado

### Diagnóstico SM6:
1. Stop PA (range da barra de sinal) é muito curto para M5
2. A barra de sinal é relativamente pequena (0.4 ATR mínimo), então o stop fica apertado
3. O preço oscila e pega o stop antes de ir na direção correta
4. **SOLUÇÃO**: Usar stop estrutural (extremo do pullback) ou stop fixo em ATR

## SM7 — Momentum Breakout
- **94.6% das saídas são por STOP** — mesma coisa
- Target de 2:1 quase nunca é atingido (5.4%)
- Avg Win = R$27.8, Avg Loss = R$16.3 → Payoff 1.71
- Muitos wins (114) mas são parciais (trailing/stop ajustado), não targets

### Diagnóstico SM7:
1. O stop está sendo atingido rapidamente após entrada
2. A SM7 entra a mercado (market), então não há "confirmação"
3. O momentum pode reverter imediatamente após a barra de breakout
4. **SOLUÇÃO**: Usar stop mais amplo (1.5-2x ATR) ou entrada STOP (acima da barra)

## Problema Comum: STOP MUITO APERTADO
- Em M5, o ruído intrabar é alto
- Um stop de 1 range de barra (~0.5 ATR) vai ser pego em 70-80% dos casos
- Precisamos de stop mínimo de 1-1.5 ATR para dar "respiro" ao trade

## Plano de Correção
1. SM6: Forçar stop mínimo de 1.0 ATR (independente do modo)
2. SM7: Forçar stop mínimo de 1.0 ATR
3. Testar com target menor (1.5:1) para aumentar WR
4. Combinar: stop 1.0 ATR + target 1.5:1 → breakeven WR = 40%, alcançável
