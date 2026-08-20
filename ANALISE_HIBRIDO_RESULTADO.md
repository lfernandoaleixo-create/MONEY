# Análise Comparativa: Nova vs Oficial — Melhor dos Dois Mundos

## Resultado por Instância (SM1-SM11 apenas, BacktestRunner contínuo, 10 minis)

| Instância | Oficial PnL | Nova PnL | Δ | Melhor | Decisão |
|---|---|---|---|---|---|
| SM1 WIN | R$ +1.668 | R$ +1.668 | R$ 0 | IGUAL | Manter (qualquer) |
| SM1 WDO | R$ +6.144 | R$ +6.144 | R$ 0 | IGUAL | Manter (qualquer) |
| SM2 WIN | R$ +719 | R$ +604 | R$ -115 | OFICIAL | Usar OFICIAL |
| SM2 WDO | R$ +1.793 | R$ +1.955 | R$ +161 | NOVA | Usar NOVA |
| SM3 WDO | R$ +1.990 | R$ +3.890 | R$ +1.900 | NOVA | Usar NOVA |
| SM5 WIN | R$ +7.547 | R$ +13.955 | R$ +6.408 | NOVA | Usar NOVA |
| SM5 WDO | R$ +746 | R$ +3.270 | R$ +2.524 | NOVA | Usar NOVA |
| SM6 WIN | R$ +4.335 | R$ +4.335 | R$ 0 | IGUAL | Manter (qualquer) |
| SM7 WIN | R$ +1.290 | R$ +1.410 | R$ +120 | NOVA | Usar NOVA |
| SM8 WDO | R$ +10.547 | R$ +6.486 | R$ -4.061 | OFICIAL | Usar OFICIAL |
| SM9 WIN | R$ +3.446 | R$ +3.446 | R$ 0 | IGUAL | Manter (qualquer) |
| SM9 WDO | R$ +11.062 | R$ +11.062 | R$ 0 | IGUAL | Manter (qualquer) |
| SM10 WIN | R$ +4.510 | R$ +4.510 | R$ 0 | IGUAL | Manter (qualquer) |
| SM11 WIN | R$ +8.605 | R$ +10.165 | R$ +1.560 | NOVA | Usar NOVA |

## Totais

| Cenário | PnL Total SM1-SM11 |
|---|---|
| Tudo OFICIAL | R$ +64.403 |
| Tudo NOVA | R$ +72.901 |
| **HÍBRIDO (melhor de cada)** | **R$ +77.077** |

## Ganhos do Híbrido

- vs Oficial: **+R$ 12.673** (+19,7%)
- vs Nova: **+R$ 4.176** (+5,7%)

## Detalhamento das Decisões

### Usar OFICIAL (2 instâncias):
- **SM2 WIN**: Oficial ganha R$ 115 a mais (12→13 trades, PF 1.23→1.19)
- **SM8 WDO**: Oficial ganha R$ 4.061 a mais! (trail_be_trigger=0.5 vs 1.0)

### Usar NOVA (6 instâncias):
- **SM2 WDO**: Nova ganha R$ 161 (regime_type='trend' + min_payoff=0.5)
- **SM3 WDO**: Nova ganha R$ 1.900 (trailing_trigger_r=0.8 + entry_type='voltadinha')
- **SM5 WIN**: Nova ganha R$ 6.408! (max_daily_trades=1 + time_stop=20 + amplitude filters)
- **SM5 WDO**: Nova ganha R$ 2.524 (amplitude filters + time_stop=20)
- **SM7 WIN**: Nova ganha R$ 120 (time_stop=20 vs 15)
- **SM11 WIN**: Nova ganha R$ 1.560 (target_rr=2.5 + time_stop=25 vs target_rr=3.0 + time_stop=20)

### Manter (6 instâncias — configs idênticas):
- SM1 WIN, SM1 WDO, SM6 WIN, SM9 WIN, SM9 WDO, SM10 WIN

## Nota Importante sobre SM5 WIN

A nova parametrização gera MAIS trades (38 vs 25) mas com PnL muito superior (+R$ 13.955 vs +R$ 7.547).
Isso ocorre porque `max_daily_trades=1` + `time_stop_bars=20` + filtros de amplitude permitem que trades
que antes seriam cortados pelo time_stop=12 cheguem ao target. O PF é menor (1.97 vs 2.26) mas o lucro
absoluto é 85% maior.

## Nota Importante sobre SM8 WDO

A diferença CRUCIAL é `trail_be_trigger`: 0.5 (oficial) vs 1.0 (nova).
Com 0.5, o stop é movido para breakeven após 0.5R de excursão favorável — muito mais agressivo.
Isso protege mais trades e resulta em PF=1.82 vs PF=1.36. Diferença de R$ 4.061!

## SM12 (7 instâncias — já estão perfeitas, Δ=0)

As SM12 não precisam de ajuste — rodam mês a mês com reset e já batem exatamente com o oficial.
PnL total SM12 = R$ 61.735 (confirmado).

## PORTFÓLIO FINAL HÍBRIDO PROJETADO

- SM1-SM11 Híbrido: R$ 77.077
- SM12 (7 instâncias): R$ 61.735
- **TOTAL: R$ 138.812** (vs R$ 121.938 oficial = +13,8%)
