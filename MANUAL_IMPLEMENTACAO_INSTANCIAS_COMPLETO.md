# MANUAL DE IMPLEMENTAÇÃO DE INSTÂNCIAS — VERSÃO EXAUSTIVA (ETAPA 4)

Este documento define a ordem, agrupamento, dependências, protocolo de calibração e critérios de aprovação para a implementação das 68 instâncias de trading no Framework de Backtest. Ele é o guia definitivo para toda a Etapa 4 do projeto.

**Status:** PARA APROVAÇÃO
**Data:** 19/07/2026
**Nível de Detalhe:** Exaustivo (Consolidação de todos os documentos de trabalho)

---

## CAPÍTULO 1 — CLASSIFICAÇÃO DE VIABILIDADE POR INSTÂNCIA

Das 68 instâncias mapeadas nos 12 Contratos de Interface, a viabilidade técnica foi avaliada individualmente com base nos dados disponíveis (Parquets M5, jul/2023 a jul/2026).

### 1.1 Critérios de Classificação

**🟢 VERDE (Viável AGORA):** Todos os dados necessários existem nos Parquets M5. A instância pode ser implementada, calibrada e validada imediatamente sem nenhuma dependência externa.

**🟡 AMARELO (Viável com Limitação Declarada):** A lógica principal funciona com M5, mas algum componente secundário requer dados externos (obtíveis via Yahoo Finance) ou simplificação (heurística intra-barra). O resultado terá uma margem de erro declarada e quantificada.

**🔴 VERMELHO (Bloqueada):** A instância depende de dados que NÃO existem nos Parquets e NÃO possuem proxy razoável. Especificamente: leitura de book de ofertas, absorção passiva, iceberg orders, e divergência agressão×deslocamento. Estas são impossíveis de modelar com dados OHLCV M5.

### 1.2 Classificação Detalhada por Setup-Mãe

#### SM1 — A Clássica (10 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 1.1 | Trend WIN | 🟢 | PRs (VWAP, EMA21, Pivô), regime, candle de força — tudo calculável em M5 |
| 1.2 | Trend WDO | 🟢 | Idem 1.1, apenas muda tick_size (0.5) e custos (R$2.40) |
| 1.3 | Consolidação WIN | 🟢 | Classificador is_trading_range usa amplitude/ATR e overlap — M5 suficiente |
| 1.4 | Consolidação WDO | 🟢 | Idem 1.3 |
| 1.5 | Maré Macro WIN | 🟡 | Gate: EWZ_is_aligned() AND SP500_is_aligned(). Dados obtíveis via Yahoo Finance (ETF EWZ intraday, ES futures) |
| 1.6 | Maré Macro WDO | 🟡 | Gate: DXY_is_aligned() AND Juros_are_aligned(). Dados obtíveis via Yahoo Finance (DX-Y.NYB, DI1F) |
| 1.7 | Absorção WIN | 🔴 | Gate: passive_absorption_defending(). Requer leitura de book L2 — impossível em M5 |
| 1.8 | Absorção WDO | 🔴 | Idem 1.7 |
| 1.9 | Emendada WIN | 🟢 | Lógica de encadear trades (next_bar_is_candle_forca) usa apenas dados M5 |
| 1.10 | Emendada WDO | 🟢 | Idem 1.9 |

**Resumo SM1:** 6 VERDE, 2 AMARELO, 2 VERMELHO

#### SM2 — Trade da Bunda (6 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 2.1 | TDB Tendência WIN | 🟢 | Bandeira (>=2 candles recuo + trendline) + rompimento — detectável em M5 |
| 2.2 | TDB Tendência WDO | 🟢 | Idem 2.1 |
| 2.3 | TDB Consolidação WIN | 🟢 | Classificador TR + bandeira dentro do range |
| 2.4 | TDB Consolidação WDO | 🟢 | Idem 2.3 |
| 2.5 | TDB Macro WIN | 🟡 | Gate macro EWZ/SP500 — Yahoo Finance |
| 2.6 | TDB Macro WDO | 🟡 | Gate macro DXY/Juros — Yahoo Finance |

**Resumo SM2:** 4 VERDE, 2 AMARELO, 0 VERMELHO

#### SM3 — Momentum (5 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 3.1 | Voltadinha WIN | 🟡 | Opera INTRA-BARRA (reteste dentro da barra M5). Heurística OHLC: se High > PR e Low < voltadinha, assume que houve reteste. Margem de erro estimada: ~15% de falsos positivos |
| 3.2 | Voltadinha WDO | 🟡 | Idem 3.1 |
| 3.3 | Susto (Fechamento) WIN | 🟢 | Opera no FECHAMENTO da barra — perfeito para M5 (score_4_tiques avaliado no close) |
| 3.4 | Susto (Fechamento) WDO | 🟢 | Idem 3.3 |
| 3.5 | Lotes Clonados | 🟢 | Extensão de 3.3/3.4 com adição de lote na barra seguinte — M5 suficiente |

**Resumo SM3:** 3 VERDE, 2 AMARELO, 0 VERMELHO

#### SM4 — Pedala Robinho (4 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 4.1 | Pedala WIN | 🟢 | Falso rompimento (barra 10Q + engolfo/descredenciamento) — detectável em M5 |
| 4.2 | Pedala WDO | 🟢 | Idem 4.1 |
| 4.3 | Pedala + Absorção WIN | 🔴 | Gate: detect_iceberg_order() OR divergencia_agressao_deslocamento() — impossível em M5 |
| 4.4 | Pedala + Absorção WDO | 🔴 | Idem 4.3 |

**Resumo SM4:** 2 VERDE, 0 AMARELO, 2 VERMELHO

#### SM5 — Segunda Barra (4 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 5.1 | Segunda Barra WIN | 🟡 | Gatilho "último minuto da barra 1" = proxy no Close. Agregação M5→M15 viável (3 barras M5 = 1 M15) |
| 5.2 | Segunda Barra WDO | 🟡 | Idem 5.1 |
| 5.3 | Segunda Barra Macro WIN | 🟡 | Idem 5.1 + gate EWZ gap pré-mercado (Yahoo Finance) |
| 5.4 | Segunda Barra Macro WDO | 🟡 | Idem 5.2 + gate DXY gap pré-mercado (Yahoo Finance) |

**Resumo SM5:** 0 VERDE, 4 AMARELO, 0 VERMELHO

#### SM6 — Pullback Trend (7 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 6.1 | H1/L1 Pullback WIN | 🟢 | EMA20, EMA220, ATR, measured move, pullback depth — tudo em M5 |
| 6.2 | H1/L1 Pullback WDO | 🟢 | Idem 6.1 |
| 6.3 | H1/L1 Tendência Forte WIN | 🟢 | Variação com filtro EMA20 slope > threshold |
| 6.4 | H1/L1 Tendência Forte WDO | 🟢 | Idem 6.3 |
| 6.5 | H1/L1 + Macro WIN | 🟡 | Gate macro EWZ/SP500 — Yahoo Finance |
| 6.6 | H1/L1 + Macro WDO | 🟡 | Gate macro DXY/Juros — Yahoo Finance |
| 6.7 | Wedge Flag (H3/L3) | 🟢 | Contagem de 3 pushes em M5 — viável |

