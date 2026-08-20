# Parecer Técnico: Kelly Criterion vs Realidade do Day Trade
**Data:** 04 de Agosto de 2026
**Autor:** Manus AI

## 1. O Problema
A Etapa 7 do *Cronograma Definitivo do Cérebro* propõe a substituição do lote fixo (10 minis) por um dimensionamento dinâmico usando o **Kelly Criterion** (Critério de Kelly). No entanto, a visão prática do usuário apontou uma inconsistência: *day trade de futuros não é gestão de carteira de ações*. O modelo mental do usuário prioriza risco diário fixo, formação de poupança com lucros, e aumento de exposição apenas quando há conforto psicológico e financeiro.

Este parecer técnico avalia matematicamente ambas as abordagens usando os dados reais das 21 instâncias do Cérebro (763 trades em 6 meses).

## 2. A Inadequação do Kelly Criterion para o Day Trade
A pesquisa teórica e a simulação prática confirmam que o Kelly Criterion puro é inadequado e perigoso para o nosso caso de uso [1] [2].

### 2.1 Limitações Teóricas
- **Probabilidades mutáveis:** A fórmula de Kelly exige que a probabilidade de vitória ($p$) e o *payoff* ($b$) sejam fixos e conhecidos [2]. No day trade, esses valores mudam de acordo com o regime de mercado (tendência vs. consolidação).
- **Assunção de reinvestimento contínuo:** O modelo de Kelly assume que todo o capital (incluindo lucros) é continuamente reinvestido na próxima aposta [1]. O modelo do usuário exige a **retirada** de lucros para formação de poupança de segurança.
- **Risco de Ruína (Drawdown):** O Kelly otimiza a taxa de crescimento a longo prazo, mas exige estômago para drawdowns que podem ultrapassar 50% [1]. No day trade alavancado, isso resulta em *margin call* pela corretora muito antes do longo prazo chegar.

### 2.2 Evidência Prática (Simulação com Dados Reais)
Aplicamos a fórmula de Kelly aos resultados reais das 21 instâncias. A soma das frações de Kelly recomendadas foi de **311% do capital**. 

Como o Cérebro tem um limite estrito de posições simultâneas (1 WIN + 1 WDO), normalizamos essa proporção para caber no "budget" de 20 contratos. O resultado foi desastroso:
- O PnL do semestre despencou de **R$ 90.427** (baseline com 10 minis fixo) para **R$ 10.603** (Kelly normalizado).
- Uma perda de R$ 79.824 de lucro potencial.
- A maioria das instâncias foi reduzida para 1 ou 2 minicontratos, subutilizando o potencial do Cérebro.

## 3. O Modelo "Fernando" (Risco Diário Fixo)
O modelo mental proposto pelo usuário é conhecido na literatura como *Fixed Daily Risk Budget* com *Anti-Martingale* discreto [3].

### 3.1 Como Funciona
1. Define-se um limite de perda diária (ex: 3% do capital de R$ 50.000 = R$ 1.500/dia).
2. Se o limite for atingido, as operações do dia são encerradas (*Daily Loss Limit*).
3. Se houver lucro, uma porcentagem (ex: 50% do lucro do dia) é retirada para uma "poupança".
4. O capital operacional base é preservado, reduzindo o estresse psicológico.

### 3.2 Resultado da Simulação
- **Capital Final:** R$ 74.274 (na conta de trading)
- **Poupança Acumulada:** R$ 50.161 (sacados)
- **Lucro Total (Capital + Poupança):** R$ 74.435
- **Dias Cortados pelo Loss Limit:** 20 dias (em 6 meses)

O modelo gerou **R$ 15.992 a menos** que o baseline. No entanto, o baseline assume que o trader nunca para de operar num dia de fúria e nunca saca lucros. O modelo do usuário custa ~17% do lucro bruto, mas em troca entrega uma **poupança de R$ 50k garantida no bolso** e corta 20 dias que poderiam ter destruído a conta.

## 4. A Solução Proposta: Modelo Híbrido (Edge + Teto)
Para extrair o melhor da matemática sem ferir a realidade do day trade, desenvolvemos o Modelo Híbrido:

1. **Alocação por Edge:** Calculamos a expectativa matemática (Edge) de cada instância. As melhores (ex: SM3, SM12_SC, SM8) operam com **13 a 15 minis**. As piores, mas ainda aprovadas (ex: SM10, SM12_MC), operam com o lote mínimo de **5 minis**.
2. **Teto Diário:** Aplicamos a mesma regra de risco diário fixo (3%) e formação de poupança do modelo do usuário.

### 4.1 Resultado da Simulação Híbrida
- **Capital Final:** R$ 83.927
- **Poupança Acumulada:** R$ 47.257
- **Lucro Total:** R$ 81.185
- **Dias Cortados:** Apenas 12 dias (o sizing dinâmico reduziu os dias de stop).

O Modelo Híbrido **recuperou R$ 6.749** em relação ao modelo puro do usuário, reduziu os dias de "stop loss diário" de 20 para 12, e manteve a filosofia de proteção e retirada de capital.

## 5. Veredicto e Recomendação
O Kelly Criterion puro deve ser **descartado** do Cronograma Definitivo. Sua intuição estava matematicamente e conceitualmente correta.

**Recomendação Oficial:**
Substituir a Etapa 7 por: **Implementação do Fixed Daily Risk Budget com Sizing Baseado em Edge**.

O Cérebro passará a ter duas novas regras globais:
1. **Lote Variável por Edge:** De 5 a 15 minicontratos dependendo da eficiência histórica da instância (já calculada).
2. **Daily Loss Limit:** Se o PnL do dia bater R$ -1.500 (ajustável), o Cérebro entra em "lockdown" e rejeita novas ordens até o dia seguinte.

Isso nos prepara perfeitamente para a Etapa 8 (Backtest Integrado no Laboratório), onde rodaremos o sistema completo.

---
### Referências
[1] QuantStart. "Money Management via the Kelly Criterion". https://www.quantstart.com/articles/Money-Management-via-the-Kelly-Criterion/
[2] Reddit (r/options). "Why Retail Traders Should Avoid The Kelly Criterion Method". https://www.reddit.com/r/options/comments/mnhrj9/why_retail_traders_should_avoid_the_kelly/
[3] Trade That Swing. "Setting a Maximum Daily Loss When Day Trading". https://tradethatswing.com/setting-a-daily-loss-limit-when-day-trading/
