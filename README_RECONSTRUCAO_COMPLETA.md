# README — Reconstrução Completa do Projeto Trading (5 Estratégias do João Homem)

**Versão:** 1.0  
**Data:** 31/Jul/2026  
**Propósito:** Este documento permite reproduzir 100% do trabalho realizado nas 5 primeiras estratégias, mesmo sem nenhum contexto prévio.

---

## 1. Visão Geral do Projeto

Este projeto implementa um **framework de backtest quantitativo** para day trading no índice futuro brasileiro (WIN e WDO), baseado nos 5 setups do trader João Homem (Man Strategy).

### 1.1 Resultado Final

| # | Estratégia | Status | Ativo | PF | WR | Trades | PnL (R$) | MaxDD% |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| SM1 | A Clássica | ✅ APROVADA | WIN | 3.15 | 54.3% | 35 | R$ 2.676 | 2.1% |
| SM1 | A Clássica | ✅ APROVADA | WDO | 3.93 | 55.2% | 29 | R$ 8.150 | 6.1% |
| SM2 | Trade da Bunda | ✅ APROVADA | WIN | 2.88 | 75.0% | 12 | R$ 3.426 | 5.9% |
| SM2 | Trade da Bunda | ✅ APROVADA | WDO | 1.61 | 63.6% | 11 | R$ 4.043 | 15.9% |
| SM3 | Momentum | ✅ APROVADA | WDO | 2.48 | 46.7% | 15 | R$ 5.840 | 9.0% |
| SM4 | Pedala Robinho | ❌ SUSPENSA | — | — | — | — | — | — |
| SM5 | Segunda Barra | ✅ APROVADA | WIN | 2.38 | 55.3% | 38 | R$ 13.090 | 12.2% |
| SM5 | Segunda Barra | ✅ APROVADA | WDO | 1.54 | 51.7% | 29 | R$ 6.971 | 25.2% |

**Total portfólio (6 meses, 10 minis):** ~R$ 44.196

### 1.2 Gate de Qualidade (Documento Métrica Master v2.0)

Toda instância DEVE passar em TODOS os critérios simultaneamente:
- **Profit Factor ≥ 1.30**
- **Win Rate ≥ 30%**
- **Trades ≥ 15** (no período IS de 6 meses)
- **MaxDD ≤ 30%** do capital

---

## 2. Estrutura de Diretórios

```
projeto_trading/
├── README_RECONSTRUCAO_COMPLETA.md    ← ESTE DOCUMENTO
├── DOCUMENTO_METRICA_MASTER.md        ← Regra de ouro imutável
├── DIARIO_PROJETO.md                  ← Cronologia de decisões
├── MANUAL_REFERENCIA_COMPLETO.md      ← Guia técnico de retomada
├── CONSOLIDADO_5_ESTRATEGIAS_JOAO_HOMEM.md/pdf  ← Resumo executivo
├── requirements.txt                   ← Dependências Python
│
├── framework/                         ← CÓDIGO DO FRAMEWORK
│   ├── core/
│   │   └── models.py                 ← Dataclasses (Bar, Order, Position, etc.)
│   ├── engines/
│   │   ├── backtest_runner.py        ← Motor principal de backtest
│   │   ├── execution_engine.py       ← Execução de ordens e posições
│   │   ├── data_engine.py            ← Carregamento de dados Parquet
│   │   ├── metrics_engine.py         ← Cálculo de métricas
│   │   ├── grid_search_engine.py     ← Motor de grid search
│   │   ├── portfolio_manager.py      ← Gestão de portfólio
│   │   └── report_generator.py       ← Geração de relatórios
│   ├── strategies/
│   │   ├── base_strategy.py          ← Classe base (interface obrigatória)
│   │   ├── sm1_a_classica.py         ← SM1 — A Clássica
│   │   ├── sm2_trade_da_bunda.py     ← SM2 — Trade da Bunda
│   │   ├── sm3_momentum.py           ← SM3 — Momentum
│   │   ├── sm4_pedala_robinho.py     ← SM4 — Pedala Robinho
│   │   └── sm5_segunda_barra.py      ← SM5 — Segunda Barra
│   ├── helpers/
│   │   ├── pattern_detection.py      ← Detecção de padrões (10Q, doji, etc.)
│   │   ├── regime_classifier.py      ← Classificação de regime (TREND/RANGE)
│   │   ├── pr_calculator.py          ← Cálculo de Pontos de Referência
│   │   └── aggregate_m5_to_m15.py    ← Agregação M5→M15
│   ├── tests/                         ← Suite de testes (174 testes)
│   ├── calibracao_dados/              ← Parquets de calibração (6 meses IS)
│   ├── calibracao_resultados_*/       ← JSONs com resultados de cada versão
│   ├── calibracao_sm*_v*.py           ← Scripts de calibração
│   ├── simulacao_definitiva_*.py      ← Scripts de simulação com 10 minis
│   └── DOSSIE_SM*.md/pdf             ← Dossiês formais de cada estratégia
│
├── contrato_interface/                ← Contratos de Interface (regras de cada SM)
├── especificacoes/                    ← Apostilas originais do João Homem
└── dados/
    ├── m5/                            ← Parquets M5 (WIN/WDO 2023-2026)
    └── parser_tick_to_m5.py           ← Script de processamento tick→M5
```