**Resumo SM6:** 5 VERDE, 2 AMARELO, 0 VERMELHO

#### SM7 — Momentum Breakout (6 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 7.1 | Breakout Trend WIN | 🟢 | EMA20, ATR, breakout_score (body/range/tail/volume), spike_size — tudo em M5 |
| 7.2 | Breakout Trend WDO | 🟢 | Idem 7.1 |
| 7.3 | Breakout Compressão WIN | 🟢 | Padrões ii, TTR, triângulo — detectáveis em M5 |
| 7.4 | Breakout Compressão WDO | 🟢 | Idem 7.3 |
| 7.5 | Gap Spike Abertura [WIN] | 🟢 | Gap + spike nas primeiras barras (Apenas WIN) |
| 7.6 | Breakout Pullback [WIN] | 🟢 | Pullback após breakout com validade 1 barra (Apenas WIN) |

**Resumo SM7:** 6 VERDE, 0 AMARELO, 0 VERMELHO
**Nota:** Timeframe adaptativo M2 (ATR > 2x) declarado como LIMITAÇÃO — usaremos M5 com nota.

#### SM8 — Range Fader (4 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 8.1 | Fade Range WIN | 🟢 | Terços do range, failed breakout, second entry — tudo em M5 |
| 8.2 | Fade Range WDO | 🟢 | Idem 8.1 |
| 8.3 | Fade + Absorção WIN | 🔴 | Gate: absorção passiva no extremo do range — impossível em M5 |
| 8.4 | Fade + Absorção WDO | 🔴 | Idem 8.3 |

**Resumo SM8:** 2 VERDE, 0 AMARELO, 2 VERMELHO

#### SM9 — Breakout Mode (4 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 9.1 | Bilateral OCO WIN | 🟢 | Compressão + OCO bilateral — engine já suporta (Sprint 1) |
| 9.2 | Bilateral OCO WDO | 🟢 | Idem 9.1 |
| 9.3 | Direcional Macro WIN | 🟡 | Remove bilateralidade + gate macro EWZ/SP500 |
| 9.4 | Direcional Macro WDO | 🟡 | Remove bilateralidade + gate macro DXY/Juros |

**Resumo SM9:** 2 VERDE, 2 AMARELO, 0 VERMELHO

#### SM10 — MTR (6 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 10.1 | MTR Classic WIN | 🟢 | Trendlines, swing pivots, EMA20, TL break — tudo em M5 |
| 10.2 | MTR Classic WDO | 🟢 | Idem 10.1 |
| 10.3 | MTR + Macro WIN | 🟡 | Gate macro EWZ/SP500 — Yahoo Finance |
| 10.4 | MTR + Macro WDO | 🟡 | Gate macro DXY/Juros — Yahoo Finance |
| 10.5 | MTR + Absorção WIN | 🔴 | Gate: absorção no teste do extremo — impossível em M5 |
| 10.6 | MTR + Absorção WDO | 🔴 | Idem 10.5 |

**Resumo SM10:** 2 VERDE, 2 AMARELO, 2 VERMELHO

#### SM11 — Wedge (6 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 11.1 | Wedge Flag (a favor) | 🟢 | Contagem de pushes, overlap, TCL — M5 suficiente |
| 11.2 | Wedge Reversal | 🟢 | TL break + teste do extremo — M5 suficiente |
| 11.3 | Parabolic Wedge | 🟢 | TCL + give-up bars — M5 suficiente |
| 11.4 | Nested Wedge | 🟢 | Micro-wedge dentro de macro — M5 suficiente |
| 11.5 | Failed Wedge (S&R) | 🟢 | Stop-and-reverse — engine já suporta (Sprint 1) |
| 11.6 | Triangle Wedge | 🟢 | Apex + retorno em contexto de final flag — M5 suficiente |

**Resumo SM11:** 6 VERDE, 0 AMARELO, 0 VERMELHO

#### SM12 — Spike & Channel (6 instâncias)

| ID | Nome | Cor | Justificativa Detalhada |
|----|------|:---:|-------------------------|
| 12.1 | Trend from Open | 🟢 | Primeiras 1-3 barras do dia — M5 suficiente |
| 12.2 | Micro Canal Ignição | 🟢 | Tight channel (5-8 barras, overlap alto) — M5 suficiente |
| 12.3 | Spike & Channel Padrão | 🟢 | Spike + canal + pullbacks H2/L2 — M5 suficiente |
| 12.4 | Dueling Lines (Wedge Flag) | 🟢 | Lógica M5 de canal amplo |
| 12.5 | Fade Overshoot | 🟢 | Scalp contra overshoot com time stop 3 barras — M5 suficiente |
| 12.6 | Retorno à Origem | 🟢 | Alvo magnético = origem do canal — M5 suficiente |

**Resumo SM12:** 6 VERDE, 0 AMARELO, 0 VERMELHO

### 1.3 Consolidação Geral

| Classificação | Quantidade | % do Total |
|:-------------:|:----------:|:----------:|
| 🟢 VERDE (Viável AGORA) | 44 | 64,7% |
| 🟡 AMARELO (Viável com Limitação) | 16 | 23,5% |
| 🔴 VERMELHO (Bloqueada) | 8 | 11,8% |
| **TOTAL** | **68** | **100%** |

**Padrão identificado:** TODAS as 8 instâncias vermelhas dependem de leitura de absorção/book (gate tipo F1). São exatamente as instâncias marcadas com [GATE_CEREBRO_PENDENTE] nos CIs.

**Conclusão prática:** Se buscarmos dados macro via Yahoo Finance, 14 das 16 amarelas viram VERDE. Sobram apenas 2 amarelas (SM3.1/3.2 Voltadinha) com limitação intrínseca do M5 (heurística OHLC).

---

## CAPÍTULO 2 — HIERARQUIA DE HERANÇA E REUSO DE CÓDIGO

### 2.1 Princípio Arquitetural

Cada Setup-Mãe terá UMA classe-base que encapsula toda a lógica comum. As instâncias são variações parametrizadas dessa classe (não classes separadas). Isso reduz drasticamente o código e facilita manutenção futura.

### 2.2 Árvore de Herança Completa

