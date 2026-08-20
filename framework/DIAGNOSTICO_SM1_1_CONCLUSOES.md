# Diagnóstico SM1.1 — Conclusões Definitivas

## EVIDÊNCIA IRREFUTÁVEL: O PROBLEMA É O STOP

### Fato 1: 58% dos stops acontecem em 1 BARRA
- 73 de 126 trades stopados morrem na PRIMEIRA barra após a entrada
- Isso confirma a hipótese: **fill e stop na mesma barra**
- O execution_engine preenche a LIMIT e verifica stop na MESMA barra

### Fato 2: 53% dos stops têm distância < 50 pts
- Mediana da distância entry→exit: 46 pts
- 83% dos stops perdem menos de 100 pts
- Para o WIN (que tem ATR ~200-300 pts), um stop de 46 pts é ABSURDAMENTE apertado

### Fato 3: O stop está correto mas MUITO perto
- Exemplos LONG: Entry=118760, Exit=118738 (22 pts de loss!)
- Exemplos LONG: Entry=119135, Exit=119100 (35 pts de loss!)
- O "meio da barra" está muito perto da "zona de briga" (entrada)

## DIAGNÓSTICO RAIZ

O problema NÃO é um bug de código. O problema é **arquitetural**:

1. **A SM1 entra na ZONA DE BRIGA** (um PR próximo ao candle de força)
2. **O stop é no MEIO DA BARRA DE FORÇA** (50% do movimento)
3. **A distância entre a zona de briga e o meio da barra é MUITO PEQUENA**

### Por que isso acontece?

O candle de força CRUZA um PR (isso é requisito). Então:
- A entrada é NESSE PR (zona de briga)
- O meio da barra está a ~50% do range da barra ABAIXO do PR

Se a barra tem range de 200 pts e cruzou o PR no meio:
- Entry = PR (digamos 120.000)
- Meio da barra = 120.000 - 100 = 119.900
- Stop = 119.900 (apenas 100 pts abaixo da entrada!)

Mas se a barra cruzou o PR PERTO DO TOPO:
- Entry = PR (120.000)
- Meio da barra = 120.000 - 30 = 119.970
- Stop = 119.970 (apenas 30 pts abaixo da entrada!)

**Esse é o cenário que está acontecendo em 53% dos trades.**

## SOLUÇÃO PROPOSTA

### Opção A: Stop mínimo obrigatório
Adicionar uma regra: `stop_distance = max(meio_da_barra_distance, MIN_STOP_DISTANCE)`
Onde MIN_STOP_DISTANCE = 100 pts para WIN, 5 pts para WDO.

### Opção B: Veto de risco mínimo
Se a distância entry→stop < ATR/3, VETAR o trade (risco muito pequeno = stop
vai ser atingido por ruído).

### Opção C: Corrigir a lógica de entrada
Em vez de entrar na zona de briga do PR que FOI CRUZADO, entrar na zona de briga
do PR ANTERIOR (mais distante). Isso dá mais espaço ao stop.

### Opção D: Corrigir o engine
Não verificar stop na mesma barra do fill (dar 1 barra de "graça" ao trade).
Isso é controverso mas é o que acontece na vida real (o stop não é atingido
no mesmo instante do fill).

## RECOMENDAÇÃO

**Opção D é a mais urgente e correta.** Na vida real, quando uma ordem LIMIT
é preenchida, o stop NÃO é verificado no mesmo instante. O preço precisa
VOLTAR ao stop DEPOIS do fill. O engine atual é pessimista demais.

Depois de corrigir o engine (Opção D), aplicar Opção B como filtro adicional.
