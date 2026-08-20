# Apostila Oficial: SM3 — Momentum
**Autoria:** Manos e Fernando
**Data:** 28/06/2026

> **Aviso de Natureza do Setup:** O Momentum é classificado pelo mestre como o setup mais agressivo e arriscado do método. Trata-se de uma entrada antecipada, DENTRO de uma barra em formação, surfando a pujança do movimento. Por sua natureza não-convencional (stop financeiro, sem alvo fixo), exige disciplina férrea na execução da gestão determinística.

---

## 1. O que é a SM3 — Momentum?
O Momentum é a **Clássica comprimida dentro de um único candle** `[FONTE]`. 
Em vez de esperar uma barra de força fechar, fazer o recuo (pivô) em candles subsequentes e só então dar a entrada, o Momentum captura a barra que faz todo esse ciclo microestrutural **antes de fechar os 5 minutos**. O preço ganha força, faz um micro-recuo no pavio (a "voltadinha") e retoma a pujança. O trader entra nessa retomada, apostando que a barra fechará forte ou continuará o movimento de uma vez.

## 2. Dicionário do Setup
- **Barra de Força/Momentum:** Candle que se destaca visualmente pelo tamanho (assimétrico) e pela facilidade com que consome liquidez `[FONTE]`.
- **Voltadinha / Micro-pivô:** O recuo que o preço faz *dentro* da própria barra de 5 minutos, formando um pavio antes de voltar a subir/cair `[FONTE]`.
- **Os 4 Tiques:** Régua de qualidade da barra: Assimetria (obrigatória), Rompimento, Fechamento e Preenchimento `[FONTE]`.
- **Risco de Lote:** Risco baseado em um valor financeiro fixo, ignorando a estrutura técnica do gráfico (risco de range) `[FONTE]`.

## 3. Gatilho de Entrada (Como entrar)
O gatilho ocorre **dentro da barra de 5 minutos, antes do fechamento**. Há duas condições de entrada:

1. **Entrada no Reteste ("A Voltadinha"):** O preço rompe um Ponto de Referência, recua levemente (testando o ponto rompido ou formando pavio) e volta a ganhar força. A entrada ocorre na retomada da força `[FONTE]`.
   - *Profundidade da voltadinha:* Deve ser proporcional aos recuos que o preço já vinha fazendo no movimento atual `[FONTE]`.
2. **Entrada no Fechamento ("No Susto"):** Se a barra foi e voltou muito rápido e fechou forte nos últimos segundos (o pivô já foi consumido no pavio), entra-se no fechamento e adiciona-se lote clonado na continuidade `[FONTE]`.

## 4. Onde Fica o Stop
- **Stop Financeiro Fixo:** O stop **NÃO** fica em um Ponto de Referência técnico. Ele é um valor financeiro pré-calculado (ex.: 100 ou 200 pontos), acionado "na mão" ou por ordem fixa (atalho de boleta) `[FONTE]`.
- **Racional:** No Momentum, o trader assume 100% de risco de lote e ZERO risco de range. O stop já está calculado antes do clique `[FONTE]`.

## 5. Alvo (Onde sair)
- **Não há alvo técnico pré-definido:** A saída é decidida pela leitura do fluxo e da continuidade da barra `[FONTE]`.
- **Regra do Risco Primeiro:** Assim que o preço andar a favor a mesma distância do stop (1:1), o risco deve ser zerado (breakeven ou parcial) `[FONTE]`.
- **Payoff Mínimo:** A meta da operação é entregar no mínimo **2:1** em relação ao risco financeiro assumido `[FONTE]`.

## 6. Gestão da Posição (Fase 1 - Determinística)
Para enquadrar o Momentum na Fase 1 (robô), a gestão discricionária é substituída por regras matemáticas estritas baseadas no conceito de "Risco de Lote":

| Etapa | Ação Determinística |
| :--- | :--- |
| **Pré-Trade** | Lote calculado para que o Stop Financeiro Fixo represente a perda máxima aceitável por operação. |
| **Entrada** | Lote cheio disparado no rompimento do micro-pivô ou no fechamento da barra "susto". |
| **Stop Loss** | Ordem OCO fixa posicionada a `[PROPOSTA A CALIBRAR]` pontos da entrada. |
| **Alvo Parcial (1:1)** | Ordem fixa posicionada a 1× o tamanho do stop para garantir o trade. |
| **Alvo Final** | Ordem fixa posicionada a no mínimo 2× o tamanho do stop (Payoff 2:1). |

## 7. Perfil de Risco e Payoff
- **Risco:** Alto. A entrada antecipada aumenta a chance de violinada (falso rompimento).
- **Probabilidade:** Menor que a Clássica (pois a barra ainda não fechou).
- **Payoff:** Alto (≥ 2:1). Como o stop financeiro é muito curto em relação ao tamanho da barra projetada, a relação risco-retorno é a melhor do método `[FONTE]`.

## 8. Vetos (Quando NÃO operar)
1. **Falta de Assimetria:** Se a barra não quebra o padrão de tamanho do último momento do mercado, o trade está VETADO `[FONTE]`.
2. **Barra Climática / Notícia:** Movimentos gerados por Payroll, CPI ou que esticam de forma irracional (ex.: 2.000 pontos) sem estrutura prévia `[FONTE]`.
3. **Falta de Rompimento:** Se a barra grande está presa dentro de um range vazio, sem romper nenhum Ponto de Referência `[FONTE]`.
4. **Filtro dos 4 Tiques:** Se a barra tiver menos de 3 tiques de qualidade (Assimetria, Rompimento, Fechamento, Preenchimento), está vetada `[FONTE]`.