```text
BaseStrategy (framework/strategies/base_strategy.py) — JÁ EXISTE
│
├── SM1Base (sm1_a_classica.py) — JÁ EXISTE (~460 linhas)
│   ├── SM1_Trend(asset=WIN)         → Instância 1.1
│   ├── SM1_Trend(asset=WDO)         → Instância 1.2
│   ├── SM1_Consol(asset=WIN)        → Instância 1.3
│   ├── SM1_Consol(asset=WDO)        → Instância 1.4
│   ├── SM1_Macro(asset=WIN)         → Instância 1.5 [AMARELO]
│   ├── SM1_Macro(asset=WDO)         → Instância 1.6 [AMARELO]
│   ├── SM1_Emendada(asset=WIN)      → Instância 1.9
│   └── SM1_Emendada(asset=WDO)      → Instância 1.10
│
├── SM2Base (sm2_trade_da_bunda.py) — HERDA DICIONÁRIO DE SM1 (~200 linhas)
│   ├── SM2_Trend(asset=WIN)         → Instância 2.1
│   ├── SM2_Trend(asset=WDO)         → Instância 2.2
│   ├── SM2_Consol(asset=WIN)        → Instância 2.3
│   ├── SM2_Consol(asset=WDO)        → Instância 2.4
│   ├── SM2_Macro(asset=WIN)         → Instância 2.5 [AMARELO]
│   └── SM2_Macro(asset=WDO)         → Instância 2.6 [AMARELO]
│
├── SM3Base (sm3_momentum.py) — INDEPENDENTE (~250 linhas)
│   ├── SM3_Voltadinha(asset=WIN)    → Instância 3.1 [AMARELO]
│   ├── SM3_Voltadinha(asset=WDO)    → Instância 3.2 [AMARELO]
│   ├── SM3_Susto(asset=WIN)         → Instância 3.3
│   ├── SM3_Susto(asset=WDO)         → Instância 3.4
│   └── SM3_Clonados(asset=WIN/WDO)  → Instância 3.5
│
├── SM4Base (sm4_pedala_robinho.py) — USA DICIONÁRIO SM1 (~180 linhas)
│   ├── SM4_Pedala(asset=WIN)        → Instância 4.1
│   └── SM4_Pedala(asset=WDO)        → Instância 4.2
│
├── SM5Base (sm5_segunda_barra.py) — INDEPENDENTE (~220 linhas)
│   ├── SM5_SegundaBarra(asset=WIN)  → Instância 5.1 [AMARELO]
│   ├── SM5_SegundaBarra(asset=WDO)  → Instância 5.2 [AMARELO]
│   ├── SM5_Macro(asset=WIN)         → Instância 5.3 [AMARELO]
│   └── SM5_Macro(asset=WDO)         → Instância 5.4 [AMARELO]
│
├── SM6Base (sm6_pullback_trend.py) — INDEPENDENTE (~500 linhas)
│   ├── SM6_H1L1(asset=WIN)          → Instância 6.1
│   ├── SM6_H1L1(asset=WDO)          → Instância 6.2
│   ├── SM6_TendForte(asset=WIN)     → Instância 6.3
│   ├── SM6_TendForte(asset=WDO)     → Instância 6.4
│   ├── SM6_Macro(asset=WIN)         → Instância 6.5 [AMARELO]
│   ├── SM6_Macro(asset=WDO)         → Instância 6.6 [AMARELO]
│   └── SM6_WedgeFlag()              → Instância 6.7
│
├── SM7Base (sm7_momentum_breakout.py) — INDEPENDENTE (~550 linhas)
│   ├── SM7_Trend(asset=WIN)         → Instância 7.1
│   ├── SM7_Trend(asset=WDO)         → Instância 7.2
│   ├── SM7_Compress(asset=WIN)      → Instância 7.3
│   ├── SM7_Compress(asset=WDO)      → Instância 7.4
│   ├── SM7_GapSpike()               → Instância 7.5
│   └── SM7_BkPullback()             → Instância 7.6
│
├── SM8Base (sm8_range_fader.py) — INDEPENDENTE (~350 linhas)
│   ├── SM8_Fade(asset=WIN)          → Instância 8.1
│   └── SM8_Fade(asset=WDO)          → Instância 8.2
│
├── SM9Base (sm9_breakout_mode.py) — INDEPENDENTE (~400 linhas)
│   ├── SM9_Bilateral(asset=WIN)     → Instância 9.1
│   ├── SM9_Bilateral(asset=WDO)     → Instância 9.2
│   ├── SM9_Direcional(asset=WIN)    → Instância 9.3 [AMARELO]
│   └── SM9_Direcional(asset=WDO)    → Instância 9.4 [AMARELO]
│
├── SM10Base (sm10_mtr.py) — INDEPENDENTE (~400 linhas)
│   ├── SM10_Classic(asset=WIN)      → Instância 10.1
│   ├── SM10_Classic(asset=WDO)      → Instância 10.2
│   ├── SM10_Macro(asset=WIN)        → Instância 10.3 [AMARELO]
│   └── SM10_Macro(asset=WDO)        → Instância 10.4 [AMARELO]
│
├── SM11Base (sm11_wedge.py) — INDEPENDENTE (~450 linhas)
│   ├── SM11_Flag()                  → Instância 11.1
│   ├── SM11_Reversal()              → Instância 11.2
│   ├── SM11_Parabolic()             → Instância 11.3
│   ├── SM11_Nested()                → Instância 11.4
│   ├── SM11_Failed()                → Instância 11.5
│   └── SM11_Triangle()              → Instância 11.6
│
└── SM12Base (sm12_spike_channel.py) — INDEPENDENTE (~500 linhas)
    ├── SM12_TrendFromOpen()         → Instância 12.1
    ├── SM12_MicroCanal()            → Instância 12.2
    ├── SM12_SpikeChannel()          → Instância 12.3
    ├── SM12_DuelingLines()          → Instância 12.4
    ├── SM12_FadeOvershoot()         → Instância 12.5
    └── SM12_RetornoOrigem()         → Instância 12.6
```

### 2.3 Módulos Compartilhados (Helpers)

Para evitar duplicação entre famílias que compartilham conceitos, serão criados 5 módulos de funções puras:

**1. `helpers/pattern_detection.py` (~200 linhas)**
Funções usadas por múltiplas famílias:
- `is_candle_forca(bar, params)` → SM1, SM2, SM4
- `is_bandeira(bars, direction)` → SM2
- `is_trading_range(bars, atr)` → SM1, SM2, SM4, SM8
- `is_broad_channel(bars, ema20)` → SM1, SM6, SM7, SM12
- `is_breakout_bar(bar)` → SM7, SM9
- `is_three_pushes(bars, direction)` → SM6, SM11, SM12
- `is_tl_break(bars, trendline)` → SM10, SM11
- `is_failed_breakout(bars, level)` → SM4, SM8

**2. `helpers/regime_classifier.py` (~150 linhas)**
Classificador unificado de regime de mercado:
- `classify_regime(bars, ema20, atr)` → retorna enum: TREND_STRONG, TREND_WEAK, RANGE_TIGHT, RANGE_BROAD, SPIKE, CHANNEL, BARB_WIRE

