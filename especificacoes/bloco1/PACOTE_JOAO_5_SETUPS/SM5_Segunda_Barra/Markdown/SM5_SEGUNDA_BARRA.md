# APOSTILA OFICIAL: SM5 — Trade de Segunda Barra (T2B)

**Bloco 1: João Homem (Execução)**
**Produto:** Robôs de Trading Algorítmico (Fase 1 - Determinística)
**Ativos:** WIN e WDO
**Timeframe Operacional:** 5 Minutos
**Janela:** Abertura do pregão (1ª e 2ª barra do dia)

> **Nota de fronteira (leia primeiro):** esta apostila é do **Trade de Segunda Barra (T2B)**, o **setup-mãe 5** do Bloco 1 (João Homem — Execução). Toda referência aqui é ao operacional do João sobre a **barra de abertura**. As reversões de tendência da linha Brooks/Aranha pertencem ao Bloco 2 e são tratadas em apostilas próprias.

---

## 1. Identidade e Filosofia

O Trade de Segunda Barra é a operação de **abertura** do Man Strategy: opera-se **a favor da primeira barra de força do dia**, entrando na virada para a segunda barra. Ele nasceu como resposta a um problema real — a primeira hora de pregão é a janela mais difícil de operar — e virou, nas palavras do autor, *"a estratégia que ganhou nome mais rápido"* e uma das protagonistas para sair do **drawdown de 2021** [FONTE Aula 13].

Segundo João Homem: *"O trade de segunda barra é na barra de abertura, tá?"* — ele corrige a aluna duas vezes para fixar que o setup **é da abertura**; aplicá-lo a outra barra "muito provável" do dia só depois de dominar o método [FONTE R05 §5].

**A Premissa (a leitura da abertura):** no começo do dia ainda há pouca informação e o mercado "está montando posição". A **primeira barra do dia é de força em mais de 90% dos dias**; quando não é, geralmente **a segunda** assume a direção [FONTE R11]. O T2B lê essa primeira barra grande (com volume) como uma **declaração de intenção** e opera a continuação na abertura da segunda barra, buscando o próximo ponto de referência. Justamente porque há pouca informação, o início do dia "pode cavolar os dois lados" — por isso o setup é cercado de filtros de volume, tamanho e contexto para **não virar refém** [FONTE Aula 13].

**A dupla natureza (o aviso do mestre):** *"apesar dela ser simples, ser muito clara e parecer ser facilmente setupizada, não se engane."* O setup **"vai se transformando à medida que o mercado se transforma"** (volatilidade, volume); torná-lo rígido e fixo complica [FONTE Aula 13]. Essa é a razão de vários parâmetros desta apostila nascerem como `[PROPOSTA A CALIBRAR]`: o próprio autor se recusou a congelar os números na gravação.

---

## 2. Dicionário Matemático

Para transformar o visual em código (robô), os conceitos subjetivos foram definidos:

- **Barra 1 (Barra de Abertura):**
  - **Definição [FONTE]:** o primeiro candle de 5 minutos do pregão (WIN: 09h00–09h05). É a "barra de força" que dá a direção.
  - **Atributo grande [FONTE]:** precisa ser **grande** — grande cheia, ou de corpo muito grande. A rejeição (pavio) não pode ser grande a ponto de "descredenciar" a barra [FONTE Aula 13].
  - **Métrica de tamanho [PROPOSTA A CALIBRAR]:** o João usava **"350 pontos para cima"** (começou em **400**) no ativo estrangeiro em 2021–2022 e avisa que **muda com a volatilidade**. Para WIN/WDO isso precisa ser medido; proposta inicial: tamanho total `≥ 150%` da maior barra das últimas 5 barras, com piso absoluto por ativo.
- **Volume da Barra 1:**
  - **Definição [FONTE]:** *"o volume precisa ser bom"* — os stops que o João tomava vinham de **barras vazias** [FONTE Aula 13].
  - **Métrica [PROPOSTA A CALIBRAR]:** ele usava **> R$4 bilhões** de volume financeiro (fim 2021–mar 2022) e **se recusou a anotar** para não virar regra pirateada. Precisa de piso por ativo/volatilidade atual.
- **Barra 2 (Barra de Gatilho):**
  - O segundo candle de 5min (WIN: 09h05–09h10). É onde a posição é iniciada, na sua **abertura**, após o fechamento confirmado da Barra 1.
