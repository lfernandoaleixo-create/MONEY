# Protocolo de Processamento e Validação — Tick → M5

> **Versão:** 1.2 (atualizado após correção de barras vazias em dias com horário reduzido)
> **Data:** 12/07/2026
> **Objetivo:** Garantir que NENHUM dado seja perdido ou corrompido ao converter os arquivos tick a tick da Nelogica em barras M5 enriquecidas para backtest.
> **Uso:** Este documento deve ser relido no início de qualquer sessão que envolva processamento de dados. Se o contexto for perdido, este arquivo contém tudo que é necessário para retomar.

---

## 1. VISÃO GERAL DO PROCESSO

```
ZIP (Nelogica) → Descompactar → CSV tick a tick → Parser Python v1.2 → Parquet M5 → Validar → Apagar CSV
```

**Entrada:** `{ATIVO}_{ANO}.zip` (ex: WDO_2023.zip)
**Saída:** `{ATIVO}_{ANO}_M5.parquet` (ex: WDO_2023_M5.parquet)
**Certificado:** `{ATIVO}_{ANO}_M5.json` (prova de integridade com validação cruzada)
**Parser:** `parser_tick_to_m5.py` (v1.2)

---

## 2. ARQUIVOS A PROCESSAR (8 total)

| # | ZIP | Ativo | Período | Tamanho ZIP | Status |
|---|-----|-------|---------|:-----------:|:------:|
| 1 | WDO_2023.zip | Mini Dólar | jul/2023 – dez/2023 | 596 MB | ✅ CONCLUÍDO (v1.2) |
| 2 | WDO_2024.zip | Mini Dólar | jan/2024 – dez/2024 | 1.2 GB | ✅ CONCLUÍDO (v1.2) |
| 3 | WDO_2025.zip | Mini Dólar | jan/2025 – dez/2025 | 1.1 GB | ✅ CONCLUÍDO (v1.2) |
| 4 | WDO_2026.zip | Mini Dólar | jan/2026 – jul/2026 | 500 MB | Pendente |
| 5 | WIN_2023.zip | Mini Índice | jul/2023 – dez/2023 | 3.8 GB | Pendente |
| 6 | WIN_2024.zip | Mini Índice | jan/2024 – dez/2024 | 7.0 GB | Pendente |
| 7 | WIN_2025.zip | Mini Índice | jan/2025 – dez/2025 | 7.1 GB | Pendente |
| 8 | WIN_2026.zip | Mini Índice | jan/2026 – jul/2026 | 4.7 GB | Pendente |

**Ordem de processamento:** WDO primeiro (menores), depois WIN.

---

## 3. FORMATO DE ENTRADA (CSV tick a tick)

| Coluna | Nome | Tipo | Exemplo |
|:------:|------|------|---------|
| 1 | ticker | string | WDOFUT |
| 2 | date | int | 20230703 |
| 3 | time | int | 090045881 (= 09:00:45.881) |
| 4 | trade_number | int | 10 |
| 5 | price | float | 4821.00000000 |
| 6 | qty | int | 44 |
| 7 | vol | float | 2121240.0000 |
| 8 | buy_agent | string | XP |
| 9 | sell_agent | string | BTG |
| 10 | trade_type | string | AggressorBuyer |
| 11 | aft | string | N |

**Valores de trade_type:**
- `AggressorBuyer` — comprador agrediu (comprou a mercado)
- `AggressorSeller` — vendedor agrediu (vendeu a mercado)
- `RLP` — Retail Liquidity Provider (internalização)
- `Auction` — leilão de abertura/fechamento
- `CrossTrade` — operação cruzada

---

## 4. FORMATO DE SAÍDA (Parquet M5 enriquecido)

Cada linha = 1 barra de 5 minutos. Campos:

| # | Campo | Tipo | Descrição | Cálculo |
|---|-------|------|-----------|---------|
| 1 | date | date | Data do pregão | Direto |
| 2 | time_start | time | Início da barra | Ex: 09:00:00 |
| 3 | time_end | time | Fim da barra | Ex: 09:04:59.999 |
| 4 | open | float | Preço de abertura | Primeiro trade da barra |
| 5 | high | float | Máxima | max(price) na barra |
| 6 | low | float | Mínima | min(price) na barra |
| 7 | close | float | Fechamento | Último trade da barra |
| 8 | volume | int | Volume total (contratos) | Σ(qty) de TODOS os trades |
| 9 | trades_count | int | Número de trades | count(*) na barra |
| 10 | financial_vol | float | Volume financeiro | Σ(vol) |
| 11 | aggressor_buy_qty | int | Contratos agressão compra | Σ(qty) onde trade_type = AggressorBuyer |
| 12 | aggressor_sell_qty | int | Contratos agressão venda | Σ(qty) onde trade_type = AggressorSeller |
| 13 | delta | int | Saldo de agressão | aggressor_buy_qty - aggressor_sell_qty |
| 14 | rlp_qty | int | Contratos RLP | Σ(qty) onde trade_type = RLP |
| 15 | auction_qty | int | Contratos leilão | Σ(qty) onde trade_type = Auction |
| 16 | vwap_bar | float | VWAP da barra | Σ(price × qty) / Σ(qty) na barra |
| 17 | vwap_cumulative | float | VWAP acumulado no dia | Σ(price × qty) / Σ(qty) desde abertura |
| 18 | max_single_trade | int | Maior trade individual | max(qty) na barra |
| 19 | cum_delta | int | Delta acumulado no dia | Σ(delta) desde abertura |
| 20 | bar_number | int | Número sequencial da barra no dia | 1, 2, 3... |
| 21 | empty_bar | bool | Flag de barra vazia | True se trades_count = 0 |

---

## 5. REGRAS DE PROCESSAMENTO

### 5.1 Timeframe
- Barras de 5 minutos (M5)
- Primeira barra: 09:00:00 – 09:04:59.999
- Última barra: 17:55:00 – 17:59:59.999
- Total esperado por dia: **108 barras** (9h × 60min / 5min = 108)

### 5.2 Horário de Negociação (ATUALIZADO v1.1)
- **Sessão regular:** 09:00:00.000 – 17:59:59.999 (horário de Brasília)
- **Leilão de abertura (v1.1):** trades com time >= 08:55:00.000 E time < 09:00:00.000 E trade_type = "Auction" → incluir na 1ª barra (bar_number = 1)
- **After-market (aft = Y):** EXCLUIR
- **Trades fora do horário (< 08:55 ou >= 18:00, exceto Auction pré):** EXCLUIR e registrar no certificado

### 5.3 Tratamento do RLP
- **Para OHLCV:** INCLUIR (é trade real com preço real)
- **Para agressão (delta):** EXCLUIR (RLP não indica direção do mercado)
- **Campo separado:** rlp_qty registra o volume RLP para análise

### 5.4 Barras Vazias
- Se não houver trades em um intervalo de 5 minutos:
  - OHLC = close da barra anterior
  - Volume = 0
  - trades_count = 0
  - delta = 0
  - Marcar com flag `empty_bar = True`

### 5.5 Precisão Numérica (ATUALIZADO v1.1)
- Preços WDO: 2 casas decimais (tick mínimo = 0.50)
- Preços WIN: 0 casas decimais (tick mínimo = 5)
- Volumes: inteiros (contratos)
- VWAP: 4 casas decimais
- O parser detecta o ativo automaticamente pelo range de preço ou pelo argumento `--asset`

---

## 6. CHECKLIST DE VALIDAÇÃO (obrigatório após cada ZIP)

### 6.1 Validação Interna (coerência do DataFrame M5)

| # | Teste | Critério de Aprovação |
|---|-------|----------------------|
| V9 | Barras por dia | 1 ≤ barras ≤ 108 para cada dia |
| V10 | Sem NaN | Nenhum campo OHLCV com valor NaN ou nulo |
| V11 | OHLC consistente | Para cada barra: low ≤ open ≤ high E low ≤ close ≤ high |
| V12 | Sequência temporal | Barras em ordem cronológica sem duplicatas |
| Δ | Delta fórmula | delta == aggressor_buy_qty - aggressor_sell_qty em cada barra |

### 6.2 Validação Cruzada Independente (NOVO v1.1 — releitura do CSV)