**3. `helpers/pr_calculator.py` (~100 linhas)**
Cálculo de Pontos de Referência (PRs do João Homem):
- `calculate_all_prs(bars, daily_data)` → dict com VWAP Mensal, SMA200, Ajuste, VWAP Semanal, VWAP Diária, EMA21, Pivô, Max/Min/Close Anterior, Gap Abertura

**4. `helpers/trendline_engine.py` (~150 linhas)**
Detecção e tracking de trendlines (Brooks):
- `detect_trendline(pivots, direction)` → Trendline object
- `is_tl_broken(bar, trendline)` → bool
- `get_tcl(trendline)` → Trend Channel Line (paralela)
- `update_trendline(pivots, trendline)` → Trendline atualizada

**5. `helpers/macro_gate.py` (~80 linhas)**
Filtros macro (ativados na Onda 5):
- `check_ewz_aligned(timestamp, direction)` → bool
- `check_dxy_aligned(timestamp, direction)` → bool
- `check_sp500_aligned(timestamp, direction)` → bool
- `check_juros_aligned(timestamp, direction)` → bool

### 2.4 Estimativa de Complexidade por Classe-Base

| Classe | Linhas Estimadas | Complexidade | Justificativa |
|--------|:----------------:|:------------:|---------------|
| SM1Base | ~460 | ALTA | JÁ EXISTE — referência para as demais |
| SM2Base | ~200 | MÉDIA | Herda muito de SM1, adiciona bandeira e trendline de recuo |
| SM3Base | ~250 | MÉDIA | Lógica própria mas simples (assimetria + stop financeiro fixo) |
| SM4Base | ~180 | BAIXA | Herda dicionário SM1, lógica curta (armadilha/falso rompimento) |
| SM5Base | ~220 | MÉDIA | Lógica de abertura, agregação M5→M15, janela temporal restrita |
| SM6Base | ~500 | MUITO ALTA | 14 vetos, rearme automático, TBTL, truque de risco, 7 instâncias |
| SM7Base | ~550 | MUITO ALTA | 4 regimes, 3 modos entrada, hard stop, invalidação rápida, handoff |
| SM8Base | ~350 | ALTA | Terços do range, stop-and-reverse, time stop, fade |
| SM9Base | ~400 | ALTA | OCO bilateral, double stop, reversão com dobragem de lote |
| SM10Base | ~400 | ALTA | Máquina de estados expandida (5 estados), rearme, reentrada |
| SM11Base | ~450 | ALTA | Estado COUNTING, 6 subtipos de wedge, failed wedge S&R |
| SM12Base | ~500 | MUITO ALTA | Máquina transversal (4 fases), scale-in escalonado, handoff |
| Helpers | ~680 | MÉDIA | Funções puras compartilhadas (5 módulos) |
| **TOTAL ESTIMADO** | **~5.740** | | |

### 2.5 Dependências entre Classes (Grafo)

```text
SM2Base ──depends──> SM1Base (dicionário: is_candle_forca, lista_PR, zona_de_briga)
SM4Base ──depends──> SM1Base (dicionário: is_candle_forca, is_barra_10Q)
SM4Base ──shared_state──> SM1Base (trava disciplinar: precisa saber se SM1 perdeu no dia)
SM7Base ──handoff──> SM12Base (transfere posição quando canal se estabelece)
SM10Base ──precedence──> SM12Base (SM10 tem prioridade em exaustão de canal)
SM11Base ──S&R_internal──> SM11Base (11.5 Failed Wedge reverte 11.2)
SM9Base ──sequential──> SM7Base (spike→compressão, sem conflito)
```

**Implicação prática:** SM2 e SM4 DEVEM ser implementadas DEPOIS de SM1. SM12 DEVE ser implementada DEPOIS de SM7 (handoff). SM10 DEVE ser implementada ANTES de SM12 (precedência).

---

## CAPÍTULO 3 — ORDEM DE IMPLEMENTAÇÃO (AS 7 ONDAS)

### 3.1 Critérios para Definir a Ordem

1. **Complexidade crescente** — começar pelas mais simples para validar o framework progressivamente
2. **Reuso de código** — implementar primeiro as que criam infraestrutura reutilizável (helpers)
3. **Independência de dados** — priorizar VERDE sobre AMARELO sobre VERMELHO
4. **Valor informacional** — priorizar famílias que testam capacidades novas do engine
5. **Dependências entre famílias** — respeitar a cadeia SM1→SM2→SM4 e SM7→SM12

### 3.2 Onda 1: "Bloco João — Fundação" (14 instâncias VERDES)

**Justificativa:** São as mais simples (Bloco 1 do João Homem), já temos SM1 como referência, e testam o fluxo básico do framework (LIMIT, STOP, MARKET, trailing por PR, parciais, trava disciplinar).

**Pré-requisitos:** Criar `pattern_detection.py`, `regime_classifier.py`, `pr_calculator.py`

| Ordem | Família | Instâncias | O que Testa no Engine |
|:-----:|---------|:----------:|------------------------|
| 1 | SM1 (ajustes) | 1.1-1.4, 1.9-1.10 (6) | Regime consolidação, emendada |
| 2 | SM2 | 2.1-2.4 (4) | Bandeira, trendline de recuo, payoff 1:1 |
| 3 | SM4 | 4.1-4.2 (2) | Falso rompimento, trava disciplinar, Kelly |
| 4 | SM3 | 3.3-3.5 (3) | Stop financeiro fixo, assimetria, lotes clonados |

**Total Onda 1:** 15 instâncias (SM1 já existe, precisa de ajustes + 9 novas implementações)
**Entregável:** Relatório de backtest do Bloco 1 completo (instâncias VERDES)
**Tempo estimado:** 2-3 sessões

### 3.3 Onda 2: "Brooks Pullback & Breakout" (11 instâncias VERDES)

**Justificativa:** SM6 e SM7 são as famílias mais ricas do Bloco 2 (Brooks) e testam capacidades avançadas que nenhuma outra família usa: rearme automático de ordens, hard stop de emergência, invalidação rápida, handoff entre instâncias, e o conflito SM6 vs SM7 no Portfolio Manager.

**Pré-requisitos:** Criar `trendline_engine.py`. SM7 deve ser implementada ANTES de SM12.

| Ordem | Família | Instâncias | O que Testa no Engine |
|:-----:|---------|:----------:|------------------------|
| 5 | SM6 | 6.1-6.4, 6.7 (5) | Rearme automático, TBTL, measured move, scale-out 50/25/25, truque de risco, lotes clonados |
| 6 | SM7 | 7.1-7.6 (6) | 4 regimes de contexto, 3 modos de entrada, hard stop 300pts, invalidação rápida, trailing por degraus |

**Total Onda 2:** 11 instâncias
**Entregável:** Relatório SM6+SM7, teste do conflito SM6 vs SM7 no Portfolio Manager
**Tempo estimado:** 2-3 sessões