- **Gap:**
  - Diferença entre o fechamento do dia anterior e a abertura do dia. **A favor do gap** = gap + 1ª barra na mesma direção (força → pode alongar). **Contra o gap** = 1ª barra contra o gap (alvo mais curto) [FONTE Aula 13].
- **Barra de Definição (indecisa) [FONTE Aula 13]:**
  - Barra 1 grande, com volume, mas que fecha **indecisa** (dois rabos grandes, corpo mínimo). Não dá direção nos 5min → busca-se a direção no fechamento dos **15min** (3 candles de 5min).
- **Precoce [FONTE R05/R10]:**
  - Entrada no último minuto da Barra 1 **em formação**, só se ela **já** for uma boa barra de força naquele ponto. **A precoce é na barra de força (a 1ª), nunca na 2ª barra** [FONTE R10].
- **VWAP:**
  - Média ponderada por volume que nasce junto da abertura; referência de stop no setup [FONTE Aula 13].

---

## 3. Gatilho de Entrada

**A ordem de leitura (as 5 regras + bônus, ditadas e exibidas em slide na Aula 13):**

1. **Barra grande** — a Barra 1 precisa ser grande (cheia ou de corpo grande). [FONTE Aula 13]
2. **Volume bom** — a Barra 1 precisa ter volume; barra vazia veta. [FONTE Aula 13]
3. **Esperar o fechamento da 1ª barra** — só entra depois que a Barra 1 fecha (na abertura da Barra 2). [FONTE Aula 13]
4. **Não precisa ser barra cheia** — barra com sombra vale, desde que o corpo continue mostrando força perto da sombra. E se a barra encher e **devolver tudo** para o lado contrário (mega rabo), *"é só ir para o outro lado"* — continua sendo uma baita 1ª barra. [FONTE Aula 13]
5. **Contra o gap, o 1º alvo tende a ser mais próximo** — usa o estudo dos gaps; gap grande dá mais range, mas o alvo fica mais conservador. [FONTE Aula 13]

**Bônus — Barra de Definição:** se a Barra 1 for grande com volume mas fechar **indecisa** (dois rabos), esperar o fechamento da **1ª barra dos 15min** para achar a direção. Nesse caso, o **risco é medido nos 15min** (meia-barra) e o **alvo é calculado nos 5min** (próximo ponto de referência) [FONTE Aula 13].

**Regra Exata para o robô:**
1. Ao **fechar** a Barra 1 (5min), validar: tamanho grande + volume bom + assimetria (corpo domina a barra).
2. Determinar a direção: a favor do corpo da Barra 1; se ela devolveu tudo, a favor do lado contrário à devolução.
3. Iniciar a posição na **abertura da Barra 2** (ou na **precoce** nos segundos finais da Barra 1, se ela já estiver validada).
4. Se a Barra 1 fechou indecisa, escalar para a leitura dos 15min antes de operar.

*Nota de execução:* *"apesar de aconteça várias vezes desse 15% te dar a mamata da entrada, às vezes não é vantajoso, porque o risco está muito grande"* — mede-se o payoff antes de clicar [FONTE Aula 13].

---

## 4. Stop de Proteção

**Regra de Posicionamento:**
- **Base [FONTE Aula 13]:** *"o risco normalmente é no meio da barra"* — o stop técnico fica em ≈**50% da Barra 1**.
- **VWAP [FONTE Aula 13]:** nos exemplos, o stop é colocado **em cima/abaixo da VWAP** da 1ª barra (que nasce junto da abertura). VWAP e meia-barra frequentemente coincidem no início do dia.
- **Ponto de referência encurta o stop [FONTE Aula 13]:** *"tem um ponto de referência aqui para te salvar, para reduzir seu risco"* — havendo PR a favor no caminho, o stop pode ser posicionado nele (mais curto).
- **Gap conta no cálculo dos 50% [FONTE Aula 13]:** existem **dois "50%"** — com o gap (o movimento todo, stop grande) e sem o gap (stop razoável). O robô deve medir os dois e escolher o coerente com o payoff.

*Regra Financeira:* o robô calcula o risco em pontos (da entrada até o stop). Se exceder o teto financeiro da conta, o trade é abortado. Como não há cálculo exato de alvo, **o stop não pode ser longo** — senão não fecha o payoff mínimo [FONTE R03 §4.4].

