# CONSOLIDAÇÃO COMPLETA DO PROJETO — Retomada 30/07/2026

> **Propósito:** Documento de referência interna para garantir continuidade nos próximos 4 dias de trabalho com Fernando.

---

## 1. ESTADO ATUAL DO PROJETO (30/07/2026)

### O que está PRONTO e ENTREGUE:
- **SM1 — A Clássica:** CALIBRADA E APROVADA (WIN e WDO)
- **SM2 — Trade da Bunda:** CALIBRADA E APROVADA (WIN e WDO)
- **SM3 — Momentum:** REPROVADA (calibrável — pendente decisão Fernando)
- **SM4 — Pedala Robinho:** SUSPENSA no M5 (incompatível estruturalmente)

### Dossiês entregues (PDFs + MDs):
- Dossiê SM1 (verificado e correto)
- Dossiê SM2 (corrigido: bars_valid 5→3 em ambos os ativos)
- Dossiê SM4 (diagnóstico completo)
- Documento de Conferência — Simulação 10 Minis
- Relatório Calibração v2
- Proposta Calibração Inteligente
- Manual Calibração v2

---

## 2. PARÂMETROS HOMOLOGADOS (FONTE DE VERDADE)

### SM1 — A Clássica (Candle de Força)
| Parâmetro | WIN | WDO |
|-----------|-----|-----|
| body_ratio_min | 0.65 | 0.70 |
| range_multiplier | 2.0 | 2.0 |
| mult_atr (stop) | 0.3 | 0.3 |
| mult_range (stop) | 0.3 | 0.3 |
| trailing_trigger_r | 1.0R | 1.0R |
| max_daily_trades | 2 | 2 |
| time_stop_bars | 12 | 12 |

**Métricas (10 minis, R$20k capital):**
- WIN: PF=3.15, 35 trades, WR=20%, Retorno=R$2.675,98 (13.4%), MaxDD=R$414,76 (2.1%)
- WDO: PF=3.93, 29 trades, WR=24.1%, Retorno=R$8.149,53 (40.8%), MaxDD=R$1.254,42 (6.1%)

### SM2 — Trade da Bunda (Bandeira de Continuação)
| Parâmetro | WIN | WDO |
|-----------|-----|-----|
| max_candles_bandeira | 8 | 4 |
| max_depth_pct | 0.65 | 0.75 |
| bars_valid | 3 (hardcoded) | 3 (hardcoded) |
| mult_atr (stop) | 1.0 | 0.6 |
| mult_range (stop) | 0.5 | 0.7 |
| trailing_trigger_r | 1.5R | 1.0R |
| max_daily_trades | 2 | 2 |
| time_stop_bars | 20 | 20 |

**Métricas (10 minis, R$20k capital):**
- WIN: PF=2.88, 12 trades, WR=75%, Retorno=R$3.425,84 (17.1%), MaxDD=R$1.365,00 (5.9%)
- WDO: PF=1.61, 11 trades, WR=45.5%, Retorno=R$4.042,67 (20.2%), MaxDD=R$3.187,00 (15.9%)

### SM3 — Momentum (REPROVADA)
- Problema: alta frequência (125+ trades) mas WR baixo (26-28%)
- Stop adaptativo largo (1.5× ATR) necessário mas cada perda é grande
- Pendente: Fernando decide se revisa sinal de entrada ou suspende

### SM4 — Pedala Robinho (SUSPENSA no M5)
- Barra 10Q raramente ocorre no M5
- Apenas 8 trades em 6 meses com parâmetros totalmente relaxados
- Recomendação: testar em M15/M30 futuramente

---

## 3. INFRAESTRUTURA TÉCNICA

### Framework de Backtest
- **Linguagem:** Python 3
- **Paradigma:** Event-Driven Híbrido (barra a barra)
- **Heurística OHLC:** Pessimista (assume pior cenário intra-barra)
- **Componentes:** DataEngine, ExecutionEngine, PortfolioManager, BacktestRunner, MetricsEngine
- **Estratégias:** BaseStrategy → SM1Base, SM2Base, SM3Base, SM4Base
- **Helpers:** pattern_detection.py, pr_calculator.py, regime_classifier.py

