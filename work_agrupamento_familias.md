# AGRUPAMENTO POR FAMÍLIA E HIERARQUIA DE HERANÇA

## PRINCÍPIO: MAXIMIZAR REUSO, MINIMIZAR DUPLICAÇÃO

A ideia é que cada Setup-Mãe tenha uma classe-base que encapsula a lógica comum, e as instâncias sejam variações parametrizadas (não classes separadas). Isso reduz drasticamente o código e facilita manutenção.

---

## HIERARQUIA DE HERANÇA PROPOSTA

```
BaseStrategy (framework/strategies/base_strategy.py)
├── SM1Base (sm1_a_classica.py) ← JÁ EXISTE
│   ├── SM1_Trend(asset=WIN)         → Instância 1.1
│   ├── SM1_Trend(asset=WDO)         → Instância 1.2
│   ├── SM1_Consol(asset=WIN)        → Instância 1.3
│   ├── SM1_Consol(asset=WDO)        → Instância 1.4
│   ├── SM1_Macro(asset=WIN)         → Instância 1.5 [AMARELO]
│   ├── SM1_Macro(asset=WDO)         → Instância 1.6 [AMARELO]
│   ├── SM1_Emendada(asset=WIN)      → Instância 1.9
│   └── SM1_Emendada(asset=WDO)      → Instância 1.10
│
├── SM2Base (sm2_trade_da_bunda.py) ← HERDA DICIONÁRIO DE SM1
│   ├── SM2_Trend(asset=WIN)         → Instância 2.1
│   ├── SM2_Trend(asset=WDO)         → Instância 2.2
│   ├── SM2_Consol(asset=WIN)        → Instância 2.3
│   ├── SM2_Consol(asset=WDO)        → Instância 2.4
│   ├── SM2_Macro(asset=WIN)         → Instância 2.5 [AMARELO]
│   └── SM2_Macro(asset=WDO)         → Instância 2.6 [AMARELO]
│
├── SM3Base (sm3_momentum.py) ← INDEPENDENTE (lógica própria)
│   ├── SM3_Voltadinha(asset=WIN)    → Instância 3.1 [AMARELO]
│   ├── SM3_Voltadinha(asset=WDO)    → Instância 3.2 [AMARELO]
│   ├── SM3_Susto(asset=WIN)         → Instância 3.3
│   ├── SM3_Susto(asset=WDO)         → Instância 3.4
│   └── SM3_Clonados(asset=WIN/WDO)  → Instância 3.5
│
├── SM4Base (sm4_pedala_robinho.py) ← USA DICIONÁRIO DE SM1 (is_candle_forca)
│   ├── SM4_Pedala(asset=WIN)        → Instância 4.1
│   └── SM4_Pedala(asset=WDO)        → Instância 4.2
│
├── SM5Base (sm5_segunda_barra.py) ← INDEPENDENTE (lógica de abertura)
│   ├── SM5_SegundaBarra(asset=WIN)  → Instância 5.1 [AMARELO]
│   ├── SM5_SegundaBarra(asset=WDO)  → Instância 5.2 [AMARELO]
│   ├── SM5_Macro(asset=WIN)         → Instância 5.3 [AMARELO]
│   └── SM5_Macro(asset=WDO)         → Instância 5.4 [AMARELO]
│
├── SM6Base (sm6_pullback_trend.py) ← INDEPENDENTE (lógica Brooks pullback)
│   ├── SM6_H1L1(asset=WIN)          → Instância 6.1
│   ├── SM6_H1L1(asset=WDO)          → Instância 6.2
│   ├── SM6_TendForte(asset=WIN)     → Instância 6.3
│   ├── SM6_TendForte(asset=WDO)     → Instância 6.4
│   ├── SM6_Macro(asset=WIN)         → Instância 6.5 [AMARELO]
│   ├── SM6_Macro(asset=WDO)         → Instância 6.6 [AMARELO]
│   └── SM6_WedgeFlag()              → Instância 6.7
│
├── SM7Base (sm7_momentum_breakout.py) ← INDEPENDENTE (lógica Brooks breakout)
│   ├── SM7_Trend(asset=WIN)         → Instância 7.1
│   ├── SM7_Trend(asset=WDO)         → Instância 7.2
│   ├── SM7_Compress(asset=WIN)      → Instância 7.3
│   ├── SM7_Compress(asset=WDO)      → Instância 7.4
│   ├── SM7_GapSpike()               → Instância 7.5
│   └── SM7_BkPullback()             → Instância 7.6
│
├── SM8Base (sm8_range_fader.py) ← INDEPENDENTE (lógica de fade)
│   ├── SM8_Fade(asset=WIN)          → Instância 8.1
│   └── SM8_Fade(asset=WDO)          → Instância 8.2
│
├── SM9Base (sm9_breakout_mode.py) ← INDEPENDENTE (lógica de compressão)
│   ├── SM9_Bilateral(asset=WIN)     → Instância 9.1
│   ├── SM9_Bilateral(asset=WDO)     → Instância 9.2
│   ├── SM9_Direcional(asset=WIN)    → Instância 9.3 [AMARELO]
│   └── SM9_Direcional(asset=WDO)    → Instância 9.4 [AMARELO]
│
├── SM10Base (sm10_mtr.py) ← INDEPENDENTE (lógica de reversão)
│   ├── SM10_Classic(asset=WIN)      → Instância 10.1
│   ├── SM10_Classic(asset=WDO)      → Instância 10.2
│   ├── SM10_Macro(asset=WIN)        → Instância 10.3 [AMARELO]
│   └── SM10_Macro(asset=WDO)        → Instância 10.4 [AMARELO]
│
├── SM11Base (sm11_wedge.py) ← INDEPENDENTE (lógica de cunha)
│   ├── SM11_Flag()                  → Instância 11.1
│   ├── SM11_Reversal()              → Instância 11.2
│   ├── SM11_Parabolic()             → Instância 11.3
│   ├── SM11_Nested()                → Instância 11.4
│   ├── SM11_Failed()                → Instância 11.5
│   └── SM11_Triangle()              → Instância 11.6
│
└── SM12Base (sm12_spike_channel.py) ← INDEPENDENTE (lógica de ciclo)
    ├── SM12_TrendFromOpen()         → Instância 12.1
    ├── SM12_MicroCanal()            → Instância 12.2
    ├── SM12_SpikeChannel()          → Instância 12.3
    ├── SM12_BroadScaleIn()          → Instância 12.4
    ├── SM12_FadeOvershoot()         → Instância 12.5
    └── SM12_RetornoOrigem()         → Instância 12.6
```

