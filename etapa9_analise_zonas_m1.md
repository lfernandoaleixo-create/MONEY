# Análise de Formação de Zonas — M1 WDO

## Dia analisado: 03/Jul/2023 (manhã 9-12)
- Range: 4821.0 - 4783.5 = 37.5 pts
- Open: 4821.0, Close 12h: 4808.5

## O que os dados mostram:

### 1. Volume Profile
O volume se concentra numa FAIXA (4798-4808), não num ponto.
Os 20 preços com mais volume estão todos entre 4798.5 e 4808.0 — uma faixa de 9.5 pts.
Isso é a "região de briga" real do dia.

### 2. Swing Points (reversões M1)
- 14 topos e 15 fundos em 3 horas (1 reversão a cada ~6 minutos)
- Swings com ALTO VOLUME + DELTA FORTE são os mais significativos
- Exemplo: 4817.0 (bar 61, vol 29.289, delta +9.825) = resistência forte
- Exemplo: 4783.5 (bar 26, vol 11.388, delta -3.725) = suporte forte

### 3. Toques
Os preços mais tocados (4800-4806) coincidem com o volume profile.
Isso confirma: a zona de briga é onde o preço FICA (volume) e VOLTA (toques).

## CONCLUSÃO PARA O NOVO MOTOR DE ZONAS:

Uma zona REAL de suporte/resistência no WDO M1 se identifica por:
1. **Reversão confirmada**: preço chegou, reverteu (swing high/low)
2. **Volume na reversão**: a barra de reversão teve volume acima da média
3. **Delta na reversão**: o delta confirmou a rejeição (positivo no suporte, negativo na resistência)
4. **Repetição**: o preço voltou e respeitou novamente (reteste)

O que NÃO é zona:
- Apenas OHLC diário sem contexto de volume
- Preços que foram "passados" sem parar (sem volume concentrado)
- Swings fracos (volume baixo, sem delta)

## NOVO CONCEITO: Zona = Preço onde houve REJEIÇÃO com VOLUME
- Identificar swings M1 com volume >= 1.5x mediana
- Dar peso extra se delta confirma (comprador no fundo, vendedor no topo)
- Agrupar em cluster de 2 pts (não 5 — mais preciso)
- Peso cresce com cada reteste respeitado
- Recência: últimos 20 dias, mas peso decai exponencialmente
