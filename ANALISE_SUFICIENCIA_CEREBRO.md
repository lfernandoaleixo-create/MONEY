# Análise de Suficiência para Construção do Cérebro

**Data:** 03/08/2026 | **Autores:** Manos e Fernando

---

## 1. O Que é o "Cérebro"

Conforme o MANUAL_REFERENCIA_COMPLETO.md (Etapa 5-6), o Cérebro é o **sistema de decisão integrado** que orquestra todas as instâncias aprovadas simultaneamente sobre os mesmos dados de mercado, resolvendo conflitos, gerenciando risco e maximizando o retorno ajustado.

O BLUEPRINT_FRAMEWORK_BACKTEST_V4.md (Capítulo 6) especifica que o Cérebro = Portfolio Manager + BacktestRunner + Regras de Precedência + Alocação de Lotes.

---

## 2. O Que JÁ TEMOS (Verificado no Código)

### 2.1 Infraestrutura de Código (100% implementada)

| Componente | Arquivo | Linhas | Status |
|---|---|---|---|
| BaseStrategy (classe abstrata) | strategies/base_strategy.py | 629 | COMPLETO |
| BacktestRunner (orquestrador) | engines/backtest_runner.py | 503 | COMPLETO |
| ExecutionEngine (ordens/posições) | engines/execution_engine.py | 504 | COMPLETO |
| DataEngine (dados/indicadores) | engines/data_engine.py | 393 | COMPLETO |
| PortfolioManager (árbitro) | engines/portfolio_manager.py | 637 | COMPLETO |
| GridSearchEngine (calibração) | engines/grid_search_engine.py | 614 | COMPLETO |
| MetricsEngine (métricas) | engines/metrics_engine.py | 597 | COMPLETO |
| ReportGenerator (relatórios) | engines/report_generator.py | 403 | COMPLETO |
| Models (tipos/enums/dataclasses) | core/models.py | ~300 | COMPLETO |

### 2.2 Estratégias Implementadas (12 famílias, ~9000 linhas)

Todas as 12 famílias têm código funcional com factory functions (`create_smX_instances()`):

| Estratégia | Arquivo | Linhas | Factory |
|---|---|---|---|
| SM1 — A Clássica | sm1_a_classica.py | 776 | create_sm1_instances() |
| SM2 — Trade da Bunda | sm2_trade_da_bunda.py | 584 | create_sm2_instances() |
| SM3 — Momentum | sm3_momentum.py | 581 | create_sm3_instances() |
| SM4 — Pedala Robinho | sm4_pedala_robinho.py | 574 | create_sm4_instances() |
| SM5 — Segunda Barra | sm5_segunda_barra.py | 718 | create_sm5_instances() |
| SM6 — Pullback Trend | sm6_pullback_trend.py | 786 | create_sm6_instances() |
| SM7 — Momentum Breakout | sm7_momentum_breakout.py | 607 | create_sm7_instances() |
| SM8 — Range Fader | sm8_range_fader.py | 663 | create_sm8_instances() |
| SM9 — Breakout Mode | sm9_breakout_mode.py | 578 | create_sm9_instances() |
| SM10 — MTR | sm10_mtr.py | 710 | create_sm10_instances() |
| SM11 — Wedge | sm11_wedge.py | 460 | create_sm11_instances() |
| SM12 — Spike & Channel | sm12_spike_channel.py | 1946 | create_sm12_bloco_a/b_instances() |

### 2.3 Funcionalidades do Engine Já Implementadas

- Ordens MARKET, LIMIT, STOP, STOP_LIMIT
- OCO bilateral (SM9) com cancelamento automático da oposta
- Stop-and-Reverse (`reverse_position`)
- Close Partial (scale-out)
- Trailing Stop (automático e manual via `update_stop`)
- Time Stop (barras máximas posicionado)
- End-of-Day forçado (fecha tudo às 17h)
- Expiração de ordens (`bars_valid`)
- Máquina de estados expandida (7 estados além dos 4 básicos)
- Handoff SM7→SM12 (`execute_handoff` no Runner)
- Scale-In (`add_to_position` na BaseStrategy)

### 2.4 Portfolio Manager — Regras Implementadas

Todas as 12 regras de precedência do Blueprint V4 estão implementadas:

| # | Regra | Implementação |
|---|---|---|
| 1 | SM10 vs SM12 — SM10 vence | `_apply_precedence_rules` |
| 2 | SM6 vs SM7 (spike) — SM7 vence | `_resolve_sm6_vs_sm7` |
| 3 | SM6 vs SM7 (canal) — SM6 vence | `_resolve_sm6_vs_sm7` |
| 4 | SM11 vs SM8 — SM11 vence | `_apply_precedence_rules` |
| 5 | SM11 vs SM9 — contexto diferente | Não conflitam |
| 6 | SM8 vs SM9 — SM9 vence | `_apply_precedence_rules` |
| 7 | SM8 vs SM4 — vetar dupla | Implícito (1 pos/ativo) |
| 8 | SM8 vs SM7 — FIFO | `_resolve_opposite_directions` |
| 9 | SM7→SM12 — Handoff | `execute_handoff` |
| 10 | SM12 vs SM7 (overshoot) | Coberto por regra 2/3 |
| 11 | SM11+SM10 — confluência | Ambos aprovados |
| 12 | SM7→SM9 — sequenciais | Sem conflito |

