# Fase III — Mapeamento de Dados Disponíveis

## Dados Disponíveis (M5 Parquets)
- WIN_2023: Jul/2023 a Dez/2023 (6 meses, 124 dias)
- WIN_2024: Jan/2024 a Dez/2024 (12 meses, 251 dias)
- WIN_2025: Jan/2025 a Dez/2025 (12 meses, 250 dias)
- WIN_2026: Jan/2026 a Jul/2026 (7 meses, 125 dias)
- WDO_2023: Jul/2023 a Dez/2023 (6 meses, 124 dias)
- WDO_2024: Jan/2024 a Dez/2024 (12 meses, 251 dias)
- WDO_2025: Jan/2025 a Dez/2025 (12 meses, 250 dias)
- WDO_2026: Jan/2026 a Jul/2026 (7 meses, 126 dias)

## IS (In-Sample) — Laboratório da Fase II
- Meses usados: Mai/2024, Ago/2024, Out/2024, Dez/2024, Fev/2025, Jul/2025
- Total: 6 meses, 128 dias

## Cronograma Fase III

### Etapa 9: Expansão IS (18 meses)
- Cronograma diz: "Jul/2023 a Dez/2024"
- Dados disponíveis: WIN_2023 (Jul-Dez) + WIN_2024 (Jan-Dez) = 18 meses, 375 dias
- Critério: PF Global >= 1.30, Drawdown Max <= 15%

### Etapa 10: Aquisição de Dados OOS
- Cronograma diz: "Jan/2025 a Jul/2026"
- Dados disponíveis: WIN_2025 (Jan-Dez) + WIN_2026 (Jan-Jul) = 19 meses, 375 dias
- Critério: 100% dos dias úteis OOS disponíveis

### Etapa 11: Validação OOS
- Período: Jan/2025 a Jul/2026 (19 meses)
- Critério: PF OOS >= 1.10, Degradação IS→OOS <= 30%, Max DD <= R$ 3.000/lote

### Etapa 12: Monte Carlo
- 10.000 simulações bootstrap sobre trades OOS
- Critério: Probabilidade de Ruína (perder 50% do capital) <= 5%

## Coluna de dados nos parquets
- date: data da barra
- time_start: horário de início
- time_end: horário de fim
- open, high, low, close: OHLC
- volume, trades_count, financial_vol
- aggressor_buy_qty, aggressor_sell_qty, delta
- rlp_qty, auction_qty, vwap_bar, vwap_cumulative
- max_single_trade, cum_delta, bar_number, empty_bar

## Configuração do Cérebro (Fase II Final)
- 21 instâncias (12 WIN, 9 WDO)
- 10 minicontratos fixos
- Exposição: 2x2 (max 2 WIN + 2 WDO simultâneos)
- Gate de Regime: ativo, threshold 0.3
- Prioridade Dinâmica: por aderência ao contexto
