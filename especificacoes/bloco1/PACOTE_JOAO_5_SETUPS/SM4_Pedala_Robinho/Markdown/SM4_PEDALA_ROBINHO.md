# Apostila Oficial: SM4 — Pedala Robinho
**Autoria:** Manos e Fernando
**Data:** 01/07/2026 (Revisão de Abertura Total)

> **Aviso de Natureza do Setup:** O Pedala Robinho é um setup de **armadilha e reversão**. Ele exige que o trader atue contra o movimento que parecia mais provável segundos antes. Por sua natureza contra-intuitiva ("vai pra lá que eu vou pra cá"), exige disciplina férrea para não ser confundido com tentativas aleatórias de caçar topos e fundos (a temida "espinha de peixe").

---

## 1. O que é a SM4 — Pedala Robinho?
A lógica-mãe do Pedala Robinho é a **armadilha e reversão** `[FONTE: Aula 12, L4-19]`. O mercado mostra extrema força para um lado, falha rapidamente, e reverte. O João usa a metáfora do Jiu-Jitsu: "Você está numa posição, de repente acha melhor soltar o braço e pegar o pescoço" `[FONTE: Aula 12, L52-64]`. É uma **variação de posição** (virada de mão), normalmente após tomar um stop numa operação que parecia perfeita `[FONTE: R03, L806]`.

## 2. Dicionário do Setup
- **Barra 10Q (A Isca):** A barra que antecede o Pedala. Tem que ser "a mais top", aquela extremamente assimétrica que "tica todos os checkboxes" e convence o trader de que vai arrebentar a favor da tendência `[FONTE: R13, L1213-1231]`.
- **Descredenciamento (A Falha):** O momento em que a barra seguinte (ou as 2-3 seguintes) engole a força da barra 10Q, descredenciando totalmente a probabilidade inicial `[FONTE: Aula 12, L160-166]`. A devolução pode ser rápida ou nascer quando o mercado "estourou para um lado e veio devolvendo aquilo tudo devagarinho" `[FONTE: Aula 07, L440-470]`.
- **Exaustão ≠ Reversão:** Um candle de exaustão do movimento não significa fim ou reversão, pode ser só correção. O Pedala lida com a *confirmação* da reversão, não com o chute de topo/fundo `[FONTE: Aula 09_2, L195-210]`.
- **A Mesma Barra:** Em casos de falso rompimento climático que é devolvido devagarinho, a barra que te stopa na Clássica é a **mesma barra** em que você entra no Pedala `[FONTE: Aula 07, L438-448]`.

## 3. Gatilho de Entrada (Como entrar)
O gatilho ocorre **após a falha da barra 10Q**. Há duas formas de execução `[FONTE: Aula 12]`:
1. **Intra-candle (Não espera fechar):** Diferente de outros setups, se a barra 10Q rompeu, te stopou e imediatamente engolfou perdendo a região de defesa, entra-se na própria barra que stopou `[FONTE: Aula 12, L235-243]`.
2. **Descredenciamento Progressivo:** Se leva 2 ou 3 barras fortes para engolfar a barra 10Q, entra-se no fechamento dessa sequência de falha `[FONTE: Aula 12, L529-531]`.

*Pré-requisito eliminatório:* A entrada só é válida se a barra isca era de altíssima probabilidade. "Quanto mais explode na tua cara, mais pedala é" `[FONTE: R07, L151]`.
*Regra de Ouro Anti-Espinha:* O robô só pode engatilhar a reversão se o mercado "vier com o candle numa direção **e não devolver no mesmo candle**, e romper algum ponto" `[FONTE: Aula 07, L345-349]`.

## 4. Onde Fica o Stop
- **Ponto de Defesa Técnico:** O stop do Pedala **NÃO** fica nos 50% da barra (como na Clássica). Ele é posicionado no **ponto de defesa** (o extremo do falso rompimento que a barra de falha travou) `[FONTE: R07, L584-590]`.
- **Limite de Risco:** O stop técnico nunca pode ultrapassar o stop financeiro máximo.

