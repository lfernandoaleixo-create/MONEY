# Dossiê de Calibração Definitiva: SM2 — Trade da Bunda (Bandeira de Continuação)

**Autores:** Manos e Fernando  
**Data da Homologação:** Julho/2025  
**Status:** APROVADA para operação em conta real  

Este dossiê documenta de forma exaustiva e independente a parametrização final da estratégia SM2, garantindo que o conhecimento empírico e as métricas obtidas não sejam perdidos e possam ser replicados a qualquer momento no futuro.

---

## 1. Visão Geral da Estratégia

A **SM2 (Trade da Bunda)** é um setup clássico de continuação de tendência. A premissa é identificar um movimento de ignição (mastro) seguido de uma consolidação lateral ou levemente inclinada contra a tendência (bandeira). A entrada ocorre via ordem STOP no rompimento da linha de tendência da bandeira, capturando a retomada do movimento principal.

### 1.1. O Problema Identificado na Fase Exploratória
Na configuração inicial, a SM2 gerava pouquíssimos trades (apenas 5 em 6 meses). O "funil" de entrada era estreito demais: exigia bandeiras curtas (máximo 4 barras) e recuos rasos (máximo 50%). No timeframe M5, a microestrutura do mercado exige mais tempo e espaço para formar uma bandeira válida.

### 1.2. A Solução: Relaxamento Estrutural e Stop Adaptativo
A calibração revelou que o WIN e o WDO possuem comportamentos distintos na formação de bandeiras. O WIN faz bandeiras mais longas e profundas, enquanto o WDO é mais rápido. Além disso, o Stop Adaptativo precisou ser mais largo que o da SM1, pois o mercado frequentemente "balança" dentro da bandeira antes de romper definitivamente.

---

## 2. Parâmetros Definitivos (Homologados)

Os parâmetros abaixo foram validados em um backtest de 6 meses representativos (Mai/24, Ago/24, Out/24, Dez/24, Fev/25, Jul/25).

### 2.1. Mini Índice (WIN)
*   **Regime de Mercado:** TREND (Tendência)
*   **Filtros de Entrada:**
    *   Máximo de candles na bandeira: 8 (`max_candles_bandeira = 8`)
    *   Recuo máximo da bandeira: 65% do mastro (`max_recuo_bandeira = 0.65`)
    *   Validade da ordem STOP: 3 barras (15 minutos)
*   **Gestão de Risco (Saída):**
    *   Multiplicador ATR (Stop): 1.0
    *   Multiplicador Range (Stop): 0.5
    *   *Fórmula do Stop:* `max(ATR_10 × 1.0, Range_Barra × 0.5)`
    *   Trailing Trigger: 1.5R (move para o Breakeven quando anda 1.5x o risco a favor)

### 2.2. Mini Dólar (WDO)
*   **Regime de Mercado:** TREND (Tendência)
*   **Filtros de Entrada:**
    *   Máximo de candles na bandeira: 4 (`max_candles_bandeira = 4`)
    *   Recuo máximo da bandeira: 75% do mastro (`max_recuo_bandeira = 0.75`)
    *   Validade da ordem STOP: 3 barras (15 minutos)
*   **Gestão de Risco (Saída):**
    *   Multiplicador ATR (Stop): 0.6
    *   Multiplicador Range (Stop): 0.7
    *   *Fórmula do Stop:* `max(ATR_10 × 0.6, Range_Barra × 0.7)`
    *   Trailing Trigger: 1.0R (move para o Breakeven quando anda 1x o risco a favor)

---

## 3. Métricas de Desempenho (Simulação 10 Minis)

Abaixo, os resultados financeiros utilizando 10 mini contratos (WIN = R$2,00/ponto; WDO = R$100,00/ponto) com R$ 20.000,00 de capital alocado por ativo.

| Métrica | WIN (Mini Índice) | WDO (Mini Dólar) |
| :--- | :--- | :--- |
| **Total de Operações** | 12 | 11 |
| **Win Rate (Taxa de Acerto)** | 75.0% | 45.5% |
| **Profit Factor (Fator de Lucro)** | 2.88 | 1.61 |
| **Resultado Líquido (6 meses)** | R$ 3.425,84 | R$ 4.042,67 |
| **Retorno sobre Capital** | 17.1% | 20.2% |
| **Drawdown Máximo (MaxDD)** | R$ 1.365,00 (5.9%) | R$ 3.187,00 (15.9%) |

### 3.1. Análise Crítica dos Resultados
A SM2 atua como o nosso "setup sniper". Embora a frequência de operações seja baixa (cerca de 2 trades por mês por ativo), a assertividade é impressionante. No WIN, a estratégia cravou **75% de Win Rate**, o que traz enorme estabilidade psicológica para o portfólio. O trailing mais longo (1.5R) no WIN foi fundamental para evitar que o balanço natural tirasse a operação no zero a zero prematuramente.

---

## 4. Histórico de Versões e Aprendizados

*   **v1.0 (Exploratória):** Filtros rígidos (bandeira de 4 barras, 50% recuo). Resultado: Escassez de trades.
*   **v2.0 (Homologada):** Flexibilização da bandeira e aplicação de Stop Adaptativo. Descoberta fundamental: O WIN precisa de bandeiras mais longas (até 8 barras) e um Trailing Trigger mais frouxo (1.5R) para sobreviver à volatilidade intraday, enquanto o WDO forma bandeiras rápidas e respeita triggers mais curtos.

---

## 5. Nota de Revisão (22/07/2026)

> **Correção aplicada:** O parâmetro "Validade da ordem STOP" estava documentado como 5 barras em ambos os ativos. Após verificação cruzada com o código-fonte (`sm2_trade_da_bunda.py`, linha 363) e com o script de simulação definitiva (`simulacao_definitiva_10minis.py`), confirmou-se que o valor efetivamente utilizado na simulação é **3 barras (15 minutos)** — hardcoded na classe SM2Base. Todos os resultados apresentados neste dossiê (PF, WR, PnL, MaxDD) foram gerados com `bars_valid=3`. Documento corrigido para refletir a realidade da simulação.

---
*Fim do Dossiê. Documento gerado para arquivamento definitivo e replicação.*
