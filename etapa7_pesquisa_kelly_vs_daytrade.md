# Etapa 7 — Pesquisa: Kelly Criterion vs Day Trade de Futuros

## O que o Cronograma Propõe
Etapa 7: "Alocação Inteligente (Kelly Criterion) — Substitui o lote fixo por sizing dinâmico (Kelly fracionário) baseado em PF e WR."
Critério de aceite: "Sharpe Ratio do portfólio aumenta vs alocação fixa. Nenhuma instância >30% do capital."

## O que o Fernando Propõe (Modelo Mental)
- Assumir um risco diário de perda como proporção do montante
- Retirar o lucro diário e formar uma poupança
- Quando confortável, aumentar a exposição diária
- Essência: "Day trade não é gestão de carteira"

## Pesquisa: Limitações do Kelly no Day Trade

### Fonte 1: QuantStart (quantstart.com)
- Kelly assume retornos NORMALMENTE DISTRIBUÍDOS (Gaussianos) — day trade tem fat tails
- Kelly assume MESMA média e desvio padrão no futuro — day trade muda de regime
- Kelly assume REINVESTIMENTO TOTAL dos lucros — Fernando quer RETIRAR lucros
- Kelly assume INDEPENDÊNCIA entre trades — nossos robôs podem ter correlação temporal
- Kelly sugere alavancagem de 5x+ em exemplos realistas — SUICÍDIO para day trade
- Prática: "Half-Kelly" ou "Quarter-Kelly" é o que traders usam (divide por 2 ou 4)
- Kelly deve ser visto como TETO MÁXIMO de alavancagem, não como meta

### Fonte 2: Reddit r/options (post viral)
4 razões para NÃO usar Kelly no varejo:
1. Kelly exige PROBABILIDADE CONHECIDA — no mercado é opaca
2. Kelly exige que NÃO haja outras regras — conflita com daily loss limit, 2% rule
3. Kelly é CAPITAL INTENSIVO — assume strings de perdas que drenam conta
4. Kelly só funciona NO PRESENTE — não pode ser backtestado (condições mudam)
- "The Stock Market is closer to a game of Slots than a game of Blackjack"
- Kelly funciona em jogos com probabilidades FIXAS e CONHECIDAS (blackjack com contagem)

### Fonte 3: Curso Man Strategy (João Homem)
- João usa Kelly como CONCEITO, não como fórmula exata
- Classifica em: probabilidade máxima (80-90%), razoável (60-70%), baixa (<50%)
- Dimensiona posição conforme classificação (mais lotes = mais confiança)
- Gestão patrimonial: "Com X de dinheiro → pode fazer Y → pode se expor a Z"
- Abordagem conservadora no início, evolui gradualmente

### Fonte 4: Pesquisa sobre alternativas
- **Fixed Fractional (2% Rule):** Risco fixo por trade (1-2% do capital)
- **Fixed Daily Risk Budget:** Risco diário fixo (ex: 3% do capital/dia)
- **Anti-Martingale:** Aumenta lotes quando ganhando, reduz quando perdendo
- **CME Group recomenda:** 2% Rule para futuros (nunca mais que 2% em risco por trade)
- **Optimus Futures:** "Low day-trading margins don't reduce risk—they increase it"

## Análise: Kelly vs Nosso Caso Específico

### Por que Kelly NÃO se aplica diretamente:
1. **Não temos probabilidade fixa:** WR muda com o regime de mercado
2. **Não reinvestimos tudo:** Fernando quer retirar lucros diários
3. **Não é jogo infinito:** Temos 763 trades em 6 meses (finito)
4. **Exposição é INTRADAY:** Não carregamos posição overnight
5. **Margem é fixa:** B3 exige margem por contrato, não % do capital
6. **Risco é por TRADE, não por capital:** Stop é em pontos, não em % da conta

### O que FUNCIONA para nosso caso:
1. **Daily Risk Budget:** Definir perda máxima diária (ex: R$ 1.500/dia)
2. **Sizing por Confiança:** Robôs com melhor PF/WR operam com mais lotes
3. **Escalonamento Progressivo:** Começar com 5 minis, subir para 10 após X dias positivos
4. **Poupança de Segurança:** Retirar lucro e manter colchão de 3 meses de loss máximo

### Proposta de Modelo Híbrido (Kelly Adaptado):
Em vez de Kelly puro, usar a ESSÊNCIA do Kelly (alocar mais para quem tem melhor edge)
combinada com a realidade do day trade (risco diário fixo, retirada de lucros):

1. **Calcular o "edge" de cada instância:** edge = WR × avg_win - (1-WR) × avg_loss
2. **Ranquear instâncias por edge/risco**
3. **Alocar lotes proporcionalmente ao edge** (instância com edge 2x maior = 2x mais lotes)
4. **Mas LIMITAR pelo Daily Risk Budget** (nunca perder mais que X% do capital/dia)
5. **Escalonar progressivamente** (começar conservador, subir com track record)

## Conclusão Preliminar
Kelly puro é INADEQUADO para nosso caso. Mas o CONCEITO de alocar mais para quem tem melhor edge é válido. A Etapa 7 deve ser REFORMULADA para um modelo de "Alocação por Edge com Teto de Risco Diário" — que é exatamente o que o Fernando intuiu.
