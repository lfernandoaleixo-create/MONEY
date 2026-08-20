# Destilação do André Hanna — Fluxo, Microestrutura e Gestão/Psicologia

> Documento-irmão de `DESTILACAO_ANDRE_HANNA_MACRO.md`. Enquanto o documento macro tratava da **maré** (Pilar 4 — o preço reflete a expectativa macro), este documento desce para o **tijolo**: como o André lê o fluxo de ordens, a microestrutura do mini índice e como ele organiza gestão de risco e emocional em cima disso.
>
> **Fonte:** 32 transcrições completas do canal André Hanna (~134 mil palavras de conteúdo limpo, sem cabeçalhos). Esta destilação será expandida conforme o restante dos 227 vídeos for transcrito.
>
> **Quem é o André Hanna nesta camada:** ex-sócio da Scalper, criador do plugin Tape Reading da Nelógica (~10–11 anos atrás), ex-funcionário de mesa/corretora. Hoje opera mini índice na mão (discricionário), com forte base de microestrutura e macrofinanças. É a referência do projeto MONEY para **leitura de fluxo real no mercado pós-HFT**.

---

## Tese central (uma frase)

> No mercado de hoje, **nenhum indicador isolado conta a história inteira** — saldo, agressão e passivo se contradizem de propósito; o que dá direção não é escolher um deles, mas ter **clareza da oportunidade que você quer tirar do mercado** e deixar a microestrutura confirmar ou negar essa hipótese.

---

# PARTE I — FLUXO E MICROESTRUTURA

## Princípio 1 — Os três indicadores se contradizem: saldo ≠ agressão ≠ passivo

O André é categórico: **saldo, agressão líquida e passivo líquido, olhados isoladamente, dão sinais completamente contraditórios na maior parte das vezes.** São três métricas para cada uma de dezenas de corretoras, com dezenas/centenas de clientes dentro de cada uma. Querer "escolher o melhor indicador" é o erro.

Caso concreto que ele dissecou (queda do mini índice, 10h52→11h19, ~2.000 pontos):

| Lente | O que aparece | O que esconde |
|---|---|---|
| **Saldo** (compra − venda) | Uma única corretora "vendeu" ~33 mil contratos; parece o único grande vendedor | Esconde corretoras que estavam compradas e viraram vendedoras |
| **Agressão líquida** (agressão de compra − agressão de venda) | Soma de >100 mil contratos vendidos; várias corretoras invisíveis no saldo aparecem como grandes agressoras | Uma corretora que parecia compradora no saldo, na verdade causou ~55 mil contratos de lote agredido |
| **Passivo líquido** | Não houve venda passiva significativa → o mercado caiu **com agressão de fato**, não com vendedor passivo | — |

**Lição operacional:** o saldo "esconde" o que a agressão revela. Quem só olha saldo vê uma história; quem só olha agressão vê outra (e, em geral, **só vê HFT**). A leitura correta é cruzar as três lentes conforme a oportunidade exige.

## Princípio 2 — A oportunidade edita a ferramenta, não o contrário

A frase que organiza tudo: *"Você não pode partir de um setup. Você até pode setupizar depois, mas tem que entender a oportunidade que você quer pegar, e aí usar indicadores, telas ou ferramental para pegar aquela oportunidade."*

- Se você quer pegar **player institucional grande executando ordem grande** (algoritmo low-frequency), a tela de evolução do tempo "padrãozão" não pega — precisa de tela de **análise de player** (ou o aprofundamento que ele desenvolve fora da Nelógica).
- Se você quer entender a **onda do HFT**, precisa olhar **agressão pura** (e o descasamento entre agressão e passivo), nunca o saldo.
- Se você quer **giro/scalp**, precisa de uma tela que mostre a **escora** (lote passivo numérico) e a **desaceleração do ritmo de agressão**.

> A ferramenta é consequência da pergunta. Ficar "pingando" entre saldo/agressão/passivo achando que uma delas resolve é o caminho do fracasso.

## Princípio 3 — Algoritmo Low-Frequency vs HFT: dois mundos diferentes

**Algoritmo Low-Frequency (LF)** = institucional/gringo executando ordem grande fatiada ao longo do tempo. Pode ser:
- 100% agressivo;
- híbrido (agressivo + passivo);
- agressivo → vira passivo → volta a ser agressivo.

Um caso extremo é o **TWAP/2up**: compra/venda de **quantidades fixas em tempos fixos** → vira uma **reta** no gráfico de saldo acumulado ao longo do tempo. Mas "ligar um 2up perfeito com um só player operando por aquela corretora é raro — os planetas têm que se alinhar". Normalmente está confuso, misturado com pessoa física e outros players.

