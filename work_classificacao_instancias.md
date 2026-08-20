# CLASSIFICAÇÃO DE VIABILIDADE — 68 INSTÂNCIAS

## CRITÉRIOS DE CLASSIFICAÇÃO

**VERDE (Viável AGORA):** Todos os dados necessários estão nos Parquets M5. Pode ser implementada e testada imediatamente.

**AMARELO (Viável com Limitação Declarada):** A lógica principal funciona com M5, mas algum filtro secundário (gate macro, operação intra-barra) precisa de simplificação ou proxy. Resultado terá margem de erro declarada.

**VERMELHO (Bloqueada):** Depende de dados que NÃO existem (book de ofertas, absorção passiva, iceberg orders) e NÃO tem proxy razoável. Não pode ser testada de forma confiável.

---

## SM1 — A CLÁSSICA (10 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 1.1 | Trend WIN | 🟢 VERDE | Todos os indicadores disponíveis (PRs, EMA21, VWAP, regime) |
| 1.2 | Trend WDO | 🟢 VERDE | Idem 1.1 |
| 1.3 | Consolidação WIN | 🟢 VERDE | Classificador de TR usa dados M5 |
| 1.4 | Consolidação WDO | 🟢 VERDE | Idem 1.3 |
| 1.5 | Maré Macro WIN | 🟡 AMARELO | Depende de EWZ/SP500 (dados externos — Yahoo Finance, viável de obter) |
| 1.6 | Maré Macro WDO | 🟡 AMARELO | Depende de DXY/Juros (dados externos — Yahoo Finance, viável de obter) |
| 1.7 | Absorção WIN | 🔴 VERMELHO | Depende de leitura de book (absorção passiva) — impossível em M5 |
| 1.8 | Absorção WDO | 🔴 VERMELHO | Idem 1.7 |
| 1.9 | Emendada WIN | 🟢 VERDE | Lógica de encadear trades usa apenas dados M5 |
| 1.10 | Emendada WDO | 🟢 VERDE | Idem 1.9 |

**Resumo SM1:** 6 VERDE, 2 AMARELO, 2 VERMELHO

---

## SM2 — TRADE DA BUNDA (6 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 2.1 | TDB Tendência WIN | 🟢 VERDE | Bandeira + rompimento de trendline — tudo em M5 |
| 2.2 | TDB Tendência WDO | 🟢 VERDE | Idem 2.1 |
| 2.3 | TDB Consolidação WIN | 🟢 VERDE | Classificador de TR + bandeira |
| 2.4 | TDB Consolidação WDO | 🟢 VERDE | Idem 2.3 |
| 2.5 | TDB Macro WIN | 🟡 AMARELO | Depende de EWZ/SP500 (Yahoo Finance) |
| 2.6 | TDB Macro WDO | 🟡 AMARELO | Depende de DXY/Juros (Yahoo Finance) |

**Resumo SM2:** 4 VERDE, 2 AMARELO, 0 VERMELHO

---

## SM3 — MOMENTUM (5 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 3.1 | Voltadinha WIN | 🟡 AMARELO | Opera INTRA-BARRA — heurística OHLC com margem de erro ~15% |
| 3.2 | Voltadinha WDO | 🟡 AMARELO | Idem 3.1 |
| 3.3 | Susto (Fechamento) WIN | 🟢 VERDE | Opera no fechamento da barra — perfeito para M5 |
| 3.4 | Susto (Fechamento) WDO | 🟢 VERDE | Idem 3.3 |
| 3.5 | Lotes Clonados | 🟢 VERDE | Extensão de 3.3/3.4 com adição de lote — M5 suficiente |

**Resumo SM3:** 3 VERDE, 2 AMARELO, 0 VERMELHO

---

## SM4 — PEDALA ROBINHO (4 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 4.1 | Pedala WIN | 🟢 VERDE | Falso rompimento + engolfo — tudo em M5 |
| 4.2 | Pedala WDO | 🟢 VERDE | Idem 4.1 |
| 4.3 | Pedala + Absorção WIN | 🔴 VERMELHO | Depende de iceberg/absorção — impossível em M5 |
| 4.4 | Pedala + Absorção WDO | 🔴 VERMELHO | Idem 4.3 |

