# AUDITORIA DOS 3 HELPERS — Cruzamento contra CIs

**Data:** 19/07/2026
**Objetivo:** Verificar se cada função dos helpers está fiel ao CI correspondente.

---

## 1. pattern_detection.py

### 1.1 is_candle_forca()

**CI SM1 diz (linhas 20-24):**
```python
is_candle_forca = (body_size >= 0.70 * total_range) AND \
                  (total_range >= 1.50 * max_range_last_5_bars) AND \
                  (total_range >= (150_pts_WIN OR 7_pts_WDO)) AND \
                  (crosses_and_closes_beyond(lista_PR))
```

**Helper implementa:**
- ✅ Critério 1: body_ratio >= min_body_pct (default 0.70)
- ✅ Critério 2: range >= range_multiplier × max(últimas 5) (default 1.50)
- ✅ Critério 3: range >= min_range_pts (parametrizável WIN/WDO)
- ✅ Critério 4: _find_crossed_pr() verifica cruzamento

**PROBLEMAS ENCONTRADOS:**
- ⚠️ NENHUM — Fiel ao CI.

---

### 1.2 is_bandeira()

**CI SM2 diz (linhas 19-25):**
```python
is_bandeira = count_recuo_candles() >= 2 AND \
              forms_trendline_against_main_move() AND \
              NOT_violates(50_percent_of_candle_forca)
```

**Helper implementa:**
- ✅ Critério 1: len(recuo_bars) >= 2
- ✅ Critério 2: Verificação de ordenação (lows progressivos = proxy de trendline)
- ✅ Critério 3: base_level >= depth_limit (50% do candle de força)

**PROBLEMAS ENCONTRADOS:**
- ⚠️ SIMPLIFICAÇÃO: A "trendline" é simplificada como lows progressivos. O CI diz "forms_trendline_against_main_move()" que seria uma regressão linear dos extremos. A simplificação é aceitável para M5 (diferença mínima em 2-6 barras), mas deve ser documentada.
- ⚠️ TOLERÂNCIA: A ordenação usa tolerância de 10% do range do candle de força. Isso não está no CI — é uma decisão de design. Aceitável mas deve ser parametrizável.

**GRAVIDADE:** BAIXA — a simplificação não vai gerar falsos positivos significativos.

---

### 1.3 is_trading_range()

**CI SM1 diz (linha 42):**
```python
regime_consolidacao = is_trading_range()
```

**Blueprint V4 diz (Cap. 7, auditoria):**
- Amplitude < 2×ATR
- Nenhum fechamento fora das bandas
- Overlap alto entre barras

**Helper implementa:**
- ✅ Critério 1: amplitude < max_amplitude_atr × ATR (default 2.0)
- ✅ Critério 2: Overlap >= 60% entre pares consecutivos, com 70% dos pares
- ✅ Critério 3: Closes dentro de 80% central do range (máx 20% outliers)

**PROBLEMAS ENCONTRADOS:**
- ⚠️ NENHUM — Fiel ao Blueprint e ao CI.

---

### 1.4 is_broad_channel()

**CI SM1 diz (linha 41):**
```python
regime_tendencia = is_broad_channel()
```

**Helper implementa:**
- ✅ 65% das barras de um lado da EMA20
- ✅ Distância do preço à EMA < 3×ATR
- ✅ Amplitude > 2×ATR (não é TR)

**PROBLEMAS ENCONTRADOS:**
- ⚠️ NENHUM — Lógica coerente com a definição de broad channel.

---

### 1.5 is_breakout_bar()

**CI SM7 diz (linhas 15-20):**
```python
is_breakout_bar = body >= 0.70 AND tail_contra <= 0.15 AND ruptura por ATR
```

**Helper implementa:**
- ✅ body_ratio >= min_body_pct (default 0.60)
- ✅ Fecha além do nível na direção correta
- ❌ **NÃO VERIFICA tail_contra <= 0.15** (pavio contra deve ser pequeno)
- ❌ **NÃO VERIFICA ruptura por ATR** (deslocamento mínimo)
- ⚠️ Default é 0.60 mas CI diz 0.70

**GRAVIDADE:** MÉDIA — Faltam 2 critérios do CI SM7. A função vai gerar MAIS breakouts do que deveria (falsos positivos). Precisa ser corrigida.

---

### 1.6 is_three_pushes()

**CI SM11 e SM12:**
- 3 novos extremos progressivos
- Momentum decrescente (pushes diminuem)

**Helper implementa:**
- ✅ Encontra pivôs (swing highs/lows)
- ✅ Verifica progressão (cada pivot mais extremo)
- ✅ Verifica momentum decrescente (último push < primeiro)
- ⚠️ Parâmetro min_overlap_pct declarado mas NÃO USADO

**GRAVIDADE:** BAIXA — O parâmetro não usado é code smell mas não afeta a lógica.

---

### 1.7 is_tl_break()

**CI SM10 diz (linhas 15-20):**
```python
is_tl_break = romper trendline AND cruzar EMA20 AND gap bars AND múltiplas trend bars
```

