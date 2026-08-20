# CRONOGRAMA DEFINITIVO DO CÉREBRO — PROJETO MONEY

**Data:** 04/08/2026
**Autores:** Manos e Fernando
**Status Atual:** Fase I concluída. Iniciando Fase II.

Este documento é a fonte da verdade metodológica para a conclusão do Cérebro. Ele foi construído com rigor absoluto, cruzando o *Blueprint V4*, o *Documento Métrica Master*, o *Protocolo de Calibração*, o *Manual de Implementação* e as *Destilações do André Hanna* (Macro + Fluxo/Microestrutura + Ampliada). Nenhuma etapa pode ser pulada, e nenhum critério de aceite pode ser flexibilizado.

---

## FASE I: VALIDAÇÃO DO NÚCLEO (Concluída ✅)

Garante que a base do Cérebro (21 instâncias aprovadas) funciona perfeitamente de forma isolada e sincronizada no laboratório de 6 meses representativos.

| Etapa | O que faz | Entregáveis | Status |
|:---:|---|---|:---:|
| **1** | **Auditoria (Factories vs JSONs)**<br>Verifica se o código usa exatamente os parâmetros híbridos validados. | `auditoria_factories.py`<br>`RELATORIO_AUDITORIA.md` | ✅ PASS |
| **2** | **Validação Individual**<br>Roda as 21 instâncias no BacktestRunner para garantir reprodução exata trade a trade. | `validacao_individual.py`<br>`VALIDACAO_RESULTADO.md` | ✅ PASS |
| **3** | **DualAssetRunner Básico**<br>Sincroniza WIN+WDO barra a barra, rodando as 21 instâncias juntas (testes unitários aprovados). | `dual_asset_runner.py`<br>`test_dual_asset.py` | ✅ PASS |

---

## FASE II: ORQUESTRAÇÃO E GESTÃO DE RISCO (Em Andamento 🔄)

Transforma os robôs independentes em um sistema inteligente, gerenciado pelo Position Manager (PM).

| Etapa | O que faz | Entregáveis & Critérios de Aceite |
|:---:|---|---|
| **4** | **Integração com Position Manager (PM)**<br>Ativa o árbitro. O PM veta exposição dupla (max 1 WIN + 1 WDO), resolve conflitos de margem e aplica travas disciplinares. | **Entregável:** Log de execução com decisões do PM.<br>**Aceite:** Nenhuma violação do limite de exposição registrada no log. |
| **5** | **Análise de Precedência e Interferência**<br>Mede o impacto financeiro das 12 regras de precedência (quem vence quem) e da redução por correlação WIN×WDO. | **Entregável:** `RELATORIO_INTERACOES_PM.md`.<br>**Aceite:** Todas as 12 regras documentadas com frequência e impacto em R$. |
| **6** | **Resolução de SM3 e SM4**<br>Decisão final e documentada sobre as instâncias suspensas/reprovadas. | **Entregável:** Documento de Decisão Final SM3/SM4.<br>**Aceite:** Decisão formal de descarte ou migração (ex: M15). |
| **7** | **Alocação Inteligente (Kelly Criterion)**<br>Substitui o lote fixo por sizing dinâmico (Kelly fracionário) baseado em PF e WR. | **Entregável:** `ALOCACAO_KELLY.md`.<br>**Aceite:** Sharpe Ratio do portfólio aumenta vs alocação fixa. Nenhuma instância >30% do capital. |
| **8** | **Backtest Integrado no Laboratório (6 meses)**<br>Roda o Cérebro completo (PM + Kelly) nos 6 meses representativos. | **Entregável:** `RESULTADO_LABORATORIO.json`.<br>**Aceite:** PF Global ≥ 1.30, 5/6 meses positivos. |

---

## FASE III: VALIDAÇÃO DE ROBUSTEZ (A Prova de Fogo 🛡️)

*Regra de Ouro do Documento Master:* Expansão progressiva do dataset para garantir que não há overfitting e calcular a Probabilidade de Ruína.

> **Aviso do André Hanna (Destilação Ampliada):** "IA na mão de quem não entende de causa e efeito é faca e queijo para overfitting. Vai ser lindo no backtest e péssimo na prática." — Cada estratégia do Cérebro possui uma hipótese de causa e efeito documentada nos Contratos de Interface. As Etapas 11-12 existem para provar que essa hipótese sobrevive ao futuro.

