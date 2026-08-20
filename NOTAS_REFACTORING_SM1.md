# Notas para Refactoring da SM1

## Objetivo
Ajustar SM1 existente para usar os novos helpers (pattern_detection, regime_classifier, pr_calculator).

## Mudanças Necessárias

### 1. Substituir `_is_candle_forca()` hardcoded → usar `helpers.pattern_detection.is_candle_forca()`
- A SM1 atual (linhas 271-302) implementa a lógica inline
- O helper retorna `CandleForceResult` com `is_valid`, `direction`, `pr_crossed`, `midpoint`
- Basta chamar `is_candle_forca(bar, self._last_5_ranges[:-1], self._prs_list, min_range_pts=self.min_range_forca)`

### 2. Substituir `_crosses_pr()` hardcoded → usar `helpers.pr_calculator.crosses_pr()`
- A SM1 atual (linhas 304-315) faz a verificação inline
- O helper `crosses_pr(bar, prs_list)` faz o mesmo

### 3. Substituir `_build_pr_list()` hardcoded → usar `helpers.pr_calculator.build_pr_list()`
- A SM1 atual (linhas 482-516) constrói PRs manualmente
- O helper retorna `List[PRLevel]` com mais PRs (SMA200, OPEN_D0, S1/S2/R1/R2)
- Usar `get_pr_prices(pr_levels)` para obter lista de floats

### 4. Substituir `_find_nearest_pr_for_entry()` → usar `helpers.pr_calculator.find_entry_pr()`
- SM1 atual (linhas 518-539)
- Helper: `find_entry_pr(close, direction, pr_levels)` retorna PRLevel ou None

### 5. Substituir `_find_target_pr()` → usar `helpers.pr_calculator.find_target_pr()`
- SM1 atual (linhas 541-562)
- Helper: `find_target_pr(close, direction, pr_levels, min_distance)` retorna PRLevel ou None

### 6. Substituir `_is_regime_valid()` → usar `helpers.regime_classifier`
- SM1 atual (linhas 254-265) usa `indicators.is_trading_range` (booleano)
- Novo: usar `classify_regime(bars, ema20, atr)` + `can_trade_trend_strategy()` / `can_trade_range_strategy()`
- PROBLEMA: classify_regime precisa de `bars` (lista de barras recentes), não apenas a barra atual
  - Solução: manter um buffer de barras recentes (últimas 20-30) na SM1

### 7. Fazer SM1.3/1.4 (consolidação) funcionar
- Atualmente gera 0 trades porque `indicators.is_trading_range` é muito restritivo
- Com o novo regime_classifier, a detecção de consolidação é mais sofisticada
- Precisa do buffer de barras para funcionar

### 8. Fazer SM1.9/1.10 (emendada) funcionar melhor
- A lógica de emendada (linhas 447-476) já existe
- O problema é que `_is_candle_forca()` raramente detecta 2 barras de força consecutivas
- Com o helper, os parâmetros são calibráveis (pode relaxar body_ratio para emendada)

## Decisão de Design
- NÃO vou reescrever a SM1 do zero — vou refatorar para usar os helpers
- Manter a mesma interface pública (create_sm1_instances() retorna List[BaseStrategy])
- Adicionar buffer de barras para regime_classifier
- Manter compatibilidade com os testes existentes (test_sm1_smoke.py)