---

## 5. Alvo de Lucro

**Regra de Saída:**
- O alvo padrão é o **próximo ponto de referência** na direção do trade, medido no **timeframe de 5 minutos** (mesmo quando a direção veio dos 15min) [FONTE Aula 13].
- **Contra o gap → alvo mais próximo / conservador** (o gap pode não ser preenchido na 1ª hora) [FONTE Aula 13].
- **A favor do gap com força → pode alongar** transformando em variação Clássica [FONTE Aula 13].
- **Regra do alvo (herdada do método) [FONTE R05]:** bateu no alvo → **ou rompe e segue para o próximo, ou volta e sai no zero a zero**. Nunca deixar um trade que foi no alvo voltar ao vermelho.
- **Probabilidade acima do payoff perfeito [FONTE Aula 13]:** *"o payoff ficou meio ruim, mas muito forte o gap, muito forte o primeiro candle, eu não perderia essa oportunidade, que a probabilidade está muito grande de ir até o próximo ponto."* O T2B da abertura vive de **probabilidade alta**, aceitando payoff apenas razoável quando a força é indiscutível.

---

## 6. Gestão Determinística (Fase 1)

A SM5 opera na Fase 1 (determinística): as entradas, o médio e o stop são calculados **antes** do gatilho. O **médio projetado** é a âncora [FONTE R05 §6.1].

**Versão Padrão (lote no fechamento):**
- Entra com o lote-base na **abertura da Barra 2** (ou na precoce validada). *"Sendo um T2B daqueles, sim, dá para entrar com um lote um pouco maior no fechamento… depende muito do range, não estou tomando muito risco."* [FONTE Aula 18].

**Variação: Divisão de Lotes (geometria do método) [FONTE R11 / R05]:**
1. **Entrada 1 (Precoce / Close):** fechamento da Barra 1 — lote menor.
2. **Entrada 2 (Meio do caminho):** entre o close e a meia-barra/VWAP.
3. **Entrada 3 (Última fronteira / 50%):** na região dos 50% — **a mais pesada** (traz o médio). Pesos citados: **30/20/50** (R11) e **25/25/50** (R05).
- **Entrada por proteção, não pelo "50% exato" [FONTE R11]:** *"os 50% é pra dar uma ideia; o que a gente busca é proteção, é armadura."*
- **Barra que devolve no fim → deslocar toda a estrutura para baixo** (não entra no close) [FONTE R11].

**Variação para Clássica dentro do T2B [FONTE Aula 13]:** quando o gap é a favor e o 1º candle vem forte e continua, pode-se **emendar uma Clássica** para o mesmo lado (duas operações em uma, cada uma com seu risco calculado).

**Realização com muito lote [FONTE Aula 13]:** *"às vezes não dá tempo de puxar tudo"* — prioriza-se realizar **os lotes maiores** primeiro.

---

## 7. Payoff e Perfil de Risco

O T2B equilibra os **três pilares**: risco, retorno e **probabilidade**. Na abertura, a **probabilidade é o pilar forte** — *"a probabilidade desse trade ir é muito grande"* — e sustenta a operação mesmo quando o payoff não é o unicórnio [FONTE Aula 16].

- **Stop:** curto, confinado à meia-barra/VWAP da Barra 1 (encurtável por PR).
- **Take Profit:** o próximo ponto de referência; a favor do gap com força, alongável.
- **Medição do "pior dos casos" [FONTE Aula 16]:** o João mede a entrada **na abertura** como pior cenário (exemplo: stop ~120–130 pts abaixo da VWAP, alvos ~209–338 pts).
- **Comissão derruba o payoff real [FONTE R08]:** um 2:1 nominal vira ~1,6–1,7:1 líquido no mês — contar sempre a comissão.
- **Fronteira da megabarra [FONTE R05]:** barra gigante já perto do alvo → payoff apertado, entrada atrasada; *"fácil de identificar, difícil de operar."*
- **Fechar o dia cedo [FONTE Aula 13]:** o T2B permite encerrar o dia em 10–15 min — mas isso não deve virar pressão para forçar trade.

---

## 8. Filtros de Veto (Quando NÃO Operar)

O robô **cancela** a operação se qualquer condição for verdadeira:

1. **Barra vazia (sem volume) [FONTE Aula 13]:** a principal origem de stop no setup.
2. **Payoff ruim / alvo colado [FONTE Aula 13]:** range curto demais até o próximo ponto → *"eu não sei se eu faria, o payoff não está legal."*
3. **Candle 3 que "ferra" o candle 2 [FONTE Aula 13]:** o 3º candle devolve e ganha metade do 2º sem ponto de proteção atrás → sair com o lucro que houver.
4. **2ª barra presa no rabo da 1ª [FONTE R10]:** *"a segunda barra ficou praticamente toda no rabo da primeira… não tem nada pra fazer ali"*; só valeria se **rompesse a mínima** da 1ª barra.
5. **Espinha de peixe [FONTE Aula 07]:** 1ª e 2ª barra grandes com **rabos opostos** (uma deixa rabo pra cima, a outra pra baixo) = mercado curto e complicado → não operar.
6. **Megabarra [FONTE R05]:** barra que já nasce exagerada, deixando o stop de meia-barra enorme e o payoff ruim.
7. **Início do dia "cavolando os dois lados" [FONTE Aula 13]:** com pouca informação, exigir assimetria/volume claros para não virar refém.
8. **Janelas de horário [FONTE Aula 04]:** não atravessar posicionado as aberturas importantes (à vista B3 ~10h; americano ~10h30).
9. **Veto do índice brasileiro [FONTE R10]:** barra bonita do americano às 10h30 **não** dá confiança automática no WIN; a correlação WIN×S&P se perdeu — exige confirmação de contexto.

---

## 9. Matriz de Variações (As Instâncias da SM5)

Conforme a Especificação Técnica do Bloco 1 e o arquivo de contagem de variações, o escopo programável é **2 perfis × 2 ativos = 4 instâncias** [FONTE Especificação Técnica / _contagem_variacoes].

### Manobras herdadas do método (gestão)
- **Precoce [FONTE R05/R10]:** entrada no último minuto da Barra 1, só se já for boa barra de força. Nunca na 2ª barra.
- **Divisão de lotes [FONTE R11/R05]:** 30/20/50 (ou 25/25/50), última fronteira mais pesada.
- **Emenda para Clássica [FONTE Aula 13]:** a favor do gap com força, encadeia uma Clássica no mesmo sentido.

### As 4 Instâncias Algorítmicas
1. **5.1 — Segunda Barra Pura [WIN]** (C3+M0+F0): Barra 1 09h00–09h05, Barra 2 09h05–09h10; entra a favor da 1ª barra de força após o fechamento dela.
2. **5.2 — Segunda Barra Pura [WDO]:** idêntico ao 5.1, aplicado ao Dólar.
3. **5.3 — Segunda Barra + Gap Macro M1 [WIN]** (C3+M1+F0): o sentido da Barra 1 deve concordar com o **gap do EWZ** no pré-mercado.
4. **5.4 — Segunda Barra + Gap Macro M1 [WDO]:** o sentido da Barra 1 deve concordar com o gap projetado por **DXY / 6L** overnight.

> **Descarte explícito:** a **reversão de abertura pura** foi atribuída à SM5 (T2B) e retirada da SM4 (Pedala) para não haver duplicação de escopo [FONTE _contagem_variacoes].

---

## 10. Interface com o Cérebro (Conexão com o Robô-Mãe)

### 10.1. Regime Ideal (Matriz de Decisão)
| Regime | Condição para LIGAR a SM5 | Condição para DESLIGAR a SM5 |
| :--- | :--- | :--- |
| **Macro (Hanna)** | Gap coerente (EWZ/DXY) apontando direção na abertura. | Notícia relevante no horário da abertura; gap ambíguo. |
| **Gráfico (Brooks)** | 1ª barra grande, assimétrica e com volume; 2ª barra livre (não presa no rabo). | Espinha de peixe; 2ª barra presa no rabo; megabarra colada no alvo. |
| **Fluxo (Hanna)** | Volume bom enchendo a 1ª barra na abertura. | Barra vazia; início "cavolando os dois lados". |