| Etapa | O que faz | Entregáveis & Critérios de Aceite |
|:---:|---|---|
| **9** | **Expansão In-Sample (IS Completo)**<br>Roda o Cérebro completo nos 18 meses do IS (Jul/2023 a Dez/2024). Confirma se a performance se sustenta fora dos 6 meses do laboratório. | **Entregável:** Relatório IS 18 Meses.<br>**Aceite:** PF Global ≥ 1.30, Drawdown Máx ≤ 15%. |
| **10** | **Aquisição de Dados OOS**<br>Garante que os parquets M5 de Jan/2025 a Jul/2026 estão disponíveis e íntegros. | **Entregável:** Script de validação de parquets.<br>**Aceite:** 100% dos dias úteis OOS disponíveis. |
| **11** | **Validação Out-of-Sample (OOS)**<br>Roda o Cérebro na base "intocável" (Jan/2025 a Jul/2026). | **Entregável:** Relatório OOS 18 Meses.<br>**Aceite:** PF OOS ≥ 1.10. Degradação IS→OOS ≤ 30%. Max DD ≤ R$ 3.000/lote. |
| **12** | **Simulação de Monte Carlo**<br>10.000 simulações bootstrap sobre os trades OOS para estressar a sequência de perdas. | **Entregável:** Gráfico de Distribuição de Drawdown.<br>**Aceite:** Probabilidade de Ruína (perder 50% do capital) ≤ 5%. |

---

## FASE IV: EXPANSÃO DE INTELIGÊNCIA — MACRO HANNA (Obrigatória 🚀)

Adiciona as 12 instâncias AMARELAS (Onda 5) que dependem de leitura macroeconômica. Fundamentada nos **7 princípios destilados do André Hanna**.

**Premissa fundamental (Hanna, Princípio 1):** O gate macro reage à **surpresa** (realizado − esperado), não ao nível absoluto dos indicadores. A polaridade das correlações depende do **regime** vigente (inflação/ciclo de juros).

| Etapa | O que faz | Entregáveis & Critérios de Aceite |
|:---:|---|---|
| **13** | **Integração de Dados Externos (Kit por Ativo)**<br>Script para baixar diariamente o "kit" de variáveis correlacionadas de cada ativo (Hanna, Princípio 3):<br>• **WDO:** DXY, 6L/CME, diferencial de juros (DI1F vs Fed Funds), commodities (CRB), moedas emergentes<br>• **WIN:** EWZ, SP500/ES, BOVA11, bolsas internacionais, risk-on/risk-off | **Entregável:** `fetch_macro_data.py`.<br>**Aceite:** CSV macro gerado diariamente antes do pregão com todas as variáveis do kit completo. |
| **14** | **Modelagem do Regime Macro**<br>Classifica o regime vigente para definir a polaridade das correlações (Hanna, Princípio 5):<br>• Inflação sob controle vs descontrolada<br>• Ciclo de alta vs queda de juros<br>• Posicionamento estrutural dos fundos (comprado/vendido) | **Entregável:** `helpers/regime_macro_classifier.py`.<br>**Aceite:** Classificador identifica corretamente o regime em ≥80% dos meses históricos (validação manual com Fernando). |
| **15** | **Construção do Macro Gate (Hanna)**<br>Filtro que opera por **variação marginal intradiária** (Hanna, Princípio 4 — NÃO usa viés estático overnight). Aplica a sequência diagnóstica em camadas: macro → fluxo → player (Hanna, Princípio 6). Bloqueia trades contra a tendência macro do dia. | **Entregável:** `helpers/macro_gate.py`.<br>**Aceite:** Filtro reduz trades perdedores sem eliminar >20% dos ganhadores. |
| **16** | **Backtest Integrado V2 (33 Instâncias)**<br>Roda o Cérebro completo (21 base + 12 Macro Hanna) no IS e OOS. | **Entregável:** Relatório de Valor Informacional.<br>**Aceite:** O PF global melhora com a adição da Hanna vs sem ela. |

---

## FASE V: DOCUMENTAÇÃO E HOMOLOGAÇÃO (Conta Real 🏁)

