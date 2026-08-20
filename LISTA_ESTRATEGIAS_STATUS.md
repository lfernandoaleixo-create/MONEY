# Lista Completa de Estratégias — Status de Aprovação

**Projeto:** Day Trading Automatizado (Man Strategy)
**Data:** 03/08/2026 | **Autores:** Manos e Fernando
**Critério de Aprovação:** PF >= 1.30, Trades >= 15, WR >= 30% (ou aprovação condicional)

---

## SM1 — A Clássica

| # | Instância | Ativo | Status |
|---|---|---|---|
| 1 | SM1.1 — A Clássica Trend | WIN | APROVADO |
| 2 | SM1.2 — A Clássica Trend | WDO | APROVADO |
| 3 | SM1.3 — A Clássica Consolidação | WIN | REPROVADO |
| 4 | SM1.4 — A Clássica Consolidação | WDO | REPROVADO |
| 5 | SM1.9 — A Clássica Emendada | WIN | APROVADO (= Trend WIN) |
| 6 | SM1.10 — A Clássica Emendada | WDO | APROVADO (= Trend WDO) |

---

## SM2 — Trade da Bunda

| # | Instância | Ativo | Status |
|---|---|---|---|
| 7 | SM2.1 — Trade da Bunda Trend | WIN | APROVADO (condicional) |
| 8 | SM2.2 — Trade da Bunda Trend | WDO | APROVADO (condicional) |
| 9 | SM2.3 — Trade da Bunda Consolidação | WIN | REPROVADO |
| 10 | SM2.4 — Trade da Bunda Consolidação | WDO | REPROVADO |

---

## SM3 — Momentum

| # | Instância | Ativo | Status |
|---|---|---|---|
| 11 | SM3.1 — Momentum Voltadinha | WIN | REPROVADO (PF=1.79, apenas 11 trades) |
| 12 | SM3.2 — Momentum Voltadinha | WDO | APROVADO (condicional — PF=2.78, 12 trades) |
| 13 | SM3.3 — Momentum Susto | WIN | REPROVADO |
| 14 | SM3.4 — Momentum Susto | WDO | REPROVADO |
| 15 | SM3.5 — Momentum Lotes Clonados | WIN | REPROVADO |

---

## SM4 — Pedala Robinho

| # | Instância | Ativo | Status |
|---|---|---|---|
| 16 | SM4.1 — Pedala Range | WIN | REPROVADO |
| 17 | SM4.2 — Pedala Range | WDO | REPROVADO |
| 18 | SM4.3 — Pedala Absorção | WIN | REPROVADO |
| 19 | SM4.4 — Pedala Absorção | WDO | REPROVADO |

---

## SM5 — Segunda Barra

| # | Instância | Ativo | Status |
|---|---|---|---|
| 20 | SM5.1 — Segunda Barra | WIN | APROVADO |
| 21 | SM5.2 — Segunda Barra | WDO | APROVADO |

---

## SM6 — Pullback Trend

| # | Instância | Ativo | Status |
|---|---|---|---|
| 22 | SM6.1 — Pullback Trend | WIN | APROVADO |
| 23 | SM6.2 — Pullback Trend | WDO | REPROVADO |

---

## SM7 — Momentum Breakout

| # | Instância | Ativo | Status |
|---|---|---|---|
| 24 | SM7.1 — Momentum Breakout | WIN | APROVADO |
| 25 | SM7.2 — Momentum Breakout | WDO | REPROVADO |

---

## SM8 — Range Fader

| # | Instância | Ativo | Status |
|---|---|---|---|
| 26 | SM8.1 — Range Fader | WIN | REPROVADO |
| 27 | SM8.2 — Range Fader | WDO | APROVADO |

---

## SM9 — Breakout Mode

| # | Instância | Ativo | Status |
|---|---|---|---|
| 28 | SM9.1 — Breakout Mode | WIN | APROVADO |
| 29 | SM9.2 — Breakout Mode | WDO | APROVADO |

---

## SM10 — MTR (Major Trend Reversal)

| # | Instância | Ativo | Status |
|---|---|---|---|
| 30 | SM10.1 — MTR | WIN | APROVADO |
| 31 | SM10.2 — MTR | WDO | REPROVADO |

---

## SM11 — Wedge

| # | Instância | Ativo | Status |
|---|---|---|---|
| 32 | SM11.1 — Wedge | WIN | APROVADO |
| 33 | SM11.2 — Wedge | WDO | REPROVADO |

---

## SM12 — Spike & Channel

| # | Instância | Ativo | Status |
|---|---|---|---|
| 34 | SM12.1 — Trend From Open | WIN | APROVADO |
| 35 | SM12.1 — Trend From Open | WDO | APROVADO |
| 36 | SM12.2 — Micro Canal de Ignição | WIN | APROVADO |
| 37 | SM12.2 — Micro Canal de Ignição | WDO | REPROVADO |
| 38 | SM12.3 — Spike & Channel Padrão | WIN | APROVADO |
| 39 | SM12.3 — Spike & Channel Padrão | WDO | APROVADO |
| 40 | SM12.4 — Dueling Lines (Wedge Flag) | WIN | REPROVADO |
| 41 | SM12.4 — Dueling Lines (Wedge Flag) | WDO | APROVADO |
| 42 | SM12.5 — Fade the Overshoot | WIN | REPROVADO |
| 43 | SM12.5 — Fade the Overshoot | WDO | REPROVADO |
| 44 | SM12.6 — Retorno à Origem | WIN | APROVADO |
| 45 | SM12.6 — Retorno à Origem | WDO | REPROVADO |

---

## Resumo Geral

| Métrica | Valor |
|---|---|
| Total de Instâncias Testadas | 45 |
| Aprovadas | 21 |
| Reprovadas | 24 |
| Taxa de Aprovação | 47% |

---

**Legenda:**
- **APROVADO** = Passou no Gate de Qualidade (PF >= 1.30) e integra o portfólio ativo
- **APROVADO (condicional)** = PF excelente mas volume de trades abaixo do ideal (< 15 em 6 meses)
- **REPROVADO** = Não atingiu o critério mínimo de aprovação

---

Documento para impressão. Manos e Fernando, 03/08/2026.