---

## MÓDULOS COMPARTILHADOS (MIXINS / HELPERS)

Para evitar duplicação entre famílias que compartilham conceitos:

### 1. `helpers/pattern_detection.py`
Funções puras de detecção de padrão usadas por múltiplas famílias:
- `is_candle_forca()` → SM1, SM2, SM4
- `is_bandeira()` → SM2
- `is_trading_range()` → SM1, SM2, SM4, SM8
- `is_broad_channel()` → SM1, SM6, SM7, SM12
- `is_breakout_bar()` → SM7, SM9
- `is_three_pushes()` → SM6, SM11, SM12
- `is_tl_break()` → SM10, SM11
- `is_failed_breakout()` → SM4, SM8

### 2. `helpers/regime_classifier.py`
Classificador de regime de mercado (usado por quase todas):
- `classify_regime()` → retorna TREND_STRONG, TREND_WEAK, RANGE_TIGHT, RANGE_BROAD, SPIKE, CHANNEL

### 3. `helpers/pr_calculator.py`
Cálculo de Pontos de Referência (PRs do João):
- `calculate_all_prs()` → VWAP Mensal, SMA200, Ajuste, VWAP Semanal, VWAP Diária, EMA21, Pivô, Max/Min/Close Anterior, Gap

### 4. `helpers/trendline_engine.py`
Detecção e tracking de trendlines (usado por SM6, SM7, SM10, SM11, SM12):
- `detect_trendline()`, `is_tl_broken()`, `get_tcl()`

### 5. `helpers/macro_gate.py`
Filtros macro (quando dados externos estiverem disponíveis):
- `check_ewz_aligned()`, `check_dxy_aligned()`, `check_sp500_aligned()`

---

## ESTIMATIVA DE COMPLEXIDADE POR CLASSE-BASE

| Classe | Linhas Estimadas | Complexidade | Justificativa |
|--------|:----------------:|:------------:|---------------|
| SM1Base | ~460 | ALTA | JÁ EXISTE — referência para as demais |
| SM2Base | ~200 | MÉDIA | Herda muito de SM1, adiciona bandeira |
| SM3Base | ~250 | MÉDIA | Lógica própria mas simples (assimetria + stop fixo) |
| SM4Base | ~180 | BAIXA | Herda dicionário SM1, lógica curta (armadilha) |
| SM5Base | ~220 | MÉDIA | Lógica de abertura, agregação M15 |
| SM6Base | ~500 | MUITO ALTA | 14 vetos, rearme, TBTL, truque de risco, 7 instâncias |
| SM7Base | ~550 | MUITO ALTA | 4 regimes, 3 modos entrada, hard stop, handoff |
| SM8Base | ~350 | ALTA | Terços do range, stop-and-reverse, time stop |
| SM9Base | ~400 | ALTA | OCO bilateral, double stop, reversão com dobragem |
| SM10Base | ~400 | ALTA | Máquina de estados expandida, rearme, reentrada |
| SM11Base | ~450 | ALTA | Estado COUNTING, 6 subtipos, failed wedge S&R |
| SM12Base | ~500 | MUITO ALTA | Máquina transversal, scale-in escalonado, handoff |
| Helpers | ~600 | MÉDIA | Funções puras compartilhadas |
| **TOTAL** | **~5.060** | | |

---

## DEPENDÊNCIAS ENTRE CLASSES

```
SM2Base ──depends──> SM1Base (dicionário: is_candle_forca, lista_PR, zona_de_briga)
SM4Base ──depends──> SM1Base (dicionário: is_candle_forca, is_barra_10Q)
SM4Base ──depends──> SM1Base (trava disciplinar: precisa saber se SM1 perdeu no dia)
SM7Base ──handoff──> SM12Base (transfere posição quando canal se estabelece)
SM10Base ──precedence──> SM12Base (SM10 tem prioridade em exaustão)
SM11Base ──S&R──> SM11Base (11.5 Failed Wedge reverte 11.2)
```