### 3.4 Onda 3: "Brooks Range & Compressão" (4 instâncias VERDES)

**Justificativa:** SM8 e SM9 testam mecanismos únicos que precisam ser validados antes de SM11 (que também usa Stop-and-Reverse): terços do range, time stop por trade, OCO bilateral, double stop com dobragem de lote.

| Ordem | Família | Instâncias | O que Testa no Engine |
|:-----:|---------|:----------:|------------------------|
| 7 | SM8 | 8.1-8.2 (2) | Stop-and-reverse, time stop (5 barras), terços do range, fade, anulação por doji |
| 8 | SM9 | 9.1-9.2 (2) | OCO bilateral, double stop, reversão com dobragem, regra Aranha, regra 80/50 |

**Total Onda 3:** 4 instâncias
**Entregável:** Relatório SM8+SM9, validação do mecanismo S&R e OCO no engine
**Tempo estimado:** 1-2 sessões

### 3.5 Onda 4: "Brooks Reversão & Estrutura" (14 instâncias VERDES)

**Justificativa:** SM10, SM11 e SM12 são as mais complexas do projeto (máquinas de estado expandidas, contagem progressiva de pushes, ciclo transversal de vida do canal). Precisam de SM7 (handoff) e SM8 (S&R) já prontas e validadas.

| Ordem | Família | Instâncias | O que Testa no Engine |
|:-----:|---------|:----------:|------------------------|
| 9 | SM10 | 10.1-10.2 (2) | Máquina expandida (5 estados), rearme automático, reentrada após lateralização |
| 10 | SM11 | 11.1-11.6 (6) | Estado COUNTING (contagem de pushes), 6 subtipos, failed wedge S&R, give-up bars |
| 11 | SM12 | 12.1-12.6 (6) | Ciclo transversal (SPIKE→CHANNEL→EXHAUSTION), scale-in escalonado, handoff SM7→SM12 |

**Total Onda 4:** 14 instâncias
**Entregável:** Relatório SM10+SM11+SM12, validação do handoff SM7→SM12 e precedência SM10>SM12
**Tempo estimado:** 3-4 sessões

### 3.6 Onda 5: "Dados Externos — Macro" (12 instâncias AMARELAS → VERDES)

**Justificativa:** Só pode ser executada DEPOIS de obter dados macro via Yahoo Finance. Implementa o `macro_gate.py` e ativa as instâncias que dependem de EWZ/SP500/DXY/Juros.

| Ordem | Tarefa | Instâncias | Dados Necessários |
|:-----:|--------|:----------:|-------------------|
| 12 | fetch_macro_data.py | — | EWZ (intraday 5min), DXY (intraday), DI1F (diário), ES (intraday) |
| 13 | SM1 Macro | 1.5-1.6 (2) | EWZ/SP500 (WIN), DXY/Juros (WDO) |
| 14 | SM2 Macro | 2.5-2.6 (2) | Idem |
| 15 | SM5 | 5.1-5.4 (4) | Gap pré-mercado EWZ/DXY + agregação M15 |
| 16 | SM6 Macro | 6.5-6.6 (2) | EWZ/SP500 (WIN), DXY/Juros (WDO) |
| 17 | SM9 Direcional | 9.3-9.4 (2) | Macro direcional (remove bilateralidade) |
| 18 | SM10 Macro | 10.3-10.4 (2) | EWZ/SP500 (WIN), DXY/Juros (WDO) |

**Total Onda 5:** 12 instâncias + 1 script de download
**Entregável:** Relatório comparativo (com macro vs sem macro — mede o valor informacional do gate)
**Tempo estimado:** 1-2 sessões

### 3.7 Onda 6: "Intra-Barra — Limitação Declarada" (2 instâncias AMARELAS)

**Justificativa:** SM3.1/3.2 (Voltadinha) operam DENTRO da barra M5 (reteste microestrutural). Implementamos com heurística OHLC e declaramos margem de erro de ~15%.

| Ordem | Família | Instâncias | Limitação |
|:-----:|---------|:----------:|-----------|
| 19 | SM3 Voltadinha | 3.1-3.2 (2) | Heurística: se High > PR e Low < ponto_voltadinha → assume reteste. Falsos positivos estimados em ~15% |

**Total Onda 6:** 2 instâncias
**Entregável:** Relatório com nota de limitação e análise de sensibilidade
**Tempo estimado:** 0.5 sessão

### 3.8 Onda 7: "Bloqueadas — Absorção" (10 instâncias VERMELHAS)

**Justificativa:** Estas instâncias dependem de leitura de book/absorção que é IMPOSSÍVEL em M5. Serão documentadas como "não-testáveis na rodada atual" e reservadas para quando/se tivermos dados de book (Times & Trades, Level 2).

| Instâncias Adiadas | Motivo | Condição de Desbloqueio |
|--------------------|--------|-------------------------|
| 1.7, 1.8 (SM1 Absorção) | passive_absorption_defending() | Dados T&T ou L2 |
| 4.3, 4.4 (SM4 Absorção) | detect_iceberg_order() | Dados T&T ou L2 |
| 8.3, 8.4 (SM8 Absorção) | absorção no extremo do range | Dados T&T ou L2 |
| 10.5, 10.6 (SM10 Absorção) | absorção no teste do extremo | Dados T&T ou L2 |

**Total Onda 7:** 10 instâncias (NÃO IMPLEMENTADAS)
**Entregável:** Documento declarando a limitação e condições para desbloqueio futuro

### 3.9 Resumo Consolidado

| Onda | Foco | Instâncias | Acumulado | Pré-Requisitos |
|:----:|------|:----------:|:---------:|----------------|
| 1 | Bloco João (fundação) | 15 | 15 | Helpers 1-3 |
| 2 | Brooks Pullback & Breakout | 11 | 26 | Helper 4 (trendline) |
| 3 | Brooks Range & Compressão | 4 | 30 | — |
| 4 | Brooks Reversão & Estrutura | 14 | 44 | SM7 e SM8 prontas |
| 5 | Dados Externos (Macro) | 12 | 56 | Helper 5 (macro_gate) + Yahoo Finance |
| 6 | Intra-Barra (Limitação) | 2 | 58 | — |
| 7 | Bloqueadas (Absorção) | 10 | — | Dados T&T/L2 (futuro) |
| **TOTAL IMPLEMENTÁVEL** | | **58** | | |

### 3.10 Helpers — Ordem de Criação

| Helper | Criado ANTES de | Usado por |
|--------|-----------------|-----------|
| `pattern_detection.py` | Onda 1 | SM1, SM2, SM4, SM7, SM8, SM9 |
| `regime_classifier.py` | Onda 1 | Todas as famílias |
| `pr_calculator.py` | Onda 1 | SM1, SM2, SM3, SM4, SM5 |
| `trendline_engine.py` | Onda 2 | SM6, SM7, SM10, SM11, SM12 |
| `macro_gate.py` | Onda 5 | SM1, SM2, SM5, SM6, SM9, SM10 |