## 5. Alvo e Dimensionamento (Kelly)
- **Alvo Técnico:** O próximo ponto de referência no sentido da reversão `[FONTE: Aula 12, L594]`.
- **Payoff Conciliado:** O piso aceitável para o setup é **1:1** (quando a defesa é muito curta) `[FONTE: R13, L1249]`, mas o objetivo ideal a ser buscado pelo trade system é **2:1 ou mais** `[FONTE: Aula 12, L600]`.
- **Mão Máxima (Critério de Kelly):** Como a entrada ocorre após a falha, o stop costuma ser muito curto (apenas o pavio do falso rompimento). Nesse cenário de risco de range mínimo e alta probabilidade contextual, "posso ir com a mão máxima" `[FONTE: Aula 12, L111-121; Aula 16]`.

## 6. Gestão da Posição (Fase 1 - Determinística)
Para enquadrar o Pedala Robinho na Fase 1 (robô), a gestão discricionária é substituída por regras matemáticas estritas:

| Etapa | Ação Determinística |
| :--- | :--- |
| **Pré-Trade** | Verificar se a barra anterior atingiu o limiar de assimetria extremo (Barra 10Q). |
| **Entrada** | Ordem a mercado no momento em que a barra engolfa a Barra 10Q de volta para dentro do range. |
| **Stop Loss** | Ordem fixa a `1 tick` além da máxima/mínima do falso rompimento `[PROPOSTA A CALIBRAR]`. |
| **Alvo Final** | Ordem fixa posicionada no extremo oposto do range ou a ≥ 1× o tamanho do stop `[PROPOSTA A CALIBRAR]`. |
| **Gestão do Risco** | Proibido mover o stop para o 0x0 cedo demais (se o médio está adiantado, o 0x0 tira o trader do jogo no primeiro respiro) `[FONTE: Aula 19, L188-200]`. |

## 7. Perfil de Risco e Payoff
- **Risco:** Médio/Alto. Exige virada rápida de mão e agilidade mental.
- **Probabilidade:** Alta. O mercado se desloca no vácuo de liquidez gerado pelos stops acionados da barra 10Q.
- **Payoff:** Moderado a Alto. É uma das fontes clássicas de "unicórnio" do método (stop curtíssimo perto da entrada + alvo distante) `[FONTE: Aula 16, L297-303]`.

## 8. Vetos (Quando NÃO operar)
1. **Espinha de Peixe / Tubarão:** Vetado operar reversões no meio de consolidações curtas (chop). A "espinha de tubarão" é uma espinha de peixe muito maior que dá "stops nervosos que doem". Conduta: levantar, tomar um café e esperar direção `[FONTE: Aula 07, L332-345]`.
2. **Barra Isca Fraca:** Se a barra isca tinha sombra (não era cheia) ou não era assimétrica, o Pedala está VETADO. O contraexemplo didático do candle 12/14 na aula 12 prova que a falta de assimetria descredencia o setup `[FONTE: Aula 12, L567-593]`.
3. **Volatilidade Extrema:** Se o mercado volta muito volátil e errático `[FONTE: R05, L723-727]`.
4. **Abertura à Vista:** Cuidado com a abertura do mercado à vista (Vale/Petro/ITUB) `[FONTE: Aula 12, L146-166]`.
5. **A Trava Disciplinar:** "Dia em que a barra provável stopou E o Pedala stopou = para o dia" `[FONTE: R15, L705]`.
6. **Candle Climático (Notícia):** Barra gerada por breaking news não serve de isca para o Pedala (probabilidade vai para o escanteio) `[FONTE: Aula 09_2, L230-249]`.

## 9. Variações do Setup (As 4 Instâncias do Robô)
Conforme o catálogo do Bloco 1, o Pedala possui 4 perfis programáveis (2 contextos × 2 ativos), excluindo propositalmente a reversão de abertura (que pertence à SM5):

1. **4.1 — Pedala Robinho em Range [WIN]:** A barra 10Q rompe o extremo de um canal lateral no Índice, falha e fecha de volta dentro do range.
2. **4.2 — Pedala Robinho em Range [WDO]:** Idêntico ao 4.1, aplicado ao Dólar.
3. **4.3 — Pedala Robinho + Absorção F1 [WIN]:** O falso rompimento no Índice ocorre contra um grande lote passivo no book (iceberg). O preço não desloca e reverte.
4. **4.4 — Pedala Robinho + Absorção F1 [WDO]:** Idêntico ao 4.3, aplicado à fita do Dólar.

