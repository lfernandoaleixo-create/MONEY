# Cronograma de Construção do Cérebro

**Data:** 03/08/2026 | **Autores:** Manos e Fernando

---

## Visão Geral

O cronograma está dividido em **8 etapas sequenciais**, cada uma com escopo fechado, critérios de aceite explícitos e entregáveis verificáveis. Nenhuma etapa deve ser iniciada sem que a anterior esteja 100% validada.

**Premissa fundamental:** Rigor absoluto. Cada etapa será concluída com evidência documental de que funciona corretamente antes de avançar.

---

## Etapa 1 — Auditoria de Parâmetros (Factories vs JSONs)

**Objetivo:** Garantir que os parâmetros embutidos nas 13 factories correspondem exatamente aos melhores parâmetros dos JSONs de calibração. Qualquer divergência será corrigida antes de prosseguir.

**Escopo:**
- Criar script automatizado que lê cada JSON de calibração e extrai os parâmetros ótimos (top 1).
- Comparar automaticamente com os parâmetros hardcoded em cada `create_smX_instances()`.
- Gerar relatório de divergências (se houver).
- Corrigir qualquer divergência encontrada.

**Entregáveis:**
- Script `auditoria_factories.py`
- Relatório `AUDITORIA_FACTORIES_RESULTADO.md` (com status PASS/FAIL por instância)
- Factories corrigidas (se necessário)

**Critério de Aceite:** 21/21 instâncias com status PASS (parâmetros idênticos entre JSON e factory).

---

## Etapa 2 — Validação Individual de Cada Instância Aprovada

**Objetivo:** Rodar cada uma das 21 instâncias individualmente com os parâmetros da factory e confirmar que os resultados (PF, trades, equity) batem com os resultados da calibração original. Isso garante que nenhum bug foi introduzido nas refatorações.

**Escopo:**
- Rodar backtest individual de cada instância (21 backtests).
- Comparar PF, total de trades e equity final com os valores do JSON de calibração.
- Tolerância: PF ±0.02, trades ±2, equity ±5%.

**Entregáveis:**
- Script `validacao_individual_21.py`
- Relatório `VALIDACAO_INDIVIDUAL_RESULTADO.md` (tabela com esperado vs obtido)

**Critério de Aceite:** 21/21 instâncias dentro da tolerância. Se alguma falhar, diagnosticar e corrigir antes de avançar.

---

## Etapa 3 — Construção do DualAssetRunner

**Objetivo:** Criar o orquestrador que sincroniza WIN e WDO barra a barra, permitindo que todas as instâncias rodem simultaneamente sobre ambos os ativos com o Portfolio Manager arbitrando em tempo real.

**Escopo:**
- Criar `engines/dual_asset_runner.py` (~200-300 linhas).
- Sincronizar dois DataEngines (WIN e WDO) por timestamp.
- A cada barra, alimentar todas as instâncias do ativo correspondente.
- Passar sinais de ambos os ativos ao Portfolio Manager para arbitragem.
- Respeitar a regra de exposição máxima (1 WIN + 1 WDO simultâneos).
- Implementar a redução por correlação WIN×WDO (50% do lote quando ambos ativos).

**Entregáveis:**
- `engines/dual_asset_runner.py`
- Teste unitário `test_dual_asset_runner.py` (cenários: sem conflito, com conflito, correlação)

**Critério de Aceite:** 
- Teste com 2 instâncias simples (1 WIN + 1 WDO) roda sem erro.
- PM bloqueia corretamente quando exposição excede o limite.
- Redução de correlação aplicada quando ambos os ativos estão posicionados.

---

## Etapa 4 — Integração das 21 Instâncias no DualAssetRunner

**Objetivo:** Montar o script que carrega todas as 21 instâncias aprovadas e as executa simultaneamente no DualAssetRunner sobre os 6 meses de dados.

**Escopo:**
- Criar `cerebro_backtest_integrado.py` que:
  - Instancia todas as 21 estratégias via suas factories (filtrando apenas as aprovadas).
  - Configura o DualAssetRunner com ambos os parquets.
  - Roda o backtest integrado de Jan/2024 a Jun/2024.
- Resolver conflitos reais entre instâncias (regras de precedência ativadas).
- Gerar log detalhado de cada decisão do PM (qual instância foi vetada e por quê).

**Entregáveis:**
- `cerebro_backtest_integrado.py`
- Log de execução com decisões do PM
- Resultado bruto: trades totais, PF global, equity curve, drawdown máximo

**Critério de Aceite:**
- Execução completa sem erros.
- Número de trades total coerente (esperado: ~700-948, considerando que o PM vetará alguns por conflito).
- PF global > 1.30 (se cair abaixo, diagnosticar antes de avançar).

---

## Etapa 5 — Análise de Interações e Conflitos

**Objetivo:** Analisar detalhadamente como as regras de precedência afetaram o resultado. Identificar se alguma regra está vetando trades lucrativos desnecessariamente ou permitindo trades que deveriam ser bloqueados.

**Escopo:**
- Gerar relatório de conflitos: quantas vezes cada regra foi ativada.
- Para cada regra ativada, calcular o impacto (trade vetado teria sido lucrativo ou não?).
- Identificar instâncias que se beneficiam vs se prejudicam pela integração.
- Calcular a "sinergia" do portfólio (resultado integrado vs soma dos individuais).