### 10.2. Parâmetros Moduláveis
O Cérebro pode alterar em tempo real:
- **Tamanho do Lote no close:** maior "se for um T2B daqueles" (range e força claros); menor em dúvida.
- **Ativação da Divisão de Lotes:** ligar 30/20/50 quando houver espaço para o preço testar a meia-barra.
- **Referência de Stop:** alternar entre meia-barra, VWAP e PR de proteção conforme o mais curto coerente.
- **Filtro de Gap (5.3/5.4):** exigir concordância com EWZ/DXY para elevar a probabilidade.

### 10.3. Contrato de Estado
- `IDLE`: aguardando o fechamento da Barra 1.
- `ARMED`: Barra 1 validada (grande + volume + assimetria); aguardando abertura da Barra 2 / precoce.
- `POSITIONED`: posição iniciada (informa Risco Atual e Lucro Aberto).
- `ABORTED`: veto acionado (barra vazia, espinha de peixe, 2ª presa no rabo, payoff ruim, megabarra, janela de horário).
- `FINISHED`: trade encerrado (Gain, Loss ou zero a zero).

---

## 11. Quadro de Parâmetros Etiquetados

| Parâmetro | Valor | Tipo de Etiqueta | Origem/Justificativa |
| :--- | :--- | :--- | :--- |
| Timeframe operacional | 5 minutos (com leitura 15min no bônus) | `[FONTE]` | Aula 13 |
| Janela | 1ª e 2ª barra do dia (abertura) | `[FONTE]` | Aula 13, R05 |
| Regra 1 | Barra 1 grande | `[FONTE]` | Aula 13 (slide) |
| Regra 2 | Volume bom | `[FONTE]` | Aula 13 (slide) |
| Regra 3 | Esperar fechamento da 1ª barra | `[FONTE]` | Aula 13 (slide) |
| Regra 4 | Não precisa barra cheia (sombra vale) | `[FONTE]` | Aula 13 (slide) |
| Regra 5 | Contra o gap → 1º alvo mais próximo | `[FONTE]` | Aula 13 (slide) |
| Bônus | Barra de definição → direção nos 15min | `[FONTE]` | Aula 13 |
| Stop base | ~50% da Barra 1 / VWAP | `[FONTE]` | Aula 13 |
| Gap no cálculo dos 50% | Medir com e sem gap | `[FONTE]` | Aula 13 |
| Alvo padrão | Próximo ponto de referência (5min) | `[FONTE]` | Aula 13 |
| Entrada no close com lote maior | "Se for um T2B daqueles" | `[FONTE]` | Aula 18 |
| Divisão de lotes | 30/20/50 (ou 25/25/50) | `[FONTE]` | R11, R05 |
| Regra do alvo | Rompe e segue OU volta e sai no zero | `[FONTE]` | R05 |
| Veto barra vazia | Sem volume não opera | `[FONTE]` | Aula 13 |
| Veto 2ª barra presa no rabo | Só se romper a mínima da 1ª | `[FONTE]` | R10 |
| Veto espinha de peixe | Rabos opostos 1ª/2ª barra | `[FONTE]` | Aula 07 |
| Veto janelas de horário | ~10h (B3) / ~10h30 (EUA) | `[FONTE]` | Aula 04 |
| Veto índice BR | Correlação WIN×S&P perdida | `[FONTE]` | R10 |
| Tamanho mínimo da Barra 1 | "350/400 pts" (estrangeiro 2021-22) | `[PROPOSTA A CALIBRAR]` | Aula 13 (o mestre diz que muda) |
| Volume mínimo da Barra 1 | > R$4 bi (2021-22) | `[PROPOSTA A CALIBRAR]` | Aula 13 (recusou fixar) |
| Assimetria da Barra 1 | corpo > 70% / ≥150% da maior das 5 | `[PROPOSTA A CALIBRAR]` | Especificação Técnica |
| R:R do alvo | 1.5:1 (chute de especificação) | `[PROPOSTA A CALIBRAR]` | Especificação Técnica |
| Filtro de gap macro (5.3/5.4) | EWZ (WIN) / DXY-6L (WDO) | `[PROPOSTA A CALIBRAR]` | Especificação Técnica |

---

## 12. Gabarito Visual de Calibração (imagens reais embutidas)

O cérebro do robô deve ser calibrado contra as imagens reais onde o autor do método desenha e opera o setup. As provas abaixo estão **fisicamente embutidas** nesta apostila.

