# Dossiê de Calibração Definitiva: SM1 — A Clássica (Candle de Força)

**Autores:** Manos e Fernando  
**Data da Homologação:** Julho/2025  
**Status:** APROVADA para operação em conta real  

Este dossiê documenta de forma exaustiva e independente a parametrização final da estratégia SM1, garantindo que o conhecimento empírico e as métricas obtidas não sejam perdidos e possam ser replicados a qualquer momento no futuro.

---

## 1. Visão Geral da Estratégia

A **SM1 (A Clássica)**, também conhecida como **Candle de Força**, é um setup de zona de briga. A premissa fundamental é identificar um movimento institucional claro (marcado por um candle excepcionalmente grande e direcional) e entrar a favor desse movimento no momento em que o mercado faz um leve recuo (pullback) até o meio desse candle (a "zona de briga").

### 1.1. O Problema Identificado na Fase Exploratória
Inicialmente, o setup utilizava um stop fixo ou baseado no fundo do candle de força. Isso resultava em perdas expressivas, pois o mercado frequentemente violava o fundo antes de seguir a tendência, ou o stop ficava financeiramente inviável em dias voláteis.

### 1.2. A Solução: Stop Adaptativo Curto
A calibração revelou uma característica microestrutural crucial da SM1: **se o mercado perde a metade do candle de força, o setup já desconfigurou**. Não faz sentido segurar a operação até o fundo do candle. A solução foi implementar um **Stop Adaptativo Curto** (0.3× ATR), que corta a perda imediatamente caso o mercado não respeite a zona de briga, enquanto os ganhos são deixados para correr.

---

## 2. Parâmetros Definitivos (Homologados)

Os parâmetros abaixo foram validados em um backtest de 6 meses representativos (Mai/24, Ago/24, Out/24, Dez/24, Fev/25, Jul/25).

### 2.1. Mini Índice (WIN)
*   **Regime de Mercado:** TREND (Tendência)
*   **Filtros de Entrada:**
    *   Corpo mínimo do candle: 65% do range total da barra (`body_ratio_min = 0.65`)
    *   Multiplicador de Range: O candle deve ser 2.0x maior que a média histórica (`range_multiplier = 2.0`)
*   **Gestão de Risco (Saída):**
    *   Multiplicador ATR (Stop): 0.3
    *   Multiplicador Range (Stop): 0.3
    *   *Fórmula do Stop:* `max(ATR_10 × 0.3, Range_Barra × 0.3)`
    *   Trailing Trigger: 1.0R (move para o Breakeven quando anda 1x o risco a favor)
*   **Gestão Operacional:**
    *   Máximo de trades por dia: 2
    *   Time Stop: 12 barras (60 minutos)

### 2.2. Mini Dólar (WDO)
*   **Regime de Mercado:** TREND (Tendência)
*   **Filtros de Entrada:**
    *   Corpo mínimo do candle: 70% do range total da barra (`body_ratio_min = 0.70`)
    *   Multiplicador de Range: O candle deve ser 2.0x maior que a média histórica (`range_multiplier = 2.0`)
*   **Gestão de Risco (Saída):**
    *   Multiplicador ATR (Stop): 0.3
    *   Multiplicador Range (Stop): 0.3
    *   *Fórmula do Stop:* `max(ATR_10 × 0.3, Range_Barra × 0.3)`
    *   Trailing Trigger: 1.0R (move para o Breakeven quando anda 1x o risco a favor)
*   **Gestão Operacional:**
    *   Máximo de trades por dia: 2
    *   Time Stop: 12 barras (60 minutos)

---

## 3. Métricas de Desempenho (Simulação 10 Minis)

Abaixo, os resultados financeiros utilizando 10 mini contratos (WIN = R$2,00/ponto; WDO = R$100,00/ponto) com R$ 20.000,00 de capital alocado por ativo.

| Métrica | WIN (Mini Índice) | WDO (Mini Dólar) |
| :--- | :--- | :--- |
| **Total de Operações** | 35 | 29 |
| **Win Rate (Taxa de Acerto)** | 20.0% | 24.1% |
| **Profit Factor (Fator de Lucro)** | 3.15 | 3.93 |
| **Resultado Líquido (6 meses)** | R$ 2.675,98 | R$ 8.149,53 |
| **Retorno sobre Capital** | 13.4% | 40.8% |
| **Drawdown Máximo (MaxDD)** | R$ 414,76 (2.1%) | R$ 1.254,42 (6.1%) |

### 3.1. Análise Crítica dos Resultados
O Win Rate (20-24%) pode parecer baixo à primeira vista, mas o Profit Factor altíssimo (3.15 e 3.93) prova a eficiência da estratégia. O stop adaptativo curto garante que as perdas sejam minúsculas (gerando um Drawdown Máximo insignificante), enquanto as operações vencedoras capturam tendências longas e explosivas. A SM1 no WDO é o "carro-chefe" de rentabilidade do portfólio.

---

## 4. Histórico de Versões e Aprendizados

*   **v1.0 (Exploratória):** Uso de stop fixo. Resultado: Negativo. O mercado violava o stop frequentemente.
*   **v2.0 (Homologada):** Implementação do Stop Adaptativo (ATR + Range) e Trailing Breakeven. Descoberta fundamental: A SM1 não sobrevive a stops longos. Se o trade não for a favor imediatamente a partir do meio da barra de força, a premissa falhou. O stop deve ser agressivamente curto (0.3x).

---
*Fim do Dossiê. Documento gerado para arquivamento definitivo e replicação.*
