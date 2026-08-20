# NOTAS DE PESQUISA — CUSTOS B3 E ESPECIFICAÇÕES

## CUSTOS OPERACIONAIS (Fonte: B3 + Santander Corretora)

### WIN (Mini Índice Bovespa)
- **Tick Size:** 5 pontos
- **Valor do Ponto:** R$ 0,20 por ponto por contrato
- **Valor do Tick:** R$ 1,00 por tick (5 pts × R$ 0,20)
- **Emolumentos + Taxa de Registro (Day Trade):** ~R$ 0,25 por contrato (ida) = R$ 0,50 round-trip
- **Corretagem:** Maioria das corretoras: R$ 0,00 (zero) para day trade em 2024-2026
- **Total de custos por contrato (round-trip):** ~R$ 0,50

### WDO (Mini Dólar)
- **Tick Size:** 0,5 pontos
- **Valor do Ponto:** R$ 10,00 por ponto por contrato (USD 10.000 / 1000)
- **Valor do Tick:** R$ 5,00 por tick (0,5 pts × R$ 10,00)
- **Emolumentos + Taxa de Registro (Day Trade):** ~R$ 1,20 por contrato (ida) = R$ 2,40 round-trip
- **Corretagem:** Maioria das corretoras: R$ 0,00 (zero) para day trade em 2024-2026
- **Total de custos por contrato (round-trip):** ~R$ 2,40

### Nota sobre RLP (Retail Liquidity Provider)
- Corretoras que usam RLP podem ter custos ligeiramente diferentes
- O RLP pode melhorar ou piorar o preço de execução em até 1 tick
- Para o backtest, ignoramos o efeito do RLP e usamos slippage fixo

## ESPECIFICAÇÕES TÉCNICAS DOS CONTRATOS

| Atributo | WIN | WDO |
|----------|-----|-----|
| Tamanho do Contrato | R$ 0,20/ponto | USD 10.000 |
| Tick Mínimo | 5 pontos | 0,5 pontos |
| Valor do Tick | R$ 1,00 | R$ 5,00 |
| Horário de Negociação | 09:00 - 18:00 | 09:00 - 18:00 |
| Sessão nos dados M5 | 09:00 - 17:59 | 09:00 - 17:59 |
| Barras M5 por dia | 108 | 108 |
| Custo Round-Trip/Contrato | R$ 0,50 | R$ 2,40 |

## MELHORES PRÁTICAS DE BACKTEST (Pesquisa)

### Vieses a Evitar
1. **Look-Ahead Bias:** Usar apenas dados disponíveis no momento da decisão
2. **Survivorship Bias:** N/A (operamos apenas WIN e WDO, não há delisting)
3. **Overfitting/Curve-Fitting:** Separar dados em IS (In-Sample) e OOS (Out-of-Sample)

### Arquitetura: Event-Driven vs Vectorized
- **Vectorized:** Rápido, mas propenso a look-ahead bias e não suporta path-dependency
- **Event-Driven:** Mais lento, mas elimina look-ahead bias estruturalmente e suporta lógica complexa
- **DECISÃO:** Usar abordagem HÍBRIDA — loop iterativo (bar-by-bar) com pre-cálculo vectorizado de indicadores

### O Problema da Ambiguidade Intra-Barra (Paper SSRN #6240638)
- Em barras OHLC, quando stop e alvo estão ambos dentro do range da barra, é impossível saber qual foi atingido primeiro
- Soluções: (1) Heurística OHLC (assumir caminho), (2) Dados de maior resolução, (3) Worst-case assumption
- Para nosso caso (M5 com dados tick-by-tick originais): podemos usar a heurística OHLC com validação estatística