---

## CAPÍTULO 4 — PROTOCOLO DE CALIBRAÇÃO (WALK-FORWARD)

### 4.1 Divisão de Dados

| Período | Função | Datas | Dias Úteis | Barras M5 |
|---------|--------|-------|:----------:|:---------:|
| **In-Sample (IS)** | Calibração de parâmetros | jul/2023 a dez/2024 | ~375 | ~40.500 |
| **Out-of-Sample (OOS)** | Validação (intocável) | jan/2025 a jul/2026 | ~375 | ~40.500 |

**Regra Inviolável:** O período OOS (jan/2025 a jul/2026) NUNCA é usado para ajustar parâmetros. Ele existe APENAS para validar que a instância não está overfitada.

### 4.2 Método Escolhido: Walk-Forward Anchored

Treinar no IS completo e testar no OOS completo. Se a degradação IS→OOS for aceitável (< 30% no Profit Factor), a instância é APROVADA.

**Por que NÃO usar Walk-Forward Rolling:** Com apenas 3 anos de dados e instâncias que operam ~1 trade/dia, não temos amostra suficiente para dividir em múltiplas janelas rolling. O método anchored é mais robusto para amostras pequenas.

### 4.3 O que é Calibrável (e o que NÃO é)

**NÃO CALIBRÁVEL (fixo pela especificação — vem do João/Brooks):**
- Lógica de entrada (gatilho, condições de armamento)
- Tipo de ordem (LIMIT/STOP/MARKET)
- Direção do trade (compra/venda)
- Regras de gestão (trailing, parciais, S&R)
- Estrutura da máquina de estados

**CALIBRÁVEL (otimizável no IS):**
- Parâmetros numéricos de filtro (limiares de amplitude, multiplicadores)
- Horários de corte (início/fim da janela de operação)
- Tamanho mínimo de padrão (amplitude mínima em pontos, número de barras)
- Payoff mínimo aceitável (R:R mínimo)
- Parâmetros de time stop (número de barras)

### 4.4 Tabela Completa de Parâmetros Calibráveis por Família

| Família | Parâmetro | Descrição | Range WIN | Range WDO | Steps |
|---------|-----------|-----------|:---------:|:---------:|:-----:|
| SM1 | PARAM_BODY_PCT | % mínimo de corpo no candle de força | 55-80% | 55-80% | 4 |
| SM1 | PARAM_RANGE_MULT | Multiplicador de amplitude vs média | 1.2-2.0 | 1.2-2.0 | 5 |
| SM1 | PARAM_MIN_RANGE_PTS | Amplitude mínima em pontos | 80-200 | 3-7 | 4 |
| SM1 | PARAM_ZONA_OFFSET | Offset da zona de briga em pontos | 15-40 | 1-3 | 5 |
| SM2 | PARAM_MIN_PAYOFF | R:R mínimo aceitável | 0.8-1.5 | 0.8-1.5 | 4 |
| SM2 | PARAM_MAX_CANDLES_BANDEIRA | Máximo de candles no recuo | 3-6 | 3-6 | 4 |
| SM2 | PARAM_RECUO_MAX_PCT | Profundidade máxima do recuo | 40-60% | 40-60% | 5 |
| SM3 | PARAM_LIMIAR_ASSIMETRIA | Multiplicador para detectar assimetria | 1.5-3.0 | 1.5-3.0 | 7 |
| SM3 | PARAM_STOP_FINANCEIRO | Stop fixo em pontos | 100-250 | 5-15 | 7 |
| SM3 | PARAM_MAX_VOLTADINHA_PCT | % máximo de retração na voltadinha | 20-40% | 20-40% | 5 |
| SM4 | PARAM_LIMIAR_ISCA | Multiplicador para detectar isca | 2.0-3.5 | 2.0-3.5 | 4 |
| SM4 | PARAM_STOP_TICKS | Distância do stop em ticks | 1-3 | 1-3 | 3 |
| SM5 | PARAM_MIN_AMPLITUDE_ABERTURA | Multiplicador vs média de aberturas | 1.0-2.0 | 1.0-2.0 | 5 |
| SM5 | PARAM_VOLUME_MIN | Multiplicador de volume mínimo | 1.5-3.0 | 1.5-3.0 | 4 |
| SM6 | PARAM_EXPIRACAO_BARRAS | Validade da ordem pendente | 1-3 | 1-3 | 3 |
| SM6 | PARAM_PROFUNDIDADE_MAX | Profundidade máxima do pullback | 40-70% | 40-70% | 7 |
| SM6 | PARAM_RISCO_PCT | % do capital por trade | 1-3% | 1-3% | 3 |
| SM6 | PARAM_TBTL_BARRAS | Barras para regra TBTL | 8-12 | 8-12 | 5 |
| SM7 | PARAM_BREAKOUT_SCORE_MIN | Score mínimo para breakout válido | 4-6 | 4-6 | 3 |
| SM7 | PARAM_HARD_STOP | Stop de emergência em pontos | 200-400 | 10-20 | 5 |
| SM7 | PARAM_INVALIDACAO_RAPIDA | Ativar saída antecipada por reversão | T/F | T/F | 2 |
| SM8 | PARAM_TIME_STOP_BARRAS | Barras para time stop | 3-7 | 3-7 | 5 |
| SM8 | PARAM_MIN_RANGE_BARRAS | Mínimo de barras para confirmar TR | 10-30 | 10-30 | 5 |
| SM8 | PARAM_OVERLAP_MIN | Overlap mínimo entre barras para TR | 60-80% | 60-80% | 5 |
| SM9 | PARAM_PATTERN_MIN_HEIGHT | Altura mínima da compressão | 50-150 | 3-8 | 5 |
| SM9 | PARAM_TIME_STOP | Barras para time stop OCO | 3-5 | 3-5 | 3 |
| SM9 | PARAM_DOUBLE_STOP | Ativar reversão com dobragem | T/F | T/F | 2 |
| SM10 | PARAM_RR_MIN | R:R mínimo obrigatório | 1.5-3.0 | 1.5-3.0 | 4 |
| SM10 | PARAM_REARME_MAX | Máximo de rearmes permitidos | 1-3 | 1-3 | 3 |
| SM10 | PARAM_LATERAL_BARRAS | Barras para detectar lateralização | 15-30 | 15-30 | 4 |
| SM11 | PARAM_MIN_PUSHES | Mínimo de pushes para wedge | 3-5 | 3-5 | 3 |
| SM11 | PARAM_OVERLAP_MIN | Overlap mínimo entre pushes | 50-80% | 50-80% | 7 |
| SM11 | PARAM_GIVE_UP_BARRAS | Barras sem follow-through para abortar | 2-4 | 2-4 | 3 |
| SM12 | PARAM_SPIKE_MIN_SIZE | Tamanho mínimo do spike em pontos | 100-300 | 5-15 | 5 |
| SM12 | PARAM_CHANNEL_MIN_BARRAS | Barras mínimas para confirmar canal | 5-15 | 5-15 | 6 |
| SM12 | PARAM_SCALE_IN_LEVELS | Número de níveis de scale-in | 2-4 | 2-4 | 3 |

