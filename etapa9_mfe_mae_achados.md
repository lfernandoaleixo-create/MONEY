# Análise MFE/MAE — Instância S/R WDO (Jan-Jun/2025)

## Dados: 679 sinais em 6 meses (5.5 sinais/dia)

## MFE (Máximo Favorável — quanto o preço anda A FAVOR)
- Média: 12.5 pts
- Mediana: 9.5 pts
- P25: 4.5 pts
- P75: 17.8 pts
- P90: 26.5 pts

## MAE (Máximo Adverso — quanto o preço anda CONTRA)
- Média: 13.2 pts
- Mediana: 10.5 pts
- P25: 5.5 pts
- P75: 18.5 pts
- P90: 28.0 pts

## Distribuição MFE (% de trades que atingem X pontos a favor):
- >= 2 pts: 91.0%
- >= 3 pts: 86.2%
- >= 4 pts: 78.9%
- >= 5 pts: 73.6%
- >= 6 pts: 68.2%
- >= 7 pts: 62.6%
- >= 8 pts: 58.2%
- >= 10 pts: 48.5%
- >= 12 pts: 41.4%
- >= 15 pts: 31.8%

## Distribuição MAE (% de trades que vão X pontos contra):
- >= 2 pts: 91.2%
- >= 3 pts: 86.6%
- >= 4 pts: 81.1%
- >= 5 pts: 78.1%
- >= 6 pts: 73.0%
- >= 7 pts: 69.2%
- >= 8 pts: 63.2%
- >= 10 pts: 52.4%

## CONCLUSÃO CRÍTICA:
O MFE e MAE são QUASE IDÊNTICOS. Isso significa que os sinais são ALEATÓRIOS — 
o preço anda tanto a favor quanto contra na mesma proporção.
Se o sinal fosse bom, o MFE deveria ser significativamente maior que o MAE.

73.6% dos trades vão pelo menos 5 pts a favor — MAS 78.1% também vão 5 pts contra.
Isso explica por que com alvo 6 e stop 4 temos WR de 38%: o stop é atingido antes do alvo
porque o MAE é ligeiramente maior que o MFE.

## O QUE ISSO SIGNIFICA PARA O FERNANDO:
Os sinais de entrada (zona + delta) NÃO estão identificando momentos com EDGE real.
O preço se comporta quase aleatoriamente após a entrada.
Precisamos de sinais de entrada MELHORES ou de gestão que capture o MFE antes do MAE.
