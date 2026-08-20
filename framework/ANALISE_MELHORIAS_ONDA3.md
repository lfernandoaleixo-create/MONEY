# Análise de Melhorias — Onda 3

## SM8 WDO (Baseline: PF=1.36, 45 trades)

| Melhoria | PF | Trades | Decisão |
|---|---|---|---|
| Baseline | 1.36 | 45 | Referência |
| **Trail BE 0.5** | **1.82** | 45 | **ADOTAR** (+33.8% PF) |
| Só Manhã | 1.72 | 20 | PF alto mas poucos trades |
| Trail BE 0.8 | 1.47 | 45 | Bom mas Trail 0.5 é melhor |
| TS=4 | 1.41 | 45 | Marginal |
| Hora 9h30-16h30 | 1.16 | 42 | Piorou |

**Decisão SM8 WDO:** Adotar trail_be_trigger=0.5 (BE após 0.5R). PF sobe de 1.36 → 1.82.

## SM9 WIN (Baseline: PF=1.64, 39 trades)

| Melhoria | PF | Trades | Decisão |
|---|---|---|---|
| **Baseline** | **1.64** | 39 | **MANTER** |
| Hora 9h30-16h30 | 1.64 | 39 | Igual (sem efeito) |
| MM 2.5 | 1.61 | 38 | Marginal |
| TS=4 | 1.63 | 39 | Igual |
| Trail 1.5 | 1.64 | 39 | Igual |
| MM 1.5 | 1.54 | 38 | Piorou |

**Decisão SM9 WIN:** Manter baseline. Nenhuma melhoria agrega valor.

## SM9 WDO (Baseline: PF=1.94, 51 trades)

| Melhoria | PF | Trades | Decisão |
|---|---|---|---|
| **Hora 9h30-16h30** | **2.03** | 50 | **ADOTAR** (+4.6% PF) |
| Baseline | 1.94 | 51 | Referência |
| Trail 1.5 | 1.95 | 51 | Marginal |
| Trail 0.8 | 1.89 | 51 | Marginal |
| MM 1.5 | 1.76 | 52 | Piorou |

**Decisão SM9 WDO:** Adotar filtro horário 9h30-16h30. PF sobe de 1.94 → 2.03.

## Resumo Final Otimizado

| Instância | PF Original | PF Otimizado | Trades | Melhoria Aplicada |
|---|---|---|---|---|
| SM8 WDO | 1.36 | **1.82** | 45 | trail_be_trigger=0.5 |
| SM9 WIN | 1.64 | **1.64** | 39 | Nenhuma (já ótimo) |
| SM9 WDO | 1.94 | **2.03** | 50 | Filtro horário 9h30-16h30 |
