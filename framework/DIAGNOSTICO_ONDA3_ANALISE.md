# Diagnóstico Onda 3 — Análise e Plano de Correção

## SM8 — Range Fader

**PROBLEMA PRINCIPAL:** `is_trading_range` é True em apenas 12 barras (0.1% de 13.824).
O Data Engine quase NUNCA classifica o mercado como Trading Range.

**SOLUÇÃO:** Não depender do `Indicators.is_trading_range`. Implementar detecção própria
de Trading Range baseada em:
- Overlap alto entre barras consecutivas (> 50%)
- EMA20 flat (slope < threshold)
- Amplitude do range < 2.5× ATR
- Mínimo de N barras com essas condições

Isso é exatamente o que o CI diz: `is_TR = is_flat(EMA20) AND (bar_overlap > 0.50) AND (frequent_reversals == TRUE)`

## SM9 — Breakout Mode

**PROBLEMA PRINCIPAL:** `compression_max_range_atr = 1.0` é muito restritivo.
- 165.128 rejeições por amplitude > 1.0 ATR
- Apenas 27 compressões encontradas (0.20% das barras)
- 4 trades gerados no backtest (muito poucos)

**SOLUÇÃO:** Relaxar `compression_max_range_atr` para 1.5-2.0 ATR.
Também reduzir `WIN_MIN_COMPRESSION_PTS` de 300 para 200 (ou parametrizável).
E reduzir `compression_min_overlap` de 0.60 para 0.50.

## Plano de Ação

1. SM8: Implementar detecção própria de TR (não depender do Indicators)
2. SM9: Relaxar parâmetros de compressão
3. Re-rodar diagnóstico para confirmar volume adequado (> 50 trades)
4. Calibrar com grid search
