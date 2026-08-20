# AUDITORIA DE RIGOR MÁXIMO — SM2, SM3, SM4

**Data:** 2026-07-19
**Objetivo:** Cruzar código contra CIs linha por linha, encontrar bugs, garantir certeza absoluta.

---

## BUG #1: find_target_pr — ORDEM DE ARGUMENTOS INVERTIDA

**Assinatura real (helpers/pr_calculator.py:288):**
```python
def find_target_pr(prs: List[PRLevel], close: float, direction: int, min_distance: float = 0.0)
```

**Chamadas nas estratégias (TODAS erradas):**
- SM1 linha 266: `find_target_pr(bar.close, direction, self._prs_list, ...)`
- SM1 linha 503: `find_target_pr(bar.close, result.direction, self._prs_list, ...)`
- SM2 linha 304: `find_target_pr(entry_price, self._candle_forca_direction, self._prs_list, ...)`
- SM4 linha 301: `find_target_pr(entry_price, trade_direction, self._prs_list, ...)`

**Problema:** Todas passam `(close, direction, prs)` mas o helper espera `(prs, close, direction)`.
**Impacto:** Em runtime, `prs` recebe um float (o close), `close` recebe um int (direction), e `direction` recebe a lista. Isso causaria TypeError ou resultados absurdos.
**Correção:** Inverter para `find_target_pr(self._prs_list, close, direction, ...)` em TODAS as estratégias.

---

## BUG #2: is_bandeira — ARGUMENTOS NOMEADOS ERRADOS

**Assinatura real (helpers/pattern_detection.py:165):**
```python
def is_bandeira(bars_after_force, force_bar, force_direction, max_candles=6, max_depth_pct=0.50)
```

**Chamada na SM2 (linha 272):**
```python
bandeira = is_bandeira(
    bars=self._recuo_bars,
    direction=self._candle_forca_direction,
    candle_forca_range=self._candle_forca_bar.range_size,
    max_depth_pct=self.max_depth_pct,
)
```

**Problema:** 
- Usa `bars=` mas o param é `bars_after_force`
- Usa `direction=` mas o param é `force_direction`
- Usa `candle_forca_range=` que NÃO EXISTE — o helper espera `force_bar` (o Bar inteiro)
- Falta o argumento `force_bar`

**Impacto:** TypeError em runtime (unexpected keyword argument).
**Correção:** Reescrever para:
```python
bandeira = is_bandeira(
    bars_after_force=self._recuo_bars,
    force_bar=self._candle_forca_bar,
    force_direction=self._candle_forca_direction,
    max_candles=self.max_candles_bandeira,
    max_depth_pct=self.max_depth_pct,
)
```

---

## BUG #3 (já corrigido): classify_regime — kwargs errados
- SM2 e SM4 chamavam com `ema_20=` e `atr_14=`
- Helper espera `(bars, indicators)`
- **Status: CORRIGIDO**

## BUG #4 (já corrigido): SM4 bb_upper/bb_lower
- Modelo usa `bollinger_upper`/`bollinger_lower`
- **Status: CORRIGIDO**

## BUG #5 (já corrigido): SM2 on_day_start não resetava ARMED
- **Status: CORRIGIDO**

---

## PRÓXIMOS PASSOS DA AUDITORIA

- [ ] Corrigir find_target_pr em SM1, SM2, SM4
- [ ] Corrigir is_bandeira na SM2
- [ ] Verificar SM4 contra CI_SM4 (is_failed_breakout vs lógica inline)
- [ ] Auditar SM3 contra CI_SM3
- [ ] Rodar todos os testes novamente