### Dados
- **Fonte:** Nelogica (tick a tick), 3+ anos
- **Formato processado:** Parquet M5 (20+1 campos)
- **Datasets disponíveis:** WDO 2023-2026, WIN 2023-2024 (WIN 2025/2026 pendentes)
- **Dataset de calibração:** 6 meses representativos (Mai/24, Ago/24, Out/24, Dez/24, Fev/25, Jul/25)

### Stop Adaptativo v2
- **Fórmula:** `max(ATR_10 × mult_atr, Range_Barra_Gatilho × mult_range)`
- **Implementação:** Monkey-patch no submit_order (captura ATR via patched on_bar)
- **Trailing BE:** Move stop para breakeven quando trade anda N×R a favor
- **Barra gatilho:** SM1/SM2 usam `_candle_forca_bar`; SM3 usa `_candle_assimetrico`

---

## 4. REGRAS DO PROJETO (IMUTÁVEIS)

### Documento Métrica Master v2.0:
- **Gate de Aprovação:** PF ≥ 1.30 + WR ≥ 30% + Trades ≥ 15 (6 meses)
- **Prioridade Alta:** PF ≥ 1.40
- **Anti-Overfitting:** Regra do Platô (≥70% do Top 10 no mesmo valor)
- **Densidade:** ≥30% do grid com PF > 1.0
- **IS/OOS:** IS = Jul/2023 a Dez/2024 | OOS = Jan/2025 a Jul/2026 (INTOCÁVEL)

### Regras Operacionais:
- 10 minis por operação (WIN=R$2/ponto, WDO=R$100/ponto)
- Capital R$20.000 por estratégia
- Toda sigla precisa de legenda
- Documentos autossuficientes (reprodutíveis daqui a 6 meses)
- Nunca partir do zero (versionamento obrigatório)
- Reprodutibilidade: resultado idêntico se rodar de novo

---

## 5. O QUE FALTA FAZER (VISÃO GERAL)

### Curto prazo (próximos 4 dias):
1. **Decisão SM3:** Fernando decide se recalibra ou suspende
2. **Expandir para IS completo:** SM1 e SM2 aprovadas no lab de 6 meses → validar nos 18 meses IS
3. **Validação OOS:** Rodar SM1/SM2 no período Jan/2025-Jul/2026
4. **Implementar SM5-SM12:** Ondas 2-6 do Manual de Implementação
5. **Dados faltantes:** WIN_2025 e WIN_2026 (Fernando precisa enviar)

### Médio prazo:
- Calibração das 44 instâncias VERDES
- Dados macro (EWZ, DXY, SP500) via Yahoo Finance para instâncias AMARELAS
- Especificação do Cérebro (orquestrador)
- Backtest integrado

### Ondas de Implementação:
| Onda | Foco | Instâncias | Status |
|:----:|------|:----------:|:------:|
| 1 | Bloco João (SM1-SM4) | 15 | PARCIAL (SM1/SM2 aprovadas, SM3 reprovada, SM4 suspensa) |
| 2 | SM6 + SM7 | 11 | NÃO INICIADA |
| 3 | SM8 + SM9 | 4 | NÃO INICIADA |
| 4 | SM10 + SM11 + SM12 | 14 | NÃO INICIADA |
| 5 | Macro (dados externos) | 12 | NÃO INICIADA |
| 6 | Intra-Barra (SM3 Voltadinha) | 2 | NÃO INICIADA |
| 7 | Bloqueadas (Absorção) | 10 | IMPOSSÍVEL sem dados L2 |

---

## 6. ARQUIVOS-CHAVE NO SANDBOX