### 4.5 Método de Otimização: Grid Search Exaustivo

**Por que Grid Search (e NÃO otimização genética):** Com 2-4 parâmetros por família e ranges pequenos (3-7 steps cada), o grid search é computacionalmente viável (~500-800 combinações por instância) e garante que encontramos o ótimo global. Otimização genética é overkill para este tamanho de espaço e pode convergir para mínimos locais.

**Procedimento Formal:**
1. Definir grid de valores para cada parâmetro (conforme tabela acima)
2. Rodar backtest IS para CADA combinação do grid
3. Ranquear todas as combinações por Profit Factor (critério primário)
4. Selecionar o TOP 5 (NÃO o #1 — evitar overfitting)
5. Verificar se os TOP 5 são VIZINHOS no grid (teste de robustez)
6. Se vizinhos → parâmetro robusto → usar a MEDIANA dos TOP 5
7. Se dispersos → parâmetro instável → usar o DEFAULT conservador do CI

### 4.6 Critério de Robustez (Anti-Overfitting)

> Um parâmetro é considerado **robusto** se pelo menos 60% dos valores no grid produzem PF > 1.0. Se apenas 1-2 valores produzem PF > 1.0, o parâmetro está overfitado ao período IS e deve ser fixado no default (que vem da experiência do João/Brooks).

### 4.7 Protocolo Passo a Passo (Para Cada Instância)

```
PASSO 1: BACKTEST BASELINE (parâmetros default do CI)
  → Rodar IS com parâmetros default
  → Se PF < 0.80 → instância provavelmente inviável, marcar para revisão
  → Se PF ≥ 0.80 → prosseguir para calibração

PASSO 2: GRID SEARCH (IS apenas)
  → Definir grid conforme tabela 4.4
  → Rodar todas as combinações no IS
  → Ranquear por PF
  → Verificar robustez (60% do grid com PF > 1.0?)
  → Selecionar parâmetros finais (mediana dos TOP 5 vizinhos)

PASSO 3: VALIDAÇÃO OOS
  → Rodar OOS com parâmetros selecionados no Passo 2
  → Calcular degradação IS→OOS (PF_OOS / PF_IS)
  → Verificar todos os 10 critérios de aprovação (Cap. 5)

PASSO 4: MONTE CARLO
  → 10.000 simulações bootstrap sobre os trades OOS
  → Calcular P(Ruína), DD percentis (50/95/99)
  → Verificar critério #10

PASSO 5: DECISÃO FINAL
  → APROVADA / CONDICIONAL / REPROVADA / INSUFICIENTE
  → Documentar resultado no relatório padronizado da instância
```

---

## CAPÍTULO 5 — CRITÉRIOS DE APROVAÇÃO (GATE DE QUALIDADE)

### 5.1 Os 10 Critérios Obrigatórios

Uma instância é **APROVADA** para produção se atender TODOS os 10 critérios abaixo simultaneamente:

| # | Critério | Limiar Mínimo | Justificativa |
|:-:|----------|:-------------:|---------------|
| 1 | **Profit Factor (IS)** | ≥ 1.30 | Precisa gerar lucro líquido significativo no período de treino |
| 2 | **Profit Factor (OOS)** | ≥ 1.10 | Precisa ser positivo fora da amostra (prova que não é overfitting) |
| 3 | **Degradação IS→OOS** | ≤ 30% | PF_OOS / PF_IS ≥ 0.70 (a performance não pode cair mais que 30%) |
| 4 | **Número de Trades (IS)** | ≥ 30 | Significância estatística mínima (Lei dos Grandes Números) |
| 5 | **Número de Trades (OOS)** | ≥ 20 | Amostra mínima para validação confiável |
| 6 | **Max Drawdown (OOS)** | ≤ R$ 3.000 (1 lote) | Não pode ter drawdown catastrófico que inviabilize a operação |
| 7 | **Sharpe Ratio (OOS)** | ≥ 0.50 | Retorno ajustado ao risco minimamente aceitável |
| 8 | **Win Rate (OOS)** | ≥ 25% | Evitar instâncias que dependem de 1-2 trades outliers |
| 9 | **Seq. Máx. de Perdas (OOS)** | ≤ 10 | Psicologicamente suportável para operação real |
| 10 | **Monte Carlo P(Ruína) (OOS)** | ≤ 5% | Probabilidade de perder 50% do capital deve ser < 5% |

### 5.2 Classificação Final

| Resultado | Condição | Ação |
|-----------|----------|------|
| **APROVADA** | Atende TODOS os 10 critérios | Vai para produção (Etapa 5 — Cérebro) |
| **CONDICIONAL** | Atende 7-9 critérios | Revisão manual: quais critérios falharam? São contornáveis? |
| **REPROVADA** | Atende < 7 critérios | Simplificar lógica e retestar. Se falhar de novo, DESCARTAR |
| **INSUFICIENTE** | < 30 trades no IS | Amostra insuficiente — não pode ser avaliada estatisticamente |

### 5.3 Procedimento para Instâncias Reprovadas

1. **Primeiro:** Verificar se o código está fiel ao CI (bug de implementação?)
2. **Segundo:** Verificar se o classificador de regime está correto (falsos positivos gerando trades ruins?)
3. **Terceiro:** Simplificar a lógica (remover filtros secundários, usar defaults conservadores)
4. **Quarto:** Se ainda reprovada após simplificação → DESCARTAR

> Uma instância descartada NÃO é um fracasso. Significa que aquele setup específico, com aqueles parâmetros, naquele ativo, naquele período, não tem edge estatístico detectável. Isso é informação valiosa para o Cérebro.

---

## CAPÍTULO 6 — REGRAS ANTI-OVERFITTING

1. **Nunca otimizar mais de 4 parâmetros por instância** — quanto mais graus de liberdade, maior o risco de ajustar ao ruído
2. **Nunca aceitar o #1 do grid** — sempre usar a mediana dos TOP 5 vizinhos (suavização)
3. **Verificar robustez do grid** — se < 60% do grid é positivo, o parâmetro é instável e deve ser fixado no default
4. **Degradação máxima 30%** — se cair mais que 30% do IS para OOS, está overfitado
5. **Mínimo de 30 trades no IS** — sem isso, qualquer métrica é estatisticamente insignificante
6. **Nunca recalibrar usando OOS** — se falhou no OOS, simplificar a LÓGICA (não ajustar parâmetros ao OOS)
7. **Preferir parâmetros conservadores** — na dúvida, usar o default do CI (que vem da experiência empírica do João/Brooks, não de dados)

---

## CAPÍTULO 7 — TEMPLATE DE RELATÓRIO POR INSTÂNCIA

Cada instância validada gerará um relatório padronizado com a seguinte estrutura:

```markdown
# RELATÓRIO DE BACKTEST — Instância X.Y

## Identificação
- Setup-Mãe: SMX (Nome)
- Instância: X.Y (Nome da Variação)
- Ativo: WIN / WDO
- Classificação: VERDE / AMARELO
- Onda de Implementação: X

## Parâmetros Finais
| Parâmetro | Default (CI) | Calibrado | Robusto? | % Grid PF>1 |
|-----------|:------------:|:---------:|:--------:|:------------:|
| PARAM_A   | 2.0          | 1.8       | Sim      | 72%          |
| PARAM_B   | 150          | 175       | Sim      | 65%          |

## Resultados In-Sample (jul/2023 — dez/2024)
- Trades: XX
- Win Rate: XX%
- Profit Factor: X.XX
- Sharpe Ratio: X.XX
- Max Drawdown: R$ X.XXX
- Expectância: R$ X.XX/trade
- Payoff Ratio: X.XX

## Resultados Out-of-Sample (jan/2025 — jul/2026)
- Trades: XX
- Win Rate: XX%
- Profit Factor: X.XX
- Sharpe Ratio: X.XX
- Max Drawdown: R$ X.XXX
- Expectância: R$ X.XX/trade
- Payoff Ratio: X.XX

## Degradação IS→OOS
- PF: X.XX → X.XX (degradação: XX%)
- Sharpe: X.XX → X.XX (degradação: XX%)
- Win Rate: XX% → XX%

## Monte Carlo (10.000 simulações sobre OOS)
- DD Mediano: R$ XXX
- DD 95%: R$ X.XXX
- DD 99%: R$ X.XXX
- P(Ruína 50%): X.X%

## Decisão Final: APROVADA / CONDICIONAL / REPROVADA / INSUFICIENTE

## Critérios Atendidos: X/10
[Lista dos critérios com ✅ ou ❌]

## Notas e Limitações
- [Observações específicas da instância]
- [Limitações conhecidas]
- [Sugestões para melhoria futura]
```

---

## CAPÍTULO 8 — CRONOGRAMA DE CALIBRAÇÃO

### 8.1 Estimativa de Tempo por Onda

| Onda | Instâncias | Grid Combinations (est.) | Tempo Sequencial | Tempo Paralelo (8 cores) |
|:----:|:----------:|:------------------------:|:----------------:|:------------------------:|
| 1 | 15 | ~500 × 15 = 7.500 | ~19 h | ~2,3 h |
| 2 | 11 | ~800 × 11 = 8.800 | ~22 h | ~2,8 h |
| 3 | 4 | ~600 × 4 = 2.400 | ~6 h | ~45 min |
| 4 | 14 | ~800 × 14 = 11.200 | ~28 h | ~3,5 h |
| 5 | 12 | ~500 × 12 = 6.000 | ~15 h | ~1,9 h |
| 6 | 2 | ~400 × 2 = 800 | ~2 h | ~15 min |
| **TOTAL** | **58** | **~36.700** | **~92 h** | **~11,5 h (8 cores)** |

**Base de cálculo:** 2.550 barras/segundo (medido no Sprint 1). Cada combinação roda ~27.000 barras (1 Parquet IS) em ~9 segundos. Se rodar contra 8 Parquets = ~72 segundos. **Estratégia adotada:** calibrar contra 1 Parquet IS (WIN_2024 ou WDO_2024), validar contra 1 Parquet OOS (WIN_2025 ou WDO_2025).

### 8.2 Cronograma de Sessões

| Sessão | Atividade | Entregável |
|:------:|-----------|------------|
| 1 | Helpers + SM1 ajustes + SM2 + SM4 + SM3 (Onda 1) | Relatório Bloco João |
| 2 | SM6 + SM7 (Onda 2) | Relatório Brooks Pullback/Breakout |
| 3 | SM8 + SM9 (Onda 3) + SM10 (início Onda 4) | Relatório Range/Compressão |
| 4 | SM11 + SM12 (Onda 4) | Relatório Reversão/Estrutura |
| 5 | Macro data + Onda 5 + Onda 6 | Relatório Final Consolidado |

---

## CAPÍTULO 9 — LIMITAÇÕES DECLARADAS

### 9.1 Limitações Intrínsecas do M5

| Limitação | Instâncias Afetadas | Decisão | Impacto Estimado |
|-----------|---------------------|---------|:----------------:|
| Operação intra-barra | SM3.1, SM3.2 | Heurística OHLC | ~15% falsos positivos |
| Timeframe adaptativo M2 | SM7 (dias ATR>2x) | Usar M5 com nota | ~5% dos dias |
| Gatilho "último minuto" | SM5.1, SM5.2 | Proxy no Close | Margem pequena |
| Agregação M5→M15 | SM5 (barra indecisa) | Agregar 3 barras | Sem perda |

### 9.2 Limitações de Dados Externos

| Limitação | Instâncias Afetadas | Solução | Status |
|-----------|---------------------|---------|:------:|
| EWZ/SP500 intraday | SM1.5, SM2.5, SM5.3, SM6.5, SM9.3, SM10.3 | Yahoo Finance | Pendente (Onda 5) |
| DXY/Juros intraday | SM1.6, SM2.6, SM5.4, SM6.6, SM9.4, SM10.4 | Yahoo Finance | Pendente (Onda 5) |
| Book de ofertas (L2) | SM1.7-1.8, SM4.3-4.4, SM8.3-8.4, SM10.5-10.6 | SEM SOLUÇÃO | Adiado indefinidamente |

### 9.3 Limitações Estatísticas

| Limitação | Descrição | Mitigação |
|-----------|-----------|-----------|
| Amostra de 3 anos | Pode não capturar todos os regimes de mercado | Declarar nos relatórios |
| ~1 trade/dia por instância | Amostra pequena para instâncias de baixa frequência | Critério mínimo de 30 trades |
| Sem dados de crise severa | Período 2023-2026 não inclui crash tipo 2020 | Monte Carlo com P(Ruína) |

---

## CAPÍTULO 10 — PRÓXIMOS PASSOS

Com este manual aprovado, a execução da Etapa 4 começará pela **Onda 1** (Bloco João — Fundação):

1. Criar os 3 helpers iniciais (pattern_detection, regime_classifier, pr_calculator)
2. Ajustar SM1 existente (adicionar regime consolidação e emendada)
3. Implementar SM2Base, SM4Base, SM3Base
4. Rodar calibração (Grid Search IS) para as 15 instâncias
5. Validar no OOS
6. Gerar relatórios padronizados
7. Apresentar resultados ao Fernando

**Critério de sucesso da Onda 1:** Pelo menos 8 das 15 instâncias APROVADAS (>50%).
