# AUDITORIA SM3 vs CI_SM3_MOMENTUM.md — Ponto a Ponto

**Data:** 2026-07-19

---

## CHECKLIST DE ADERÊNCIA

### DICIONÁRIO DE TERMOS (CI linhas 15-39)

| Requisito CI | Implementação | Status |
|---|---|---|
| `is_assimetrico`: amplitude > PARAM × média(últimas 10) | `assimetria = bar.range_size / avg_range; if < limiar: return` | ✅ OK |
| `is_voltadinha_valida`: pavio contra ≤ 30% amplitude | `pavio_pct = pavio_contra / bar.range_size; if > max_voltadinha_pct: return` | ✅ OK |
| `is_movimento_climatico`: amplitude > PARAM_MAX | `if bar.range_size > self.max_amplitude_climatica: return` | ✅ OK |
| `score_4_tiques`: assimétrico + rompimento PR + fechamento forte + preenchimento sólido | `_score_4_tiques()` calcula os 4 critérios | ✅ OK |
| `rompimento_de_PR`: candle cruza PR | `_check_rompimento_pr()` verifica se high/low cruza algum PR | ✅ OK |

### MÁQUINA DE ESTADOS (CI linhas 44-55)

| Requisito CI | Implementação | Status |
|---|---|---|
| `IDLE → ARMED_MOMENTUM` quando assimétrico | **NÃO usa estado ARMED.** Vai direto de IDLE para submissão de ordem. | ⚠️ DIVERGÊNCIA ACEITA |
| `regime_invalido = is_movimento_climatico()` → DESLIGADO | Verificado inline: se climático, retorna sem entrar | ✅ OK |

**Nota sobre ARMED:** O CI define um estado intermediário ARMED_MOMENTUM entre detecção e entrada. A implementação pula esse estado porque:
1. A voltadinha (proxy M5) é avaliada na MESMA barra que detecta a assimetria.
2. O susto entra no FECHAMENTO da mesma barra.
3. Não há "espera" entre detecção e entrada — tudo acontece na mesma barra.

Isso é semanticamente correto para M5. Se migrarmos para tick-by-tick, precisaremos do estado ARMED.

### GATILHO VOLTADINHA — Instâncias 3.1/3.2 (CI linhas 67-92)

| Requisito CI | Implementação | Status |
|---|---|---|
| Avaliação intra-barra (tick-by-tick) | **PROXY M5**: avalia pavio contra da barra fechada | ⚠️ LIMITAÇÃO DECLARADA |
| `rompeu_PR` | `_check_rompimento_pr(bar, direction)` | ✅ OK |
| `fez_voltadinha` (price retraced and resumed) | Proxy: pavio contra ≤ 30% | ✅ OK (proxy) |
| Veto 1: `NOT is_assimetrico` (perdeu assimetria) | Implícito: se não é assimétrico, não entra no fluxo | ✅ OK |
| Veto 2: `is_movimento_climatico` | Verificado antes da entrada | ✅ OK |
| Veto 3: `NOT rompeu_PR` | `if not rompeu_pr: return` | ✅ OK |
| Veto 4: voltadinha muito profunda | `if pavio_pct > max_voltadinha_pct: return` | ✅ OK |
| Tipo ordem: MARKET | `OrderType.MARKET` | ✅ OK |
| Condição: `preco_atual > (ponto_da_voltadinha + offset)` | Proxy: entra no close da barra | ⚠️ LIMITAÇÃO DECLARADA |

### STOP E ALVO (CI linhas 94-101)

| Requisito CI | Implementação | Status |
|---|---|---|
| `stop_inicial = preco_entrada - PARAM_STOP_FINANCEIRO_PONTOS` | `stop_price = entry_price - self.stop_financeiro` (ou +) | ✅ OK |
| `alvo_final = preco_entrada + (PARAM × 2)` | `alvo = entry_price + (self.stop_financeiro * PAYOFF_RATIO)` com PAYOFF_RATIO=2.0 | ✅ OK |

### GESTÃO E SIZING (CI linhas 103-117)

