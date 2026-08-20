# Destilação — O Modelo Mental Macro de André Hanna

> **O que é este documento:** a forma de pensar de André Hanna (canal @andrehannafarath) destilada a partir das transcrições dos vídeos macro/microestrutura do canal. Foco no **Pilar 4 do Projeto MONEY** (o preço reflete expectativa macroeconômica — "a maré por trás do tijolo").
>
> **Por que André Hanna importa para nós:** ele é o elo que faltava entre o **macro** (o "porquê" do preço, que o Fernando acredita) e a **microestrutura/fluxo** (o "como" o preço se forma). Brooks e Aranha ensinam a ler o gráfico (o tijolo). João tem o estilo próprio de execução. Hanna ensina a **modelar o porquê** de o preço se mover, e — crucialmente — a saber **quando o macro manda e quando não manda**.
>
> _Fonte: transcrições locais em `transcricoes_txt/`. Vídeos-núcleo: DI×Dólar (YO_h4gc3CGc), DI puxa dólar ou o contrário (uLsVLNmgOyw), Selic×Índice×Dólar×DI (6s7YJvyQUJ8), opções e preço (II06V5N3Qiw), ETF puxando mini-índice (w5yMofAi97U), pré-mercado internacional (j5sh-kVH6hU), dólar atípico pré-Payroll (HcDYnZDk-ug), notícia boa e mercado cai (xOX9OOE-1wU), Trump derruba o mercado / dias sem notícia (pDgdFU0UiV8)._

---

## SÍNTESE EM UMA FRASE

> **O preço é a expectativa média dos players sobre o futuro, dentro de um horizonte relevante; o que move o preço não é a notícia, é a *surpresa* da notícia contra o que já estava precificado — e cada ativo tem um "kit" de variáveis correlacionadas que *contribuem* (não determinam) para a formação do seu preço.**

Isso valida e refina o Pilar 4 do Fernando: o macro é a maré, mas a maré não age pelo nível absoluto e sim pela **variação marginal contra a expectativa**.

---

## OS 7 PRINCÍPIOS DO MODELO MENTAL DE HANNA

### Princípio 1 — Preço = expectativa descontada; o que move é a SURPRESA, não a notícia
O mercado já tem embutido no preço aquilo que a média dos players espera para um horizonte relevante. Uma notícia "boa" só faz o preço subir se vier **melhor do que o mercado já esperava**. Por isso "notícia boa + mercado cai" é comum: o resultado veio bom, mas **pior que o esperado** (ex.: lucro de R$20bi quando o consenso era R$21bi). 

Implicação para nós: um robô macro **não pode reagir ao valor absoluto** de um indicador. Tem de reagir à **surpresa = (realizado − esperado)**. Sem o "esperado" (consenso), o dado bruto é inútil.

### Princípio 2 — A dispersão do consenso importa tanto quanto o consenso
Não basta saber que o mercado espera "21bi". Importa se os analistas estão **homogêneos** (todos perto de 21) ou **dispersos** (uns em 15, outros em 30). Mercado homogêneo surpreendido = movimento violento; mercado disperso = reação mais morna. 

Implicação: a intensidade esperada da reação a um evento depende do **grau de consenso**, não só do número.

### Princípio 3 — Cada ativo tem um "KIT" de variáveis correlacionadas (portas de entrada de fluxo)
Cada ativo brasileiro é formado por um conjunto de outros ativos que **contribuem** (não determinam) para seu preço:
- **WDO (dólar):** DXY (dólar contra cesta desenvolvida), diferencial de juros (DI local × juros externo), commodities (termos de troca), cesta de moedas emergentes, risk-on/risk-off visível nas bolsas, e o **6L na CME/Globex** (o próprio real/dólar negociado lá fora, quase 24h — dá o "cheiro" da abertura).
- **WIN (índice):** EWZ no pré-mercado lá fora (proxy do índice), bolsas internacionais, e o **"porta de entrada" via ETF BOVA11** (fluxo entrando no ETF arrasta o mini-índice por arbitragem).
- **Ações:** o ativo equivalente lá fora (Petro → petróleo + petrolíferas internacionais; Vale → minério + mineradoras), mais a cadeia de opções por arbitragem (HFT mantém os strikes alinhados).

Implicação: o "contexto macro" do Pilar 4 é **operacionalizável** como um painel do "kit" de cada ativo. É a resposta concreta ao "como rastrear o macro" que ficou em aberto na conversa-marco.

### Princípio 4 — Macro define a ABERTURA; o intraday é o caminho da variação marginal (NÃO use pré-mercado como viés fixo)
O erro raso que Hanna combate: "lá fora DXY subindo → dólar vai subir aqui o dia todo". Errado. O pré-mercado/kit explica **o gap de abertura**; mas o **passeio dentro do dia** é guiado pela **variação marginal** dessas variáveis *após* a abertura e por novos choques. Usar o viés overnight como direção fixa do dia é perigoso.

Implicação (importantíssima para o Pilar 4): o macro **contextualiza a abertura e o regime**, mas não dá direção mecânica para o dia inteiro. O robô macro deve trabalhar com **a variação das variáveis em tempo real**, não com um viés estático.

### Princípio 5 — A relação entre variáveis NÃO é fixa: depende do REGIME (inflação) e do POSICIONAMENTO ESTRUTURAL dos fundos
A correlação DI×Dólar×Bolsa **inverte conforme o cenário**:
- **Cenário "inflação é o problema" (acima da meta):** alta de juros é vista como remédio insuficiente/atraso → pode vir com dólar subindo e bolsa caindo (juros sobe + real enfraquece).
- **Cenário "inflação sob controle / desinflação":** queda de juros → portfólio estrutural dos fundos é **comprado em bolsa + comprado em câmbio (hedge) + vendido em DI**. No ciclo de alta de juros, a posição estrutural vira **comprada em juros**, e a polaridade do câmbio se inverte.

