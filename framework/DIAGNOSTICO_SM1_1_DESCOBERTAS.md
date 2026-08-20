# Diagnóstico SM1.1 — Descobertas Críticas

## Dados Brutos
- 147 trades, 27 vencedores (18.4%), 120 perdedores (81.6%)
- Payoff ratio: 2.87 (bom! vencedores são 2.87x maiores que perdedores)
- PF = 0.65 (perde dinheiro porque WR é muito baixo)

## DESCOBERTA #1: 85.7% dos trades saem por STOP

| Motivo de Saída | Trades | % | PnL médio | WR |
|-----------------|:------:|:-:|:---------:|:--:|
| STOP | 126 | 85.7% | -R$ 11.93 | 5% |
| TARGET | 17 | 11.6% | +R$ 47.28 | 100% |
| TIME_STOP | 3 | 2.0% | +R$ 49.06 | 100% |
| END_OF_DAY | 1 | 0.7% | +R$ 1.05 | 100% |

**Interpretação:** O stop está sendo atingido em 86% dos trades. Isso é ANORMAL.
Na Clássica do João, o stop é no "meio da barra de força" — se 86% dos trades
batem o stop, significa que o preço está voltando contra IMEDIATAMENTE após a entrada.

## DESCOBERTA #2: Duração mediana = 1 BARRA

- Mediana: 1 barra (o trade abre e fecha na barra seguinte!)
- Perdedores: média 3.7 barras
- Vencedores: média 12 barras

**Interpretação:** A maioria dos trades está sendo STOPADA NA PRIMEIRA BARRA
após a entrada. Isso sugere que:
1. O stop está MUITO apertado (meio da barra de força é muito perto)
2. OU a entrada está sendo feita em um preço ruim (longe do stop ideal)
3. OU o preço de entrada está errado (bug na lógica de fill)

## DESCOBERTA #3: 86 de 147 trades (58%) entram às 9h

- 09h: 86 trades | PnL: -R$ 578.74 (DESASTRE)
- 10h-17h: 61 trades | PnL: +R$ 27.48 (breakeven)

**Interpretação:** A estratégia está entrando massivamente na abertura (09h)
e perdendo. Isso pode ser:
1. O candle de força de abertura (gap) está sendo detectado erroneamente
2. A volatilidade da abertura está stopando os trades rapidamente

## DESCOBERTA #4: LONG pior que SHORT

- LONG: 68 trades, WR=15%, PnL=-R$401
- SHORT: 79 trades, WR=22%, PnL=-R$150

**Interpretação:** O lado comprado é particularmente ruim. Pode ser que
o regime_classifier esteja permitindo trades long em momentos de queda.

## HIPÓTESES PARA INVESTIGAR

1. **Bug no preço de entrada:** O fill pode estar acontecendo no preço errado
   (ex: open da barra seguinte quando deveria ser limit no meio da barra)
2. **Stop muito apertado:** O meio da barra de força pode ser muito perto
   da entrada, especialmente em barras grandes
3. **Candle de abertura (9h):** A primeira barra do dia pode estar sendo
   detectada como candle de força (é grande por causa do gap) mas não é
   um sinal válido
4. **Regime filter não está filtrando:** Pode estar deixando passar trades
   em consolidação que deveriam ser bloqueados

## PRÓXIMO PASSO

Investigar os trades das 9h — ver se são candles de abertura (gap) e se
o CI do João tem alguma regra de veto para a primeira barra do dia.
Verificar também o preço de fill vs o stop para entender por que 86% bate stop.