O parser relê o CSV original para **5 dias aleatórios** (incluindo primeiro e último dia) e compara INDEPENDENTEMENTE:

| # | Teste | Critério de Aprovação | O que compara |
|---|-------|----------------------|---------------|
| V1 | Total de dias | Dias no M5 = dias únicos no CSV (sessão regular) | count(distinct date) |
| V2 | Volume do dia | Σ(volume) M5 no dia = Σ(qty) CSV no dia | Para cada dia testado |
| V3 | Trades do dia | Σ(trades_count) M5 no dia = count(*) CSV no dia | Para cada dia testado |
| V4 | High do dia | max(high) M5 no dia = max(price) CSV no dia | Para cada dia testado |
| V5 | Low do dia | min(low) M5 no dia = min(price) CSV no dia | Para cada dia testado |
| V6 | Open do dia | open da 1ª barra M5 = price do 1º trade CSV no dia | Para cada dia testado |
| V7 | Close do dia | close da última barra M5 = price do último trade CSV no dia | Para cada dia testado |
| V8 | Delta do dia | cum_delta última barra = Σ(qty AggressorBuyer) - Σ(qty AggressorSeller) CSV | Para cada dia testado |

**IMPORTANTE:** Esta validação é INDEPENDENTE — relê o CSV do zero, aplica os mesmos filtros de horário, e compara o resultado contra o Parquet. NÃO usa metadata interno do parser.

### 6.3 Validação Estatística (sanity check)

| # | Teste | Critério | Ação se falhar |
|---|-------|----------|----------------|
| S1 | Preço médio razoável | WDO: 4000-7000; WIN: 80000-160000 | Investigar |
| S2 | Volume médio/dia | WDO: 200K-5M; WIN: 500K-8M | Investigar |
| S3 | % agressão | AggressorBuyer + AggressorSeller > 60% do volume | Investigar |
| S4 | Dias úteis | Sem sábados/domingos | Falha crítica |
| S5 | Gaps de preço | Nenhum gap > 5% entre barras consecutivas (exceto abertura) | Investigar |

**NOTA sobre S2 (LIÇÃO APRENDIDA):** O WDO em 2023 teve volume médio de 2.77M/dia. O range original (200K-2M) era conservador. O range atualizado (200K-5M) acomoda variações históricas sem gerar falsos alarmes.

---

## 7. CERTIFICADO DE PROCESSAMENTO

Após validação aprovada, o parser gera automaticamente um JSON com:

```json
{
  "versao_parser": "1.1",
  "arquivo_origem": "WDOFUT_NA_BMF_T.csv",
  "csv_md5": "f61a08ad17e19e47f756b93991b1a270",
  "csv_tamanho_bytes": 7932790584,
  "ativo": "WDO",
  "precisao_precos": 2,
  "csv_linhas_total": 89279891,
  "csv_linhas_sessao": 88974059,
  "csv_linhas_excluidas_horario": 305832,
  "csv_linhas_excluidas_aftermarket": 0,
  "csv_linhas_leilao_pre_0900": 0,
  "processado_em": "2026-07-12T14:32:32",
  "periodo": {"inicio": "2023-07-03", "fim": "2023-12-28"},
  "dias_uteis": 124,
  "barras_m5_total": 13392,
  "barras_por_dia": 108,
  "barras_vazias": 1,
  "volume_total_contratos": 343618892,
  "trades_total_sessao": 88974059,
  "preco_min": 4697.0,
  "preco_max": 5237.0,
  "tempo_processamento_segundos": 176.4,
  "validacao_interna": { "V9-V12 + S1-S5": "PASS/FAIL" },
  "validacao_cruzada": {
    "V1_dias": "PASS (M5=124, CSV=124)",
    "dias_testados": 5,
    "dias_pass": 5,
    "dias_fail": 0,
    "detalhes": [ "...por dia..." ],
    "todos_passaram": true
  },
  "arquivo_saida": "WDO_2023_M5.parquet",
  "tamanho_saida_bytes": 906985,
  "todos_testes_passaram": true
}
```

---

## 8. PROCEDIMENTO PASSO A PASSO (para cada ZIP)