Quem puxa quem (DI × dólar) também depende do regime: o impacto do DI no dólar pela fórmula de preço teórico (spot elevado ao diferencial de juros local/externo) é **marginal**; o que realmente move o spot é o **fluxo e o cenário**, não a aritmética do preço teórico.

Implicação: **não existe correlação fixa para programar**. O robô precisa saber **em que regime macro estamos** (inflação sob controle vs descontrolada; ciclo de alta vs queda de juros) para saber **qual é a polaridade vigente** das correlações. Isto é o coração do "ler a maré".

### Princípio 6 — Sequência diagnóstica quando o preço se move "sem motivo" (macro → fluxo → player)
O processo real de Hanna quando vê um movimento atípico:
1. **Há respaldo macro?** As variáveis do "kit"/preço-justo justificam o movimento? (no caso do dólar pré-Payroll: havia *um pouco* de risco local — DI longo subindo, curva inclinando — mas **não o suficiente** para explicar a porrada).
2. Se não há respaldo macro suficiente → **é fluxo idiossincrático**. Vai para a microestrutura.
3. **Tem algoritmo ligado?** (mais comum no índice; raro no dólar).
4. **Análise de player:** quem está fazendo o preço? (no caso, um cliente via UBS com **~40% de participação** no mini-dólar — atípico — comprando majoritariamente de forma **passiva**, o que explica preço subindo mesmo com agressão líquida de venda).

Implicação: a leitura de contexto do nosso sistema deve ser **em camadas**, exatamente como o Fernando intuiu (ler contexto e adaptar): primeiro macro/preço-justo, e só quando o macro não explica, descer para fluxo/player. Isso é o oposto do "robô de regrinha".

### Princípio 7 — Posição técnica e mecanismos não-fundamentais também fazem preço
Além do macro, o preço pode se mover por razões **técnicas/estruturais**, não fundamentais:
- **Posição técnica:** cada grupo (fundos, estrangeiros, PF) tem um limite histórico de exposição comprada/vendida. Quando um grupo-chave bate seu extremo histórico, mesmo notícia boa não o faz comprar mais → o mercado vira ("chacoalha a roseira e desarma a posição").
- **Opções (gamma/defesa de strike):** market makers fazendo delta-hedge amortecem (long gamma) ou amplificam (short gamma) a volatilidade; players grandes podem **gastar lote para acionar/defender um strike** (especialmente opções com barreira/nocaute); eventos de stop em posições vendidas (ex.: empresas vendidas em call de dólar) geram movimentos violentos.

Implicação: nem todo movimento tem causa macro ou fundamental. O sistema precisa reconhecer que **posicionamento e opções** são "portas de entrada" de fluxo que distorcem o preço fora da lógica macro.

---

## COMO ISSO RESPONDE AO QUE FICOU EM ABERTO NA CONVERSA-MARCO

Na conversa-marco, o Pilar 4 terminou com a pergunta: **"COMO rastrear o contexto macro em tempo real?"** — deixada em aberto. O modelo de Hanna entrega um caminho concreto:

| Em aberto na conversa-marco | O que Hanna oferece |
|---|---|
| Como rastrear o macro em tempo real | Painel do **"kit" de cada ativo** (DXY, 6L, diferencial DI×juros externo, commodities, EWZ/BOVA11, moedas emergentes) monitorado pela **variação marginal**, não pelo nível |
| Como saber se uma notícia é boa/ruim | **Surpresa = realizado − esperado** (com a dispersão do consenso), não o valor absoluto |
| Como o macro modula a operação | Define **regime** (inflação sob controle vs não; ciclo de juros) → define a **polaridade das correlações** → modula direção/agressividade do robô |
| Por que não basta o price action | Macro define abertura e regime; price action/fluxo define o caminho; **camadas** (macro → fluxo → player) |

---

## CONEXÃO COM OS OUTROS "CÉREBROS" DO PROJETO

- **vs Brooks/Aranha (price action):** Brooks/Aranha descrevem o **tijolo** (como o preço se move barra a barra). Hanna explica **por que a força existe** (a maré) e **quando a microestrutura diverge do macro**. São complementares: Hanna dá o contexto; Brooks/Aranha dão o gatilho.
- **vs João (Man Strategy):** João tem operacional próprio de execução intraday; Hanna não dá "setup de entrada", ele mesmo diz que isso "não é pro seu gatilho, é pra entender o contexto". → Hanna alimenta a **camada de contexto** que decide *se* e *com que agressividade* os setups do João/Aranha devem operar.
- **vs Pilar 2 (divórcio critério/estado humano):** o modelo de Hanna é puramente analítico/sistemático — ideal para virar **camada de contexto programável**, sem emoção.

---

## PONTOS PARA APROFUNDAR COM O FERNANDO (próxima conversa)

1. O Fernando concorda que o macro age por **surpresa/variação marginal** (não por nível absoluto)? Isso muda como pensaríamos o robô macro.
2. Faz sentido construir um **"painel de kit"** por ativo (WIN e WDO) como primeira materialização do Pilar 4?
3. A **sequência em camadas** (macro → fluxo → player) é a forma certa de implementar o "ler contexto e adaptar" que o Fernando quer como diferencial?
4. Concordância sobre **regimes** (inflação/ciclo de juros) determinando a polaridade das correlações — quem define/atualiza o regime vigente?

---

_Documento vivo. Será expandido conforme mais vídeos do canal forem transcritos (download em andamento). Próxima expansão: microestrutura/fluxo (agressão, player, HFT, algoritmos low-frequency) e gestão/psicologia, que aparecem fortes no canal._
