# ETAPA 4 — Integração com Position Manager (PM)

**Status: ✅ APROVADA**
**Data: 04/08/2026**

---

## Objetivo

Ativar o árbitro (Position Manager). O PM veta exposição dupla (max 1 WIN + 1 WDO), resolve conflitos de margem e aplica travas disciplinares.

## Critério de Aceite

> Nenhuma violação do limite de exposição registrada no log.

**Resultado: ZERO VIOLAÇÕES** — Critério atingido.

---

## Resultados Consolidados

| Métrica | Valor |
|---|---|
| Total de decisões do PM | 1.946 |
| Ordens aprovadas | 1.030 (52,9%) |
| Ordens rejeitadas | 916 (47,1%) |
| Total de trades executados | 771 |
| PnL total (6 meses) | R$ 88.028,56 |
| Exposição máxima WIN | 1 (limite: 1) ✅ |
| Exposição máxima WDO | 1 (limite: 1) ✅ |
| Exposição máxima total | 2 (limite: 2) ✅ |
| Violações de exposição | 0 ✅ |
| Reduções por correlação WIN×WDO | 36 |

---

## Impacto do PM no Resultado

| Cenário | Trades | PnL |
|---|---|---|
| Sem PM (individual isolado) | 967 | R$ 138.812 |
| Sem PM (DualAssetRunner) | 932 | R$ 135.625 |
| **Com PM ativo** | **771** | **R$ 88.029** |
| Diferença (PM vs sem PM) | -161 trades | -R$ 47.596 |

O PM reduz o resultado em ~35% ao bloquear trades que violam limites de exposição. Isso é **esperado e desejável** — o PM prioriza **segurança** sobre **lucro máximo**. Na conta real, ter 2 posições WIN abertas simultaneamente seria catastrófico em um flash crash.

---

## Motivos de Rejeição (Top 5)

| Motivo | Ocorrências | % |
|---|---|---|
| Limite de posições WIN atingido (1) | 332 | 36,2% |
| Instância já tem ordens pendentes | 310 | 33,8% |
| Perdeu precedência para outra instância | 246 | 26,9% |
| Limite de posições WDO atingido (1) | 27 | 2,9% |
| Instância já posicionada | 1 | 0,1% |

---

## Taxa de Aprovação por Instância

| Instância | Aprovadas | Rejeitadas | Taxa |
|---|---|---|---|
| SM2_2_TDB_TREND_WDO | 14 | 0 | 100% |
| SM8_1_RANGE_FADER_WDO | 61 | 4 | 93,8% |
| SM3_2_MOMENTUM_VOLTADINHA_WDO | 14 | 1 | 93,3% |
| SM5_2_SEGUNDA_BARRA_WDO | 27 | 2 | 93,1% |
| SM1_1_CLASSICA_TREND_WIN | 49 | 4 | 92,5% |
| SM5_1_SEGUNDA_BARRA_WIN | 35 | 3 | 92,1% |
| SM12_3_SC_WDO | 32 | 3 | 91,4% |
| SM12_4_DL_WDO | 66 | 8 | 89,2% |
| SM1_2_CLASSICA_TREND_WDO | 38 | 6 | 86,4% |
| SM6_1_PULLBACK_TREND_WIN | 57 | 21 | 73,1% |
| SM7_1_MOMENTUM_BREAKOUT_WIN | 21 | 9 | 70,0% |
| SM2_1_TDB_TREND_WIN | 12 | 5 | 70,6% |
| SM12_2_MC_WIN | 128 | 68 | 65,3% |
| SM10_1_MTR_WIN | 55 | 35 | 61,1% |
| SM12_6_RO_WIN | 193 | 125 | 60,7% |
| SM11_1_WEDGE_WIN | 85 | 57 | 59,9% |
| SM12_3_SC_WIN | 19 | 14 | 57,6% |
| SM9_2_BREAKOUT_MODE_WDO | 62 | 246 | 20,1% |
| SM9_1_BREAKOUT_MODE_WIN | 51 | 271 | 15,8% |
| SM12_1_TFO_WDO | 5 | 13 | 27,8% |
| SM12_1_TFO_WIN | 6 | 21 | 22,2% |

**Observação:** SM9 (Breakout Mode) tem a menor taxa de aprovação (15-20%) porque submete ordens OCO bilaterais com alta frequência, e a maioria é bloqueada por "ordens pendentes já existentes" ou "perdeu precedência".

---

## Bugs Corrigidos Nesta Etapa

1. **SM9 não transicionava para State.ARMED** — após submeter OCO, permanecia em IDLE e re-armava na barra seguinte. Fix: adicionado `self.state = State.ARMED` em `_submit_oco()`.

2. **PM não verificava has_pending_orders()** — aprovava novas ordens de instâncias que já tinham ordens pendentes no mercado. Fix: adicionado check no filtro individual.

3. **DualAssetRunner não verificava exposição no fill de ordens pendentes** — quando 2 ordens pendentes (de instâncias diferentes) preenchiam na mesma barra, ambas eram registradas sem verificação. Fix: adicionado gate de exposição em `_process_fills()`.

4. **Script usava key 'total_pnl' inexistente** — `_compile_results()` retorna 'equity_final'. Fix: corrigido o acesso ao dicionário.

---

## Entregável

- Log de execução com decisões do PM: `etapa4_pm_resultado.json`
- Output completo: `etapa4_output_completo.txt`
- Script de validação: `framework/etapa4_validacao_pm.py`

---

## Próxima Etapa

**Etapa 5 — Análise de Precedência:** Investigar como as regras de precedência afetam o resultado. Quantificar o impacto de cada regra individualmente.
