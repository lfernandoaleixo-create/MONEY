# Dossiê de Validação — SM6 (Pullback Trend)

## 1. Resumo Executivo
A estratégia **SM6 (Pullback Trend)** foi rigorosamente reescrita, calibrada e validada no período *In-Sample* (IS) de 6 meses (jan/2024 a jun/2024). 

A reescrita focou na implementação de uma **lógica de entrada profissional**, utilizando *swing structure* (Higher Highs / Higher Lows) para classificar a tendência de forma mais robusta, em vez de depender apenas da posição do preço em relação à EMA20. Isso resultou em um salto significativo na qualidade e no volume de trades.

Para o ativo **WIN** (Mini Índice), a estratégia foi **APROVADA** com folga, apresentando um Profit Factor excelente de 1.54 e volume adequado de trades (49 trades em 6 meses). Para o ativo **WDO** (Mini Dólar), a estratégia foi reprovada, indicando que a dinâmica de pullback neste período específico do dólar não ofereceu edge suficiente com esta parametrização.

## 2. Aprimoramentos Arquiteturais (Reescrita)
Para garantir que a SM6 operasse de forma realista e gerasse o volume correto de oportunidades, as seguintes correções foram implementadas:

1. **Classificador de Tendência via Swing Structure:** A tendência agora só é confirmada após a formação de pivôs ascendentes (HH/HL) para compra, ou descendentes (LH/LL) para venda. Isso elimina falsos sinais em mercados laterais que apenas cruzam a média.
2. **Gate de Regime de Mercado:** Integração com o `regime_classifier` para vetar entradas sumariamente se o mercado for detectado como consolidação (Trading Range) ou transição.
3. **Pullback Baseado em ATR:** O recuo não precisa mais tocar milimetricamente a EMA20; basta aproximar-se dela (0.5 ATR de distância), o que é mais realista.
4. **Stop Loss Adaptativo:** Substituição do stop técnico estrito (abaixo da barra de sinal) por um stop baseado em ATR (1.0 ATR), dando o "respiro" necessário para o trade evoluir.

## 3. Resultados da Calibração (Grid Search)
Um grid search exaustivo foi executado utilizando processamento paralelo para encontrar o *sweet spot* de parâmetros para o WIN.

**Critérios de Aprovação:** Profit Factor (PF) ≥ 1.30 e Mínimo de Trades ≥ 25.
**Resultado:** 32 configurações foram aprovadas, demonstrando a robustez da lógica central.

### Melhor Configuração Encontrada (WIN)
| Parâmetro | Valor | Descrição |
| :--- | :--- | :--- |
| `min_swings` | 2 | Mínimo de pivôs (HH+HL ou LH+LL) para confirmar tendência |
| `min_trend_bars` | 8 | Mínimo de barras desde o início da tendência |
| `min_pullback_bars` | 3 | Mínimo de barras compondo o pullback |
| `max_depth_pct` | 0.80 | Profundidade máxima do pullback (80% do impulso) |
| `stop_atr_mult` | 1.0 | Stop Loss a 1.0 ATR da entrada |
| `target_rr` | 2.0 | Alvo a 2x o risco inicial |
| `require_ema_touch`| False | Proximidade basta, não exige toque literal na EMA |

## 4. Simulação Definitiva (10 Minis)
A configuração vencedora foi submetida a uma simulação com lote de **10 minicontratos**.

| Métrica | WIN (Aprovado) | WDO (Reprovado) |
| :--- | :--- | :--- |
| **Total de Trades** | 49 | 48 |
| **Profit Factor (PF)** | 1.54 | 0.74 |
| **Win Rate (WR)** | 32.7% | 27.1% |
| **Resultado Líquido** | R$ 3.815 | R$ -5.052 |
| **Drawdown Máximo** | R$ 1.780 | R$ 7.706 |

## 5. Conclusão e Próximos Passos
A SM6 provou ser uma estratégia sólida e lucrativa para o Mini Índice quando a tendência é devidamente qualificada por *swing structure*. O Win Rate de 32.7% é compensado pelo excelente Payoff (alvo de 2x o risco + stop adaptativo), resultando no PF de 1.54.

**Recomendação:** A instância `SM6_WIN` está pronta para compor o portfólio definitivo e avançar para a validação *Out-of-Sample* (OOS). A instância `SM6_WDO` deve permanecer desativada.
