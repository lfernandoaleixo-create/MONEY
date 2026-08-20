# Diagnóstico SM2 e SM4 — Achados em Andamento

## SM2 — Trade da Bunda

### Funil de Conversão (dataset 6 meses WIN, 13.824 barras)
- Candles de força detectados MANUALMENTE (com PRs): **168** (1.2% das barras)
- Candles de força detectados pela SM2: **ZERO**
- O problema está na SM2, não no is_candle_forca

### Critérios Individuais (quantas barras passam cada um):
- C1 Body >= 70%: 2600 (18.8%)
- C2 Range >= 1.5×max5: 498 (3.6%) ← MAIS RESTRITIVO
- C3 Range >= 150 pts: 4806 (34.8%)
- C4 Cruza PR: 4170 (30.2%)
- TODOS juntos: 168 (1.2%)

### Bug Identificado (Bar 115):
- O teste MANUAL detecta candle de força (6 PRs, todos os critérios passam)
- A SM2 NÃO arma apesar de ter os MESMOS 6 PRs e o MESMO buffer de ranges
- O problema é que a SM2 chama on_bar DEPOIS do nosso teste manual
- Hipótese: A SM2 está chamando _check_candle_forca com os ranges ANTIGOS
  (antes de atualizar o buffer) ou com PRs diferentes

### Investigação Necessária:
- Verificar a ORDEM das operações no on_bar da SM2:
  1. Atualiza _last_5_ranges (linha 153-155)
  2. Constrói _prs_list e _pr_prices (linhas 162-163)
  3. Chama _check_candle_forca (linha 167)
  
- Na _check_candle_forca (linha 205-212):
  - Usa self._pr_prices (OK, já atualizado)
  - Usa recent_ranges = self._last_5_ranges[:-1] (últimos 5 EXCLUINDO o atual)
  - Mas self._last_5_ranges já TEM a barra atual (adicionada na linha 153)!
  - Então recent_ranges = [bar_n-5, bar_n-4, bar_n-3, bar_n-2, bar_n-1]
  - E no teste manual, recent = last_5_ranges[:-1] = [bar_n-5, bar_n-4, bar_n-3, bar_n-2, bar_n-1]
  - DEVERIA SER IGUAL!

### Próximo Passo:
- Comparar EXATAMENTE os recent_ranges passados pela SM2 vs manual
- Pode ser que o buffer da SM2 tem tamanho diferente (guarda 6, pega [:-1] = 5)
  vs manual que guarda 6 e pega [:-1] = 5. Deveria ser igual.
- Pode ser que o on_bar da SM2 está sendo chamado ANTES de atualizar os buffers
  (por causa da ordem do nosso teste: chamamos on_bar da SM2 DEPOIS de detectar
  manualmente, então o on_bar atualiza os buffers e DEPOIS chama _check_candle_forca
  com os buffers JÁ atualizados para a barra SEGUINTE)

### HIPÓTESE FORTE:
No nosso teste, chamamos on_bar da SM2 DEPOIS de já ter feito o teste manual.
O on_bar da SM2:
1. Adiciona bar.range_size ao buffer (agora buffer tem barra atual)
2. Constrói PRs
3. Chama _check_candle_forca com recent = buffer[:-1]

Mas o teste manual usa recent = last_5_ranges[:-1] ANTES de adicionar a barra atual.
Ou seja:
- Manual: recent = [n-5, n-4, n-3, n-2, n-1] (sem a barra atual)
- SM2: recent = buffer[:-1] = [n-4, n-3, n-2, n-1, n] (COM a barra atual!)

WAIT — NÃO! O buffer da SM2 adiciona a barra atual PRIMEIRO (linha 153),
então buffer = [..., n-1, n]. E recent = buffer[:-1] = [..., n-1].
Isso é CORRETO — exclui a barra atual.

Mas o buffer tem tamanho máximo 6 (pop(0) se > 6).
Então buffer = [n-5, n-4, n-3, n-2, n-1, n] → recent = [n-5, n-4, n-3, n-2, n-1]

No manual: last_5_ranges guarda 6 também → recent = [n-5, n-4, n-3, n-2, n-1]

DEVERIA SER IGUAL. Preciso debugar mais a fundo — imprimir os valores exatos.

## SM4 — Pedala Robinho

### DIAGNÓSTICO FINAL COMPLETO (com mult=1.5):

**Funil quantificado (WIN, 13.824 barras):**
- C1 Body >= 75%: 1919 (13.9%)
- C2 Range >= 2.5× média: 96 (0.69%) ← GARGALO PRINCIPAL
- C3 Range >= 200 pts: 2539 (18.4%)
- C4 Cruza PR: 6001 (43.4%)
- C5 Extremo Bollinger: 9539 (69.0%)
- TODOS: 37 candles 10Q (0.27%)

**Com mult relaxado para 1.5:** 127 candles 10Q → 76 armados → 6 descred → 0 trades

**Por que os 6 descredenciamentos não viram trade:**
- Descred #1: risco=665 pts > max 300 ← RISCO ALTO
- Descred #2: risco=335 pts > max 300 ← RISCO ALTO
- Descred #3: risco=570 pts > max 300 ← RISCO ALTO
- Descred #4: risco=440 pts > max 300 ← RISCO ALTO
- Descred #5: risco=280 pts OK, mas payoff=0.08 (min 1.0) ← PAYOFF BAIXO
- Descred #6: risco=290 pts OK, mas payoff=0.73 (min 1.0) ← PAYOFF BAIXO

### RAIZ DO PROBLEMA:
1. **Risco alto (4/6):** O extremo_falha fica MUITO longe do entry porque a barra 10Q
   é extremamente grande (por definição — é 1.5× a média). O stop vai no extremo da
   10Q + tick, que fica 400-600 pts distante. O max_risco=300 veta.
2. **Payoff baixo (2/6):** Quando o risco é aceitável (~280-290 pts), o próximo PR
   está muito perto (payoff < 1:1). Isso é esperado porque após um falso rompimento,
   o PR rompido está logo ali.

### SOLUÇÃO PROPOSTA:
- **Aumentar max_risco_pts para 500-600** (aceitar o risco maior da 10Q)
- **Reduzir PARAM_MIN_PAYOFF para 0.5** (aceitar payoff menor)
- **OU usar stop adaptativo (ATR)** ao invés do extremo da 10Q
- **OU aumentar MAX_CANDLES_FALHA para 5-6** (dar mais tempo para descredenciar)

### ALTERNATIVA RADICAL:
O setup Pedala Robinho no M5 é ESTRUTURALMENTE raro porque:
- Exige barra 10Q extrema (1.5-2.5× média) → só 37-127 em 6 meses
- Exige descredenciamento em 3 barras (8% dos armados)
- Exige risco < 300 pts (impossível quando a 10Q tem 400+ pts de range)

Possível que esse setup funcione melhor em timeframe maior (M15/M30)
ou com dados de 12+ meses para ter amostra estatística.
