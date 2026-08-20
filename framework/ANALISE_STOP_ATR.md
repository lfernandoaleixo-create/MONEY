# Análise: Stop ATR NÃO resolve o problema

## Resultados
- SM6: Stop de 0.3 ATR a 1.5 ATR — PF varia de 0.59 a 0.85. NENHUM acima de 1.0.
- SM7: Melhor resultado com stop 0.8 ATR + target 1.5:1 → PF=1.10, 339 trades, WR=35.7%

## Conclusão
O problema NÃO é apenas o stop. A ENTRADA está errada.

### SM6:
- Com qualquer configuração de stop/target, PF < 1.0
- Isso significa que a lógica de pullback está entrando em sinais aleatórios
- O filtro de "pullback touch EMA" + "barra de sinal" não é suficiente para criar edge

### SM7:
- Com stop 0.8 ATR + target 1.5:1, PF=1.10 (marginalmente positivo)
- 339 trades em 6 meses (~2.7/dia) — volume bom
- O edge é FRACO mas existe

## Diagnóstico Final
1. **SM6**: A lógica de detecção de tendência (barras de um lado da EMA20) é muito fraca
   - Qualquer oscilação lateral pode parecer "tendência"
   - O pullback "tocando EMA" acontece em QUALQUER contexto
   - Precisamos de um classificador de tendência MUITO mais robusto

2. **SM7**: O edge existe mas é fraco
   - Melhor resultado: PF=1.10 com 339 trades
   - Precisamos melhorar a qualidade da barra de breakout
   - Talvez exigir que a barra feche acima de um range de consolidação

## Plano de Ação
1. SM6: Implementar classificador de tendência baseado em HIGHER HIGHS / LOWER LOWS
   (não apenas "barras de um lado da EMA")
2. SM7: Adicionar filtro de consolidação prévia (range apertado antes do breakout)
3. Ambos: Testar com dados de WDO também para ver se o edge é específico do WIN

## Melhor resultado encontrado até agora:
- SM7 WIN: PF=1.10, 339 trades, WR=35.7% (stop=0.8ATR, target=1.5:1)
- Isso dá ~R$345 em 6 meses com 1 mini. Com 10 minis = R$3.450.
- Não é excelente mas é positivo e com volume adequado.
