# Status do Grid Search Engine — 19/07/2026

## DESCOBERTA IMPORTANTE

O teste de debug mostrou que a SM1.1 **funciona corretamente** quando rodada diretamente:
- 40.281 barras processadas
- 18.041 candles de força detectados
- 211 vezes armou (ARMED)
- **147 trades gerados**

O problema era no Grid Search Engine: a função `_run_single_backtest()` estava
passando `date_end=self.IS_END_DATE` (string '2024-12-31') como filtro, mas o 
Parquet concatenado JÁ contém apenas dados IS (2023+2024). O filtro de data
estava causando problemas porque comparava string com date.

## CORREÇÃO NECESSÁRIA

No `grid_search_engine.py`, a função `_run_single_backtest()` deve:
1. NÃO filtrar por data se o Parquet já é o período IS (que é o nosso caso)
2. OU converter a string para date antes de comparar

A solução mais simples: passar `date_end=None` quando o Parquet já é IS puro.

## PARÂMETROS JÁ TORNADOS CONFIGURÁVEIS

- SM1: body_ratio_min, range_multiplier, min_range_forca, zona_tolerancia
- SM2: min_payoff, max_candles_bandeira, max_depth_pct (já eram configuráveis)
- SM3: limiar_assimetria, stop_financeiro, max_voltadinha_pct (já eram configuráveis)
- SM4: limiar_assimetria, max_candles_falha (corrigido hoje)

## GRID SIZES (Design de Calibração)

- SM1 WIN: 4×5×4×5 = 400 combinações por instância
- SM1 WDO: 4×5×4×5 = 400 combinações por instância
- SM2: 4×4×5 = 80 combinações por instância
- SM3: 7×7×5 = 245 combinações por instância
- SM4: 4×3 = 12 combinações por instância

## PRÓXIMO PASSO

Corrigir o date_end no grid_search_engine.py (passar None quando IS já é puro)
e re-rodar o teste de SM1.1 com grid reduzido para confirmar.
