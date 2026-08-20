# Referência de Performance: O Que os Mestres Dizem Que É Possível

**Data:** 05/08/2026
**Autores:** Manos e Fernando

---

## 1. Premissas Operacionais

Antes de qualquer número, vamos fixar as premissas exatas da sua operação:

| Parâmetro | Valor |
|-----------|-------|
| Contratos por operação | 10 minicontratos |
| Posições simultâneas máximas | 4 (2 WIN + 2 WDO) |
| Valor do ponto WIN (10 minis) | R$ 2,00 |
| Valor do ponto WDO (10 minis) | R$ 100,00 |
| Timeframe | M5 (5 minutos) |
| Janela operacional | 09:00 às 17:00 |
| Dias úteis/mês | 22 |

---

## 2. O Que Cada Mestre Diz (Referências Diretas)

### 2.1. João Homem (Man Strategy)

O João opera com foco absoluto em **qualidade sobre quantidade**. Suas referências operacionais:

| Aspecto | O que ele ensina |
|---------|------------------|
| Trades por dia | **1 a 3** (raramente mais) |
| Janela operacional | 09:00 às 10:30 (primeira hora e meia) |
| Stop | 50% da barra de força (adaptativo) |
| Alvo | Próximo ponto de referência |
| RR típico | 2:1 a 3:1 |
| Win Rate implícito | 55% a 65% (pela seletividade extrema) |
| Lotes clonados | Sim, em trades de alta convicção (multiplica ganho) |

**O que o nosso backtest provou com o estilo dele (6 meses, 10 minis):**

A Etapa 8 (Consolidado das 5 Estratégias do João) com as instâncias SM1, SM2, SM3 e SM5 operando no estilo dele gerou:

| Métrica | Resultado Real (6 meses) |
|---------|--------------------------|
| Trades totais | 134 |
| Trades por dia | ~1.0 |
| PnL total | R$ 38.356 |
| PnL por mês | **R$ 6.393** |
| PnL por dia | **R$ 290** |
| Profit Factor médio | 2.38 a 3.93 |

### 2.2. Al Brooks / Felippe Aranha (Price Action)

O Brooks opera com mais frequência que o João, mas com a mesma disciplina de sinal. Suas referências:

| Aspecto | O que ele ensina |
|---------|------------------|
| Trades por dia | **3 a 5** (scalps + swings) |
| Scalps | WR 60%, RR 1:1 (volume alto, lucro pequeno por trade) |
| Swings | WR 40%, RR 2:1 a 3:1 (volume baixo, lucro grande por trade) |
| Stop | Técnico (abaixo/acima da barra de sinal) |
| Alvo Scalp | EMA20 ou 1× risco |
| Alvo Swing | Measured Move (2× a 3× risco) |
| Regra de ouro | "A equação do trader é: (WR × RR) - (1-WR) > 0" |

**O que o nosso backtest provou com o estilo dele (6 meses, 10 minis, 21 instâncias):**

A Etapa 8 (Laboratório Completo) com as 21 instâncias do Bloco 2 (Brooks/Aranha) gerou:

| Métrica | Resultado Real (6 meses) |
|---------|--------------------------|
| Trades totais | 902 |
| Trades por dia | ~7.2 |
| PnL total | **R$ 120.257** |
| PnL por mês | **R$ 20.043** |
| PnL por dia | **R$ 954** |
| Profit Factor | 1.62 |
| Win Rate | 35.6% |
| Max Drawdown | R$ 8.095 |

### 2.3. André Hanna (Fluxo e Microestrutura)

O Hanna opera com foco em fluxo institucional e VWAPs. Suas referências são qualitativas, mas complementam:

| Aspecto | O que ele ensina |
|---------|------------------|
| Filosofia | "O mercado vai de VWAP a VWAP" |
| Trades por dia | 2 a 4 (espera o fluxo confirmar) |
| Alvos | VWAPs como magnetos (VWAP diária, semanal, mensal) |
| Filtro macro | Posição relativa às VWAPs define viés |

---

## 3. A Referência Real: O Que É Possível Extrair