**HFT (High-Frequency)** = o André é honesto: *"Eu não consigo operar em cima de HFT."* Ele só usa o HFT para **não ser atropelado** — enxergar o "trem" vindo contra a sua intenção e esperar ele **desacelerar** antes de entrar. Não tenta modelar a continuidade do HFT porque *"entendo o que ele faz, mas não tenho pistas da continuidade do que ele vai fazer."*

- Para ler HFT: **agressão pura** dá o tamanho exato da onda. O saldo **não presta** para HFT.
- O sinal de HFT está no **descasamento temporal entre o agressivo e o passivo**.
- A maioria das corretoras com muito HFT também tem pessoa física → é multiplayer, impossível segregar. Só uma ou duas corretoras são "puramente HFT" e dão métrica melhor.

## Princípio 4 — Agressão nem sempre move o mercado: a era da absorção

Houve uma **mudança estrutural**. No passado (mercado com muito lote em cada nível de preço), valia a regra: *"sem agressão o mercado não anda"* — para subir, alguém tem que tomar/agredir a liquidez, corroendo a venda, abrindo espaço para o próximo nível. O André ensinou isso para muita gente.

Hoje, com mercado **mais volátil, com menos lote em cada nível**, onde a maior parte dos lotes na tela são de **market makers e HFTs (lotes "mentirosos", não liquidez real)**, essa verdade absoluta deixou de ser sempre verdadeira. Em micromomentos:

> Vem agressão de venda, agressão de venda, agressão de venda — **e o mercado não cai**. Depois dispara 150–200 pontos. O que importava não era a agressão, era o **lote passivo sendo absorvido**.

A absorção pode ser: iceberg da bolsa, iceberg automatizado, reposição manual de lote, ou nada disso. O ponto é: **naquele momento o passivo ganha da agressão e é ele que explica o movimento.**

## Princípio 5 — Trocação de lote: nem tudo é briga

"Trocação de lote" = quando começa a rodar muito mais lote do que o normal no mesmo nível de preço (ou faixa). O instinto é chamar de "briga entre dois players". **Erro perigoso.** Pode ser:

1. Dois institucionais/fundos disputando intraday (era comum no dólar 10–15 anos atrás; hoje raro);
2. **Algoritmo executor de um lado vs HFT do outro** — o HFT entra, empurra o preço, e você acha que "alguém ganhou a briga" quando não era briga nenhuma;
3. Alguém grande comprando + um **broker** que precisava vender e finalmente achou contraparte (usa a liquidez disponível, não está apostando intraday).

> *"Não dá para associar tudo a briga de intraday."* Na maior parte das vezes **não dá para saber** quem ganhou. Generalizar que "sempre há um ganhador identificável" é receita de prejuízo.

**Onde** a trocação acontece importa tanto quanto **o quê**: no suporte/resistência (cuidado com a armadilha de misturar price action com fluxo) ou no meio do caminho.

## Princípio 6 — Zonas de aceitação vs zonas de rejeição

Conceito que o André herdou de "um cara que respeita muito": **é difícil vender quando o mercado está aceitando o preço.**

- **Aceitação:** o mercado vai do 1 ao 9, e no 9 fica confortável, troca muito lote no 9. → NÃO é hora de vender no 9 (você estaria apostando em quem ganha a briga).
- **Rejeição:** o mercado bate no 9 e **volta muito rápido** para o meio (6, 5). → AQUI sim faz sentido vender, porque o mercado **exagerou** no curto prazo e está rejeitando aquele preço.

A referência mental de "exagero": **quantos lotes de agressão o mercado gastou para andar quantos pontos** (X lotes para X pontos). Banco de dados mental construído de tanto olhar o mercado. O cálculo de "preço justo" do André é mais médio/longo que o do HFT, mas dá para perceber o exagero.

## Princípio 7 — Sinal vs Ruído mudou de definição

No passado (trade de fila / dentro do spread):
- **Ruído** = qualquer agressão de HFT, pessoa física, market maker, arbitrador.
- **Sinal** = agressões que pareciam institucionais (maiores, pelo modus operandi, pelo tamanho, pela corretora).

Hoje a definição **mudou por completo**:
- O HFT tomou tamanho;
- A pessoa física, irrelevante no passado, hoje **faz preço** no índice;
- Surgiu o **RLP** (corretora carrega estoque, se importa com o movimento dentro de uma faixa) — uma rivalidade gigante com o varejo que "quase ninguém no Brasil enxerga numericamente".

