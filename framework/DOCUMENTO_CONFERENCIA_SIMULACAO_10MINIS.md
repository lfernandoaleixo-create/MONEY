# Documento Oficial de Conferência — Simulação Definitiva (10 Minis)

**Autores:** Manos e Fernando  
**Data de Geração:** Julho/2025  

Este documento apresenta os resultados definitivos da simulação financeira do portfólio de estratégias automatizadas. Todos os dados aqui presentes são baseados no backtest real executado sobre o histórico de 6 meses representativos, utilizando a metodologia **Stop Adaptativo v2 + Trailing Breakeven**.

---

## 1. Parâmetros Globais da Simulação

Para garantir a reprodutibilidade exata destes resultados no futuro, os seguintes parâmetros globais foram fixados:

*   **Capital Alocado:** R$ 20.000,00 por estratégia (Total: R$ 120.000,00)
*   **Tamanho do Lote:** 10 Mini Contratos por operação (fixo)
*   **Valor Financeiro por Ponto (WIN):** R$ 2,00 (10 minis × R$ 0,20)
*   **Valor Financeiro por Ponto (WDO):** R$ 100,00 (10 minis × R$ 10,00)
*   **Período de Backtest:** 6 Meses Representativos (Mai/24, Ago/24, Out/24, Dez/24, Fev/25, Jul/25)
*   **Metodologia de Saída:** Stop Adaptativo (baseado no ATR e range da barra) + Trailing Breakeven (proteção no zero a zero).

---

## 2. Legenda Técnica (Glossário)

Para facilitar a leitura por qualquer pessoa da equipe, segue o significado de cada métrica utilizada neste relatório:

*   **WIN / WDO:** Siglas dos ativos operados. WIN = Mini Índice Bovespa. WDO = Mini Dólar.
*   **Oper (Operações):** Número total de vezes que a estratégia comprou e vendeu (trades concluídos).
*   **WR% (Win Rate):** Taxa de acerto. Percentual de operações que terminaram com lucro.
*   **PF (Profit Factor):** Fator de Lucro. É a soma de todo o dinheiro ganho dividida pela soma de todo o dinheiro perdido. Valores acima de 1.0 indicam estratégia lucrativa. Ex: PF 2.0 significa que ganha R$ 2 para cada R$ 1 que perde.
*   **PnL (Profit and Loss):** Lucro ou Prejuízo líquido, já descontados os custos operacionais, em Reais (R$).
*   **Ret% (Retorno):** Percentual de lucro em relação ao capital inicial alocado (R$ 20.000,00).
*   **MaxDD (Maximum Drawdown):** Rebaixamento Máximo. A maior queda de capital que a estratégia sofreu desde o seu topo histórico até o fundo. Mede o risco extremo enfrentado.
*   **DD%:** O MaxDD expresso em percentual relativo ao capital inicial.
*   **BE (Breakeven):** Ponto de equilíbrio. Operações que saíram no zero a zero (sem lucro nem prejuízo) devido à ativação do Trailing Stop.
*   **ATR (Average True Range):** Indicador que mede a volatilidade (o "balanço") do mercado nas últimas 10 barras.

---

## 3. Resumo Consolidado do Portfólio

O portfólio completo rodou 6 estratégias simultaneamente (3 setups, cada um aplicado ao WIN e ao WDO). 

| Estratégia | Ativo | Oper | WR% | PF | PnL Líquido (R$) | Ret% | MaxDD (R$) | DD% |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SM1 — A Clássica** | WIN | 35 | 20.0% | 3.15 | R$ 2.675,98 | 13.4% | R$ 414,76 | 2.1% |
| **SM1 — A Clássica** | WDO | 29 | 24.1% | 3.93 | R$ 8.149,53 | 40.8% | R$ 1.254,42 | 6.1% |
| **SM2 — Trade da Bunda** | WIN | 12 | 75.0% | 2.88 | R$ 3.425,84 | 17.1% | R$ 1.365,00 | 5.9% |
| **SM2 — Trade da Bunda** | WDO | 11 | 45.5% | 1.61 | R$ 4.042,67 | 20.2% | R$ 3.187,00 | 15.9% |
| **SM3 — Momentum Voltadinha** | WIN | 125 | 26.4% | 0.86 | -R$ 3.005,00 | -15.0% | R$ 7.575,00 | 32.2% |
| **SM3 — Momentum Susto** | WIN | 125 | 28.0% | 0.83 | -R$ 4.075,00 | -20.4% | R$ 7.030,00 | 30.6% |

### 3.1. Totais Financeiros do Portfólio

*   **Capital Total Alocado:** R$ 120.000,00 (6 × R$ 20.000,00)
*   **Resultado Líquido Total:** R$ 11.214,02
*   **Retorno sobre Capital Total:** 9.3% em 6 meses
*   **Maior Drawdown Individual:** R$ 7.575,00 (ocorrido na SM3 WIN)
*   **Saldo Final Total:** R$ 131.214,02

