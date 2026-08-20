# MANUAL DE IMPLEMENTAÇÃO DE INSTÂNCIAS (ETAPA 4)

Este documento define a ordem, agrupamento, dependências, protocolo de calibração e critérios de aprovação para a implementação das 68 instâncias de trading (CIs) no Framework de Backtest.

**Status:** APROVADO
**Data:** 19/07/2026

---

## 1. CLASSIFICAÇÃO DE VIABILIDADE

Das 68 instâncias mapeadas, a viabilidade técnica atual (considerando dados Parquet M5) é a seguinte:

- **🟢 VERDE (Viável AGORA): 44 instâncias (64,7%)**
  Todos os dados necessários estão nos Parquets. Implementação imediata.

- **🟡 AMARELO (Viável com Limitação): 14 instâncias (20,6%)**
  - 12 dependem de dados macro (EWZ/SP500/DXY/Juros). **Solução:** Baixar via Yahoo Finance (tornarão-se VERDES).
  - 2 operam intra-barra (SM3.1/3.2). **Solução:** Usar heurística OHLC (margem de erro declarada).

- **🔴 VERMELHO (Bloqueada): 10 instâncias (14,7%)**
  Dependem de leitura de book/absorção passiva (impossível em M5).
  *Instâncias afetadas:* 1.7, 1.8, 4.3, 4.4, 8.3, 8.4, 10.5, 10.6.
  **Solução:** Serão adiadas e não testadas nesta rodada.

---

## 2. HIERARQUIA DE HERANÇA E REUSO DE CÓDIGO

Para maximizar o reuso e minimizar duplicação, a implementação usará 12 Classes-Base (uma por Setup-Mãe) que herdam da `BaseStrategy` do framework. As instâncias serão variações parametrizadas dessas classes.

**Módulos Compartilhados (Helpers) a serem criados:**
1. `pattern_detection.py` (is_candle_forca, is_bandeira, is_three_pushes, etc.)
2. `regime_classifier.py` (TREND_STRONG, RANGE_TIGHT, etc.)
3. `pr_calculator.py` (VWAP Mensal, SMA200, Ajuste, etc.)
4. `trendline_engine.py` (TCL, TL break)
5. `macro_gate.py` (EWZ/DXY/SP500 alignment)

---

## 3. ORDEM DE IMPLEMENTAÇÃO (AS 7 ONDAS)

A implementação seguirá uma ordem de complexidade crescente, respeitando dependências.

### Onda 1: Bloco João — Fundação (14 instâncias VERDES)
*Foco: Testar fluxo básico, trailing, parciais, Kelly.*
- SM1 (Ajustes: 1.1-1.4, 1.9-1.10)
- SM2 (2.1-2.4)
- SM4 (4.1-4.2)
- SM3 (3.3-3.5)

### Onda 2: Brooks Pullback & Breakout (11 instâncias VERDES)
*Foco: Rearme automático, hard stop, handoff.*
- SM6 (6.1-6.4, 6.7)
- SM7 (7.1-7.6)

### Onda 3: Brooks Range & Compressão (4 instâncias VERDES)
*Foco: Stop-and-reverse, OCO bilateral, time stop.*
- SM8 (8.1-8.2)
- SM9 (9.1-9.2)

### Onda 4: Brooks Reversão & Estrutura (14 instâncias VERDES)
*Foco: Máquina de estados expandida, contagem de pushes.*
- SM10 (10.1-10.2)
- SM11 (11.1-11.6)
- SM12 (12.1-12.6)

### Onda 5: Dados Externos Macro (12 instâncias AMARELAS → VERDES)
*Foco: Baixar dados do Yahoo Finance e ativar gates macro.*
- SM1 Macro (1.5-1.6)
- SM2 Macro (2.5-2.6)
- SM5 (5.1-5.4)
- SM6 Macro (6.5-6.6)
- SM9 Direcional (9.3-9.4)
- SM10 Macro (10.3-10.4)

### Onda 6: Intra-Barra — Limitação (2 instâncias AMARELAS)
*Foco: Implementar com heurística OHLC e margem de erro.*
- SM3 Voltadinha (3.1-3.2)

### Onda 7: Bloqueadas — Absorção (10 instâncias VERMELHAS)
*Foco: Documentar limitação.*
- ADIADAS (não implementadas nesta rodada).

---

## 4. PROTOCOLO DE CALIBRAÇÃO (WALK-FORWARD)

**Períodos de Divisão:**
- **In-Sample (Treino):** jul/2023 a dez/2024 (~375 dias úteis)
- **Out-of-Sample (Teste):** jan/2025 a jul/2026 (~375 dias úteis)

**Método de Otimização:**
1. Grid Search exaustivo apenas no In-Sample (máximo 4 parâmetros por instância).
2. Ranquear por Profit Factor.
3. Verificar robustez (60% do grid com PF > 1.0).
4. Selecionar a mediana dos TOP 5 vizinhos (nunca o #1 isolado).
5. Rodar no Out-of-Sample com os parâmetros selecionados.

---

## 5. CRITÉRIOS DE APROVAÇÃO (GATE DE QUALIDADE)

Uma instância é **APROVADA** para produção se atender TODOS os 10 critérios:

1. **Profit Factor (IS):** ≥ 1.30
2. **Profit Factor (OOS):** ≥ 1.10
3. **Degradação IS→OOS:** ≤ 30%
4. **Número de Trades (IS):** ≥ 30
5. **Número de Trades (OOS):** ≥ 20
6. **Max Drawdown (OOS):** ≤ R$ 3.000 (1 lote)
7. **Sharpe Ratio (OOS):** ≥ 0.50
8. **Win Rate (OOS):** ≥ 25%
9. **Seq. Máx. de Perdas (OOS):** ≤ 10
10. **Monte Carlo P(Ruína):** ≤ 5%

Se uma instância falhar, ela é **REPROVADA**. O procedimento é simplificar a lógica e testar novamente. Se falhar repetidamente, é DESCARTADA.

---

## 6. PRÓXIMOS PASSOS

Com este manual aprovado, a execução da Etapa 4 começará pela **Onda 1** (Bloco João — Fundação), criando os helpers necessários e implementando as 14 instâncias iniciais.