> Conclusão dura do André: hoje **você não tira o sinal só da tela**, como dava no passado. Hoje **você precisa de uma hipótese prévia** — o fluxo confirma ou nega a hipótese, mas não a gera sozinho.

## O trade que morreu: "trade de fila" (registro histórico, não operacional)

O André conta em detalhe o **trade de fila** (ida/volta) que o sustentou quando virou autônomo: esperar a fila de um nível de preço (ex.: 755 lotes) ser consumida até sobrar pouco (~50), então tomar o saldo final e já se pendurar bem posicionado no próximo nível. Reduzia drasticamente o risco de exposição.

**Morreu com os HFTs:** hoje não há mais "fim de fila" legível — quando vão agredir, vem tudo de uma vez; você já vê o próximo nível de preço sem conseguir esperar o fim da fila. Quem pega isso é o HFT. Migrou de **nível de preço** para **faixa**. Fica como **memória e contexto** (Pilar do projeto: cada detalhe importa, mesmo que não vire código).

---

# PARTE II — GESTÃO DE RISCO E PSICOLOGIA

## Princípio 8 — Trade manual ≠ trade quant: o payoff é consequência, não meta

A divisão mais importante de toda a destilação:

| | **Quant / automatizado** | **Manual / discricionário (o André)** |
|---|---|---|
| Nº de estratégias | Dezenas, cobrindo vários ativos | Poucas (humanamente impossível acompanhar dezenas) |
| Risco-retorno | Pode ser **otimizado separado** da estratégia (testa modelos de risco independentes) | É **consequência**, não meta rígida |
| % de acerto | Pode jogar ligeiramente **abaixo de 50%** e ganhar no risco-retorno diluído em muitos ativos | Precisa de **alta assertividade** para sustentar o emocional |
| Risco do método | **Overfitting** (lindo no backtest, péssimo na prática) | Sustentar o emocional execução após execução |

> *"É muito difícil sustentar na mão um jogo que você ganha 51/49, ganhando só porque faz dezenas e dezenas de vezes. Manter o equilíbrio emocional executando, executando, executando, com grau de acerto muito baixo — humanamente difícil."*

**Logo:** no trade manual, **o foco é a assertividade** (alto % de acerto mantém a confiança alta), e o risco-retorno é mandatório mas vira **ferramenta de análise ex-post**, não alvo ex-ante.

## Princípio 9 — Payoff ex-ante vs ex-post

A pergunta que abriu o vídeo: *"O trader deve mudar o payoff se a assertividade não está compensando o risco?"*

**No trade de front-running de algoritmo LF:**
- A **entrada** é clara/lógica (pegar no começo a ordem grande fatiada).
- A **saída NÃO é você que escolhe** — é o algoritmo: quando ele **desacelera, desliga ou entra outro na contraparte**.
- Por isso **não dá para travar "3 para 1" ex-ante**. Se a oportunidade ia dar 1.000 pontos e você travou em 350, perdeu o trade. Se desligou cedo e você saiu com 50 pontos, **você não fez nada de errado** — foi o que deu.
- O payoff real só aparece **ex-post**, na média de 10–20–30 execuções ao longo de um mês (ex.: um deu 30, outro 100, outro 500, outro 1.000, outro 380...). A média retroativa é boa, mas é **consequência**.

**Exceções que entregam payoff claro ex-ante:**
- **Trade de abertura (cash-and-carry):** discrepância entre o IBOV teórico em formação e o índice futuro já aberto. O CDI (~90 e poucos % do CDI) ancora a convergência. Se abre 400–500 pontos de ágio/deságio, o payoff é claro porque o custo de estar errado é baixo. Um ágio de 50 não paga — não entra.
- **Estruturas de opções** seguradas até o fim (trava de alta/baixa) — payoff claríssimo. Mas viver de "apostinha barata mirando o máximo" é como Mega-Sena: ex-ante parece 1:20, ex-post (11 erros para 1 acerto ao ano) não paga a conta.

> Síntese: *"O mercado não te dá o que você predefine. Ele te dá o que ele raramente tem de dinheiro disponível para ser tirado."*

## Princípio 10 — Conheça o CUSTO de cada estratégia

Cada trade tem um **custo característico** que precisa ser respeitado:
- Quanto, na média, ele custa (tamanho do stop necessário);
- Quanto o mercado pode ir contra a sua entrada **antes** de se desenvolver a favor, **sem que o trade esteja errado** (algoritmo ainda ligado);
- Você **não pode estopar curto** num trade cujo custo histórico é grande — seria ser tirado por um balanço normal que não muda nada da tese.

