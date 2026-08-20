# Resultado da Análise dos Trades Bloqueados pelo PM

## Números Brutos

| Métrica | Valor |
|---------|-------|
| Total de trades individuais (sem PM) | 1.029 |
| Total de trades integrados (com PM) | 771 |
| **Trades bloqueados pelo PM** | **311 (30.2%)** |
| PnL individual (sem PM) | R$ 137.160 |
| PnL integrado (com PM) | R$ 88.029 |
| **PnL "perdido" pelo PM** | **R$ 49.131** |

## Análise dos 311 Trades Bloqueados

| Métrica | Valor |
|---------|-------|
| Trades bloqueados LUCRATIVOS | 123 (39.5%) |
| Trades bloqueados PERDEDORES | 188 (60.5%) |
| PnL total dos bloqueados | R$ +45.356 |
| PnL médio por trade bloqueado | R$ +146 |

## Interpretação

O PM bloqueia mais trades PERDEDORES (188) do que lucrativos (123). Isso indica que a seleção "menor SM vence" tem algum valor preditivo — as SMs de menor número tendem a ser mais lucrativas.

PORÉM: os 123 trades lucrativos bloqueados somam R$ 104.186 em lucro potencial. Se o Cérebro tivesse inteligência contextual para aprovar ESSES e bloquear os 188 perdedores, o portfólio ganharia R$ 104k a mais.

## Detalhamento por Instância (Bloqueios)

| Instância | Individual | Integrado | Bloqueados | PnL Bloq | W/L |
|-----------|-----------|-----------|-----------|----------|-----|
| SM12_2_MC_WIN | 193 | 128 | 67 | +R$ 7.005 | 25W/42L |
| SM12_6_RO_WIN | 158 | 131 | 53 | +R$ 3.655 | 16W/37L |
| SM9_1_BREAKOUT_WIN | 54 | 23 | 35 | -R$ 1.540 | 17W/18L |
| SM9_2_BREAKOUT_WDO | 58 | 30 | 30 | +R$ 5.269 | 17W/13L |
| SM11_1_WEDGE_WIN | 71 | 56 | 27 | +R$ 2.765 | 8W/19L |
| SM12_1_TFO_WIN | 21 | 4 | 17 | +R$ 6.315 | 9W/8L |
| SM10_1_MTR_WIN | 48 | 37 | 13 | +R$ 3.725 | 7W/6L |
| SM6_1_PULLBACK_WIN | 47 | 38 | 13 | +R$ 325 | 2W/11L |
| SM12_1_TFO_WDO | 15 | 4 | 11 | +R$ 4.836 | 6W/5L |
| SM12_3_SC_WIN | 24 | 14 | 10 | +R$ 1.900 | 3W/7L |

## Conclusão Crítica

O PM está fazendo um trabalho RAZOÁVEL (bloqueia mais perdedores que vencedores), mas está longe de ser inteligente. Ele bloqueia 123 trades lucrativos (R$ 104k) simplesmente porque "não tinha vaga" — não porque avaliou o contexto e decidiu que aquele trade era ruim.

A oportunidade de melhoria é enorme: R$ 104.186 em lucro potencial que poderia ser capturado com seleção contextual inteligente.