**Resumo SM4:** 2 VERDE, 0 AMARELO, 2 VERMELHO

---

## SM5 — SEGUNDA BARRA (4 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 5.1 | Segunda Barra WIN | 🟡 AMARELO | Gatilho "último minuto" = proxy no Close da barra 1. Agregação M5→M15 viável |
| 5.2 | Segunda Barra WDO | 🟡 AMARELO | Idem 5.1 |
| 5.3 | Segunda Barra Macro WIN | 🟡 AMARELO | Idem 5.1 + depende de EWZ gap pré-mercado (Yahoo Finance) |
| 5.4 | Segunda Barra Macro WDO | 🟡 AMARELO | Idem 5.2 + depende de DXY gap pré-mercado (Yahoo Finance) |

**Resumo SM5:** 0 VERDE, 4 AMARELO, 0 VERMELHO

---

## SM6 — PULLBACK TREND (7 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 6.1 | H1/L1 Pullback WIN | 🟢 VERDE | EMA20, EMA220, ATR, measured move — tudo em M5 |
| 6.2 | H1/L1 Pullback WDO | 🟢 VERDE | Idem 6.1 |
| 6.3 | H1/L1 Tendência Forte WIN | 🟢 VERDE | Variação de 6.1 com filtro de tendência forte |
| 6.4 | H1/L1 Tendência Forte WDO | 🟢 VERDE | Idem 6.3 |
| 6.5 | H1/L1 + Macro WIN | 🟡 AMARELO | Depende de EWZ/SP500 (Yahoo Finance) |
| 6.6 | H1/L1 + Macro WDO | 🟡 AMARELO | Depende de DXY/Juros (Yahoo Finance) |
| 6.7 | Wedge Flag (H3/L3) | 🟢 VERDE | Contagem de pushes em M5 — viável |

**Resumo SM6:** 5 VERDE, 2 AMARELO, 0 VERMELHO

---

## SM7 — MOMENTUM BREAKOUT (6 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 7.1 | Breakout Trend WIN | 🟢 VERDE | EMA20, ATR, breakout_score, spike_size — tudo em M5 |
| 7.2 | Breakout Trend WDO | 🟢 VERDE | Idem 7.1 |
| 7.3 | Breakout Compressão WIN | 🟢 VERDE | Padrões de compressão detectáveis em M5 |
| 7.4 | Breakout Compressão WDO | 🟢 VERDE | Idem 7.3 |
| 7.5 | Gap Spike Abertura | 🟢 VERDE | Gap + spike na abertura — dados M5 suficientes |
| 7.6 | Breakout Pullback | 🟢 VERDE | Pullback após breakout — M5 suficiente |

**Resumo SM7:** 6 VERDE, 0 AMARELO, 0 VERMELHO
**Nota:** Timeframe adaptativo (M2) declarado como LIMITAÇÃO — usaremos M5 com nota de margem de erro em dias de ATR > 2x normal.

---

## SM8 — RANGE FADER (4 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 8.1 | Fade Range WIN | 🟢 VERDE | Terços do range, failed breakout — tudo em M5 |
| 8.2 | Fade Range WDO | 🟢 VERDE | Idem 8.1 |
| 8.3 | Fade + Absorção WIN | 🔴 VERMELHO | Depende de absorção/book — impossível em M5 |
| 8.4 | Fade + Absorção WDO | 🔴 VERMELHO | Idem 8.3 |

**Resumo SM8:** 2 VERDE, 0 AMARELO, 2 VERMELHO

---

## SM9 — BREAKOUT MODE (4 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 9.1 | Bilateral OCO WIN | 🟢 VERDE | Compressão + OCO — engine já suporta OCO |
| 9.2 | Bilateral OCO WDO | 🟢 VERDE | Idem 9.1 |
| 9.3 | Direcional Macro WIN | 🟡 AMARELO | Remove bilateralidade + gate macro (Yahoo Finance) |
| 9.4 | Direcional Macro WDO | 🟡 AMARELO | Idem 9.3 |

**Resumo SM9:** 2 VERDE, 2 AMARELO, 0 VERMELHO

---