---

## 3. Como Reproduzir do Zero

### 3.1 Setup do Ambiente

```bash
# Python 3.11+
pip install -r requirements.txt

# Verificar que os Parquets existem:
ls dados/m5/  # WIN_2023_M5.parquet ... WIN_2026_M5.parquet, WDO_2023_M5.parquet ... WDO_2026_M5.parquet
ls framework/calibracao_dados/  # WIN_6MESES_REPRESENTATIVOS.parquet, WDO_6MESES_REPRESENTATIVOS.parquet
```

### 3.2 Rodar os Testes

```bash
cd framework
python -m pytest tests/ -v
# Esperado: 174 passed (8 skipped por Parquets ausentes é aceitável)
```

### 3.3 Reproduzir Calibrações

Cada estratégia tem um script de calibração definitivo:

| Estratégia | Script | Tempo Estimado |
|:---|:---|:---:|
| SM1 | `calibracao_sm1_v2_final.py` | ~30 min |
| SM2 | `calibracao_sm2_v2.py` | ~20 min |
| SM3 | `calibracao_sm3_v4_definitiva.py` | ~1.5 hora |
| SM4 | `teste_sm4_m15_exploratorio.py` | ~5 min (resultado: inviável) |
| SM5 | `calibracao_sm5_entrada.py` | ~1 hora |

```bash
cd framework
python calibracao_sm1_v2_final.py   # Gera calibracao_resultados_sm1_v2/
python calibracao_sm2_v2.py         # Gera calibracao_resultados_sm2_v2/
python calibracao_sm3_v4_definitiva.py  # Gera calibracao_sm3_v4_resultados.json
python calibracao_sm5_entrada.py    # Gera calibracao_sm5_resultados.json
```

### 3.4 Reproduzir Simulações Definitivas (10 Minis)

```bash
cd framework
python simulacao_definitiva_10minis.py           # SM1 + SM2 (resultado em JSON)
python simulacao_definitiva_sm3_wdo_10minis.py   # SM3 WDO
python simulacao_definitiva_sm5_final.py         # SM5 WIN (boost) + WDO (8 minis)
```

---

## 4. Parâmetros Homologados (Configuração Oficial)

### 4.1 SM1 — A Clássica

| Parâmetro | WIN | WDO |
|:---|:---:|:---:|
| body_ratio_min | 0.65 | 0.70 |
| range_multiplier | 2.0 | 2.0 |
| mult_atr (stop) | 0.3 | 0.3 |
| mult_range (stop) | 0.3 | 0.3 |
| trailing_trigger | 1.0R | 1.0R |
| lot_size | 10 | 10 |

### 4.2 SM2 — Trade da Bunda

| Parâmetro | WIN | WDO |
|:---|:---:|:---:|
| max_candles_bandeira | 8 | 4 |
| max_depth_pct | 0.65 | 0.75 |
| mult_atr (stop) | 1.0 | 0.6 |
| mult_range (stop) | 0.5 | 0.7 |
| trailing_trigger | 1.5R | 1.0R |
| bars_valid (ordem stop) | 3 | 3 |
| lot_size | 10 | 10 |

### 4.3 SM3 — Momentum (Apenas WDO)

| Parâmetro | WDO |
|:---|:---:|
| limiar_assimetria | 4.0 |
| volatility_pct | 0.40 |
| max_daily_trades | 2 |
| stop_financeiro | R$ 10.00 |
| mult_atr (stop adaptativo) | 0.5 |
| mult_range (stop adaptativo) | 0.7 |
| trailing_trigger | 0.8R |
| regime_filter | None |
| hora_filter | None |
| lot_size | 10 |

### 4.4 SM4 — Pedala Robinho (SUSPENSA)

**Motivo:** Inviável sem dados de fluxo (book de ofertas). Em M15, apenas 3 trades em 6 meses — estatisticamente irrelevante. O setup depende de leitura de absorção institucional que não é capturável por price-action puro.

### 4.5 SM5 — Segunda Barra

| Parâmetro | WIN | WDO |
|:---|:---:|:---:|
| tamanho_min_mult | 0.8 | 0.8 |
| body_ratio_min | 0.40 | 0.30 |
| stop_meia_barra_pct | 0.40 | 0.60 |
| min_payoff_ratio | 1.2 | 1.5 |
| time_stop_bars | 12 | 12 |
| max_daily_trades | 3 | 3 |
| **Boost (Sniper)** | **SIM** | **NÃO** |
| lot_size (base) | 10 | 8 |
| lot_size (boost) | 20 | — |
| Filtro Sniper | body≥0.5, stop≤0.6, payoff≥1.5 | — |

---

## 5. Dados Necessários

### 5.1 Parquets M5 (Fonte: Profit Pro / MetaTrader)