Além disso:
- Redução por correlação WIN×WDO (50%)
- Trava disciplinar SM4 (SM1+SM4 stoparam → SM4 bloqueada)
- Limite de exposição total (max 2: 1 WIN + 1 WDO)
- Limite de trades diários por instância

### 2.5 Dados de Mercado

- Parquets M5 WIN e WDO: Jan/2024 a Jun/2024 (6 meses)
- 21 campos por barra: OHLCV + delta + agressão + VWAP + volume profile

### 2.6 Testes de Integração Existentes

- `test_integration.py`: DataEngine + ExecutionEngine
- `test_sprint2.py`: BaseStrategy + PM + Runner multi-instância
- Smoke tests para cada família (SM1-SM12)

---

## 3. Instâncias Aprovadas com Parâmetros Calibrados (21 instâncias)

### 3.1 Status dos Parâmetros Calibrados por Instância

| # | Instância | Ativo | PF | Trades | Parâmetros no JSON | Parâmetros na Factory |
|---|---|---|---|---|---|---|
| 1 | SM1 — Clássica | WIN | 1.77 | 54 | calibracao_resultados_sm1_v2 | create_sm1_instances() |
| 2 | SM1 — Clássica | WDO | 3.13 | 24 | calibracao_resultados_sm1_v2 | create_sm1_instances() |
| 3 | SM2 — Trade da Bunda | WIN | ~2.74 | 12 | calibracao_resultados_sm2_v2 | create_sm2_instances() |
| 4 | SM2 — Trade da Bunda | WDO | ~1.70 | 10 | calibracao_resultados_sm2_v2 | create_sm2_instances() |
| 5 | SM3 — Voltadinha | WDO | 2.48 | 13 | calibracao_sm3_v4_resultados.json | create_sm3_instances() |
| 6 | SM5 — Segunda Barra | WIN | 1.73 | 25 | calibracao_sm5_resultados.json | create_sm5_instances() |
| 7 | SM5 — Segunda Barra | WDO | 1.65 | 30 | calibracao_sm5_resultados.json | create_sm5_instances() |
| 8 | SM6 — Pullback Trend | WIN | 1.54 | 49 | simulacao_onda2_final_resultado.json | create_sm6_instances() |
| 9 | SM7 — Momentum Breakout | WIN | 1.37 | 30 | simulacao_onda2_final_resultado.json | create_sm7_instances() |
| 10 | SM8 — Range Fader | WDO | 1.36 | 45 | calibracao_onda3_resultado.json | create_sm8_instances() |
| 11 | SM9 — Breakout Mode | WIN | 1.64 | 39 | calibracao_onda3_resultado.json | create_sm9_instances() |
| 12 | SM9 — Breakout Mode | WDO | 1.94 | 51 | calibracao_onda3_resultado.json | create_sm9_instances() |
| 13 | SM10 — MTR | WIN | 1.64 | 48 | calibracao_onda4_resultado.json | create_sm10_instances() |
| 14 | SM11 — Wedge | WIN | 1.67 | 71 | calibracao_onda4_resultado.json | create_sm11_instances() |
| 15 | SM12.1 — TFO | WIN | 1.80 | 21 | calibracao_sm12_bloco_a_resultado.json | create_sm12_bloco_a_instances() |
| 16 | SM12.1 — TFO | WDO | 1.66 | 15 | calibracao_sm12_bloco_a_resultado.json | create_sm12_bloco_a_instances() |
| 17 | SM12.3 — Spike & Channel | WIN | 2.55 | 24 | calibracao_sm12_bloco_a_resultado.json | create_sm12_bloco_a_instances() |
| 18 | SM12.3 — Spike & Channel | WDO | 2.60 | 21 | calibracao_sm12_bloco_a_resultado.json | create_sm12_bloco_a_instances() |
| 19 | SM12.6 — Retorno à Origem | WIN | 1.35 | 136 | calibracao_sm12_bloco_a_resultado.json | create_sm12_bloco_a_instances() |
| 20 | SM12.2 — Micro Canal | WIN | 1.32 | 193 | cal_bloco_b_result.json | create_sm12_bloco_b_instances() |
| 21 | SM12.4 — Dueling Lines | WDO | 1.55 | 74 | cal_bloco_b_result.json | create_sm12_bloco_b_instances() |

---

## 4. O Que FALTA para Construir o Cérebro

### 4.1 LACUNA PRINCIPAL: Backtest Integrado Multi-Ativo Simultâneo

O BacktestRunner atual processa **um ativo por vez** (WIN OU WDO). Para o Cérebro funcionar de verdade, precisamos de um **BacktestRunner Dual** que:

- Processe WIN e WDO **simultaneamente** (barra a barra sincronizadas)
- Permita que o PM veja ordens de ambos os ativos na mesma barra
- Aplique a regra de correlação WIN×WDO corretamente (precisa ver ambos)
- Gerencie a exposição total (1 WIN + 1 WDO) de forma real