## SM10 — MTR (6 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 10.1 | MTR Classic WIN | 🟢 VERDE | Trendlines, pivots, EMA20 — tudo em M5 |
| 10.2 | MTR Classic WDO | 🟢 VERDE | Idem 10.1 |
| 10.3 | MTR + Macro WIN | 🟡 AMARELO | Depende de EWZ/SP500 (Yahoo Finance) |
| 10.4 | MTR + Macro WDO | 🟡 AMARELO | Depende de DXY/Juros (Yahoo Finance) |
| 10.5 | MTR + Absorção WIN | 🔴 VERMELHO | Depende de absorção/book — impossível em M5 |
| 10.6 | MTR + Absorção WDO | 🔴 VERMELHO | Idem 10.5 |

**Resumo SM10:** 2 VERDE, 2 AMARELO, 2 VERMELHO

---

## SM11 — WEDGE (6 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 11.1 | Wedge Flag (a favor) | 🟢 VERDE | Contagem de pushes, overlap — M5 suficiente |
| 11.2 | Wedge Reversal | 🟢 VERDE | TL break + teste — M5 suficiente |
| 11.3 | Parabolic Wedge | 🟢 VERDE | TCL + give-up bars — M5 suficiente |
| 11.4 | Nested Wedge | 🟢 VERDE | Micro-wedge dentro de macro — M5 suficiente |
| 11.5 | Failed Wedge (S&R) | 🟢 VERDE | Stop-and-reverse — engine já suporta |
| 11.6 | Triangle Wedge | 🟢 VERDE | Apex + retorno — M5 suficiente |

**Resumo SM11:** 6 VERDE, 0 AMARELO, 0 VERMELHO

---

## SM12 — SPIKE & CHANNEL (6 instâncias)

| ID | Nome | Classificação | Justificativa |
|----|------|:-------------:|---------------|
| 12.1 | Trend from Open | 🟢 VERDE | Primeiras barras do dia — M5 suficiente |
| 12.2 | Micro Canal Ignição | 🟢 VERDE | Tight channel detection — M5 suficiente |
| 12.3 | Spike & Channel Padrão | 🟢 VERDE | Spike + canal + pullbacks — M5 suficiente |
| 12.4 | Broad Channel Scale-In | 🟢 VERDE | LIMIT escalonado na EMA20/TL — M5 suficiente |
| 12.5 | Fade Overshoot | 🟢 VERDE | Scalp contra overshoot — M5 suficiente |
| 12.6 | Retorno à Origem | 🟢 VERDE | Alvo magnético — M5 suficiente |

**Resumo SM12:** 6 VERDE, 0 AMARELO, 0 VERMELHO

---

## CONSOLIDAÇÃO GERAL

| Classificação | Quantidade | % do Total |
|:-------------:|:----------:|:----------:|
| 🟢 VERDE (Viável AGORA) | 44 | 64,7% |
| 🟡 AMARELO (Viável com Limitação) | 14 | 20,6% |
| 🔴 VERMELHO (Bloqueada) | 10 | 14,7% |
| **TOTAL** | **68** | **100%** |

### INSTÂNCIAS VERMELHAS (10 bloqueadas):
- 1.7, 1.8 (SM1 Absorção)
- 4.3, 4.4 (SM4 Absorção)
- 8.3, 8.4 (SM8 Absorção)
- 10.5, 10.6 (SM10 Absorção)

**Padrão:** TODAS as instâncias vermelhas dependem de leitura de absorção/book. São exatamente as instâncias com [GATE_CEREBRO_PENDENTE] do tipo F1 (fluxo).

### INSTÂNCIAS AMARELAS (14 com limitação):
- 6 dependem de dados macro (EWZ/SP500/DXY/Juros) — RESOLÚVEL via Yahoo Finance
- 4 dependem de gap pré-mercado (SM5) — RESOLÚVEL via Yahoo Finance
- 2 operam intra-barra (SM3 Voltadinha) — LIMITAÇÃO DECLARADA (heurística OHLC)
- 2 dependem de macro direcional (SM9) — RESOLÚVEL via Yahoo Finance

**Conclusão:** Se buscarmos os dados macro via Yahoo Finance, 12 das 14 amarelas viram VERDE. Sobram apenas 2 amarelas (SM3.1/3.2 Voltadinha) com limitação intrínseca do M5.
