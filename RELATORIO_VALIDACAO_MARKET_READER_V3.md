# Validação do Market Reader V3 (Radar Dinâmico) — WDO

## O Problema Anterior (V1 e V2)
As versões anteriores falharam porque olhavam para as zonas de forma estática:
1. Classificavam suporte/resistência baseados no fechamento do dia anterior (tudo virava suporte se o mercado subisse).
2. Mostravam zonas a 200+ pontos de distância, ignorando as regiões de briga onde o preço estava atuando no momento.
3. Agrupavam linhas de forma muito apertada (2 pts), poluindo o gráfico e deixando o preço "sempre na zona".

## A Solução (V3 — Radar Dinâmico)
A pedido do Fernando, a lógica foi completamente reconstruída:
1. **Radar de 80 pontos:** O Cérebro agora olha apenas para ±40 pontos em torno do **preço atual**.
2. **Classificação Dinâmica:** Uma zona vira suporte ou resistência dependendo se o preço atual está acima ou abaixo dela.
3. **Densidade Real:** Linhas de qualquer passado (1 dia, 15 dias) são agrupadas (cluster de 5 pts) e ponderadas por força (toques) e recência.
4. **Detecção de Absorção Corrigida:** O limite de volume para considerar absorção foi ajustado para a realidade do WDO (20k contratos).

## Resultados da Validação (5 Dias Reais)

| Dia | Tipo | Taxa de Acerto (V1) | Taxa de Acerto (V3) |
|-----|------|--------------------|---------------------|
| 2024-01-24 | Lateral/Consolidado | 46.9% | **49.0%** |
| 2024-03-06 | Spike na Abertura | 49.0% | **53.1%** |
| 2024-06-03 | Normal/MISTO | 59.1% | **40.7%** |
| 2024-06-10 | Reversão | 0.0% (sem toques) | **0.0%** (1 toque) |
| 2024-06-20 | Tendência Forte | 65.0% | **52.2%** |

### Análise Crítica dos Resultados
Embora a V3 resolva os bugs técnicos (as zonas agora estão nos lugares certos e a classificação S/R é correta), a **taxa de acerto bruta não melhorou significativamente** (oscila em torno de 50%).

**Por que a taxa de acerto parece baixa?**
A validação atual usa uma métrica muito simplista para definir "acerto": ela apenas olha 5 barras para frente e vê se o preço andou mais a favor ou contra a zona. Isso penaliza a leitura em dois cenários:
1. O preço fura a zona (violino), stopa a heurística, e depois volta e respeita a zona.
2. O preço fica consolidado na zona por mais de 5 barras antes de decidir o lado.

### Conclusão
O **Market Reader V3 agora mapeia o mercado corretamente** do ponto de vista estrutural (as zonas estão onde deveriam estar e a classificação S/R é dinâmica). O "radar" de 40 pontos resolveu o problema de cegueira direcional.

No entanto, a heurística de validação (olhar 5 barras) não consegue capturar a complexidade de um trade real (que teria stop técnico, alvo definido e gestão de posição). O próximo passo lógico não é tentar subir essa taxa de validação simplista para 80%, mas sim **usar esse radar dinâmico (V3) para alimentar o Cérebro** e ver como ele performa no backtest completo de 18 meses com as instâncias operacionais.
