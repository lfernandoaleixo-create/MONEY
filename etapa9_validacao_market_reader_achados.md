# Validação Rigorosa do Market Reader — Achados

## Resumo por Dia

| Dia | Tipo | Amplitude | Toques | Acertos | Erros | Taxa |
|-----|------|-----------|--------|---------|-------|------|
| 2024-02-14 | Lateral/Consolidado | 20.5 pts | 49 | 23 | 26 | **46.9%** |
| 2024-03-06 | Spike na Abertura | 17.0 pts | 49 | 24 | 25 | **49.0%** |
| 2024-06-03 | Normal/Misto | 53.5 pts | 22 | 13 | 9 | **59.1%** |
| 2024-06-10 | Reversão | 74.0 pts | 0 | — | — | **N/A** |
| 2024-06-20 | Tendência Forte | 90.5 pts | 40 | 26 | 14 | **65.0%** |

## Problemas Graves Identificados

### 1. TODAS as zonas estão classificadas como SUPORTE
Nos 5 dias testados, praticamente TODAS as zonas aparecem como "SUP". Isso é um BUG.
O motivo: na linha 379 do market_reader.py, a classificação é:
```python
z_type = 'support' if avg_price < last_close else 'resistance'
```
Isso classifica TUDO como suporte se o preço está acima (o que é o caso quando o mercado subiu).
Deveria classificar com base na posição relativa ao preço ATUAL, não ao último close do buffer.

### 2. Zonas muito DISTANTES do preço atual
No dia de Reversão (2024-06-10), TODAS as zonas estão a 200+ pontos de distância!
A zona mais próxima está a 223 pts. O preço abriu em 5.356 e as zonas estão em 5.087-5.132.
Resultado: ZERO toques — o Market Reader não viu NENHUMA zona relevante.

### 3. Taxa de acerto entre 47% e 65%
- Dia lateral: 46.9% (praticamente aleatório — moeda)
- Dia spike: 49.0% (aleatório)
- Dia normal: 59.1% (levemente melhor que aleatório)
- Dia tendência: 65.0% (o melhor, mas ainda fraco)

### 4. Absorção quase nunca detectada
Em 160 toques totais, absorção foi detectada apenas 1 vez.
O threshold ABSORCAO_VOLUME_MIN_WDO = 30.000 pode estar alto demais.

### 5. O cluster de 2 pontos gera zonas demais
No dia 2024-03-06, temos zonas a cada 2-3 pontos (4.950, 4.947, 4.944, 4.941...).
Isso é DEMAIS — o preço está SEMPRE "na zona" porque as zonas estão em todo lugar.
Com 49 toques em 48 barras, basicamente TODA barra é um "toque".

## Conclusão
O Market Reader tem problemas fundamentais:
1. Bug na classificação suporte/resistência
2. Zonas muito distantes quando o mercado se moveu
3. Taxa de acerto próxima de aleatório (47-65%)
4. Zonas densas demais (preço sempre "na zona")
5. Absorção não funciona

Precisamos reconstruir a lógica de zonas com mais rigor.
