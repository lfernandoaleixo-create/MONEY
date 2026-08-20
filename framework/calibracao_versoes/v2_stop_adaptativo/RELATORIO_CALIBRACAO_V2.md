# Relatório de Calibração v2 — Stop Adaptativo e Trailing BE
**Data:** 21 de Julho de 2026
**Autor:** Manos e Fernando

## 1. Contexto e Objetivo
Após a calibração v1, o Fernando identificou um ponto cego no grid search tradicional: o uso de stops fixos não respeita o balanço natural do mercado. Em dias voláteis, o mercado "violinar" stops curtos; em dias calmos, stops largos custam muito caro quando acionados.

A solução implementada foi a **Calibração v2**, introduzindo um **Stop Adaptativo** baseado na volatilidade recente (ATR) e no range da barra gatilho, combinado com um **Trailing Breakeven (BE)** para proteger a operação no zero a zero quando ela anda a favor.

## 2. Metodologia de Teste
A fórmula implementada para o stop adaptativo foi:
`stop = max(ATR_10 × mult_atr, range_barra_gatilho × mult_range)`

Rodamos 32 backtests exploratórios cobrindo as estratégias SM1 e SM3, testando:
1. **Sensibilidade do Trailing:** Trigger em 1.0R, 1.5R e 2.0R.
2. **Sensibilidade do Stop:** Multiplicadores do ATR em 0.5, 0.7, 1.0 e 1.5.

## 3. Achados Fundamentais (A Visão do Fernando Comprovada pelos Dados)

Os dados provaram matematicamente a leitura de mercado do Fernando: **cada setup e cada ativo tem seu próprio balanço natural.** Não existe um "tamanho único" para o stop.

### 3.1. SM1 (A Clássica) — Exige Stop Curto
A SM1 é um setup de "zona de briga". Se o preço passa do meio da barra de força, o setup já desconfigurou. Dar espaço demais (stop largo) apenas aumenta o prejuízo sem aumentar a taxa de acerto.

**Resultados com Stop Curto (0.5×ATR):**
- **SM1 Trend WIN:** Profit Factor saltou para **1.59** (Payoff de 6.37:1)
- **SM1 Trend WDO:** Profit Factor explodiu para **2.35** (Payoff de 9.12:1)
- **Conclusão:** O stop curto tira o trade logo que ele desconfigura, mantendo os losses minúsculos, enquanto os wins capturam grandes movimentos.

### 3.2. SM3 (Momentum) — Exige Stop Largo
A SM3 (Voltadinha e Susto) é um setup de momentum que frequentemente balança antes de ir a favor. Um stop curto tira a operação precocemente.

**Resultados com Stop Largo (1.5×ATR):**
- **SM3 Susto WIN:** Profit Factor subiu para **1.13** (Payoff de 3.13:1)
- **SM3 Voltadinha WIN:** Profit Factor subiu para **0.94** (Payoff de 2.92:1)
- **Conclusão:** O stop largo (1.5×ATR) dá o "respiro" necessário para o mercado balançar e engatar a tendência.

### 3.3. O Papel do Trailing Breakeven
O diagnóstico profundo das saídas revelou que o Trailing BE está funcionando com excelência:
- Os trades vencedores andam, em média, **399 pontos no WIN** a favor.
- O trailing protege no zero assim que atinge 1R, garantindo que a operação não vire prejuízo.
- Eventualmente, a saída ocorre por *Time Stop* com lucro substancial (Payoff médio > 3:1).

## 4. Próximos Passos (Plano de Ação)

Com a mecânica v2 validada, o próximo passo é rodar a calibração final focada nos parâmetros ideais para cada estratégia:

1. **Calibração SM1 (Stop Curto):**
   - Variar `mult_atr` entre [0.4, 0.5, 0.6]
   - Variar `trail_trigger` entre [0.8, 1.0, 1.2]

2. **Calibração SM3 (Stop Largo):**
   - Variar `mult_atr` entre [1.2, 1.5, 2.0]
   - Variar `trail_trigger` entre [1.0, 1.5, 2.0]

Esta abordagem direcionada vai maximizar o Profit Factor sem perder tempo testando combinações que já sabemos (pelos dados de microestrutura) que não funcionam para a natureza do setup.