| Etapa | O que faz | Entregáveis & Critérios de Aceite |
|:---:|---|---|
| **17** | **Relatório Final + Manual Operacional**<br>A "Bíblia" do sistema. Inclui Equity Curve com bandas de confiança, regras, parâmetros definitivos e plano de contingência. | **Entregáveis:** `CEREBRO_RELATORIO_FINAL.pdf`, `MANUAL_OPERACIONAL.pdf`.<br>**Aceite:** Fernando aprova a completude do material. |
| **18** | **Homologação em Tempo Real (Paper Trading)**<br>Conecta o Cérebro ao feed da corretora (Profit Ultra via ProfitDLL) em ambiente de simulação. Valida as **4 perguntas operacionais** em cada trade:<br>1. O padrão que ESTE robô vigia apareceu?<br>2. O FLUXO confirma o padrão? *(camada ao vivo — veta armadilha)*<br>3. O risco/retorno paga? *(matemática fria — arriscar 1 para buscar 2+)*<br>4. Não estou exposto demais? *(gestão de carteira — camada João)* | **Entregável:** Log de execução em tempo real com as 4 perguntas verificáveis.<br>**Aceite:** Latência e slippage dentro dos limites projetados. Todas as 4 perguntas respondidas automaticamente no log de cada trade. |
| **19** | **Go-Live (Conta Real)**<br>Ativação do sistema com dinheiro real na BTG Pactual via MT5 na VPS HypeHost. | **Entregável:** Monitoramento diário via tablet/Remote Desktop.<br>**Aceite:** Operação iniciada com lote mínimo (1 mini). Escala progressiva conforme confiança. |

---

## RESTRIÇÕES FORMAIS REGISTRADAS

| Restrição | Origem | Impacto no Cronograma |
|---|---|---|
| O filtro de fluxo ao vivo (pergunta 2: "O FLUXO confirma?") **depende de Times & Trades / ProfitDLL** em produção. Não é possível implementar com dados M5 OHLCV no backtest. | Hanna, Destilação Fluxo, Princípios 1-7 | A pergunta 2 só será ativada na Etapa 18 (Paper Trading). No backtest, opera sem ela. |
| As 10 instâncias VERMELHAS (Onda 7 — fluxo/absorção) estão **congeladas** até aquisição de dados de Level 2 / Times & Trades. | Manual de Implementação | Não entram no cronograma atual. Expansão futura pós Go-Live. |
| O Macro Gate **não pode** usar viés estático overnight como direção fixa do dia. Deve operar por **variação marginal** das variáveis em tempo real. | Hanna, Princípio 4 | Impacta design da Etapa 15. |
| A relação entre variáveis (DI×Dólar×Bolsa) **inverte conforme o regime**. Não existe correlação fixa para programar. | Hanna, Princípio 5 | Impacta design da Etapa 14 (Regime Classifier). |
| O macro **contextualiza a abertura e o regime**, mas não dá direção mecânica para o dia inteiro. | Hanna, Princípio 4 | O gate não pode ser "on/off" para o dia inteiro — deve reavaliar intradiariamente. |

---

## INFRAESTRUTURA DE PRODUÇÃO (Já Contratada ✅)

| Componente | Especificação |
|---|---|
| Corretora | BTG Pactual + RLP |
| Plataforma de execução | MetaTrader 5 (instalado na VPS) |
| Fonte de dados live | Profit Ultra + ProfitDLL (Times & Trades, Book/DOM, cotação real, envio de ordens) |
| VPS principal | HypeHost Urano (Windows 10) — "computador que nunca dorme" |
| Redundância | MQL5 VPS |
| Monitoramento | Tablet via Remote Desktop |

---

**Nota de Versionamento:** A cada etapa concluída (PASS), um ZIP de backup será gerado para garantir a rastreabilidade e permitir reversões seguras.

**Nota sobre o André Hanna e Overfitting:** O aviso do Hanna ("IA na mão de quem não entende de causa e efeito é faca e queijo para overfitting") reforça a necessidade absoluta das Etapas 11-12 (OOS + Monte Carlo). Cada estratégia do Cérebro possui uma **hipótese de causa e efeito** documentada nos Contratos de Interface — não são cruzamentos de médias otimizados.

**Nota sobre Conexão entre Autores:** Brooks/Aranha descrevem o **tijolo** (como o preço se move barra a barra). Hanna explica **por que a força existe** (a maré) e **quando a microestrutura diverge do macro**. João tem o operacional de execução. São complementares: Hanna dá o contexto; Brooks/Aranha dão o gatilho; João dá a gestão.
