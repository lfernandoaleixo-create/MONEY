# Verificação Cruzada dos Dossiês SM1 e SM2
**Data:** 22/07/2026

## Fontes de Verdade Consultadas
1. `RESUMO_SM2_V2.json` — resultado canônico da calibração v2
2. `simulacao_definitiva_10minis.py` — script que gerou os resultados finais
3. `simulacao_definitiva_10minis_resultados.json` — JSON com métricas finais
4. `strategies/sm2_trade_da_bunda.py` — código-fonte da SM2Base
5. Dossiês SM1 e SM2 (MD)

## Análise do bars_valid na SM2

### Fatos Apurados:
- **Código-fonte SM2Base (linha 363):** `bars_valid=3` — hardcoded, não parametrizável
- **Script de simulação definitiva:** NÃO passa `bars_valid` nos params → usa o default da classe = 3
- **RESUMO_SM2_V2.json:**
  - WIN `best_final`: `bars_valid=5` (calibração encontrou 5 como ótimo)
  - WDO `best_final`: `bars_valid=3` (calibração encontrou 3 como ótimo)
- **Dossiê SM2:**
  - WIN: documenta `bars_valid=5` ✓ (correto com a calibração)
  - WDO: documenta `bars_valid=5` ✗ (ERRADO — calibração diz 3)

### Divergência CRÍTICA no WIN:
A calibração encontrou `bars_valid=5` como ótimo para o WIN, MAS o código-fonte usa `bars_valid=3` hardcoded.
Isso significa que a simulação definitiva rodou com `bars_valid=3` para AMBOS os ativos (WIN e WDO).
O dossiê SM2 documenta `bars_valid=5` para o WIN, que é o valor CALIBRADO, mas NÃO é o que rodou na simulação.

### Conclusão:
- O código SM2Base tem `bars_valid=3` fixo (não parametrizável)
- A simulação definitiva usou `bars_valid=3` para WIN e WDO (pois é o default da classe)
- O dossiê SM2 WIN diz `bars_valid=5` — diverge da simulação (que usou 3)
- O dossiê SM2 WDO diz `bars_valid=5` — diverge da simulação (que usou 3)
- A calibração encontrou WIN=5, WDO=3 como ótimos, mas o código não implementa essa diferenciação

### Impacto:
- Para o WDO: sem impacto, pois calibração=3 e simulação=3 (coincide com o default)
- Para o WIN: a calibração encontrou bars_valid=5 como ótimo, mas a simulação rodou com 3
  - Os resultados da simulação (PF=2.88, 12 trades, WR=75%) são com bars_valid=3
  - Se rodar com bars_valid=5, pode ter resultado diferente (possivelmente 13 trades, PF=2.74 conforme calibração)

### Decisão:
O dossiê deve documentar o que FOI EFETIVAMENTE USADO na simulação definitiva = bars_valid=3 para ambos.
Os resultados entregues ao Fernando (PF=2.88, 12 trades, WR=75% WIN / PF=1.61, 11 trades, WR=45.5% WDO) 
foram gerados com bars_valid=3 para ambos os ativos. O dossiê deve refletir isso.

## Verificação das Métricas SM1

### SM1 WIN — Dossiê vs JSON:
| Métrica | Dossiê | JSON | Status |
|---------|--------|------|--------|
| Total Trades | 35 | 35 | ✓ |
| Win Rate | 20.0% | 20.0% | ✓ |
| Profit Factor | 3.15 | 3.15 | ✓ |
| Resultado Líquido | R$2.675,98 | R$2.675,98 | ✓ |
| Retorno | 13.4% | 13.38% | ✓ (arredondamento) |
| MaxDD | R$414,76 (2.1%) | R$414,76 (2.1%) | ✓ |

### SM1 WDO — Dossiê vs JSON:
| Métrica | Dossiê | JSON | Status |
|---------|--------|------|--------|
| Total Trades | 29 | 29 | ✓ |
| Win Rate | 24.1% | 24.1% | ✓ |
| Profit Factor | 3.93 | 3.93 | ✓ |
| Resultado Líquido | R$8.149,53 | R$8.149,53 | ✓ |
| Retorno | 40.8% | 40.75% | ✓ (arredondamento) |
| MaxDD | R$1.254,42 (6.1%) | R$1.254,42 (6.1%) | ✓ |

### SM2 WIN — Dossiê vs JSON:
| Métrica | Dossiê | JSON | Status |
|---------|--------|------|--------|
| Total Trades | 12 | 12 | ✓ |
| Win Rate | 75.0% | 75.0% | ✓ |
| Profit Factor | 2.88 | 2.88 | ✓ |
| Resultado Líquido | R$3.425,84 | R$3.425,84 | ✓ |
| Retorno | 17.1% | 17.13% | ✓ (arredondamento) |
| MaxDD | R$1.365,00 (5.9%) | R$1.365,00 (5.9%) | ✓ |

### SM2 WDO — Dossiê vs JSON:
| Métrica | Dossiê | JSON | Status |
|---------|--------|------|--------|
| Total Trades | 11 | 11 | ✓ |
| Win Rate | 45.5% | 45.5% | ✓ |
| Profit Factor | 1.61 | 1.61 | ✓ |
| Resultado Líquido | R$4.042,67 | R$4.042,67 | ✓ |
| Retorno | 20.2% | 20.21% | ✓ (arredondamento) |
| MaxDD | R$3.187,00 (15.9%) | R$3.187,00 (15.9%) | ✓ |

## Parâmetros SM1 — Script vs Dossiê:
| Parâmetro | Script WIN | Dossiê WIN | Script WDO | Dossiê WDO | Status |
|-----------|-----------|------------|-----------|------------|--------|
| body_ratio_min | 0.65 | 0.65 | 0.70 | 0.70 | ✓ |
| range_multiplier | 2.0 | 2.0 | 2.0 | 2.0 | ✓ |
| mult_atr | 0.3 | 0.3 | 0.3 | 0.3 | ✓ |
| mult_range | 0.3 | 0.3 | 0.3 | 0.3 | ✓ |
| trailing_trigger_r | 1.0 | 1.0R | 1.0 | 1.0R | ✓ |
| max_daily_trades | 2 | 2 | 2 | 2 | ✓ |
| time_stop_bars | 12 | 12 | 12 | 12 | ✓ |

## Parâmetros SM2 — Script vs Dossiê:
| Parâmetro | Script WIN | Dossiê WIN | Script WDO | Dossiê WDO | Status |
|-----------|-----------|------------|-----------|------------|--------|
| max_candles_bandeira | 8 | 8 | 4 | 4 | ✓ |
| max_depth_pct | 0.65 | 0.65 | 0.75 | 0.75 | ✓ |
| mult_atr | 1.0 | 1.0 | 0.6 | 0.6 | ✓ |
| mult_range | 0.5 | 0.5 | 0.7 | 0.7 | ✓ |
| trailing_trigger_r | 1.5 | 1.5R | 1.0 | 1.0R | ✓ |
| bars_valid (código) | 3 | 5 | 3 | 5 | ✗ DIVERGE |

## Resumo Final:
- **SM1:** 100% correto em ambos os ativos (métricas e parâmetros)
- **SM2:** Métricas 100% corretas; parâmetro `bars_valid` diverge no dossiê (diz 5, simulação usou 3)
- **Correção necessária:** Alterar `bars_valid` de 5 para 3 em AMBOS os ativos no dossiê SM2