**Status:** O PM já implementa a lógica, mas o Runner só roda um ativo. Precisa de um wrapper `DualAssetRunner` que sincronize dois DataEngines.

### 4.2 LACUNA SECUNDÁRIA: Validação dos Parâmetros nas Factories

As factories (`create_smX_instances()`) foram escritas com os parâmetros calibrados embutidos, mas **não foi feita uma validação cruzada** para confirmar que os parâmetros no código correspondem exatamente aos melhores parâmetros dos JSONs de calibração. Precisa de um script de auditoria.

### 4.3 LACUNA TERCIÁRIA: Alocação de Lotes (Kelly/Sizing)

O relatório de 5 ondas usa "10 minis" para todas as instâncias. O Cérebro real precisa de:
- Alocação baseada no Kelly Criterion (ou fractional Kelly)
- Ponderação por PF, WR, e frequência de trades
- Respeito ao capital disponível e margem

### 4.4 Limitações Conhecidas (NÃO Bloqueantes)

| Limitação | Impacto | Mitigação |
|---|---|---|
| Dados macro (EWZ, SP500, DXY) | Instâncias AMARELO não entraram | Não afeta as 21 aprovadas |
| Leitura de book/absorção | Instâncias VERMELHO reprovadas | Não afeta as 21 aprovadas |
| Timeframe adaptativo (M2/M15) | SM5/SM7 operam só M5 | Heurísticas compensam |
| Operação intra-barra | Limitada por OHLC | Heurística pessimista (conservadora) |
| Validação OOS | Não temos Jul-Dez/2024 | Pode ser feita depois |

---

## 5. VEREDICTO FINAL

### O material é SUFICIENTE para construir o Cérebro?

**SIM, com uma ressalva técnica.**

Todos os blocos fundamentais existem e estão funcionais:
- 21 instâncias aprovadas com parâmetros calibrados e factories prontas
- Engine de execução com todas as funcionalidades (OCO, S&R, handoff, scale-in/out)
- Portfolio Manager com todas as 12 regras de precedência
- BacktestRunner com orquestração multi-instância

**A única peça que precisa ser construída** é o `DualAssetRunner` — um wrapper que sincronize dois DataEngines (WIN e WDO) e alimente o mesmo PM com ordens de ambos os ativos na mesma barra. Isso é trabalho de **integração** (~200-300 linhas de código), não de desenvolvimento de novos componentes.

### Plano de Construção do Cérebro (Estimativa: 2-3 sessões)

| Etapa | Descrição | Esforço |
|---|---|---|
| 1 | Criar `DualAssetRunner` (sincroniza WIN+WDO) | 1 sessão |
| 2 | Auditar factories vs JSONs de calibração | 30 min |
| 3 | Montar script integrado (21 instâncias) | 30 min |
| 4 | Rodar backtest integrado (6 meses) | 1-2h execução |
| 5 | Analisar interações e ajustar alocação | 1 sessão |
| 6 | Gerar relatório do sistema integrado | 30 min |

---

## 6. Inventário Completo de Arquivos do Projeto

### Código (14 arquivos de estratégia + 8 engines)
- `framework/strategies/base_strategy.py` (629 linhas)
- `framework/strategies/sm1_a_classica.py` a `sm12_spike_channel.py` (9.000 linhas total)
- `framework/engines/backtest_runner.py` (503 linhas)
- `framework/engines/execution_engine.py` (504 linhas)
- `framework/engines/data_engine.py` (393 linhas)
- `framework/engines/portfolio_manager.py` (637 linhas)
- `framework/engines/grid_search_engine.py` (614 linhas)
- `framework/engines/metrics_engine.py` (597 linhas)
- `framework/engines/report_generator.py` (403 linhas)
- `framework/core/models.py` (~300 linhas)

### Calibrações (JSONs com parâmetros ótimos)
- `calibracao_resultados_sm1_v2/` (6 JSONs)
- `calibracao_resultados_sm2_v2/` (4 JSONs)
- `calibracao_sm3_v4_resultados.json`
- `calibracao_sm5_resultados.json`
- `calibracao_sm6_v2_resultado.json`
- `calibracao_sm7_resultados.json`
- `calibracao_onda3_resultado.json` (SM8, SM9)
- `calibracao_onda4_resultado.json` (SM10, SM11)
- `calibracao_sm12_bloco_a_resultado.json`
- `cal_bloco_b_result.json`

### Documentação
- `BLUEPRINT_FRAMEWORK_BACKTEST_V4.md` (arquitetura)
- `MANUAL_REFERENCIA_COMPLETO.md` (manual mestre)
- `DOCUMENTO_METRICA_MASTER.md` (gates de qualidade)
- 12 Contratos de Interface (`CI_SM1` a `CI_SM12`)
- `RELATORIO_RESULTADOS_5ONDAS.md/pdf` (consolidado)
- `LISTA_ESTRATEGIAS_STATUS.md/pdf` (45 instâncias)
- Dossiês e relatórios por onda

### Dados
- `data/WIN_M5_6meses.parquet`
- `data/WDO_M5_6meses.parquet`
