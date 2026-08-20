# Estado da Implementação SM4 em M15 — 31/Jul/2026

## O Que Já Foi Feito

1. **SM3 WDO 10 minis — APROVADA:**
   - PF=2.48, Trades=15, WR=46.7%, PnL=R$5.840, MaxDD=9.0%
   - Resultado salvo em: `framework/simulacao_sm3_wdo_10minis_resultado.json`

2. **Helper de agregação M5→M15 criado:**
   - Arquivo: `framework/helpers/aggregate_m5_to_m15.py`
   - Parquets M15 gerados: `calibracao_dados/WIN_6MESES_M15.parquet` (4608 barras)
   - Parquets M15 gerados: `calibracao_dados/WDO_6MESES_M15.parquet` (4608 barras)

3. **Problema encontrado:** O Parquet M15 não tem a coluna `trades_count` que o DataEngine exige.
   - Solução: Adicionar `trades_count` na agregação (sum das 3 barras) OU
   - Solução alternativa: Fazer o DataEngine aceitar 0 quando a coluna não existe

## O Que Falta

1. Corrigir a agregação M5→M15 para incluir todas as colunas que o DataEngine espera
2. Rodar SM4 com dados M15 e parâmetros relaxados
3. Se gerar trades, calibrar a SM4 em M15
4. Gerar dossiê se aprovada

## Parâmetros M15 Planejados (Roadmap do Dossiê SM4)
- limiar_assimetria: testar 1.5, 2.0, 2.5 (relaxado de 2.5 original)
- max_candles_falha: testar 3, 5, 7 (mais tempo para descredenciar em M15)
- max_risco_pts: 500 WIN, 25 WDO (aumentado para M15)
- lot_size: 5 minis (reduzido por stop mais largo)
- Gatilho alternativo: entrada no close de candle de reversão (não no rompimento da mínima)

## Colunas que o DataEngine._row_to_bar() espera
Preciso verificar quais colunas são obrigatórias no Parquet:
- date, time_start, time_end, open, high, low, close, volume
- trades_count (FALTANDO no M15!)
- Possivelmente: tick_volume, real_volume, spread
