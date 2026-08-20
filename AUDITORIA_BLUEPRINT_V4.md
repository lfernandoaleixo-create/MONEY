# AUDITORIA CRITERIOSA DO BLUEPRINT V4

## INCONSISTÊNCIAS ENCONTRADAS

### 1. ERRO FACTUAL: Campos do Parquet vs Dataclass Bar (Cap. 2)
**O Blueprint diz:** `Bar` tem `vwap_bar`, `vwap_cumulative`, `delta`, `volume`.
**O Protocolo diz:** O Parquet tem 21 campos, incluindo `trades_count`, `financial_vol`, `aggressor_buy_qty`, `aggressor_sell_qty`, `rlp_qty`, `auction_qty`, `max_single_trade`, `cum_delta`, `bar_number`, `empty_bar`.
**Problema:** A dataclass `Bar` no Blueprint OMITE 11 campos que existem no Parquet. Alguns desses campos são USADOS pelos CIs (ex: `cum_delta` para detectar absorção, `bar_number` para saber se é a primeira barra, `trades_count` para filtrar barras vazias).
**Correção:** Expandir a dataclass `Bar` para incluir TODOS os 21 campos do Parquet.

### 2. ERRO FACTUAL: Valor do tick WIN (Cap. 5.2)
**O Blueprint diz:** "WIN: 1 tick = 5 pontos = R$ 1,00 por contrato"
**Realidade B3:** WIN: 1 ponto = R$ 0,20. Portanto 5 pontos = R$ 1,00. CORRETO.
**Mas o cálculo do exemplo diz:** "495 pontos × R$ 0,20/pt × 10 contratos = R$ 990,00"
**Verificação:** 495 × 0,20 × 10 = R$ 990,00. CORRETO.
**Status:** ✅ OK

### 3. INCONSISTÊNCIA: `is_first_bar` e `is_last_bar` vs campos reais (Cap. 2)
**O Blueprint diz:** `Bar` tem `is_first_bar: bool` e `is_last_bar: bool`.
**O Protocolo diz:** O Parquet tem `bar_number` (1, 2, 3...) e o horário é derivável de `time_start`.
**Problema:** Esses campos booleanos são deriváveis de `bar_number == 1` e `time_start == 17:55`. Não é um erro, mas é redundância. Melhor derivar no engine do que armazenar.
**Decisão:** Manter como campos derivados (calculados pelo Data Engine ao instanciar o Bar). Documentar isso.

### 4. OMISSÃO GRAVE: Tipo de Ordem STOP_LIMIT ausente (Cap. 5)
**Os CIs dizem:** Várias instâncias usam ordens "Stop com Limite" (ex: SM1 entra com Stop Order mas com preço limite para evitar slippage excessivo em gap).
**O Blueprint diz:** Só 3 tipos: MARKET, LIMIT, STOP.
**Problema:** Falta o tipo `STOP_LIMIT` (ativa como STOP, mas vira LIMIT ao ativar — não aceita slippage além do limite).
**Correção:** Adicionar `STOP_LIMIT` ao enum OrderType.

### 5. OMISSÃO: Timestamp usa int YYYYMMDDHHMM — perde a data (Cap. 2)
**O Blueprint diz:** `timestamp: int  # YYYYMMDDHHMM (ex: 202407120905)`
**O Protocolo diz:** O Parquet tem `date` (date) + `time_start` (time) como campos separados.
**Problema:** Usar um int único perde informação (não distingue entre barras de dias diferentes com mesmo horário se houver bug). Melhor usar `datetime` ou manter `date` + `time_start` separados como no Parquet.
**Correção:** Usar `datetime` do Python ou manter os campos separados.

### 6. OMISSÃO: Falta o campo `date` separado na Bar (Cap. 2)
**Problema:** O `on_day_start(date)` precisa saber a data. Se o timestamp é um int, o engine precisa parsear. Melhor ter `date` como campo explícito.
**Correção:** Adicionar `date: date` à dataclass.

### 7. OMISSÃO: Não define como detectar `is_trading_range()` (Cap. 7.2.5)
**O Blueprint diz:** "Ativado: Somente quando o classificador detecta `is_trading_range() == True`"
**Problema:** Não define COMO esse classificador funciona. Quais critérios? Quantas barras? Qual a amplitude mínima/máxima?
**Correção:** Definir formalmente: "Trading Range é detectado quando as últimas N barras (N=20 default) têm amplitude total < 2×ATR(14) E nenhuma barra fechou acima/abaixo de 1.5×ATR da média."