E o complemento (do Princípio 7): *"Quanto mais confirmação você exige de que a compra/venda vai ganhar, mais caro você paga e mais fácil você toma uma pernada contra de uma onda normal de HFT que não muda a direção do dia."* No scalping você opera **no escuro, com informação incompleta** — não existe "ver o V para crer".

## Princípio 11 — Fases ruins: a decisão mais difícil

Há **fases** (não momentos do dia) em que uma ideia de trade para de fazer sentido. No momento da gravação, o front-running de LF estava ruim — hipótese do André: **fuga estrangeira do Brasil** (CTAs lá fora, fluxo passivo de emerging markets cessou conjunturalmente). Não é estrutural, mas conjunturalmente os sinais de algoritmo LF pioraram.

A decisão: **continuar acreditando e executando numa fase ruim, ou parar?** É a lição mais difícil e pessoal. No trade de front-running é mais difícil decidir; em trades de payoff claro (abertura) é mais fácil — se o prêmio não compensa, não faz.

## Princípio 12 — IA e o varejo: faca e queijo para overfitting

(Da transcrição sobre IA no mercado — relevante para o projeto MONEY, que vai construir robôs.)

Cinco efeitos da IA no mercado, segundo o André: (1) melhora a **eficiência da precificação** (dados não estruturados para grandes players); (2) acelera **arbitragem** (mas o HFT já fez essa faxina); (3) **criação de ideia**; (4) melhora **execução de quem precisa** (institucional, não varejo — varejo não tem problema de execução); (5) **homogeneidade** entre os bons (mercados mais eficientes, menos volatilidade no curto, mais propensos a flash crashes).

A **grande limitação:** o mercado é **data-dependent** — movido a informação futura que ainda não aconteceu. A capacidade preditiva existe, mas o **horizonte é limitado**: muda uma variável e o preço justo é outro. A IA ajuda a **incorporar mais rápido** a informação quando ela chega, não a **antecipar** o que ainda não aconteceu.

> **Aviso direto e crítico para o projeto MONEY:** *"IA na mão de quem não entende de causa e efeito é faca e queijo para overfitting. Vai ser lindo no backtest e péssimo na prática."* A IA **não é boa geradora de ideia** — é boa **validadora e aceleradora de boas hipóteses**. Você ainda tem que ter a hipótese (relação de causa e efeito, o que faz preço). Cruzamento de médias otimizado no passado roda mal para frente porque **não tem causa e efeito**: explica o que aconteceu, não o que move o futuro.

---

## Como esta camada se conecta ao resto do projeto MONEY

- **Pilar 4 (maré × tijolo):** o documento macro deu a maré (expectativa macro precifica o ativo); este documento dá o tijolo (como a maré se manifesta no fluxo nível a nível). A "distância do preço em relação ao preço justo do modelo" é a ponte explícita que o André usa para **contextualizar** a leitura de fluxo.
- **Sequência diagnóstica do André:** macro → fluxo → player. Primeiro entende o driver macro; depois lê o fluxo (saldo/agressão/passivo conforme a oportunidade); depois identifica o tipo de player (LF, HFT, RLP, pessoa física).
- **Ponte com Al Brooks / Aranha:** Brooks lê o gráfico (price action puro, sem fluxo); Aranha lê o tape/order flow. O André faz a crítica honesta de que **unir price action e leitura de fluxo é difícil** porque a contagem de início/fim de movimento é diferente em cada escola. Isso é um **ponto de atenção** para o projeto: não assumir que as camadas se encaixam automaticamente.
- **Pilar 3 (honestidade radical):** o André é o trader mais honesto sobre os próprios limites — "não consigo operar HFT", "não sei avaliar quem ganha a briga", "não sei unir price action e fluxo". Esse é o tom que o projeto MONEY adota.

## Perguntas em aberto / expansão futura

1. Detalhar as "7–8 estratégias mapeadas de HFT" que o André menciona (provavelmente em outros vídeos ainda não transcritos).
2. Mapear a tela de "análise de player" e o "aprofundamento" que ele desenvolve fora da Nelógica.
3. Capturar os vídeos da série "conversa profunda" e "correção de rota" (frameworks de decisão e psicologia).
4. Aprofundar "absorção a preços piorados" (funciona em ações, às vezes índice) — ele promete vídeo dedicado.
5. Detalhar o "trade do pote da pessoa física" (operar contra o varejo em rompimentos).
6. Concluir a transcrição dos 227 vídeos para fechar a destilação completa.

---

*Documento gerado durante a madrugada de 17/06/2026 como parte do Projeto MONEY. Base: 32 transcrições do canal André Hanna. A ser expandido conforme novos vídeos forem transcritos.*
