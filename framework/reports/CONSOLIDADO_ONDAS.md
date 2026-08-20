# Relatório Consolidado do Projeto de Trading (Ondas 1 a 5)

**Autores:** Manos e Fernando | **Data:** 03 de Agosto de 2026

Este documento apresenta o status consolidado e os resultados de calibração de todas as ondas do projeto de trading automatizado até o momento. O objetivo é fornecer uma visão clara de quais estratégias demonstraram *edge* estatístico consistente e quais foram reprovadas ou necessitam de revisão.

A metodologia de validação exigiu um Profit Factor (PF) mínimo de 1.30 e uma amostragem estatisticamente relevante (mínimo de 15 trades) em um período de 6 meses de backtest, operando com 1 minicontrato.

---

## ONDA 1: Setup-Mãe 1 (Clássica e Variações)

A primeira onda focou na estratégia Clássica, explorando diferentes regimes de mercado (Tendência, Range e Emendada).

| Instância | Ativo | Status | PF | Trades | Win Rate | PnL (R$) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SM1.1 Clássica Trend** | WIN | **CONDICIONAL** | 1.37 | 152 | 30.3% | 466.45 |
| SM1.2 Clássica Trend | WDO | REPROVADA | 1.03 | 136 | 27.9% | 69.17 |
| **SM1.3 Clássica Range** | WIN | **CONDICIONAL** | 1.43 | 23 | 34.8% | 92.64 |
| SM1.4 Clássica Range | WDO | REPROVADA | 1.06 | 293 | 26.6% | 293.20 |
| **SM1.5 Clássica Emendada** | WIN | **APROVADA** | 1.35 | 152 | 29.6% | 434.67 |
| SM1.6 Clássica Emendada | WDO | REPROVADA | 1.03 | 277 | 25.3% | 142.33 |

**Conclusão da Onda 1:** A estratégia Clássica e suas variações funcionam consideravelmente melhor no Índice (WIN), onde a volatilidade favorece o modelo. No Dólar (WDO), o ruído direcional reduziu a eficácia, resultando em reprovação de todas as instâncias para este ativo.

---

## ONDA 2: Setup-Mãe 2 (Trade da Bunda)

A segunda onda focou no "Trade da Bunda", uma estratégia que busca capturar movimentos explosivos após acumulações específicas.

| Instância | Ativo | Status | PF | Trades | Win Rate | PnL (R$) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| SM2 Trade da Bunda | WIN/WDO | REPROVADA | 1.07 | 87 | 33.3% | 92.00 |

**Conclusão da Onda 2:** Nenhuma combinação de parâmetros conseguiu atingir o *gate* mínimo de PF $\ge$ 1.30. A estratégia se mostrou muito sensível ao ruído de mercado e com baixa capacidade de prever expansões direcionais sustentáveis no curto prazo.

---

## ONDA 3: Setup-Mãe 3, 4, 5, 8 e 9

A terceira onda foi um esforço massivo para testar diversas abordagens de *momentum* e *breakouts*.

### SM3 (Momentum / Voltadinha / Susto)
- **SM3 Voltadinha WDO:** **APROVADA** (PF = 2.48, 15 trades)
- **SM3 Susto WDO:** **APROVADA** (PF = 1.83, 13 trades)
- SM3 Voltadinha WIN: REPROVADA (PF = 1.02, 12 trades)

### SM5 (Pedala Robinho)
- **WIN:** **APROVADA** (Excelente robustez, 512 combinações aprovadas de 1296)
- **WDO:** **APROVADA** (49 combinações aprovadas de 1296)

### SM8 (Breakout de Trading Range)
- **WDO:** **APROVADA** (PF = 1.36, 45 trades, WR = 37.8%)
- WIN: REPROVADA (0 combinações aprovadas)

### SM4 (Segunda Barra) e SM9
- Totalmente **REPROVADAS** em ambos os ativos.

**Conclusão da Onda 3:** As estratégias de *Momentum* (SM3) e *Pedala Robinho* (SM5) demonstraram forte *edge* no Dólar e no Índice, respectivamente. O *Breakout* de Trading Range (SM8) também se mostrou viável no WDO.

---

## ONDA 4: Setup-Mãe 6, 7, 10 e 11

