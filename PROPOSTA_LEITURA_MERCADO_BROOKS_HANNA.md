# Proposta de Leitura de Mercado: Integrando Brooks, Aranha e Hanna

## Data: 2026-08-05
**Elaborado por:** Manos e Fernando

---

## 1. O Diagnóstico do Problema Atual

O resultado insatisfatório do backtest de 18 meses (PF 1.03) revelou que nosso Cérebro atual tem uma visão **muito binária e míope** do mercado. Atualmente, o `regime_classifier.py` classifica o mercado em apenas 3 estados rígidos:
1. **Consolidação (Trading Range):** Se a amplitude é menor que 2x ATR e há overlap.
2. **Tendência (Broad Channel):** Se o preço está majoritariamente de um lado da EMA20.
3. **Transição:** Qualquer coisa que não se encaixe nos dois acima (o que aconteceu em 74% do tempo).

Como Fernando bem pontuou, o mercado é cíclico e a amplitude diária é apenas uma das dimensões. Para o Cérebro ser inteligente, ele precisa incorporar a leitura de contexto qualitativa do **Al Brooks / Felipe Aranha** e a visão macro/microestrutural do **André Hanna**.

## 2. A Taxonomia de Regimes do Al Brooks

Lendo exaustivamente as Especificações Técnicas (especialmente o CI_SM7 e CI_SM9) e os testes unitários (`test_pattern_detection.py`), identificamos que o projeto já mapeou uma taxonomia muito mais rica do Al Brooks, mas que **ainda não está sendo usada pelo Cérebro central** para governar as instâncias.

O Al Brooks não divide o mercado apenas em "Tendência" ou "Consolidação". Ele o divide em ciclos contínuos:

### A. Ciclo de Tendência (Trend)
1. **Spike (Rompimento Forte):** Gap de abertura grande ou sequência de barras de tendência sem pavio. A EMA20 fica longe. *Operacional:* Buy/Sell The Close (SM7).
2. **Small Pullback Trend (Tendência Forte):** O preço corre colado na EMA20, pullbacks não chegam na média. *Operacional:* Pullback Trend (SM6).
3. **Broad Channel (Canal Amplo):** Tendência mais fraca, pullbacks profundos cruzam a EMA20, mas o direcional se mantém. *Operacional:* MTR (SM10), Spike & Channel (SM12).

### B. Ciclo de Lateralização (Trading Range)
4. **Tight Trading Range (TTR / Arame Farpado):** Barras pequenas, muito overlap, pavios proeminentes cruzando a EMA20 repetidamente. *Operacional:* NENHUM (Veto total).
5. **Broad Trading Range (Lateralização Ampla):** Amplitude grande o suficiente para operar nas extremidades. *Operacional:* Range Fader (SM8).
6. **Breakout Mode (Compressão / Triângulo):** O mercado acumula energia e a volatilidade contrai. *Operacional:* Breakout Mode (SM9).

## 3. A Camada "Hanna": Macro e Microestrutura

O material do André Hanna (`DESTILACAO_ANDRE_HANNA_MACRO.md` e `FLUXO_MICROESTRUTURA.md`) nos dá o **"Porquê"** (a maré). O Hanna ensina que o preço é a expectativa descontada e o mercado se move por fluxo.

### O que podemos quantificar do Hanna:
1. **O Filtro Macro (A Maré):** O gap de abertura e o viés do dia são ditados pelo "kit" do ativo. Para o WIN, é o EWZ no pré-mercado e o S&P 500. Se a maré macro é de alta, instâncias de venda (Short) devem ter o lote reduzido ou serem vetadas.
2. **VWAP como Referência de Valor Institucional:** O Hanna destaca que a VWAP (Diária, Semanal, Mensal) é onde os algoritmos institucionais (Low-Frequency) executam grandes lotes.
3. **Absorção vs Agressão:** A agressão pura pode ser apenas HFT (ruído). O sinal real é a agressão persistente (institucional) que desloca o preço, ou a absorção (quando há muita agressão e o preço não anda).

## 4. Proposta de Nova Arquitetura para o Cérebro

Para transformar o Cérebro em um verdadeiro maestro, propomos substituir o classificador binário por um modelo de **Máquina de Estados de Múltiplas Camadas**, integrando Brooks, Aranha, Hanna e João Homem.

### Camada 1: O Contexto Macro (Hanna)
*Avaliado no início do dia e atualizado a cada hora.*
- **Maré Direcional:** Avalia o EWZ, S&P 500 (para WIN) e DXY (para WDO). Define o "viés" do dia.
- **Expectativa de Volatilidade:** Se há payroll ou dados de inflação (IPCA/CPI), a volatilidade esperada muda os thresholds de amplitude.

### Camada 2: O Ciclo de Price Action (Brooks / Aranha)
*Avaliado a cada barra de 5 minutos.*
O Cérebro deve classificar o mercado em um dos 6 estados do Brooks:
- **SPIKE** (Ativa SM7)
- **SMALL_PULLBACK** (Ativa SM6)
- **BROAD_CHANNEL** (Ativa SM10, SM12)
- **TIGHT_TRADING_RANGE** (Veta tudo, exceto SM9 no rompimento)
- **BROAD_TRADING_RANGE** (Ativa SM8)
- **CLIMAX / EXHAUSTION** (Ativa reversões, veta continuações)

*Métricas para programar isso (já disponíveis no `data_engine.py` e `pattern_detection.py`):*
- Distância do preço para a EMA20 (mede a força da tendência).
- Percentual de overlap das últimas 10 barras (mede a lateralização).
- Inclinação (slope) da EMA20.
- Contagem de barras consecutivas sem tocar a EMA20.

### Camada 3: Os Pontos de Referência (João Homem / Hanna)
*Avaliado no momento do gatilho.*
- Onde o preço está em relação à VWAP (Diária/Semanal/Mensal)?
- Onde está em relação ao Ajuste e Máxima/Mínima do dia anterior?
- *Regra:* Não se compra rompimento colado de cara em uma VWAP Mensal (ponto de defesa institucional).

## 5. Plano de Ação e Simulação

Não vamos alterar o código de produção ainda. Vamos usar a mesma abordagem rigorosa da Etapa 9 (filtros virtuais pós-hoc).

**Passo 1:** Criar um script que leia o JSON de trades dos 18 meses e classifique CADA trade no momento da entrada usando os 6 estados do Al Brooks (calculados a partir do histórico de barras).
**Passo 2:** Analisar a performance de cada setup-mãe (SM1 a SM12) dentro de cada estado do Brooks.
*Hipótese:* Veremos que o SM6 (Pullback) ganha muito dinheiro no estado *Small Pullback*, mas é trucidado no estado *Broad Trading Range*.
**Passo 3:** Desenhar a Matriz de Permissão (qual SM opera em qual estado).
**Passo 4:** Aplicar essa matriz como um filtro virtual e comparar o PnL final com o Baseline (R$ 20.704) e com a Abordagem de Amplitude Fixa (R$ 92.656).

Se o resultado for superior a R$ 120.000 (o que é muito provável com essa sintonia fina), teremos a prova matemática de que a leitura de contexto do Al Brooks é a chave para o Cérebro.
