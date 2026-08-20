# SM3 Voltadinha WDO — Simulação Definitiva 10 Minis (RESULTADO CORRETO)

**Data:** 31/Jul/2026

## Resultado Final

| Métrica | Valor |
|:---|:---:|
| Total Trades | 15 |
| Wins | 7 |
| Losses | 8 |
| Win Rate | **46.7%** |
| Profit Factor | **2.48** |
| PnL (R$) | **R$ 5.840,00** |
| Retorno | 29.2% |
| MaxDD (R$) | R$ 1.798,00 |
| MaxDD% | **9.0%** |
| Gross Profit | R$ 9.782,00 |
| Gross Loss | R$ 3.942,00 |

## Gate de Qualidade

| Critério | Valor | Gate | Status |
|:---|:---:|:---:|:---:|
| PF >= 1.30 | 2.48 | 1.30 | ✅ |
| WR >= 30% | 46.7% | 30% | ✅ |
| Trades >= 15 | 15 | 15 | ✅ |
| MaxDD <= 30% | 9.0% | 30% | ✅ |
| **VEREDICTO** | | | **✅ APROVADA** |

## Parâmetros Homologados

- limiar_assimetria: 4.0
- volatilidade_pct: 0.4
- stop_financeiro: 10.0
- mult_atr: 0.5
- mult_range: 0.7
- trailing_trigger_r: 0.8
- time_stop_bars: 12
- max_daily_trades: 2
- regime_filter: None
- hora_filter: None
- lot_size: 10 minis
- capital: R$ 20.000

## Nota

O script original tinha bug no print (usava `wr` como se fosse percentual mas era decimal).
O resultado real é WR=46.7% — APROVADA em todos os critérios do Gate.
