# Estado da Calibração — Diagnóstico SM2

## Problema Identificado
A SM2 gera apenas **6 trades** em 40.500 barras (18 meses IS).

## Funil de Conversão (diagnóstico_sm2.py)
- Barras processadas: 40.281
- can_trade() = True: 40.281
- Regime válido (trend): 34.618 (86%)
- Candle de força detectado: 579
- ARMED: 579
- **Trades gerados: 6** (conversão ARMED→Trade = 1%)

## Causa Raiz Identificada
O problema está na função `is_bandeira()` em `helpers/pattern_detection.py`.

A SM2._process_armed() faz:
1. Acumula barras de recuo (máx 4 barras = max_candles_bandeira)
2. A cada barra, chama is_bandeira() para ver se a bandeira se formou
3. Se NÃO formou E o preço violou 50% do candle de força → aborta
4. Se demorou mais de 4 barras → aborta

O PROBLEMA é duplo:
1. **Aborto prematuro por violação de 50%:** Na linha 284-291 da SM2, ela verifica se
   bar.low < midpoint do candle de força. Mas isso é REDUNDANTE com o que is_bandeira()
   já verifica internamente (depth_limit). E pior: a SM2 usa 0.50 fixo aqui, enquanto
   max_depth_pct pode ser 0.40 ou 0.60 no grid.
   
2. **is_bandeira() exige recuo_bars >= 2:** Se a primeira barra após o candle de força
   já rompe (faz nova máxima acima do force_bar.high), o recuo_bars fica vazio e
   is_bandeira retorna fail. Isso é correto. MAS se a barra 1 recua e a barra 2 já
   rompe (break no loop), temos recuo_bars=[barra1] que é < 2, então fail.
   O problema é que muitos TDBs reais têm apenas 1 barra de recuo (micro-bandeira).

## Solução Proposta
1. **Remover a verificação redundante de 50%** na SM2._process_armed() (linhas 283-292)
   — deixar is_bandeira() cuidar disso via max_depth_pct.
2. **Reduzir o mínimo de barras de recuo de 2 para 1** em is_bandeira() — o CI diz
   "recuo de 1 a 6 barras", não "mínimo 2".
3. **Verificar o CI:** O CI_SM2 diz "count_recuo_candles() >= 2"? Se sim, manter.

## Verificação do CI_SM2
O CI diz na seção GATILHO:
> "Bandeira: recuo de 2 a 6 candles contra o movimento"
Portanto, mínimo 2 é CORRETO pelo CI.

## Nova Hipótese
Se 579 candles de força são detectados e apenas 6 geram trade, o problema é:
- A bandeira não se forma (recuo < 2 barras ou profundidade > 50%) → 573 abortados
- Preciso contar EXATAMENTE por que cada um aborta

## Próximo Passo
Instrumentar _process_armed para contar:
- Quantos abortam por "demorou demais" (> max_candles)
- Quantos abortam por "violação 50%" (linhas 283-292)
- Quantos formam bandeira mas falham no payoff

## Resultados SM1 (já concluídos)
| Instância | Status | PF | Trades |
|-----------|--------|:--:|:------:|
| SM1.1 WIN Trend | APROVADA_IS | 1.34 | 152 |
| SM1.2 WDO Trend | REPROVADA_IS | 0.89 | 194 |
| SM1.3 WIN Range | CONDICIONAL_IS | 1.41 | 23 |
| SM1.4 WDO Range | REPROVADA_IS | 1.05 | 303 |
| SM1.5 WIN Emendada | APROVADA_IS | 1.33 | 157 |
| SM1.6 WDO Emendada | REPROVADA_IS | 1.02 | 287 |

## Parâmetros Calibrados SM1 (aprovadas)
- SM1.1: body_ratio_min=0.80, range_multiplier=1.20, min_range=150, zona_tol=20
- SM1.5: body_ratio_min=0.80, range_multiplier=1.20, min_range=130, zona_tol=15

## Correções já feitas nesta sessão
1. Proteção de 1 barra no execution_engine (fill+stop na mesma barra)
2. min_range_forca parametrizável na SM2
3. BacktestRunner recebe config dict (não kwargs)
4. equity_final é PnL direto (não começa em 10000)

## Arquivos importantes
- /home/ubuntu/projeto_trading/framework/calibracao_sm2_batch.py (script SM2)
- /home/ubuntu/projeto_trading/framework/calibracao_sm1_batch.py (script SM1 — concluído)
- /home/ubuntu/projeto_trading/framework/calibracao_resultados/ (JSONs SM1)
- /home/ubuntu/projeto_trading/framework/engines/grid_search_engine.py (motor genérico)
- /home/ubuntu/projeto_trading/framework/RESULTADOS_SM1_COMPLETO.md