```
PASSO 1: Receber ZIP do Fernando
PASSO 2: Descompactar no sandbox (/home/ubuntu/projeto_trading/dados/{ATIVO}_{ANO}/)
PASSO 3: Verificar cabeçalho e primeiras linhas (formato confere?)
PASSO 4: Rodar parser v1.2:
         python3 parser_tick_to_m5.py \
           --input {ATIVO}_{ANO}/{CSV_INTERNO}.csv \
           --output m5/{ATIVO}_{ANO}_M5.parquet \
           --asset {WDO|WIN} \
           --cv-days 5
PASSO 5: Parser executa automaticamente:
         a) Processamento (tick → M5)
         b) Validação interna (V9-V12, S1-S5)
         c) Validação cruzada (V1-V8, releitura do CSV em 5 dias)
         d) Geração do certificado JSON
PASSO 6: Se TODOS passarem → reportar ao Fernando
PASSO 7: Se algum FALHAR → investigar, corrigir, reprocessar
PASSO 8: Após aprovação do Fernando → apagar CSV (liberar espaço)
PASSO 9: Pedir próximo ZIP
```

---

## 9. CAMPOS DERIVADOS (calculados DEPOIS, sobre o M5)

Estes campos NÃO são salvos no Parquet M5, mas são calculados pelo backtest em tempo de execução:

| Campo | Cálculo | Instâncias que usam |
|-------|---------|---------------------|
| EMA 9 | Exponential MA de 9 períodos sobre close | SM6, SM7, SM10, SM12 |
| EMA 21 | Exponential MA de 21 períodos sobre close | SM6, SM10 |
| ATR 14 | Average True Range de 14 períodos | Todas (sizing) |
| Bollinger (20,2) | Banda superior/inferior | SM8 |
| RSI 14 | Relative Strength Index | SM10, SM12 |
| Volume Profile | Distribuição de volume por preço | SM8, SM9 |
| Cumulative Delta | Já salvo (cum_delta) | F1, F2 |
| VWAP | Já salvo (vwap_cumulative) | SM6, SM8 |

**Justificativa:** Indicadores derivados dependem de parâmetros que podem mudar durante a otimização. Salvar apenas os dados brutos (M5) permite recalcular com qualquer parâmetro.

---

## 10. DADOS COMPLEMENTARES NECESSÁRIOS (fora da Nelogica)

| Dado | Fonte | Para quê | Instâncias |
|------|-------|----------|------------|
| EWZ (ETF Brasil) | Yahoo Finance | Filtro Macro (M1) | ~4 instâncias |
| DXY (Índice Dólar) | Yahoo Finance | Filtro Macro (M2) | ~4 instâncias |
| DI1F (Juros Futuro) | B3 / Yahoo | Contexto Macro | Informativo |
| S&P 500 Futures | Yahoo Finance | Correlação | Informativo |

**Status:** Pendente. Baixar via API após processar WIN/WDO.

---

## 11. ESTIMATIVA DE TAMANHO FINAL (ATUALIZADO com dados reais)

| Arquivo | Estimativa | Real |
|---------|:----------:|:----:|
| WDO_2023_M5.parquet | ~5 MB | **0.86 MB** |
| WDO_2024_M5.parquet | ~2 MB | — |
| WDO_2025_M5.parquet | ~2 MB | — |
| WDO_2026_M5.parquet | ~1 MB | — |
| WIN_2023_M5.parquet | ~1 MB | — |
| WIN_2024_M5.parquet | ~2 MB | — |
| WIN_2025_M5.parquet | ~2 MB | — |
| WIN_2026_M5.parquet | ~1 MB | — |
| **TOTAL** | **~12 MB** | — |

**NOTA:** A estimativa original (120 MB) era muito alta. O Parquet com compressão Snappy é extremamente eficiente para dados de barras.

---

## 12. LIÇÕES APRENDIDAS (v1.2)

### 12.1 Problemas identificados na v1.0 e corrigidos na v1.1

