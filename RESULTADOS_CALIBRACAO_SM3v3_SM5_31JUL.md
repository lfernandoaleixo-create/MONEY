# Resultados Consolidados — Calibrações SM3 v3 e SM5

**Data:** 31/Jul/2026 03:35  
**Autores:** Manos e Fernando

---

## SM5 — Segunda Barra (APROVADA)

### WIN — 512 combinações aprovadas no Gate

A SM5 WIN é um **sucesso absoluto**. Das 1.296 combinações testadas, 512 passaram no Gate de Qualidade (PF >= 1.30, WR >= 30%, Trades >= 15).

**Melhor combinação (equilíbrio PF × Trades):**

| Parâmetro | Valor |
|:---|:---:|
| tamanho_min_mult | 0.8 |
| body_ratio_min | 0.40 |
| stop_meia_barra_pct | 0.40 |
| min_payoff_ratio | 1.2 |
| max_amplitude_megabarra | 1000 |
| min_amplitude_absoluta | 100 |

| Métrica | Valor | Gate |
|:---|:---:|:---:|
| Trades | 38 | >= 15 PASSA |
| Profit Factor | 1.73 | >= 1.30 PASSA |
| Win Rate | 55.3% | >= 30% PASSA |
| PnL (6 meses IS) | R$553.54 | Positivo |

**Alternativa conservadora (WR mais alto):**
- PF=1.73, Trades=37, WR=56.8% (stop_meia_barra=0.5, payoff=1.0)

### WDO — 49 combinações aprovadas no Gate

O WDO é mais seletivo mas também aprovado.

**Melhor combinação aprovada:**

| Parâmetro | Valor |
|:---|:---:|
| tamanho_min_mult | 1.0 |
| body_ratio_min | 0.50 |
| stop_meia_barra_pct | 0.60 |
| min_payoff_ratio | 1.5 |
| max_amplitude_megabarra | 50 |
| min_amplitude_absoluta | 4 |

| Métrica | Valor | Gate |
|:---|:---:|:---:|
| Trades | 16 | >= 15 PASSA |
| Profit Factor | 1.65 | >= 1.30 PASSA |
| Win Rate | 56.2% | >= 30% PASSA |
| PnL (6 meses IS) | Positivo | Positivo |

---

## SM3 v3 — Momentum (LUCRATIVA, NÃO APROVADA FORMALMENTE)

### Voltadinha WIN — PF=1.79, 11 trades, WR=36.4%

Passa em PF e WR, mas **não atinge 15 trades** em 6 meses. Melhor entrada: limiar=3.5, volt_pct=0.2, stop=200, ts=8.

### Voltadinha WDO — PF=2.78, 12 trades, WR=50.0%

**Excelente PF e WR**, mas também fica em 12 trades (< 15). Melhor entrada: limiar=4.0, volt_pct=0.1, stop=10.0, ts=12.

### Susto WIN — PF=0.85, 102 trades, WR=41.2%

**Reprovada.** Muitos trades mas PF negativo. A variante "Susto" não funciona no WIN.

### Susto WDO — Não completada (processo morto acidentalmente)

---

## Resumo Executivo

| Estratégia | Ativo | PF | Trades | WR | Status |
|:---|:---:|:---:|:---:|:---:|:---|
| **SM5** | **WIN** | **1.73** | **38** | **55.3%** | **APROVADA** |
| **SM5** | **WDO** | **1.65** | **16** | **56.2%** | **APROVADA** |
| SM3 Voltadinha | WIN | 1.79 | 11 | 36.4% | Lucrativa (trades < 15) |
| SM3 Voltadinha | WDO | 2.78 | 12 | 50.0% | Lucrativa (trades < 15) |
| SM3 Susto | WIN | 0.85 | 102 | 41.2% | Reprovada |

---

## Decisões Pendentes

1. **SM5:** Aprovar formalmente e gerar dossiê? (Recomendação: SIM)
2. **SM3 Voltadinha:** Aceitar como "estratégia de baixa frequência" com Gate relaxado para trades? Ou expandir o IS para 12+ meses para atingir 15 trades?
3. **SM3 Susto:** Suspender definitivamente?
