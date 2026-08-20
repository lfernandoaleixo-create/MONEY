# AUDITORIA SM4 vs CI_SM4_PEDALA_ROBINHO.md — Ponto a Ponto

**Data:** 2026-07-19

---

## CHECKLIST DE ADERÊNCIA

### DICIONÁRIO DE TERMOS (CI linhas 15-36)

| Requisito CI | Implementação | Status |
|---|---|---|
| `is_barra_10Q`: is_candle_forca + assimetria ≥ 2.5× + small_wicks | `is_candle_forca(min_body_pct=0.75, range_multiplier=2.5, min_range_pts=200)` | ✅ OK |
| `is_descredenciamento`: close < open da 10Q (bull) ou > (bear) | `_is_descredenciamento()` verifica exatamente isso | ✅ OK |
| `is_falso_rompimento`: barra_10q cruzou PR e mercado devolveu | `_confirm_falso_rompimento()` + `_find_pr_rompido()` | ✅ OK |

### MÁQUINA DE ESTADOS (CI linhas 40-51)

| Requisito CI | Implementação | Status |
|---|---|---|
| `regime_invalido = is_abertura_mercado() OR is_movimento_climatico()` | Veto horário (9:00-9:15) + `classify_regime() == INVALID` | ✅ OK |
| `IF is_extremo_de_range() AND is_barra_10Q(): ARMED` | `_is_extremo_de_range()` + `is_candle_forca()` com params exigentes | ✅ OK |
| Estado ARMED_PEDALA | `self.state = State.ARMED` | ✅ OK |

### GATILHO E VETOS — Instâncias 4.1/4.2 (CI linhas 61-89)

| Requisito CI | Implementação | Status |
|---|---|---|
| Falha em 1-3 candles | `MAX_CANDLES_FALHA = 3`, timeout se `len >= 3` | ✅ OK |
| Veto 1: `is_espinha_de_peixe` (chop/meio de range) | `_is_extremo_de_range()` filtra na armação (não no gatilho) | ⚠️ PARCIAL — veto de "meio de range" já coberto por extremo_de_range |
| Veto 2: `NOT is_barra_10Q` (isca fraca) | Verificado na armação (se não é 10Q, não arma) | ✅ OK |
| Veto 3: `is_volatilidade_extrema()` | `classify_regime() == INVALID` | ✅ OK |
| Veto 4: `is_movimento_climatico_noticia()` | Coberto por `classify_regime() == INVALID` | ✅ OK |
| Veto 5: `trava_disciplinar_acionada()` | `if self._stop_classica_hoje and self._stop_pedala_hoje: return` | ✅ OK |
| Gatilho: descredenciamento + falso rompimento | `_is_descredenciamento()` + `_confirm_falso_rompimento()` | ✅ OK |
| Tipo ordem: MARKET | `OrderType.MARKET` | ✅ OK |
| Direção: CONTRA a 10Q | `trade_direction = -self._barra_10q_direction` | ✅ OK |

### STOP E ALVO (CI linhas 91-103)

| Requisito CI | Implementação | Status |
|---|---|---|
| `stop_tecnico = extremo_falha + 1 tick` | `stop_price = self._extremo_falha + self.tick_size` (ou -) | ✅ OK |
| `IF risk > PARAM_MAX_FINANCEIRO: abortar` | `if risco_pts > self.max_risco_pts: abort` | ✅ OK |
| `alvo_padrao = next_PR_in_direction` | `find_target_pr(self._prs_list, entry_price, trade_direction)` (CORRIGIDO HOJE) | ✅ OK |

### GESTÃO E SIZING (CI linhas 105-120)

| Requisito CI | Implementação | Status |
|---|---|---|
| `sizing = LOTE_MAXIMO_PERMITIDO` (Kelly) | Usa `self.lot_size = 1` (simplificação). Kelly = calibração futura. | ⚠️ SIMPLIFICAÇÃO |
| `PARAM_MIN_PAYOFF = 1.0` | `PARAM_MIN_PAYOFF = 1.0` | ✅ OK |
| `PARAM_TARGET_PAYOFF = 2.0` | `PARAM_TARGET_PAYOFF = 2.0` | ✅ OK |
| `bloqueio_0x0 = TRUE` (sem breakeven precoce) | Não há lógica de breakeven na SM4 (POSITIONED = pass) | ✅ OK |
| Saída no alvo | Gerenciado pelo Execution Engine (take_profit) | ✅ OK |

### INSTÂNCIAS 4.3/4.4 — Absorção F1 (CI linhas 124-137)

| Requisito CI | Implementação | Status |
|---|---|---|
| `[GATE_CEREBRO_PENDENTE]` | `gate_absorcao=True` na fábrica | ✅ OK |
| `absorcao_confirmada = detect_iceberg_order() OR divergencia_agressao()` | **NÃO implementado** — gate_absorcao_enabled existe mas NÃO é verificado no fluxo | ❌ BUG |
| Mesma lógica de entrada após confirmação | Sem branch diferenciado | ❌ BUG |

### MODULADORES DO CÉREBRO (CI linhas 141-146)

| Requisito CI | Implementação | Status |
|---|---|---|
| `PARAM_LIMIAR_ASSIMETRIA_ISCA = CEREBRO_DEFINE(default=2.5)` | Parametrizado via config, default 2.5 | ✅ OK |
| `PARAM_DISTANCIA_STOP_TICKS = CEREBRO_DEFINE(default=1)` | Hardcoded como `self.tick_size` (1 tick) | ✅ OK |

---

## BUGS / FALTAS ENCONTRADOS

| # | Problema | Impacto | Severidade | Ação |
|---|---|---|---|---|
| 1 | `gate_absorcao_enabled` NÃO é verificado no fluxo | Instâncias 4.3/4.4 se comportam IDENTICAMENTE a 4.1/4.2 | MÉDIO | CORRIGIR (adicionar stub que bloqueia) |
| 2 | `is_failed_breakout` importado mas NÃO usado | Helper canônico existe mas a lógica é inline | BAIXO | ACEITAR (lógica inline é equivalente) |
| 3 | `find_target_pr` com args invertidos | TypeError em runtime | ALTO | ✅ CORRIGIDO HOJE |
| 4 | `bollinger_upper`/`bollinger_lower` | AttributeError | ALTO | ✅ CORRIGIDO HOJE |
| 5 | `classify_regime` com kwargs errados | TypeError | ALTO | ✅ CORRIGIDO HOJE |

---

## DIVERGÊNCIAS ACEITAS (não são bugs)

1. **Lógica inline vs helper `is_failed_breakout`:** A implementação inline (`_is_descredenciamento` + `_confirm_falso_rompimento`) é semanticamente equivalente ao helper canônico. O helper existe para uso futuro (SM6, SM7) mas a SM4 não precisa dele obrigatoriamente.

2. **Sizing fixo (1 lote):** Simplificação para primeira rodada. Kelly = calibração futura.

3. **Veto "espinha de peixe":** Coberto indiretamente por `_is_extremo_de_range()` — se está no extremo, não é espinha de peixe (meio do range).

---

## CORREÇÃO NECESSÁRIA: gate_absorcao

As instâncias 4.3/4.4 devem ser BLOQUEADAS até que o gate de absorção seja implementado. Caso contrário, geram trades idênticos a 4.1/4.2, duplicando sinais.

---

## VEREDICTO SM4: ⚠️ APROVADA COM RESSALVA (1 bug a corrigir)

Bug #1 (gate_absorcao não verificado) deve ser corrigido antes de prosseguir.
