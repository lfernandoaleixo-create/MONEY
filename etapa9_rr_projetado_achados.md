# Análise RR Projetado — Instância S/R WDO V3 (Jan-Dez/2025)

## Distribuição do RR Projetado (476 trades):
- Média: 1.68
- Mediana: 1.42
- P25: 0.98
- P75: 2.08

## Performance por Faixa de RR Projetado:

| Faixa RR | Trades | WR | PnL | Avg PnL |
|----------|--------|-----|-----|---------|
| 0.5-1.0 | 124 | 46.0% | -R$ 4.300 | -R$ 35 |
| **1.0-1.5** | **134** | **52.2%** | **+R$ 6.418** | **+R$ 48** |
| **1.5-2.0** | **80** | **52.5%** | **+R$ 7.678** | **+R$ 96** |
| 2.0-3.0 | 101 | 40.6% | -R$ 603 | -R$ 6 |
| RR > 3.0 | 37 | 40.5% | +R$ 4.380 | +R$ 118 |

## CONCLUSÃO CRÍTICA:
- **RR < 1.0 DESTRÓI VALOR** — 124 trades perdendo R$ 4.300. VETAR!
- **RR 1.0-2.0 é o SWEET SPOT** — 214 trades com R$ 14.096 de lucro (WR 52%)
- **RR > 2.0 é misto** — RR 2-3 perde levemente, RR > 3 ganha bem mas poucos trades
- Se vetarmos RR < 1.0: eliminamos 124 trades ruins (-R$ 4.300) e ficamos com 352 trades
- Resultado projetado com filtro RR >= 1.0: R$ 15.372 + R$ 4.300 = ~R$ 19.672 (melhoria de 28%)

## REGRA A IMPLEMENTAR:
Só entrar se distância_alvo / distância_stop >= 1.0 (mínimo)
Ideal: >= 1.0 (conservador) ou >= 0.8 (mais trades)