> **Nota honesta de acervo:** a aula 13 (dedicada) só entregou nos frames extraídos **o slide de regras** — os gráficos de exemplo que o João comenta na narração não foram capturados. Por isso a prova normativa é o slide da aula 13, e a prova empírica (barra de abertura, boleta, lote, contexto BR, megabarra) veio das reuniões R02, R05, R10, R11 e R13.

---

### Imagem 1: O Slide Oficial das Regras do T2B (Gabarito-Mestre normativo)
**Fonte:** Aula 13 (~14min) | **Origem:** `modulo1_visual/aula13_trade_segunda_barra`

![Slide oficial das 5 regras do T2B](img_sm5/sm5_01_slide_regras.jpg)

**O que o cérebro deve calibrar aqui:** as 5 regras formais — barra grande, volume bom, esperar o fechamento da 1ª barra, não precisa ser cheia, e contra o gap o 1º alvo é mais próximo. [FONTE Aula 13]

---

### Imagem 2: Gatilho + Divisão de Lotes na Barra de Abertura
**Fonte:** Reunião R11 (62min) | **Ativo:** US30.cash M5 (Dow Jones)

![Gatilho e divisão de lotes](img_sm5/sm5_02_gatilho_lotes.jpg)

**O que o cérebro deve calibrar aqui:** a barra de abertura violenta como gatilho e a geometria de lotes (última entrada mais pesada, que traz o médio), com stop/alvo projetados. [FONTE R11]

---

### Imagem 3: Barra Grande "na Cara do Ponto"
**Fonte:** Reunião R13 (P08 — 41min) | **Ativo:** US100p / US30p M5

![Barra grande na cara do ponto](img_sm5/sm5_03_barra_na_cara_ponto.jpg)

**O que o cérebro deve calibrar aqui:** quando a barra chega esticada "na cara do ponto", o range restante encolhe e o payoff pode vetar a entrada; a leitura de "quanto sobra" faz parte do gatilho. [FONTE Aula 13]

---

### Imagem 4: Operação de Abertura com Boleta e Payoff 2×1
**Fonte:** Reunião R02 (59min) | **Ativo:** NAS100 M5 | Plataforma: MetaTrader

![Operação de abertura com boleta e payoff 2x1](img_sm5/sm5_04_abertura_2x1_boleta.jpg)

**O que o cérebro deve calibrar aqui:** o T2B exige **conta de risco/retorno** (a boleta mede se o alvo paga o risco); o log inferior traz parâmetros numéricos do robô a confirmar em backtest. [FONTE Aula 16 / R02]

---

### Imagem 5: Contexto de Abertura no Índice Brasileiro (9h)
**Fonte:** Reunião R13 (P10) | **Ativo:** WINV25 5Min

![Contexto do índice brasileiro na abertura das 9h](img_sm5/sm5_05_indice_br_abertura.jpg)

**O que o cérebro deve calibrar aqui:** o T2B é da janela de abertura, aqui no relógio do índice BR (abre 9h); a leitura da 2ª barra respeita a formação da informação inicial do WIN, que nem sempre replica o americano. [FONTE R05 / R10]

---

### Imagem 6: Barra de Força Vendedora (lado short do T2B)
**Fonte:** Reunião R10 (28min) | **Ativo:** US30p M5

![Barra de força vendedora](img_sm5/sm5_06_barra_vendedora.jpg)

**O que o cérebro deve calibrar aqui:** o T2B também opera na venda — 1ª barra vendedora, extensa e decisiva legitima o short, com entrada no fechamento e stop curto na VWAP/meia-barra. [FONTE Aula 13]

---

### Imagem 7: Megabarra — a fronteira da "barra grande útil"
**Fonte:** Reunião R05 (88min) | **Ativo:** GBPUSD M5

![Megabarra 271](img_sm5/sm5_07_megabarra_271.jpg)

**O que o cérebro deve calibrar aqui:** existe fronteira entre barra grande útil e megabarra ruim; a barra que já nasce exagerada estica o stop de meia-barra, piora o payoff e empurra para entrada atrasada. [FONTE R05 / Aula 13]

---

👉 **Folha de prova visual standalone:** [ABRIR GABARITO VISUAL DA SM5](GABARITO_VISUAL_SM5.md)
👉 **Dossiê de evidências rastreável:** [ABRIR DOSSIÊ DE EVIDÊNCIAS DA SM5](DOSSIE_EVIDENCIAS_SM5.md)