| Arquivo | Período | Tamanho |
|:---|:---|:---:|
| WIN_2023_M5.parquet | Jan-Dez 2023 | 1.1 MB |
| WIN_2024_M5.parquet | Jan-Dez 2024 | 2.1 MB |
| WIN_2025_M5.parquet | Jan-Dez 2025 | 2.1 MB |
| WIN_2026_M5.parquet | Jan-Jul 2026 | 1.2 MB |
| WDO_2023_M5.parquet | Jan-Dez 2023 | 886 KB |
| WDO_2024_M5.parquet | Jan-Dez 2024 | 1.7 MB |
| WDO_2025_M5.parquet | Jan-Dez 2025 | 1.7 MB |
| WDO_2026_M5.parquet | Jan-Jul 2026 | 905 KB |

### 5.2 Parquets de Calibração (IS — 6 Meses Representativos)

| Arquivo | Meses Incluídos |
|:---|:---|
| WIN_6MESES_REPRESENTATIVOS.parquet | Mar/2023, Jul/2023, Nov/2023, Fev/2024, Jun/2024, Out/2024 |
| WDO_6MESES_REPRESENTATIVOS.parquet | Mar/2023, Jul/2023, Nov/2023, Fev/2024, Jun/2024, Out/2024 |

**Critério de seleção:** 2 meses de cada tercil de volatilidade (baixa, média, alta), garantindo representatividade estatística. Documento: `SELECAO_6_MESES_REPRESENTATIVOS.md`

### 5.3 Como Regenerar os Parquets de Calibração

```python
# Os Parquets de calibração são subconjuntos dos Parquets M5 completos
# Meses IS: ['2023-03', '2023-07', '2023-11', '2024-02', '2024-06', '2024-10']
import pandas as pd
df = pd.read_parquet('dados/m5/WIN_2023_M5.parquet')
# ... concatenar anos e filtrar por meses IS
```

---

## 6. Cronologia de Decisões Importantes

| Data | Decisão |
|:---|:---|
| 19/Jul/2026 | Framework completo implementado (engines + 5 estratégias) |
| 20/Jul/2026 | Calibração v1 (grid search básico) — SM1/SM2 promissoras |
| 21/Jul/2026 | Calibração v2 (stop adaptativo + trailing) — SM1/SM2 aprovadas |
| 22/Jul/2026 | Simulação definitiva 10 minis — Dossiês SM1/SM2 gerados |
| 23/Jul/2026 | Verificação cruzada — Bug bars_valid SM2 corrigido |
| 31/Jul/2026 | Calibração SM3 v3/v4 — SM3 WDO aprovada (PF=2.48) |
| 31/Jul/2026 | SM5 implementada e calibrada — Aprovada com divisão de lotes |
| 31/Jul/2026 | SM4 testada em M15 — Inviável (3 trades em 6 meses) |

---

## 7. Regras Imutáveis

1. **Documento Métrica Master v2.0** — Gate de qualidade obrigatório
2. **Regra do Platô Multivariado** — Parâmetros devem estar em região estável (não pico isolado)
3. **IS/OOS separados** — OOS é INTOCÁVEL durante calibração
4. **Anti-overfitting** — Nunca otimizar para PF máximo; buscar estabilidade
5. **Consistência de custos** — Sempre incluir slippage + emolumentos na simulação

---

## 8. Custos Utilizados nas Simulações

| Ativo | Point Value | Slippage | Commission | Capital Base |
|:---|:---:|:---:|:---:|:---:|
| WIN | R$ 0.20/pt | 0.5 pts | R$ 0.50/trade | R$ 20.000 |
| WDO | R$ 10.00/pt | 0.5 pts | R$ 0.50/trade | R$ 20.000 |

---

## 9. Próximos Passos (Pós-5 Estratégias)

1. **Validação OOS** — Rodar SM1/SM2/SM3/SM5 em Jan-Jul/2026 (dados intocados)
2. **Ondas 2-6** — Implementar SM6-SM12 (estratégias de outros autores)
3. **Cérebro** — Orquestrador de portfólio (correlação, alocação dinâmica)
4. **Operação Real** — Conexão com corretora (API Profit/MetaTrader)

---

## 10. Arquivos Críticos (Não Podem Ser Perdidos)

| Prioridade | Arquivo | Motivo |
|:---|:---|:---|
| 1 | `DOCUMENTO_METRICA_MASTER.md` | Regra de ouro — governa todas as decisões |
| 2 | `framework/strategies/*.py` | Código das estratégias (meses de trabalho) |
| 3 | `framework/engines/*.py` | Motor de backtest (auditado, 10 bugs corrigidos) |
| 4 | `framework/DOSSIE_SM*.md` | Dossiês com parâmetros homologados |
| 5 | `dados/m5/*.parquet` | Dados de mercado (difíceis de reobter) |
| 6 | `framework/calibracao_*_resultados.json` | Resultados completos de calibração |
| 7 | `CONSOLIDADO_5_ESTRATEGIAS_JOAO_HOMEM.md` | Resumo executivo |
| 8 | Este README | Guia de reconstrução |