| Requisito CI | Implementação | Status |
|---|---|---|
| `sizing = calculate_lote_for_fixed_risk(...)` | Usa `self.lot_size` fixo (1 lote). Sizing dinâmico = TODO futuro. | ⚠️ SIMPLIFICAÇÃO |
| `alvo_parcial_1_1 = preco_entrada + PARAM` → executar_parcial(50%) | Campo `_parcial_executada` existe mas **NÃO há lógica de parcial em `_manage_position()`** | ❌ BUG/FALTA |
| `IF price_touches(alvo_final): encerrar_trade(GAIN)` | Gerenciado pelo Execution Engine (take_profit na ordem) | ✅ OK |

### SUSTO — Instâncias 3.3/3.4 (CI linhas 121-135)

| Requisito CI | Implementação | Status |
|---|---|---|
| Gatilho no FECHAMENTO da barra | Entrada no close: `entry_price = bar.close` | ✅ OK |
| `score_4_tiques >= 3` | `if score < MIN_SCORE_4_TIQUES: return` com MIN=3 | ✅ OK |
| Tipo ordem: MARKET | `OrderType.MARKET` | ✅ OK |

### LOTES CLONADOS — Instância 3.5 (CI linhas 139-150)

| Requisito CI | Implementação | Status |
|---|---|---|
| `IF next_candle_is_strong_in_favor()` | `continua_forte = close>open AND body>60%` | ✅ OK |
| Adicionar lote clonado | `submit_order(clone_order)` | ✅ OK |
| Stop do clone = entrada original (breakeven) | `stop_loss=self._entry_price` | ✅ OK |
| `ajustar_stop_medio()` | **NÃO implementado** — stop do lote original não é ajustado | ⚠️ FALTA |
| Apenas a PRÓXIMA barra (1 chance) | **NÃO tem guarda** — `_check_lotes_clonados` é chamado em TODA barra POSITIONED | ❌ BUG |

### MODULADORES DO CÉREBRO (CI linhas 154-161)

| Requisito CI | Implementação | Status |
|---|---|---|
| `PARAM_LIMIAR_ASSIMETRIA = CEREBRO_DEFINE(default=2.0)` | Parametrizado via config, default 2.0 | ✅ OK |
| `PARAM_STOP_FINANCEIRO_PONTOS = CEREBRO_DEFINE(default=150)` | Parametrizado via config, default 150 (WIN) / 7 (WDO) | ✅ OK |
| `PARAM_MAX_VOLTADINHA_PCT = CEREBRO_DEFINE(default=0.30)` | Parametrizado via config, default 0.30 | ✅ OK |
| `PARAM_MAX_AMPLITUDE_CLIMATICA = CEREBRO_DEFINE(default=1000)` | WIN=1000, WDO=50 | ✅ OK |

---

## BUGS / FALTAS ENCONTRADOS

| # | Problema | Impacto | Severidade | Ação |
|---|---|---|---|---|
| 1 | Parcial 1:1 (50%) NÃO implementada | Alvo fica em 2:1 sem parcial. Resultado será pessimista (mais stops cheios). | MÉDIO | CORRIGIR |
| 2 | Lotes clonados sem guarda de "apenas próxima barra" | Pode adicionar clone em qualquer barra subsequente, não só a primeira. | ALTO | CORRIGIR |
| 3 | `ajustar_stop_medio()` não implementado | Stop do lote original não é ajustado quando clone entra. | BAIXO | TODO (Execution Engine) |

---

## DIVERGÊNCIAS ACEITAS (não são bugs)

1. **Sem estado ARMED:** Justificado — em M5, detecção e entrada acontecem na mesma barra.
2. **Proxy M5 para voltadinha:** Limitação declarada no Blueprint V4, Cap. 8. Resultado pessimista.
3. **Sizing fixo (1 lote):** Simplificação para primeira rodada. Sizing dinâmico = calibração futura.

---

## VEREDICTO SM3: ⚠️ APROVADA COM RESSALVAS (2 bugs a corrigir)

Bugs #1 e #2 devem ser corrigidos antes de prosseguir.