**Helper implementa:**
- ✅ Close além da trendline
- ❌ **NÃO VERIFICA cruzamento da EMA20**
- ❌ **NÃO VERIFICA gap bars** (barras sem overlap)
- ❌ **NÃO VERIFICA múltiplas trend bars** (barras consecutivas na direção)

**GRAVIDADE:** ALTA — A função está MUITO simplificada. Vai gerar muitos falsos positivos. Precisa ser expandida.

---

### 1.8 is_failed_breakout()

**CI SM4 diz (linhas 19-35):**
```python
is_barra_10Q = is_candle_forca AND amplitude > 2.5x média AND small_wicks
is_descredenciamento = fecha abaixo/acima do open da breakout_bar
is_falso_rompimento = barra cruzou PR
```

**Helper implementa:**
- ✅ Descredenciamento: fecha além do open da breakout_bar
- ✅ Trap extreme calculado corretamente
- ⚠️ Parâmetro breakout_level recebido mas NÃO USADO (code smell)
- ⚠️ Não verifica se a breakout_bar é uma "barra 10Q" (isso fica no caller)

**GRAVIDADE:** BAIXA — A verificação de "é barra 10Q?" é responsabilidade do caller (SM4), não do helper. O helper só verifica o descredenciamento, que está correto.

---

## 2. regime_classifier.py

**CI SM1 diz (linhas 41-51):**
```python
regime_tendencia = is_broad_channel()
regime_consolidacao = is_trading_range()
regime_invalido = is_continuous_violent_spike() OR is_micro_consolidation()
IF regime_invalido: status = DESLIGADO
```

**Helper implementa:**
- ✅ Prioridade 1: Trading Range → CONSOLIDATION
- ✅ Prioridade 2: Broad Channel → TREND_BULL/BEAR
- ✅ Prioridade 3: Nenhum → TRANSITION
- ❌ **NÃO IMPLEMENTA regime_invalido** (spike violento contínuo / micro consolidação)

**GRAVIDADE:** MÉDIA — O regime_invalido é um VETO que impede TODAS as instâncias de operar. Sem ele, o sistema pode operar em momentos de caos extremo (payroll, circuit breaker). Precisa ser adicionado.

**SIMPLIFICAÇÃO ACEITÁVEL:**
- _calculate_ema_slope usa proxy (média de closes) em vez de EMA real — aceitável
- _count_regime_persistence é heurístico — aceitável para v1

---

## 3. pr_calculator.py

**CI SM1 diz (linha 17):**
```python
lista_PR = [VWAP_Mensal, SMA200, Ajuste, VWAP_Semanal, VWAP_Diaria, EMA21, Ponto_Pivo, Max_Min_Close_Anterior, Gap_Abertura]
```

**Helper implementa:**
- ✅ VWAP_Mensal
- ✅ VWAP_Semanal
- ✅ VWAP_Diaria
- ✅ EMA21
- ✅ Ajuste (prev_close)
- ✅ Ponto_Pivo
- ✅ Max D-1 (prev_high)
- ✅ Min D-1 (prev_low)
- ✅ S1, S2, R1, R2 (extras — não no CI mas úteis)
- ❌ **FALTA SMA200** — Listada no CI mas NÃO implementada
- ❌ **FALTA Gap_Abertura** — Listada no CI mas NÃO implementada

**GRAVIDADE:** MÉDIA — SMA200 é um PR importante (suporte/resistência de longo prazo). Gap_Abertura é o gap entre close D-1 e open D0, que serve como referência. Ambos precisam ser adicionados.

---

## RESUMO DA AUDITORIA

| Função | Status | Gravidade | Ação Necessária |
|--------|:------:|:---------:|-----------------|
| is_candle_forca | ✅ CORRETO | — | Nenhuma |
| is_bandeira | ⚠️ SIMPLIFICADO | BAIXA | Documentar simplificação |
| is_trading_range | ✅ CORRETO | — | Nenhuma |
| is_broad_channel | ✅ CORRETO | — | Nenhuma |
| is_breakout_bar | ❌ INCOMPLETO | MÉDIA | Adicionar tail_contra e deslocamento ATR |
| is_three_pushes | ⚠️ CODE SMELL | BAIXA | Remover parâmetro não usado |
| is_tl_break | ❌ INCOMPLETO | ALTA | Expandir com EMA20, gap bars, trend bars |
| is_failed_breakout | ⚠️ CODE SMELL | BAIXA | Remover parâmetro não usado |
| regime_classifier | ❌ INCOMPLETO | MÉDIA | Adicionar regime_invalido |
| pr_calculator | ❌ INCOMPLETO | MÉDIA | Adicionar SMA200 e Gap_Abertura |

**TOTAL:** 4 funções corretas, 3 com code smell (baixa gravidade), 4 com problemas reais que precisam ser corrigidos.

---

## PLANO DE CORREÇÃO

1. **is_breakout_bar** — Adicionar verificação de tail_contra e deslocamento mínimo por ATR
2. **is_tl_break** — Expandir para verificar EMA20, gap bars e trend bars
3. **regime_classifier** — Adicionar detecção de regime_invalido (spike violento + micro consolidação)
4. **pr_calculator** — Adicionar SMA200 e Gap_Abertura à lista de PRs

**Estimativa:** ~1 hora de trabalho para as 4 correções + testes.
