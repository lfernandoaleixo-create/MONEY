# Auditoria de Fidelidade: Código vs Mestres — Consolidado

**Data:** 05/08/2026
**Autores:** Manos e Fernando

---

## 1. O Que Esta Auditoria Revelou

Após cruzar o código de cada instância com os Contratos de Interface (CIs) e os ensinamentos originais dos mestres, encontrei **problemas graves de implementação** que explicam diretamente por que o sistema perde performance fora da amostra de calibração.

O sistema NÃO está operando como os mestres operam. Existem **bugs de código**, **funcionalidades faltantes**, e **simplificações que destroem edge**.

---

## 2. Bugs Críticos Encontrados (Código Quebrado)

Estes são erros de programação que fazem o sistema se comportar de forma ERRADA:

| # | Bug | Instâncias Afetadas | Impacto |
|---|-----|---------------------|---------|
| 1 | **`find_target_pr` com argumentos invertidos** — Passa `(close, direction, prs)` mas o helper espera `(prs, close, direction)`. Resultado: alvos calculados de forma ABSURDA ou TypeError silencioso. | SM1, SM2, SM4 | **CATASTRÓFICO** — Alvos errados significam que o sistema está saindo no lugar errado em TODAS as operações dessas instâncias. |
| 2 | **`is_bandeira` com argumentos nomeados errados** — Usa kwargs que não existem no helper. | SM2 | **CATASTRÓFICO** — A SM2 (Trade da Bunda) pode estar identificando bandeiras que NÃO SÃO bandeiras. |
| 3 | **Lotes clonados sem guarda "apenas próxima barra"** — O clone é verificado em TODA barra posicionada, não apenas na primeira barra após entrada. | SM3 | **ALTO** — Pode estar adicionando lotes em momentos errados, amplificando perdas. |

---

## 3. Funcionalidades Faltantes (O Mestre Faz, Nós Não)

Estas são regras que os mestres usam e que NÃO estão implementadas:

| # | Funcionalidade Faltante | Instâncias | Impacto |
|---|-------------------------|------------|---------|
| 4 | **Parcial 1:1 (50%)** — O João e o Brooks realizam 50% do lote quando atinge 1:1 e movem stop para breakeven. Nós NÃO fazemos isso. | SM3, SM6, SM7, SM10, SM11, SM12 | **MUITO ALTO** — Sem parcial, trades que vão a 1:1 e voltam viram PERDA TOTAL. Com parcial, seriam lucro parcial + breakeven. |
| 5 | **Trailing estrutural por swing** — O Brooks move o stop para o último higher low/lower high. Nós usamos trailing fixo ou nenhum. | SM6, SM7, SM11, SM12 | **ALTO** — Sem trailing estrutural, trades vencedores voltam e nos stopam. |
| 6 | **Regra TBTL (Ten Bars Two Legs)** — O Brooks ignora sinais fracos de reversão nas primeiras 10 barras/2 pernas de um trade. Nós não. | SM6, SM7 | **MÉDIO** — Saímos cedo demais de trades que dariam lucro grande. |
| 7 | **Invalidação rápida** — Se a próxima barra é uma reversão forte (corpo > 70% contra), o Brooks sai IMEDIATAMENTE sem esperar o stop. | SM7 | **MÉDIO** — Ficamos posicionados em trades que já morreram, acumulando perda até o stop. |
| 8 | **Scale-out progressivo** — O CI define saída em 3 parcelas (50% a 2R, 25% a 3R, 25% runner). Nós usamos alvo fixo único. | SM6, SM7, SM12 | **ALTO** — Alvo fixo é tudo-ou-nada. Scale-out captura lucro parcial mesmo quando o alvo final não é atingido. |
| 9 | **Rebaixamento swing→scalp** — Se a continuidade é lenta (barras pequenas, sem urgência), o Brooks rebaixa o trade de swing para scalp e realiza. | SM6 | **MÉDIO** — Ficamos esperando um alvo que nunca vem em vez de realizar o lucro disponível. |
| 10 | **`ajustar_stop_medio()`** — Quando entra lote clonado, o stop do lote original deveria ser ajustado. | SM3 | **BAIXO** — Risco médio da posição fica maior que o planejado. |

---