> **Análise Crítica:** As estratégias SM1 e SM2 demonstraram resultados excepcionais, com a SM1 no Dólar atingindo quase 41% de retorno com baixíssimo risco (MaxDD de apenas 6.1%). A SM3, por ser de altíssima frequência (125 operações), fechou negativa e precisará de revisão estrutural antes de ir para a conta real.

---

## 4. Detalhamento Mensal Consolidado (R$)

Abaixo, a evolução do lucro/prejuízo mês a mês para cada estratégia.

| Mês | SM1 WIN | SM1 WDO | SM2 WIN | SM2 WDO | SM3 Volt. WIN | SM3 Susto WIN | **TOTAL MÊS** |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Mai/2024** | -75,00 | -74,00 | 561,67 | -1.908,00 | 1.775,00 | 1.145,00 | **1.424,67** |
| **Ago/2024** | -324,00 | 135,58 | 1.360,00 | -1.279,00 | 410,00 | 100,00 | **402,58** |
| **Out/2024** | 381,22 | -790,00 | 933,33 | 1.668,67 | -1.965,00 | -1.695,00 | **-1.466,78** |
| **Dez/2024** | -106,69 | 5.343,95 | 275,00 | 6.089,00 | -215,00 | -655,00 | **10.731,26** |
| **Fev/2025** | 2.126,00 | 3.830,00 | -790,00 | 926,00 | -2.545,00 | -75,00 | **3.472,00** |
| **Jul/2025** | 674,45 | -296,00 | 1.085,84 | -1.454,00 | -465,00 | -2.895,00 | **-3.349,71** |
| **TOTAL GERAL** | **2.675,98** | **8.149,53** | **3.425,84** | **4.042,67** | **-3.005,00** | **-4.075,00** | **11.214,02** |

---

## 5. Ficha Técnica de Cada Estratégia (Reprodutibilidade)

### 5.1. SM1 — A Clássica (Nome Fantasia: Candle de Força)

**Descrição do Setup:** Entrada na retração ao meio de um candle de força (corpo grande, range acima da média).
**Mecânica de Saída:** Stop adaptativo curto. O setup desconfigura rápido, então cortamos a perda imediatamente. O Trailing Breakeven move para o zero quando o trade anda 1R (uma vez o risco) a favor.

**Parâmetros Calibrados (WIN):**
*   Corpo mínimo: 65% do range
*   Multiplicador de Range: 2.0x a média
*   Multiplicador ATR (Stop): 0.3
*   Multiplicador Range (Stop): 0.3

**Parâmetros Calibrados (WDO):**
*   Corpo mínimo: 70% do range
*   Multiplicador de Range: 2.0x a média
*   Multiplicador ATR (Stop): 0.3
*   Multiplicador Range (Stop): 0.3

### 5.2. SM2 — Trade da Bunda (Nome Fantasia: Bandeira de Continuação)

**Descrição do Setup:** Entrada no rompimento de uma bandeira de continuação formada após um movimento forte.
**Mecânica de Saída:** Stop adaptativo médio/largo, pois o mercado balança dentro da bandeira antes de romper. Trailing Breakeven mais longo no WIN (1.5R) para evitar ser violinado pelo balanço natural.

**Parâmetros Calibrados (WIN):**
*   Máximo de candles na bandeira: 8
*   Recuo máximo da bandeira: 65%
*   Multiplicador ATR (Stop): 1.0
*   Multiplicador Range (Stop): 0.5
*   Trailing Trigger: 1.5R

**Parâmetros Calibrados (WDO):**
*   Máximo de candles na bandeira: 4
*   Recuo máximo da bandeira: 75%
*   Multiplicador ATR (Stop): 0.6
*   Multiplicador Range (Stop): 0.7
*   Trailing Trigger: 1.0R

### 5.3. SM3 — Momentum (Nome Fantasia: Rompimento com Voltadinha / Susto)

**Descrição do Setup:** Entrada imediata (Susto) ou após pequeno recuo (Voltadinha) gerado por um candle altamente assimétrico.
**Mecânica de Saída:** Stop adaptativo muito largo, pois é um trade de rompimento de alta frequência que sofre muito com a volatilidade microestrutural.

**Parâmetros Calibrados (WIN Voltadinha):**
*   Limiar de assimetria: 1.5
*   Recuo (Voltadinha): 30%
*   Multiplicador ATR (Stop): 1.5
*   Multiplicador Range (Stop): 0.3

**Parâmetros Calibrados (WIN Susto):**
*   Limiar de assimetria: 1.5
*   Multiplicador ATR (Stop): 1.0
*   Multiplicador Range (Stop): 0.7

---

*Fim do Relatório. Todos os dados brutos e a lista completa de operações (trade a trade) estão arquivados no JSON original `simulacao_definitiva_10minis_resultados.json` para auditoria.*