## 9. Variações do Setup
*Não há variações documentadas para o Momentum. Ele se conecta com a tática de **Lotes Clonados** quando a entrada ocorre no fechamento "no susto" `[FONTE]`.*

## 10. Interface com o Cérebro (Integração Robô-Mãe)

O Momentum é acionado por gatilhos de volatilidade microestrutural.

### Matriz de Regime (Liga/Desliga)
- **Macro:** `LIGADO` (Independe de viés macro de longo prazo, reage a distorções pontuais).
- **Gráfico:** `LIGADO` apenas quando há expansão súbita de range (quebra de padrão de tamanho de candle).
- **Fluxo:** `LIGADO` (Exige agressão contínua e consumo rápido de liquidez no book).

### Parâmetros Moduláveis
- `limiar_assimetria_multiplicador`: `[PROPOSTA A CALIBRAR]` (ex.: 2.0)
- `tamanho_stop_financeiro_pontos`: `[PROPOSTA A CALIBRAR]` (ex.: 150)
- `profundidade_max_voltadinha_percentual`: `[PROPOSTA A CALIBRAR]` (ex.: 30% da amplitude)

### Contrato de Estado
- `IDLE`: Aguardando formação de candle que atinja o limiar de assimetria.
- `ARMED`: Candle assimétrico detectado em formação, aguardando micro-recuo (voltadinha).
- `POSITIONED`: Entrada executada, ordem OCO (stop financeiro e alvo 2:1) na pedra.
- `ABORTED`: Candle perde a assimetria ou devolve o movimento antes do gatilho.
- `FINISHED`: Alvo 2:1 atingido ou stop financeiro acionado.

## 11. Calibração (Gabarito)

> **RESSALVA DE CALIBRAÇÃO:** Os parâmetros abaixo dependem da medição de operações reais em vídeo (Fase de Gabarito). O Gabarito Visual (Seção 12) já confirma a lógica do setup (entrada intra-barra, stop financeiro, assimetria); as medições numéricas de amplitude e stop em pontos ainda precisam ser extraídas dos replays.

| Parâmetro | Valor Medido |
| :--- | :--- |
| Multiplicador real de Assimetria | `[PROPOSTA A CALIBRAR]` |
| Tamanho médio do Stop Financeiro (WIN) | `[PROPOSTA A CALIBRAR]` |
| Profundidade média da "voltadinha" | `[PROPOSTA A CALIBRAR]` |
| Tempo médio de duração do trade | `[PROPOSTA A CALIBRAR]` |

---

## 12. Gabarito Visual de Calibração

Esta seção reúne as **provas visuais reais** do Momentum garimpadas no acervo (reuniões ao vivo + aulas). São a base de calibração do cérebro: frames onde a assinatura do setup aparece na tela. O documento completo, com as legendas detalhadas de "o que o cérebro deve calibrar", está em `GABARITO_VISUAL_SM3.md`.

> **Nota honesta de acervo:** a Aula 11 (dedicada ao Momentum) é majoritariamente tela preta e webcam, sem gráfico. Por isso a prova visual foi extraída principalmente das reuniões R03 e R07 e da Aula 19 (operação real), onde o gráfico aparece de fato.

### Imagem 1 — Stop Financeiro na Operação Real (Gabarito-Mestre)
*Fonte: R03 (73min) — US100 M5, boleta Ultimate Chart Trader.*

![Stop Financeiro do Momentum](../gabarito_visual_momentum/MOM_01_stop_financeiro_boleta_R03_73min.jpg)

O campo **"Financeiro 500.00"** e a etiqueta **"Travar | -499,98 USD"** provam o conceito-chave: o stop é um valor financeiro fixo (risco de lote), não um ponto técnico. A entrada ocorre dentro da grande barra de força vermelha.

### Imagem 2 — A Entrada Intra-Barra (A Assinatura)
*Fonte: Aula 19 (00:45) — S&P E-mini 5min, 11/08/2022.*

![Entrada intra-barra do Momentum](../gabarito_visual_momentum/MOM_02_entrada_intrabarra_seta_aula19.jpg)

A **seta azul** marca a entrada dentro da barra (retomada após a "voltadinha"), com o painel de risco ("Meta Dia 318 / Stop Dia 318 pontos") visível.

### Imagem 3 — A Assimetria da Barra (Régua de Qualidade)
*Fonte: R07 (34min) — S&P/USA500 5min (BlackArrow), alta resolução.*

![Assimetria das barras de força](../gabarito_visual_momentum/MOM_03_barras_forca_assimetria_R07_34min.jpg)

As grandes barras vermelhas (candles 81/83/86) quebram o padrão de tamanho das anteriores — é essa **assimetria** que arma o Momentum.

### Imagem 4 — O Conceito Didático do Curso (Barra 16-17)
*Fonte: Aula 11 (slide final) — gráfico didático 02/02/2022.*

![Slide didático do Momentum](../gabarito_visual_momentum/MOM_04_slide_barra16_17_aula11.jpg)

O slide do próprio curso identifica a barra-momento numerada ("Barra 16-17"), provando que a entrada intra-barra é ensinada formalmente no método.