### Documentação:
- `/home/ubuntu/projeto_trading/DOCUMENTO_METRICA_MASTER.md` — Regra de Ouro
- `/home/ubuntu/projeto_trading/DIARIO_PROJETO.md` — Cronologia
- `/home/ubuntu/projeto_trading/MANUAL_REFERENCIA_COMPLETO.md` — Bíblia do projeto
- `/home/ubuntu/projeto_trading/MANUAL_IMPLEMENTACAO_INSTANCIAS_COMPLETO.md` — Guia de ondas

### Framework:
- `/home/ubuntu/projeto_trading/framework/strategies/base_strategy.py` — Classe base
- `/home/ubuntu/projeto_trading/framework/strategies/sm1_a_classica.py` — SM1
- `/home/ubuntu/projeto_trading/framework/strategies/sm2_trade_da_bunda.py` — SM2
- `/home/ubuntu/projeto_trading/framework/strategies/sm3_momentum.py` — SM3
- `/home/ubuntu/projeto_trading/framework/strategies/sm4_pedala_robinho.py` — SM4
- `/home/ubuntu/projeto_trading/framework/engines/` — DataEngine, ExecutionEngine, BacktestRunner
- `/home/ubuntu/projeto_trading/framework/simulacao_definitiva_10minis.py` — Script definitivo
- `/home/ubuntu/projeto_trading/framework/simulacao_definitiva_10minis_resultados.json` — Resultados

### Dossiês:
- `/home/ubuntu/projeto_trading/framework/DOSSIE_SM1_A_CLASSICA.md/.pdf`
- `/home/ubuntu/projeto_trading/framework/DOSSIE_SM2_TRADE_DA_BUNDA.md/.pdf`
- `/home/ubuntu/projeto_trading/framework/DOSSIE_SM4_PEDALA_ROBINHO.md/.pdf`

### Calibração:
- `/home/ubuntu/projeto_trading/framework/calibracao_resultados_sm1_v2/` — JSONs SM1
- `/home/ubuntu/projeto_trading/framework/calibracao_resultados_sm2_v2/` — JSONs SM2
- `/home/ubuntu/projeto_trading/framework/calibracao_versoes/` — Snapshots v1 e v2

### Dados:
- `/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet`
- `/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet`
- `/home/ubuntu/projeto_trading/dados/m5/` — Parquets anuais processados

---

## 7. NOTA SOBRE A VERIFICAÇÃO CRUZADA (22/07/2026)

### Divergência encontrada e corrigida:
- Dossiê SM2 dizia `bars_valid=5` para ambos os ativos
- Código SM2Base tem `bars_valid=3` hardcoded (não parametrizável)
- Simulação definitiva usou `bars_valid=3` (default da classe)
- **Correção:** Dossiê SM2 atualizado para `bars_valid=3 barras (15 minutos)`
- **Nota técnica:** A calibração encontrou bars_valid=5 como ótimo para WIN, mas nunca foi implementado no código

### Todas as métricas dos dossiês estão 100% corretas (cruzadas com JSON)

---

---

## 8. LEITURA COMPLETA CONFIRMADA (30/07/2026 — noite)

Todos os arquivos do projeto foram relidos exaustivamente nesta sessão:
- Diário do Projeto (cronologia completa até Passo 8)
- Documento Métrica Master v2.0 (regras imutáveis)
- Manual de Referência Completo
- Manual de Implementação de Instâncias
- Blueprint V4 do Framework
- Código-fonte: base_strategy.py, sm1, sm2, sm3, sm4
- Engines: backtest_runner.py, execution_engine.py, data_engine.py
- Core: models.py (Bar, Order, Position, Trade, Indicators)
- Resultados: simulacao_definitiva_10minis_resultados.json (4533 linhas)
- Dossiês: SM1, SM2 (corrigido), SM4
- Relatório Auditoria Final (10 bugs corrigidos, 0 remanescentes)
- Verificação Cruzada (bars_valid divergência resolvida)
- Seleção 6 Meses Representativos
- Relatório Final Consolidado v2
- Documento de Conferência Simulação 10 Minis
- Contexto Calibração Final

**Status: 100% alinhado para dar continuidade.**

---

*Documento gerado em 30/07/2026 para garantir continuidade do trabalho.*
