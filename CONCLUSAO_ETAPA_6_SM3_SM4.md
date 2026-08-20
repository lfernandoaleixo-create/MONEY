# Conclusão da Etapa 6 — Resolução Definitiva sobre SM3 e SM4

**Data:** 04/08/2026  
**Autores:** Manos e Fernando  
**Status:** Fase II (Orquestração e Gestão de Risco) — Etapa 6 Concluída

Este documento formaliza a decisão final sobre as estratégias SM3 (Momentum — Candle Assimétrico) e SM4 (Pedala Robinho — Reversão de Exaustão), cumprindo o requisito da Etapa 6 do Cronograma Definitivo do Cérebro. Além disso, documenta a auditoria de supressão de trades do Portfolio Manager (PM).

---

## 1. SM3 (Momentum — Candle Assimétrico)

A SM3 busca capturar a continuação do movimento após o surgimento de um candle com range excepcional (momentum institucional).

### 1.1 Estado Atual e Calibração
Após 4 rodadas de calibração exaustiva no laboratório de 6 meses (M5), os resultados demonstraram uma disparidade significativa entre os ativos:
- **WIN (Mini Índice):** A estratégia falha em gerar setups lucrativos com frequência suficiente. Limiares altos geram poucos trades, limiares baixos perdem a vantagem estatística.
- **WDO (Mini Dólar):** A estratégia `SM3_2_MOMENTUM_VOLTADINHA_WDO` encontrou um "sweet spot" (Limiar de Assimetria = 4.0).

### 1.2 Impacto Quantitativo no Portfólio Integrado
Para validar a inclusão da SM3 WDO, rodamos o `DualAssetRunner` com e sem ela no portfólio.

| Cenário | Trades | PnL (R$) | Win Rate | Profit Factor |
|---------|--------|-----------|----------|---------------|
| SEM SM3 (20 instâncias) | 745 | R$ 82.048,78 | 34,2% | 1,49 |
| **COM SM3 WDO (21 instâncias)** | **771** | **R$ 88.028,56** | **35,1%** | **1,49** |

A inclusão da SM3 WDO agrega **R$ 5.979,78 líquidos** ao portfólio no semestre, com aumento na taxa de acerto global e sem degradação do Profit Factor. 

### 1.3 Veredicto SM3
- **SM3 WDO (Voltadinha):** **APROVADA E MANTIDA**. Ela já faz parte das 21 instâncias oficiais do Cérebro. Contribui com ~7% do lucro total do sistema e atua como um excelente setup "sniper" em dias de alta volatilidade no dólar.
- **SM3 WIN (Voltadinha e Susto) e SM3 WDO (Susto):** **DESCARTADAS DEFINITIVAMENTE**. Não atingiram os critérios mínimos do Gate de Qualidade (PF ≥ 1.30 e Trades ≥ 15).

---

## 2. SM4 (Pedala Robinho — Reversão de Exaustão)

A SM4 é um setup clássico de reversão, buscando exaustão extrema (Barra 10Q) seguida de um rápido descredenciamento na direção oposta.

### 2.1 Diagnóstico Estrutural no M5
A SM4 foi submetida a calibração, mas **todas as 4 instâncias retornaram ERROR (Zero trades válidos)**. O diagnóstico aprofundado (documentado em `DOSSIE_SM4_PEDALA_ROBINHO.md`) revelou uma incompatibilidade matemática estrutural com o timeframe M5:
1. **Raridade:** Uma Barra 10Q no M5 só ocorre em eventos de notícia (Payroll, CPI), que não são exaustões naturais, mas reprecificações.
2. **Falha de Gatilho:** O mercado quase nunca reverte ("descredencia") a barra gigante nas 3 barras seguintes.
3. **Risco Proibitivo:** Quando o setup arma, o stop técnico (na extremidade da barra gigante) excede os limites de risco do portfólio.

Mesmo relaxando todos os parâmetros, o setup gerou apenas 8 ordens em 6 meses, com Win Rate negativo.

