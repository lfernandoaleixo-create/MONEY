# Achados — Sensibilidade do Stop Adaptativo v2

## Resultado Principal

O stop mais curto (0.5×ATR) MELHORA DRASTICAMENTE a SM1 mas PIORA a SM3.
O stop mais largo (1.5×ATR) MELHORA a SM3 mas PIORA a SM1.

Isso confirma exatamente o que o Fernando disse: cada ativo/setup tem seu balanço natural.

## SM1 (A Clássica) — STOP CURTO É MELHOR

| Cenário | SM1 WIN PF | SM1 WDO PF | Payoff WIN | Payoff WDO |
|---------|-----------|-----------|-----------|-----------|
| 0.5×ATR | **1.59** | **2.35** | 6.37 | 9.12 |
| 0.7×ATR | **1.45** | **1.50** | 5.19 | 5.80 |
| 1.0×ATR | 0.93 | 1.02 | 2.49 | 2.95 |
| 1.5×ATR | 0.94 | 1.20 | 1.64 | 2.14 |

A SM1 com stop 0.5×ATR tem PF de 1.59 no WIN e 2.35 no WDO!
Payoff de 6-9:1 com WR de 20%. Isso é LUCRATIVO.

## SM3 (Momentum) — STOP LARGO É MELHOR

| Cenário | SM3 Susto WIN PF | SM3 Voltadinha WIN PF |
|---------|-----------------|---------------------|
| 0.5×ATR | 0.68 | 0.63 |
| 0.7×ATR | 0.83 | 0.76 |
| 1.0×ATR | 0.90 | 0.75 |
| 1.5×ATR | **1.13** | 0.94 |

A SM3 Susto WIN com 1.5×ATR atinge PF=1.13 (quase aprovada!).

## Conclusão

CADA ESTRATÉGIA PRECISA DO SEU PRÓPRIO MULTIPLICADOR:
- SM1: mult_atr = 0.5 (stop curto, payoff alto, WR baixo mas suficiente)
- SM3: mult_atr = 1.5 (stop largo, dá espaço para o momentum se desenvolver)

## Próximo Passo

Rodar calibração com mult_atr DIFERENTE por estratégia:
- SM1: mult_atr = [0.4, 0.5, 0.6] × trail_trigger = [0.8, 1.0, 1.2]
- SM3: mult_atr = [1.2, 1.5, 2.0] × trail_trigger = [1.0, 1.5, 2.0]