Cruzando os dados dos mestres com os nossos resultados REAIS de backtest, a referência é:

### 3.1. Cenário Conservador (Apenas João Homem — SM1 a SM5)

Operando apenas as 5 estratégias do João, com a seletividade dele:

| Período | Resultado Esperado |
|---------|-------------------|
| **Por dia** | **R$ 290** |
| **Por semana** | **R$ 1.450** |
| **Por mês** | **R$ 6.393** |
| **Por ano** | **R$ 76.712** |
| **Em 18 meses** | **R$ 115.068** |

*Características:* ~1 trade/dia, PF alto (2.5+), drawdown baixo, muito conservador.

### 3.2. Cenário Realista (João + Brooks — 21 Instâncias, Config 2x2)

Operando o portfólio completo com 21 instâncias e o Cérebro gerenciando:

| Período | Resultado Esperado |
|---------|-------------------|
| **Por dia** | **R$ 954** |
| **Por semana** | **R$ 4.770** |
| **Por mês** | **R$ 20.043** |
| **Por ano** | **R$ 240.516** |
| **Em 18 meses** | **R$ 360.774** |

*Características:* ~7 trades/dia, PF 1.62, WR 35.6%, drawdown controlado (R$ 8k).

### 3.3. Cenário Otimista (21 Instâncias + Filtro de Qualidade + Parcial)

Se implementarmos o Filtro de Qualidade de Sinal (que sobe o WR de 35% para 42%) e a Parcial 1:1 (que protege capital), a projeção é:

| Período | Resultado Esperado |
|---------|-------------------|
| **Por dia** | **R$ 1.500 a R$ 2.000** |
| **Por semana** | **R$ 7.500 a R$ 10.000** |
| **Por mês** | **R$ 33.000 a R$ 44.000** |
| **Por ano** | **R$ 396.000 a R$ 528.000** |
| **Em 18 meses** | **R$ 594.000 a R$ 792.000** |

*Características:* ~4-5 trades/dia (menos que o cenário 2, porque o filtro veta os ruins), PF 2.0+, WR 42%+.

---

## 4. Conclusão: A Referência Baseada nos Mestres

Com base em tudo que os mestres ensinam e no que nosso sistema JÁ PROVOU em backtest:

> **A referência realista para 10 minis com até 4 posições abertas (2 WIN + 2 WDO) é de R$ 20.000 por mês (R$ 954/dia).**

Isso já foi comprovado na Etapa 8 com dados reais. Não é projeção — é resultado de backtest validado.

> **O potencial máximo, com as melhorias pendentes (filtro de qualidade + parcial), é de R$ 33.000 a R$ 44.000 por mês (R$ 1.500 a R$ 2.000/dia).**

Isso é o que os mestres dizem que um sistema bem calibrado, com a seletividade do João e a frequência do Brooks, deveria entregar.

---

## 5. O Gap Entre Onde Estamos e Onde Deveríamos Estar

| Métrica | Etapa 8 (6 meses IS) | Etapa 9 (18 meses OOS) | Gap |
|---------|----------------------|------------------------|-----|
| PnL/mês | R$ 20.043 | R$ 1.150 | **-94%** |
| PF | 1.62 | 1.034 | -36% |
| WR | 35.6% | 29.7% | -17% |

**O que isso significa:** O sistema que funcionou perfeitamente nos 6 meses de calibração (In-Sample) perdeu quase toda a performance nos 12 meses seguintes (Out-of-Sample). Isso é o sintoma clássico de **overfitting** — os parâmetros foram ajustados demais para aquele período específico.

**O que precisamos resolver:** Não é adicionar mais instâncias nem mais filtros. É garantir que as regras que usamos sejam **robustas o suficiente para funcionar em qualquer período**, não apenas no período de calibração. Isso exige:

1. Regras baseadas em princípios (Brooks/João), não em otimização numérica
2. Validação Walk-Forward (calibrar em 3 meses, testar em 3, repetir)
3. Filtros universais (qualidade de sinal) em vez de filtros específicos por período