## 10. Interface com o Cérebro (Integração Robô-Mãe)
O Pedala Robinho é acionado por gatilhos de exaustão e absorção nos extremos de estrutura.

### Matriz de Regime (Liga/Desliga)
- **Macro:** `LIGADO` (Opera contra distorções microestruturais).
- **Gráfico:** `LIGADO` em extremos de Range (C2). `DESLIGADO` na Abertura (C3) para não conflitar com a Segunda Barra.
- **Fluxo:** `LIGADO` (Instâncias 4.3 e 4.4 exigem divergência entre agressão e deslocamento de preço).

### Parâmetros Moduláveis
- `limiar_assimetria_isca`: `[PROPOSTA A CALIBRAR]` (O quão grande a barra anterior precisa ser para qualificar como 10Q).
- `limiar_absorcao_f1`: `[PROPOSTA A CALIBRAR]` (Volume de agressão absorvida no nível de preço).
- `distancia_stop_falso_rompimento`: `[PROPOSTA A CALIBRAR]` (Ticks além da máxima/mínima da falha).

## 11. Calibração (Gabarito Numérico)
> **RESSALVA DE CALIBRAÇÃO:** Os parâmetros abaixo dependem da medição de operações reais em vídeo. O Gabarito Visual (Seção 12) confirma a lógica da armadilha; as medições numéricas precisam ser extraídas dos replays.

| Parâmetro | Valor Medido |
| :--- | :--- |
| Tamanho mínimo da Barra 10Q (isca) | `[PROPOSTA A CALIBRAR]` |
| Distância do stop técnico além do pavio | `[PROPOSTA A CALIBRAR]` |

---

## 12. Gabarito Visual de Calibração
Esta seção reúne as **6 provas visuais reais** do Pedala Robinho garimpadas no acervo (reuniões ao vivo e aulas). Elas são a base de calibração do cérebro. O documento completo está em `GABARITO_VISUAL_SM4.md`.

### Imagem 1 — A Lógica da Reversão (Gabarito-Mestre)
![Lógica de reversão do Pedala](../gabarito_visual_sm4/SM4_02_logica_R03.jpg)
A lógica-mãe ("vai pra lá que eu vou pra cá"). O gráfico mostra uma grande barra de força de alta que rompe a consolidação. O movimento falha e reverte violentamente para baixo. A entrada do Pedala ocorre a favor dessa nova força vendedora.

### Imagem 2 — O Contexto Canônico (A Barra 10Q)
![Contexto da barra 10Q](../gabarito_visual_sm4/SM4_01_10Q.jpg)
O robô deve calibrar o filtro para só procurar o Pedala se a barra anterior for extremamente assimétrica (a barra "10Q").

### Imagem 3 — O Exemplo Didático (Barras 14-18)
![Slide didático Barras 14-18](../gabarito_visual_sm4/SM4_04_slide_aula12.jpg)
A estrutura ensinada formalmente. A barra de alta (14) tenta romper, falha, e a barra seguinte (16) engole o movimento.

### Imagem 4 — O Pré-Requisito (A Barra que Explode na Cara)
![Barra perfeita saindo de fundo](../gabarito_visual_sm4/SM4_03_isca_R07.jpg)
Para haver um Pedala válido, a barra anterior tem que ticar todos os checkboxes de uma entrada clássica antes de falhar.

### Imagem 5 — Execução Multiativo e Lotes (NOVA)
![Execução Multiativo](../gabarito_visual_sm4/SM4_05_pedala_apos_stop_R05.jpg)
Operação real ao vivo após um stop, mostrando o painel de lotes. Confirma a gestão de mão (Kelly) e o contexto de execução em tela múltipla.

### Imagem 6 — Absorção na Zona de Briga (NOVA)
![Absorção Zona de Briga](../gabarito_visual_sm4/SM4_06_absorcao_zona_briga_R02.jpg)
O João desenha em vermelho uma grande zona de absorção/briga (iceberg) seguida de um falso rompimento e reversão. Prova visual da instância "Pedala + Absorção F1".