### 8. OMISSÃO: Não aborda o LOTE CLONADO (Cap. 4 e 5)
**Os CIs SM1-SM5 dizem:** O João Homem usa "lotes clonados" — divide a posição em 2 lotes com stops e alvos diferentes (ex: Lote 1 = scalp curto, Lote 2 = swing longo).
**O Blueprint diz:** A Order tem um único `stop_loss` e um único `take_profit`.
**Problema:** Não suporta múltiplos alvos para a mesma entrada.
**Correção:** Ou (a) a instância submete 2 Orders separadas na mesma barra (cada uma com seu alvo), ou (b) a Order suporta uma lista de alvos parciais. Opção (a) é mais simples e consistente com o SoC.

### 9. OMISSÃO: Não define o `Position` dataclass (Cap. 2)
**O Blueprint diz:** `self.position = None  # Objeto Position atual`
**Problema:** Nunca define o que é `Position`. É diferente de `Trade` (Trade é fechado, Position é aberta).
**Correção:** Adicionar dataclass `Position` com: entry_price, direction, qty, stop_loss, take_profit, entry_time, unrealized_pnl.

### 10. OMISSÃO: Não define como o engine trata GAPS de abertura (Cap. 5)
**Problema:** Se o WIN fecha em 120.000 e abre no dia seguinte em 120.500 (gap de 500 pts), e uma ordem STOP estava em 120.200, ela é preenchida no 120.200 ou no 120.500 (Open)?
**Correção:** Definir regra: "Se o Open da primeira barra do dia ultrapassa o preço de uma ordem STOP pendente, a ordem é preenchida no Open (com slippage), não no preço original do Stop. Isso simula o gap."

### 11. OMISSÃO: Não define limite de trades por dia por instância (Cap. 6)
**Os CIs dizem:** Várias instâncias têm limite de 1-2 trades por dia (SM1, SM4, SM5).
**O Blueprint diz:** Nada sobre isso.
**Correção:** Adicionar campo `max_daily_trades` no config da instância, e o engine bloqueia novas ordens após atingir o limite.

### 12. INCONSISTÊNCIA: EMA(220) warm-up diz "~2 dias" (Cap. 7)
**O Blueprint diz:** "EMA(220): Warm-Up Mínimo = 220 barras (~2 dias)"
**Cálculo real:** 108 barras/dia × 2 dias = 216 barras. 220 barras = 2.04 dias.
**Status:** Aceitável (arredondamento). Mas o warm-up REAL deveria ser 220 barras, não "2 dias". Vou corrigir para ser preciso.

### 13. OMISSÃO: Não define a VWAP Semanal e Mensal (Cap. 7.2.7)
**O Blueprint diz:** "VWAP Mensal, VWAP Semanal, VWAP Diária"
**Problema:** O Parquet só tem `vwap_cumulative` (diária). As VWAPs semanal e mensal precisam ser calculadas pelo engine acumulando os dados de múltiplos dias. Não define como.
**Correção:** Definir que o Data Engine mantém buffers rolling de 5 dias (semanal) e 22 dias (mensal) para calcular VWAPs de período maior.

### 14. OMISSÃO: Não aborda o horário reduzido (Cap. 7/8)
**O Protocolo diz:** Existem dias com horário reduzido (pré-feriado, etc.) onde o pregão fecha mais cedo.
**Problema:** O Blueprint assume sempre 108 barras/dia. Em dias curtos, pode haver menos.
**Correção:** O engine deve respeitar o campo `bar_number` e não assumir 108 barras fixas.

### 15. OMISSÃO: Não define como o PM resolve conflitos ENTRE ativos (Cap. 6)
**Problema:** Se SM1_WIN quer comprar WIN e SM1_WDO quer vender WDO (mesma direção macro), o PM reduz lote. Mas e se SM6_WIN quer comprar e SM8_WIN também quer comprar? Duas instâncias do MESMO ativo na MESMA direção?
**Correção:** Definir regra: "Máximo de 1 posição por ativo por vez. Se duas instâncias querem entrar no mesmo ativo na mesma direção, a de maior prioridade (SM mais baixo) entra e a outra é bloqueada."

---

## RESUMO DA AUDITORIA

| Tipo | Qtd | Gravidade |
|------|:---:|:---------:|
| Erros Factuais | 0 | — |
| Inconsistências | 2 | Média |
| Omissões Graves | 8 | Alta |
| Omissões Menores | 5 | Baixa |
| **TOTAL** | **15** | |

## AÇÕES NECESSÁRIAS
1. Expandir dataclass `Bar` para 21 campos
2. Adicionar dataclass `Position`
3. Adicionar `STOP_LIMIT` ao OrderType
4. Usar `datetime` em vez de int para timestamp
5. Definir regra de GAP de abertura
6. Definir `is_trading_range()` formalmente
7. Definir tratamento de lotes clonados
8. Adicionar `max_daily_trades`
9. Definir cálculo de VWAP semanal/mensal
10. Tratar dias com horário reduzido
11. Definir regra de conflito entre instâncias do mesmo ativo
