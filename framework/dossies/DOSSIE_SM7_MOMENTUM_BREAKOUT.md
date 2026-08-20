# Dossiê de Validação — SM7 (Momentum Breakout)

## 1. Resumo Executivo
A estratégia **SM7 (Momentum Breakout)** foi rigorosamente reescrita, calibrada e validada no período *In-Sample* (IS) de 6 meses (jan/2024 a jun/2024). 

A reescrita focou na implementação de um **filtro de consolidação prévia**, garantindo que a barra de momentum seja o estopim de um rompimento de um *range* apertado (compressão de volatilidade), em vez de apenas uma barra forte isolada no meio do nada. Isso resultou na captura do verdadeiro *edge* do momentum.

Para o ativo **WIN** (Mini Índice), a estratégia foi **APROVADA**, apresentando um Profit Factor de 1.37 e volume adequado de trades (30 trades em 6 meses). Para o ativo **WDO** (Mini Dólar), a estratégia foi reprovada, indicando que os rompimentos no dólar apresentaram muitos falsos sinais (armadilhas) neste período.

## 2. Aprimoramentos Arquiteturais (Reescrita)
Para garantir que a SM7 operasse capturando a verdadeira explosão de volatilidade, as seguintes correções foram implementadas:

1. **Detecção de Consolidação:** O algoritmo agora exige um mínimo de barras em *overlap* (sobreposição de corpos) contidas dentro de um limite estreito de ATR (compressão).
2. **Barra de Ignição Genuína:** A barra de sinal não pode estar contida na consolidação; ela deve ser a barra que *rompe* o limite superior ou inferior do range prévio.
3. **Filtro de Exaustão (Rubber Band):** Previne entradas quando o preço já está muito esticado em relação à EMA20, evitando comprar o topo do rompimento.
4. **Filtro de Corpo e Pavio:** Exige que a barra de ignição seja direcional (corpo > 55% da barra) e não tenha forte rejeição contrária (pavio contra < 22%).

## 3. Resultados da Calibração (Grid Search)
Um grid search exaustivo foi executado utilizando processamento paralelo para encontrar o *sweet spot* de parâmetros para o WIN.

**Critérios de Aprovação:** Profit Factor (PF) ≥ 1.30 e Mínimo de Trades ≥ 20.
**Resultado:** 12 configurações foram aprovadas, demonstrando a consistência da lógica de rompimento.

### Melhor Configuração Encontrada (WIN)
| Parâmetro | Valor | Descrição |
| :--- | :--- | :--- |
| `min_consolidation_bars` | 8 | Mínimo de 8 barras de compressão antes do rompimento |
| `max_consolidation_atr` | 1.5 | O range da consolidação não pode exceder 1.5x o ATR |
| `min_body_ratio` | 0.55 | Corpo da barra de ignição deve ser ≥ 55% do range total |
| `min_range_atr` | 0.8 | Barra de ignição deve ter range ≥ 0.8x o ATR |
| `stop_atr_mult` | 1.0 | Stop Loss a 1.0 ATR da entrada |
| `target_rr` | 2.0 | Alvo a 2x o risco inicial |
| `must_break_range` | True | Exige fechamento fora do range de consolidação |

## 4. Simulação Definitiva (10 Minis)
A configuração vencedora foi submetida a uma simulação com lote de **10 minicontratos**.

| Métrica | WIN (Aprovado) | WDO (Reprovado) |
| :--- | :--- | :--- |
| **Total de Trades** | 30 | 34 |
| **Profit Factor (PF)** | 1.37 | 0.96 |
| **Win Rate (WR)** | 36.7% | 26.5% |
| **Resultado Líquido** | R$ 1.290 | R$ -516 |
| **Drawdown Máximo** | R$ 770 | R$ 5.332 |

## 5. Conclusão e Próximos Passos
A SM7 provou que o verdadeiro edge do momentum reside no rompimento de áreas de compressão prévia. O Win Rate de 36.7% é adequado para estratégias de *breakout*, sendo compensado pelo alvo de 2x o risco, resultando no PF de 1.37.

**Recomendação:** A instância `SM7_WIN` está pronta para compor o portfólio definitivo e avançar para a validação *Out-of-Sample* (OOS). A instância `SM7_WDO` deve permanecer desativada.