**Entregáveis:**
- `RELATORIO_INTERACOES_PM.md` com:
  - Tabela de frequência de ativação por regra
  - Impacto financeiro de cada regra (R$ ganhos/perdidos por vetagem)
  - Recomendação de ajustes (se necessário)

**Critério de Aceite:**
- Todas as 12 regras documentadas com frequência e impacto.
- Decisão clara sobre cada regra: manter, relaxar ou apertar.

---

## Etapa 6 — Position Sizing (Alocação de Lotes por Kelly)

**Objetivo:** Substituir a alocação fixa de "10 minis para todos" por uma alocação inteligente baseada no Critério de Kelly fracionário, ponderando por PF, WR e frequência.

**Escopo:**
- Calcular o Kelly ótimo para cada instância com base nos resultados individuais.
- Aplicar Kelly fracionário (25-50% do Kelly pleno) para segurança.
- Definir lotes mínimos e máximos por instância.
- Respeitar o capital total disponível e a margem requerida.
- Rodar o backtest integrado com a nova alocação e comparar com alocação fixa.

**Entregáveis:**
- `ALOCACAO_KELLY.md` com tabela de lotes por instância
- Backtest comparativo: alocação fixa vs Kelly fracionário
- Decisão final de lotes para cada instância

**Critério de Aceite:**
- Alocação Kelly melhora o Sharpe Ratio sem aumentar o drawdown máximo em mais de 20%.
- Nenhuma instância recebe mais de 30% do capital total.

---

## Etapa 7 — Backtest Final Integrado + Métricas Definitivas

**Objetivo:** Rodar o backtest final do Cérebro com a alocação definitiva e gerar todas as métricas de performance do sistema integrado.

**Escopo:**
- Backtest final: 6 meses, 21 instâncias, alocação Kelly, PM ativo.
- Métricas completas:
  - PF global, WR global, Sharpe, Sortino
  - Drawdown máximo (R$ e %)
  - Maior sequência de perdas
  - Equity curve com bandas de confiança
  - Decomposição por ativo (WIN vs WDO)
  - Decomposição por estratégia (contribuição de cada SM)
  - Meses positivos vs negativos
  - Projeção anual com intervalo de confiança

**Entregáveis:**
- `RESULTADO_CEREBRO_FINAL.json` (dados brutos)
- Equity curve em PNG
- Relatório completo em PDF

**Critério de Aceite:**
- PF global ≥ 1.30
- Drawdown máximo ≤ 15% do lucro acumulado
- 5 de 6 meses positivos (mínimo)
- Sharpe ≥ 1.5 (anualizado)

---

## Etapa 8 — Relatório Final do Cérebro + Documentação Operacional

**Objetivo:** Produzir o documento definitivo que descreve o sistema completo, pronto para operação real. Este documento será a "bíblia" do sistema.

**Escopo:**
- Relatório executivo com resultados finais
- Manual operacional: como o Cérebro toma decisões
- Fluxograma de decisão do PM (visual)
- Tabela de parâmetros definitivos de cada instância
- Regras de gestão de risco consolidadas
- Checklist de operação diária
- Plano de contingência (o que fazer se o drawdown exceder X%)

**Entregáveis:**
- `CEREBRO_RELATORIO_FINAL.pdf` (relatório executivo)
- `CEREBRO_MANUAL_OPERACIONAL.pdf` (manual de operação)
- Fluxograma de decisão em PNG
- ZIP completo com todo o código do Cérebro

**Critério de Aceite:**
- Fernando valida que o documento está completo e compreensível.
- Todas as decisões do sistema são rastreáveis e justificáveis.

---

## Resumo Visual do Cronograma

| Etapa | Nome | Dependência | Esforço Estimado |
|---|---|---|---|
| 1 | Auditoria de Parâmetros | Nenhuma | 1 sessão (30-60 min) |
| 2 | Validação Individual | Etapa 1 | 1 sessão (60-90 min) |
| 3 | DualAssetRunner | Etapa 2 | 1 sessão (90-120 min) |
| 4 | Integração 21 Instâncias | Etapa 3 | 1 sessão (60-90 min + execução) |
| 5 | Análise de Interações | Etapa 4 | 1 sessão (60 min) |
| 6 | Position Sizing (Kelly) | Etapa 5 | 1 sessão (60-90 min) |
| 7 | Backtest Final + Métricas | Etapa 6 | 1 sessão (60 min + execução) |
| 8 | Relatório Final + Manual | Etapa 7 | 1 sessão (90-120 min) |

**Total estimado: 8 sessões de trabalho**

---

## Regras de Conduta para Todas as Etapas

1. **Nenhuma etapa avança sem critério de aceite cumprido.** Se algo falhar, diagnosticamos e corrigimos na mesma etapa.
2. **Cada etapa gera entregáveis verificáveis.** Fernando pode auditar qualquer resultado a qualquer momento.
3. **Zero tolerância a dados inventados.** Todos os números vêm de execução real do código sobre os dados reais.
4. **Transparência total.** Se algo não funcionar como esperado, reportamos imediatamente com diagnóstico honesto.
5. **Versionamento.** Cada etapa concluída gera um ZIP de backup para que possamos reverter se necessário.

---

## Como Usar Este Cronograma

Fernando, basta me pedir: **"Faça a Etapa X"** e eu executo com o máximo rigor, entregando todos os artefatos listados e confirmando o critério de aceite antes de declarar concluída. Se preferir, pode pedir etapas combinadas (ex: "Faça Etapas 1 e 2") quando tiver disponibilidade para uma sessão mais longa.