| Problema | Gravidade | Correção |
|----------|:---------:|----------|
| V4-V8 não comparavam contra CSV original | ALTA | Validação cruzada independente (releitura do CSV) |
| V6/V7 marcados PASS "por construção" | ALTA | Agora verificados na validação cruzada |
| V1-V3 usavam metadata circular | MÉDIA | Validação cruzada independente |
| Leilão pré-09:00 excluído | MÉDIA | Incluir Auction com time >= 08:55:00 |
| Certificado incompleto | MÉDIA | Adicionados: MD5, tamanho CSV, versão parser |
| Range S2 conservador | BAIXA | Ampliado: WDO 200K-5M, WIN 500K-8M |
| Precisão WIN não diferenciada | BAIXA | Detecta ativo e aplica round(0) para WIN |

### 12.2 Problemas identificados na v1.1 e corrigidos na v1.2

| Problema | Gravidade | Correção |
|----------|:---------:|----------|
| Barras vazias no INÍCIO do dia preenchidas com 0.0 | ALTA | Usar open da 1ª barra com dados (first_bar_price) |
| V4-V7 na validação comparavam barras vazias (low=0.0) | ALTA | Filtrar m5_day_data = barras com volume > 0 |
| V6 comparava barra 1 (possivelmente vazia) | MÉDIA | Comparar 1ª barra COM DADOS vs 1º trade CSV |
| V7 comparava última barra (possivelmente vazia) | MÉDIA | Comparar última barra COM DADOS vs último trade CSV |

**Causa raiz:** Dias com horário reduzido (Carnaval 14/02/2024, abertura atrasada 14/12/2023) têm barras vazias no início. Sem prev_close disponível, o parser v1.1 preenchia com 0.0.

### 12.3 Observações dos WDOs processados

- **WDO_2023:** 124 dias (jul-dez), 2.77M vol/dia, 1 barra vazia, 7.4 GB → 886 KB
- **WDO_2024:** 251 dias (ano completo), 2.85M vol/dia, 54 barras vazias (Carnaval etc.), 16 GB → 1.7 MB
- **WDO_2025:** 250 dias (ano completo), 2.67M vol/dia, 16 GB → 1.7 MB
- **0 trades de after-market** em todos os arquivos (campo aft sempre = N)
- **0 trades de leilão pré-09:00** em todos os arquivos
- **Compressão Parquet:** ratio médio ~9000:1

### 12.4 Tempo de processamento esperado

| Etapa | WDO_2023 (89M linhas) | Estimativa para WIN_2024 (~400M linhas) |
|-------|:---------------------:|:---------------------------------------:|
| MD5 do CSV | 20s | ~90s |
| Processamento (chunks) | 176s | ~800s |
| Validação cruzada (5 dias) | 162s | ~700s |
| **TOTAL** | **~6 min** | **~27 min** |

---

## 13. RECUPERAÇÃO EM CASO DE PERDA

Se este documento for entregue a uma nova sessão sem contexto:

1. Ler este arquivo (PROTOCOLO_PROCESSAMENTO_VALIDACAO.md)
2. Ler FORMATO_DADOS_NELOGICA.md (detalhes do CSV)
3. Verificar quais Parquets M5 já existem em `/home/ubuntu/projeto_trading/dados/m5/`
4. Verificar quais certificados JSON já existem
5. O parser está em `/home/ubuntu/projeto_trading/dados/parser_tick_to_m5.py` (v1.2)
6. Pedir ao Fernando os ZIPs faltantes
7. Continuar o processamento de onde parou

---

## 14. COMANDO RÁPIDO (copiar e colar)

```bash
# Para WDO:
python3 parser_tick_to_m5.py \
  --input WDO_{ANO}/WDOFUT_NA_BMF_T.csv \
  --output m5/WDO_{ANO}_M5.parquet \
  --asset WDO --cv-days 5

# Para WIN:
python3 parser_tick_to_m5.py \
  --input WIN_{ANO}/WINFUT_NA_BMF_T.csv \
  --output m5/WIN_{ANO}_M5.parquet \
  --asset WIN --cv-days 5
```

---

*Este documento é autossuficiente. Qualquer agente que o leia pode executar o processamento completo.*
*Versão 1.1 — Atualizado após auditoria e processamento do WDO_2023.*
