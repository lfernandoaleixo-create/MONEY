# AUDITORIA: Validação dos Ranges de Parâmetros contra Dados Reais

## Dados Disponíveis para Validação

**NOTA IMPORTANTE:** Os Parquets originais não estão mais no sandbox (foram processados e removidos em sessões anteriores). Porém, temos os CSVs de trades do Sprint 5 (SM1 × 3 anos) que contêm informações suficientes para validar os ranges.

---

## 1. Estatísticas Reais Extraídas dos Trades SM1 (Sprint 5)

### WIN (282 trades, jul/2023 a jun/2026)
- **Entry prices:** 113.682 – 196.604 pts (faixa de ~83.000 pts em 3 anos)
- **Stop distance média:** 57 pts (mediana: 32 pts)
- **MFE média:** 89,1 pts (mediana: 28,1 pts)
- **MAE média:** -64,5 pts (mediana: -32,5 pts)
- **Bars held:** média 2,7 (mediana 1,0)
- **PnL por trade:** -R$ 3,05 (loss médio)

### WDO (238 trades, jul/2023 a jun/2026)
- **Entry prices:** 4.723,70 – 6.166,50 pts (faixa de ~1.443 pts em 3 anos)
- **Stop distance média:** 1,89 pts (mediana: 1,60 pts)
- **MFE média:** 4,17 pts (mediana: 1,38 pts)
- **MAE média:** -2,03 pts (mediana: -1,00 pts)
- **Bars held:** média 4,0 (mediana 1,0)
- **PnL por trade:** +R$ 7,02 (gain médio)

---

## 2. Validação dos Ranges do Manual

### PARAM_MIN_RANGE_PTS (tamanho mínimo do candle de força)
- **Manual define WIN:** 100-200 pts
- **Realidade:** Stop distance média = 57 pts, MFE média = 89 pts
- ⚠️ **PROBLEMA:** Se o range mínimo for 100 pts, estamos exigindo barras maiores que a MFE média. Isso pode ser correto (queremos barras de FORÇA, não barras normais), mas o range inferior de 100 pode ser restritivo.
- **Recomendação:** Manter 100-200 mas considerar adicionar 80 como piso do grid (80, 100, 120, 150, 200)

- **Manual define WDO:** 5-10 pts
- **Realidade:** Stop distance média = 1,89 pts, MFE média = 4,17 pts
- ⚠️ **PROBLEMA GRAVE:** Se o range mínimo for 5 pts, estamos exigindo barras MAIORES que a MFE média (4,17 pts). Isso é incoerente — o candle de força não pode ser maior que o lucro médio.
- **Realidade WDO:** O tick mínimo é 0,50 pts. Uma barra "normal" no WDO tem range de ~2-4 pts. Uma barra de "força" seria ~5-8 pts.
- **Recomendação:** Ajustar para 3-7 pts (ou 2-5 pts se quisermos mais sinais)

### PARAM_BODY_PCT (percentual corpo/range)
- **Manual define:** 60-80%
- **Realidade:** Não temos este dado diretamente nos trades, mas sabemos que:
  - O SM1 usa body > 60% como filtro base
  - Com 60%, gera 282 trades em 3 anos WIN (94/ano = ~1 a cada 2.7 dias)
  - Com 80%, geraria significativamente menos
- **Recomendação:** Range OK (60-80%), mas considerar 55% como piso

### PARAM_HARD_STOP (stop fixo máximo)
- **Manual define WIN:** 200-400 pts
- **Realidade:** Stop distance média = 57 pts, MAE média = -64,5 pts
- ✅ **OK:** O hard stop de 200-400 é um "teto de emergência" bem acima do stop normal. Faz sentido como proteção catastrófica.

- **Manual define WDO:** 10-20 pts
- **Realidade:** Stop distance média = 1,89 pts, MAE média = -2,03 pts
- ✅ **OK:** O hard stop de 10-20 é proteção catastrófica (5-10x o stop normal). Correto.

### PARAM_ATR_MULTIPLIER (multiplicador do ATR para stop)
- **Manual define:** 1.0-2.5
- **Realidade WIN:** Stop distance mediana = 32 pts. Se ATR14 ≈ 60-80 pts (estimativa), então 1.0×ATR ≈ 60-80 pts. O stop real está em ~0.5×ATR.
- ⚠️ **POSSÍVEL AJUSTE:** Considerar range 0.5-2.0 em vez de 1.0-2.5

---

## 3. Discrepâncias de Contagem e Classificação

### Confirmado nos CIs:
| SM | Instâncias no CI | Instâncias no Manual | Match? |
|----|:----------------:|:--------------------:|:------:|
| SM1 | 10 (1.1-1.10) | 10 | ✅ |
| SM2 | 6 (2.1-2.6) | 6 | ✅ |
| SM3 | 5 (3.1-3.5) | 5 | ✅ |
| SM4 | 4 (4.1-4.4) | 4 | ✅ |
| SM5 | 4 (5.1-5.4) | 4 | ✅ |
| SM6 | 7 (6.1-6.7) | 7 | ✅ |
| SM7 | 6 (7.1-7.6) | 6 | ✅ |
| SM8 | 4 (8.1 WIN/WDO, 8.2 WIN/WDO) | 4 | ✅ |
| SM9 | 4 (9.1-9.4) | 4 | ✅ |
| SM10 | 6 (10.1-10.6) | 6 | ✅ |
| SM11 | 6 (11.1-11.6) | 6 | ✅ |
| SM12 | 6 (12.1-12.6) | 6 | ✅ |
| **TOTAL** | **68** | **68** | ✅ |

