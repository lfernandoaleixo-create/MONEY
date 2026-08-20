# Resultado Final da Auditoria dos 3 Helpers

**Data:** 19/07/2026
**Status:** ✅ APROVADO

## Testes

- **63 testes passando** (pattern_detection + regime_classifier + pr_calculator)
- **133 testes passando** no framework completo (exceto 3 que dependem de Parquets reais ausentes no sandbox)
- **3 falhas** = TODAS por `FileNotFoundError` (Parquets não estão no sandbox após hibernação). NÃO são bugs de lógica.

## Correções Aplicadas na Auditoria

| # | Módulo | Problema | Correção |
|:-:|--------|----------|----------|
| 1 | pattern_detection | `is_breakout_bar` não verificava tail_contra | Adicionado critério `max_tail_contra_pct=0.15` (CI SM7) |
| 2 | pattern_detection | `is_breakout_bar` não exigia deslocamento por ATR | Adicionado parâmetro `min_displacement_atr` opcional |
| 3 | pattern_detection | `is_tl_break` era simplista | Expandido com verificação de EMA20, gap bars, trend bars (CI SM10) |
| 4 | regime_classifier | Não detectava regime inválido | Adicionado `MarketRegime.INVALID` + `_is_regime_invalid()` (spike 3×ATR, micro <0.3×ATR) |
| 5 | pr_calculator | Faltava SMA200 | Adicionado como PR com strength=0.75 |
| 6 | pr_calculator | Faltava Gap Abertura (OPEN_D0) | Adicionado usando `ref.open_day` com strength=0.70 |
| 7 | models.py | Faltava campo `sma_200` em Indicators | Adicionado |
| 8 | models.py | Faltava campo `open_day` em DailyReference | Adicionado |

## Funções Implementadas (8 total)

1. `is_candle_forca()` — 7 testes ✅
2. `is_bandeira()` — 4 testes ✅
3. `is_trading_range()` — 3 testes ✅
4. `is_broad_channel()` — 2 testes ✅
5. `is_breakout_bar()` — 4 testes ✅ (corrigido)
6. `is_three_pushes()` — 3 testes ✅
7. `is_tl_break()` — 4 testes ✅ (expandido)
8. `is_failed_breakout()` — 4 testes ✅

## Próximo Passo

Passo 4 da Onda 1: Ajustar SM1 existente para usar os novos helpers.
