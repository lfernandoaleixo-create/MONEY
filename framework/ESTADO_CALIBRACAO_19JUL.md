# Estado da Calibração — 19/07/2026

## O que foi feito hoje:

### 1. Proteção de 1 Barra no Execution Engine
- **Arquivo:** `/home/ubuntu/projeto_trading/framework/engines/execution_engine.py`
- **Mudança:** Posições recém-preenchidas via LIMIT/STOP não são verificadas para stop/alvo na mesma barra do fill
- **Exceção:** Ordens MARKET continuam sendo verificadas normalmente
- **Impacto:** PF da SM1.1 subiu de 0.65 para 0.91 (baseline)

### 2. Teste de Vizinhança Corrigido (v2 — Análise Multivariada de Platôs)
- **Arquivo:** `/home/ubuntu/projeto_trading/framework/engines/grid_search_engine.py`
- **Mudança:** Novo `_analyze_robustness` com 3 critérios:
  1. Concentração no Top 10 (≥70% usa mesmo valor → platô)
  2. Span no Top 10 (≤75% do range + densidade ≥40%)
  3. Melhor PF médio (se densidade ≥30%)
- **Fallback:** Manter default se nenhum critério atendido

### 3. SM1.1 Calibrada com Sucesso
- **Parâmetros calibrados:** body_ratio_min=0.80, range_multiplier=1.20, min_range_forca=150, zona_tolerancia=20
- **Resultado IS:** PF=1.34, 152 trades, WR=29.6%, PnL=+R$438
- **Status:** APROVADA_IS (com o novo teste de vizinhança)

### 4. Próximo: SM1.2 a SM1.6
- Script: `/home/ubuntu/projeto_trading/framework/calibracao_sm1_batch.py`
- Roda 5 instâncias em sequência (SM1.2 WDO Trend, SM1.3 Range WIN, SM1.4 Range WDO, SM1.5 Emendada WIN, SM1.6 Emendada WDO)
- Estimativa: ~5 horas (5 × 60 min cada)

## Arquivos-chave:
- Grid Search Engine: `engines/grid_search_engine.py`
- Execution Engine (corrigido): `engines/execution_engine.py`
- Calibração SM1.1 resultado: `calibracao_resultados/SM1_1_calibracao_detalhado.json`
- Script batch SM1: `calibracao_sm1_batch.py`
- Dados IS WIN: `/tmp/IS_WIN_concat.parquet` (40.500 barras)
- Dados IS WDO: `/tmp/IS_WDO_concat.parquet` (40.500 barras)
- Parquets originais: `/home/ubuntu/projeto_trading/dados/m5/`

## Decisões tomadas:
1. IS = Jul/2023 a Dez/2024 (18 meses)
2. OOS = Jan/2025 a Jul/2026 (18 meses) — NÃO TOCAR até Passo 10
3. Gate de qualidade IS: PF ≥ 1.30, Trades ≥ 30, WR ≥ 25%
4. Grid: 400 combinações por instância (4 × 5 × 4 × 5)
5. Workers: 2 (CPU-bound, sandbox tem 2 cores)

## Testes: 187 passando, 0 falhando