### Discrepâncias de Nomenclatura:
1. **SM8:** CI usa "8.1 [WIN]" e "8.1 [WDO]" (mesmo número, ativo diferente). Manual pode renumerar para 8.1-8.4 para evitar ambiguidade. → **DECISÃO: Manter numeração do CI (8.1 WIN, 8.1 WDO, 8.2 WIN, 8.2 WDO)**
2. **SM12.4:** CI diz "Dueling Lines (Wedge Flag)", Manual diz "Broad Channel Scale-In". → **CORRIGIR no Manual para "Dueling Lines (Wedge Flag)"**
3. **SM7.5 e 7.6:** CI marca como [WIN] apenas. Não têm versão WDO. → **CONFIRMAR no Manual que são WIN-only**

### Classificação VERDE/AMARELO/VERMELHO:
- **VERMELHAS (book/absorção):** 1.7, 1.8, 4.3, 4.4, 8.2 WIN, 8.2 WDO, 10.5, 10.6 = **8 instâncias**
- ⚠️ **DISCREPÂNCIA:** Manual dizia 10 vermelhas. Preciso reconfirmar quais são as outras 2.
  - Possíveis: SM3.1/3.2 (Voltadinha intra-barra) foram classificadas como AMARELO no Manual, não VERMELHO.
  - Verificar: Existem outras instâncias que dependem de book? Não — SM3 Voltadinha é AMARELO (proxy possível), não VERMELHO.
  - **CONCLUSÃO:** São **8 VERMELHAS**, não 10. O Manual precisa ser corrigido.

### Recontagem correta:
- **VERDE:** 44 instâncias (implementáveis agora)
- **AMARELO:** 16 instâncias (proxy necessário)
- **VERMELHO:** 8 instâncias (bloqueadas — book/absorção)
- **TOTAL:** 68 ✅

---

## 4. Estimativa de Tempo

### Dados reais do Sprint 5:
- SM1 (1 instância) × 8 Parquets = 71 segundos
- Ou seja: ~9 segundos por Parquet por instância

### Para calibração (Grid Search):
- Se cada combinação de parâmetros leva ~9 segundos por Parquet
- E temos 8 Parquets
- Cada combinação = ~72 segundos (não 16 como estimei)
- **CORREÇÃO NECESSÁRIA:** A estimativa de tempo no Manual está subestimada em ~4.5x

### Impacto:
- SM1 com 5 parâmetros × 5 valores cada = 3.125 combinações × 72s = **62.5 horas** (inviável!)
- **SOLUÇÃO:** Reduzir o grid (3 valores por parâmetro = 243 combinações × 72s = 4.9 horas)
- Ou: Rodar apenas contra 1 Parquet no IS (WDO_2024) = 243 × 9s = 36 minutos ✅
- **RECOMENDAÇÃO:** Calibrar contra 1 Parquet IS (WDO_2024 ou WIN_2024), validar contra 1 Parquet OOS

---

## 5. LISTA DE CORREÇÕES NECESSÁRIAS NO MANUAL

| # | Seção | Correção | Gravidade |
|:-:|-------|----------|:---------:|
| 1 | Cap. 1 | Contagem VERMELHA: 8 (não 10) | ALTA |
| 2 | Cap. 1 | Contagem AMARELA: 16 (não 14) | ALTA |
| 3 | Cap. 4 | PARAM_MIN_RANGE_PTS WDO: ajustar de 5-10 para 3-7 pts | ALTA |
| 4 | Cap. 4 | PARAM_ATR_MULTIPLIER: considerar range 0.5-2.0 (não 1.0-2.5) | MÉDIA |
| 5 | Cap. 4 | PARAM_MIN_RANGE_PTS WIN: adicionar 80 ao grid (80-200) | BAIXA |
| 6 | Cap. 4 | PARAM_BODY_PCT: considerar 55% como piso | BAIXA |
| 7 | Cap. 8 | Estimativa de tempo: corrigir para ~9s/Parquet/instância | ALTA |
| 8 | Cap. 8 | Estratégia de calibração: 1 Parquet IS + 1 OOS (não todos) | ALTA |
| 9 | Cap. 2 | SM12.4: corrigir nome para "Dueling Lines (Wedge Flag)" | BAIXA |
| 10 | Cap. 2 | SM7.5/7.6: marcar explicitamente como WIN-only | BAIXA |
| 11 | Cap. 2 | SM8: usar numeração do CI (8.1 WIN/WDO, 8.2 WIN/WDO) | MÉDIA |