A quarta onda focou em estratégias estruturais mais complexas de reversão e bandeiras.

### SM6 (Momentum) e SM7 (Breakout)
- Totalmente **REPROVADAS**. Nenhuma atingiu volume suficiente com PF aceitável.

### SM10 (Major Trend Reversal - MTR)
- **WIN:** **APROVADA** (PF = 1.64, 48 trades, PnL = R$ 451.00)
- WDO: REPROVADA

### SM11 (Wedge)
- **WIN:** **APROVADA** (PF = 1.67, 71 trades, PnL = R$ 754.50)
- WDO: REPROVADA

**Simulação Final Onda 4 (Operando com 10 minicontratos):**
O portfólio combinado de SM10 e SM11 no WIN gerou **119 trades** em 6 meses, com **Equity Total de R$ 13.115,00** (Média Mensal de R$ 2.186,00), demonstrando a viabilidade de operar essas estruturas clássicas no Índice.

---

## ONDA 5: Setup-Mãe 12 (Spike & Channel)

A quinta onda explorou a complexa dinâmica de ciclos de mercado descrita por Al Brooks, dividida em dois blocos.

### Bloco A (Fases Iniciais e Finais)
| Instância | Ativo | Status | PF | Trades | PnL (R$) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SM12.1 Trend From Open** | **WIN** | **APROVADA** | 1.80 | 21 | 443.50 |
| **SM12.1 Trend From Open** | **WDO** | **APROVADA** | 1.66 | 15 | 464.00 |
| **SM12.3 Spike & Channel** | **WIN** | **APROVADA** | 2.55 | 24 | 629.00 |
| **SM12.3 Spike & Channel** | **WDO** | **APROVADA** | 2.60 | 21 | 1209.60 |
| **SM12.6 Retorno à Origem** | **WIN** | **APROVADA** | 1.35 | 136 | 966.00 |
| SM12.6 Retorno à Origem | WDO | REPROVADA | - | - | - |

### Bloco B (Variações e Falhas)
| Instância | Ativo | Status | PF | Trades | PnL (R$) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SM12.2 Micro Canal** | **WIN** | **APROVADA** | 1.32 | 193 | 1042.50 |
| SM12.2 Micro Canal | WDO | REPROVADA | - | - | - |
| SM12.4 Dueling Lines | WIN | REPROVADA | - | - | - |
| **SM12.4 Dueling Lines** | **WDO** | **APROVADA** | 1.55 | 74 | 1467.40 |
| SM12.5 Fade Overshoot | WIN | REPROVADA | - | - | - |
| SM12.5 Fade Overshoot | WDO | REPROVADA | - | - | - |

**Conclusão da Onda 5:** A SM12 provou ser uma das estratégias mais consistentes do framework. O *Spike & Channel* padrão (SM12.3) teve performance excepcional em ambos os ativos. As variações direcionais (*Micro Canal* no WIN e *Dueling Lines* no WDO) também geraram excelente *edge*. Operações contra a tendência climática (*Fade Overshoot*) falharam sistematicamente.

---

## Resumo Executivo e Próximos Passos

Ao longo de 5 ondas de desenvolvimento e testes rigorosos, construímos um portfólio de estratégias robustas e validadas estatisticamente.

**Estratégias Aprovadas para o Portfólio Ativo:**
1. **Índice (WIN):** SM1.1, SM1.3, SM1.5 (Clássicas), SM5 (Pedala Robinho), SM10 (MTR), SM11 (Wedge), SM12.1 (TFO), SM12.3 (S&C), SM12.6 (Retorno), SM12.2 (Micro Canal).
2. **Dólar (WDO):** SM3 (Voltadinha/Susto), SM5 (Pedala Robinho), SM8 (Breakout TR), SM12.1 (TFO), SM12.3 (S&C), SM12.4 (Dueling Lines).

**Próximos Passos Recomendados:**
1. **Composição do Portfólio:** Criar uma simulação combinando todas as instâncias aprovadas para analisar o *drawdown* correlacionado e a curva de capital agregada.
2. **Onda 6:** Iniciar o planejamento e desenvolvimento do próximo Setup-Mãe, utilizando os aprendizados sobre assimetria de ativos (ex: WIN respeita mais reversões estruturais, WDO respeita mais momentum e rompimentos).