### 2.2 Diagnóstico Exploratório no M15
Para testar a hipótese de que o problema era apenas o timeframe, a SM4 foi testada no M15 (`DIAGNOSTICO_SM4_M15_DEFINITIVO.md`).
- **Resultado M15:** Das 4.608 barras de 15 minutos, 29 eram barras 10Q extremas. Destas, apenas **3 reverteram (descredenciaram)** no tempo limite.
- **Conclusão:** A SM4 falha em M15 pelo mesmo motivo. Quando o mercado faz uma barra gigante, ele geralmente continua na mesma direção (momentum). A reversão natural é rara.

### 2.3 Veredicto SM4
- **SM4 (Todas as instâncias):** **SUSPENSA DEFINITIVAMENTE NO FRAMEWORK PRICE-ACTION**. 
- A SM4 Pedala Robinho é um setup de observação visual que depende de leitura de fluxo (absorção institucional). Sem a confirmação do Times & Trades, a barra 10Q é apenas momentum, não exaustão.
- **Roadmap:** A estratégia só será viável no futuro, na Onda 7, quando o sistema integrar dados de Level 2 (book/fluxo) e for capaz de detectar absorção institucional real.

---

## 3. Auditoria de Supressão do PM (Trades Individuais vs Integrados)

Para garantir que as 21 instâncias aprovadas estão rodando corretamente no Cérebro, realizamos uma auditoria comparando os trades de cada instância rodando SOZINHA (sem PM) versus no PORTFÓLIO INTEGRADO (com PM).

### 3.1 O Efeito da Gestão de Risco
O Portfolio Manager tem uma regra inegociável: **Máximo de 1 posição WIN e 1 posição WDO simultânea**. Se 3 robôs de WIN derem sinal na mesma barra, o PM aprova o de maior precedência (menor SM) e bloqueia os outros 2.

**Resultado da Auditoria (6 meses):**
- Total de trades teóricos (soma individual): **975 trades**
- Total de trades executados no Cérebro: **771 trades**
- Trades bloqueados pelo PM: **204 trades (20,9%)**

### 3.2 Quem sofre o bloqueio?
A auditoria provou que o PM está funcionando perfeitamente, priorizando as instâncias mais robustas.
- **Instâncias Principais (SM1 a SM5, SM8):** Sofrem supressão mínima (< 8%). A maioria dos seus trades é executada (ex: SM1 WIN perdeu só 2 trades, SM9 WDO não perdeu nenhum).
- **Instâncias de Fim de Fila (SM12):** Sofrem a maior supressão. A `SM12_1_TFO_WIN` teve 81% dos seus trades bloqueados, e a `SM12_2_MC_WIN` teve 65 trades bloqueados.

### 3.3 O Custo da Segurança
Se deixássemos os 975 trades rodarem sem o PM, o lucro teórico seria de R$ 133.029. No entanto, isso exigiria margem infinita e causaria ruína em dias de drawdown correlacionado (quando 5 robôs entram na mesma direção e o mercado reverte).

O PM suprime R$ 45.000 em lucro teórico. Esse é o **"Prêmio de Seguro"** que pagamos para garantir que o Cérebro nunca fique superexposto. A regra de ouro é mantida: o sistema opera como um gestor de fundo conservador, não como um apostador alavancado.

---

## 4. Conclusão da Etapa 6

Com esta decisão, o **"Núcleo Duro" do Cérebro está definitivamente selado em 21 instâncias** (já implementadas na `cerebro_factory.py`). Nenhuma nova instância baseada em preço/tempo será adicionada.

O portfólio oficial de 21 instâncias gera **R$ 88.028,56** de lucro no semestre de laboratório (IS), com Profit Factor de **1.49** e execução disciplinada pelo Portfolio Manager.

**Próximo Passo no Cronograma:**
Avançar para a **Etapa 7 (Alocação Inteligente - Kelly Criterion)**, onde substituiremos o lote fixo por sizing dinâmico fracionário para maximizar o Sharpe Ratio do portfólio.