## 4. Simplificações Que Destroem Edge

Estas são decisões de design que fizemos para simplificar, mas que custam performance:

| # | Simplificação | Impacto Real |
|---|---------------|--------------|
| 11 | **Proxy M5 para voltadinha (SM3)** — O João entra intra-barra (vê o pavio se formando e entra). Nós esperamos a barra fechar. | Perdemos a vantagem de entrada antecipada. O stop fica mais longe. O RR piora. |
| 12 | **Regime classifier binário** — Usamos "tendência vs consolidação" quando o Brooks usa 6 estados. | O sistema opera em contextos errados porque não distingue Tight Channel de Broad Channel de TTR. |
| 13 | **Alvo fixo em vez de Measured Move real** — Muitas instâncias usam RR fixo (2:1, 2.5:1) em vez de calcular o Measured Move real baseado na perna anterior. | O alvo pode estar ALÉM do que o mercado vai entregar (alvo nunca atingido) ou AQUÉM (saímos cedo demais). |
| 14 | **Sem dados macro (EWZ/DXY/VIX)** — As instâncias 5.3/5.4, 6.5/6.6, 9.3/9.4 dependem de dados macro que não temos. | Essas instâncias operam "cegas" sem o filtro macro que o Hanna considera essencial. |

---

## 5. Diagnóstico: Por Que Funciona em 6 Meses e Falha em 18

Agora fica claro:

1. **Os bugs de `find_target_pr`** fazem os alvos serem calculados de forma errada. Durante a calibração de 6 meses, os parâmetros foram ajustados para COMPENSAR esse erro. Quando o mercado muda, a compensação não funciona mais.

2. **A falta de parcial 1:1** significa que trades que vão a favor e voltam viram perda total. Nos 6 meses de calibração, o mercado pode ter sido mais direcional (trades iam direto ao alvo). Nos 12 meses seguintes, com mais lateralidade, os trades voltam mais — e sem parcial, viram prejuízo.

3. **A falta de trailing estrutural** significa que trades vencedores não são protegidos. Em mercados de tendência forte (calibração), isso não importa tanto. Em mercados de transição (OOS), os trades voltam e nos stopam.

---

## 6. Conclusão: O Problema NÃO É Overfitting — É Implementação Incompleta

O sistema não sofre de overfitting no sentido clássico (parâmetros super-otimizados). O sistema sofre de **implementação incompleta** — faltam funcionalidades ESSENCIAIS que os mestres usam para proteger capital e capturar lucro.

Se os mestres operam há 10, 20, 30 anos com as mesmas regras e ganham dinheiro consistentemente, é porque as regras DELES são robustas. Nós implementamos apenas 60-70% dessas regras. Os outros 30-40% (parcial, trailing, invalidação rápida, scale-out) são exatamente o que torna o sistema robusto em QUALQUER condição de mercado.

---

## 7. Plano de Correção (Priorizado por Impacto)

| Prioridade | Ação | Impacto Esperado |
|------------|------|------------------|
| **P0 (Imediato)** | Corrigir bug `find_target_pr` em SM1, SM2, SM4 | Alvos corretos → trades saem no lugar certo |
| **P0 (Imediato)** | Corrigir bug `is_bandeira` na SM2 | SM2 para de entrar em falsos setups |
| **P1 (Crítico)** | Implementar Parcial 1:1 (50%) na `base_strategy.py` | Protege capital em TODAS as instâncias de uma vez |
| **P1 (Crítico)** | Implementar Trailing Estrutural (por swing) | Trades vencedores são protegidos |
| **P2 (Alto)** | Implementar Scale-out progressivo (50/25/25) | Captura lucro parcial mesmo sem alvo final |
| **P2 (Alto)** | Implementar Invalidação Rápida (SM7) | Sai de trades mortos antes do stop |
| **P3 (Médio)** | Implementar TBTL (Ten Bars Two Legs) | Não sai cedo demais de trades bons |
| **P3 (Médio)** | Implementar Rebaixamento swing→scalp | Realiza lucro disponível em vez de esperar |
| **P4 (Futuro)** | Integrar dados macro (EWZ/DXY) | Ativa instâncias 5.3/5.4, 6.5/6.6, 9.3/9.4 |
