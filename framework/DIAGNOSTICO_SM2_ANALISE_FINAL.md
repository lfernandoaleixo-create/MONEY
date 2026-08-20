# Diagnóstico SM2 — Análise Final

## Dados (44 trades, parâmetros relaxados)

- **PF = 0.57** (perde dinheiro)
- **WR = 31.8%** (14 wins, 30 losses)
- **Avg Win = 46 pts** vs **Avg Loss = -38 pts** → Payoff ratio = 1.21
- **MFE médio = 128 pts** vs **MAE médio = -208 pts**

## Diagnóstico

### O PROBLEMA CENTRAL: MFE alto (128) mas Avg Win baixo (46)

Os trades chegam a ter 128 pts de lucro máximo em média, mas o lucro realizado é apenas 46 pts.
Isso significa que **o alvo está sendo atingido muito cedo** (alvo curto) OU que **os trades que
não atingem o alvo acabam sendo stopados depois de ter estado em lucro**.

### Motivos de saída:
- 28 STOPs (64%) → PnL = -1134
- 14 TARGETs (32%) → PnL = +637
- O stop está muito largo (MAE=-208 em média) e o alvo muito curto (Avg Win=46)

### Conclusão:
O problema NÃO é a detecção de bandeira (agora funciona com 44 trades).
O problema é a **gestão de posição**:
1. Stop muito largo (base da bandeira está longe demais da entrada)
2. Alvo muito curto (próximo PR está perto demais)
3. Não há trailing stop — quando o trade vai a favor 128 pts e depois volta, perde tudo

### Solução proposta:
1. Adicionar trailing stop (mover stop para breakeven quando atingir 1R de lucro)
2. Ou: usar stop mais apertado (50% do candle de força ao invés da base da bandeira)
3. Ou: usar alvo mais ambicioso (2º PR ao invés do 1º)

### NOTA IMPORTANTE:
O CI diz: "stop_inicial = base_da_bandeira" — isso é correto.
Mas o CI também diz que o TDB tem "alta probabilidade" — WR de 31.8% não é alta probabilidade.
Pode ser que o regime_classifier esteja deixando passar trades em regimes errados.
