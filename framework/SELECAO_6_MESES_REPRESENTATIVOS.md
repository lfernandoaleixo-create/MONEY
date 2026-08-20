# Seleção dos 6 Meses Representativos para Calibração

## Análise dos 36 meses de dados

### WIN — Distribuição de regimes:
- **TENDÊNCIA (6 meses):** 2024-08, 2024-09, 2024-11, 2024-12, 2025-11, 2026-01
- **CONSOLIDAÇÃO (7 meses):** 2023-09, 2024-04, 2024-10, 2025-02, 2026-03, 2026-04, 2026-06
- **NORMAL (23 meses):** maioria

### WDO — Distribuição de regimes:
- **TENDÊNCIA (4 meses):** 2023-08, 2024-04, 2024-06, 2024-12
- **CONSOLIDAÇÃO (1 mês):** 2025-02
- **NORMAL (31 meses):** maioria

### Observação importante:
O WDO é predominantemente NORMAL (86% dos meses). Isso explica por que as instâncias WDO
de tendência tiveram dificuldade — o WDO raramente fica em tendência forte.

## Concordância entre ativos (meses onde WIN e WDO têm o mesmo regime):
- TENDÊNCIA: apenas **2024-12**
- CONSOLIDAÇÃO: apenas **2025-02**
- NORMAL: 21 meses

## Seleção Final — 6 Meses Representativos

| # | Mês | Regime WIN | Regime WDO | Justificativa |
|:-:|:---:|:----------:|:----------:|---------------|
| 1 | **2024-12** | TENDÊNCIA | TENDÊNCIA | Único mês de tendência em ambos |
| 2 | **2024-08** | TENDÊNCIA | NORMAL | Tendência forte no WIN (vol alta) |
| 3 | **2025-02** | CONSOLIDAÇÃO | CONSOLIDAÇÃO | Único mês de consolidação em ambos |
| 4 | **2024-10** | CONSOLIDAÇÃO | NORMAL | Consolidação no WIN, range no WDO |
| 5 | **2024-05** | NORMAL | NORMAL | Mês normal representativo (vol média) |
| 6 | **2025-07** | NORMAL | NORMAL | Mês normal recente (2025) |

## Características do dataset selecionado:
- **Total de dias:** ~130 dias úteis (~6 meses)
- **Total de barras M5:** ~14.000 por ativo
- **Cobertura temporal:** 2024 (4 meses) + 2025 (2 meses) — boa diversidade
- **Regimes cobertos:** 2 tendência + 2 consolidação + 2 normal
- **Velocidade estimada:** ~1/3 do tempo do IS completo (14k vs 40k barras)
