# Documento de Design: Calibração Grid Search IS (Passo 9)

> **Autor:** Manus AI e Fernando
> **Data:** 19/07/2026
> **Objetivo:** Definir a metodologia exata, os parâmetros de busca, as métricas de avaliação e as regras anti-overfitting para a calibração das estratégias SM1 a SM4, antes de rodar o backtest exaustivo.

---

## 1. Metodologia de Divisão de Dados (Walk-Forward Anchored)

Para garantir que não estamos ajustando os parâmetros ao ruído do mercado (overfitting), dividiremos os 3 anos de dados M5 em dois blocos estritos:

| Período | Função | Datas | Tamanho da Amostra |
|---------|--------|-------|:------------------:|
| **In-Sample (IS)** | Treino / Calibração | Jul/2023 a Dez/2024 | ~375 dias úteis (~40.500 barras) |
| **Out-of-Sample (OOS)** | Validação Cega | Jan/2025 a Jul/2026 | ~375 dias úteis (~40.500 barras) |

**A Regra de Ouro:** O Grid Search roda **APENAS** no período In-Sample (IS). O período OOS permanece intocável e invisível durante a calibração. Ele só será usado no Passo 10 para validar os parâmetros escolhidos. Se uma estratégia for bem no IS mas quebrar no OOS, ela será descartada ou simplificada, **nunca recalibrada**.

---

## 2. Parâmetros Calibráveis por Família (SM1 a SM4)

Apenas variáveis de limiar (filtros) serão calibradas. A lógica central de entrada (gatilhos, vetos) e a direção são fixas.

### SM1 (A Clássica)
| Parâmetro | Descrição | Range WIN | Range WDO | Steps |
|-----------|-----------|:---------:|:---------:|:-----:|
| `BODY_RATIO_MIN` | % mínimo de corpo no candle de força | 55% a 80% | 55% a 80% | 4 |
| `RANGE_MULTIPLIER` | Multiplicador de amplitude vs média | 1.2 a 2.0 | 1.2 a 2.0 | 5 |
| `WIN_MIN_RANGE_FORCA` | Amplitude mínima absoluta | 100 a 200 pts | 5 a 10 pts | 4 |
| `ZONA_TOLERANCIA` | Offset da zona de briga | 15 a 40 pts | 1 a 3 pts | 5 |

### SM2 (Trade da Bunda)
| Parâmetro | Descrição | Range Global | Steps |
|-----------|-----------|:------------:|:-----:|
| `PARAM_MIN_PAYOFF` | Risco:Retorno mínimo aceitável | 0.8 a 1.5 | 4 |
| `PARAM_MAX_CANDLES_BANDEIRA` | Máximo de candles permitidos no recuo | 3 a 6 barras | 4 |
| `PARAM_MAX_DEPTH_PCT` | Profundidade máxima do recuo | 40% a 60% | 5 |

### SM3 (Momentum)
| Parâmetro | Descrição | Range WIN | Range WDO | Steps |
|-----------|-----------|:---------:|:---------:|:-----:|
| `PARAM_LIMIAR_ASSIMETRIA` | Multiplicador para detectar assimetria | 1.5 a 3.0 | 1.5 a 3.0 | 7 |
| `STOP_FINANCEIRO` | Stop fixo em pontos | 100 a 250 pts | 5 a 15 pts | 7 |
| `PARAM_MAX_VOLTADINHA_PCT`| % máximo de retração (pavio contra) | 20% a 40% | 20% a 40% | 5 |

### SM4 (Pedala Robinho)
| Parâmetro | Descrição | Range Global | Steps |
|-----------|-----------|:------------:|:-----:|
| `RANGE_MULTIPLIER_10Q` | Multiplicador para detectar isca | 2.0 a 3.5 | 4 |
| `MAX_CANDLES_FALHA` | Tempo máximo para confirmar falha | 1 a 3 barras | 3 |

---

## 3. O Método Grid Search Exaustivo

Para cada instância (ex: SM1.1), o motor fará:
1. Gerar todas as combinações possíveis do grid de parâmetros.
2. Rodar um backtest completo do In-Sample (Jul/2023-Dez/2024) para CADA combinação.
3. Coletar as métricas de cada rodada.
4. Ranquear as combinações usando o **Profit Factor** como métrica primária.

---

## 4. Regras Anti-Overfitting (A Seleção do Parâmetro)

Encontrar a combinação com o maior PnL no passado é fácil, mas isso quase sempre resulta em overfitting (ajuste ao ruído). Para evitar isso, usaremos o **Teste de Vizinhança**:

1. **Nunca escolhemos o Top #1 cego.**
2. Pegamos o **Top 5** combinações com maior Profit Factor.
3. Verificamos se elas são "vizinhas" no grid (ex: todas usam `RANGE_MULTIPLIER` entre 1.4 e 1.6).
4. Se forem vizinhas, a região é **robusta**. Escolhemos a **mediana** dessa vizinhança.
5. Se o Top 5 for disperso (ex: um usa 1.2, outro 2.0), o parâmetro é **instável**. Nesse caso, abandonamos a calibração daquele parâmetro e usamos o **valor default** conservador (da apostila do João Homem).
6. **Critério de Densidade:** Pelo menos 60% das combinações testadas no grid precisam ter Profit Factor > 1.0. Se uma estratégia só dá lucro em 1 ou 2 combinações específicas e perde em todas as outras, ela não tem edge real.

---

## 5. Gate de Qualidade In-Sample (Critérios de Aprovação do Passo 9)

Após selecionar a melhor combinação robusta, a instância só será aprovada para avançar para o Passo 10 (Validação OOS) se o resultado do In-Sample atender a **TODOS** estes requisitos:

| # | Métrica | Limiar Mínimo (IS) | Justificativa |
|:-:|---------|:------------------:|---------------|
| 1 | **Profit Factor** | ≥ 1.30 | Margem de segurança para absorver custos e degradação futura. |
| 2 | **Amostragem (Nº Trades)** | ≥ 30 | Menos de 30 trades em 18 meses não tem significância estatística. |
| 3 | **Win Rate** | ≥ 25% | Evita sistemas que dependem de um único trade "cisne negro". |

> *Nota: Drawdown, Sharpe e Probabilidade de Ruína (Monte Carlo) serão avaliados rigorosamente no Passo 10 (OOS).*

---

## 6. Próximos Passos Executivos

Se aprovado este design, a execução seguirá:
1. Codificar o script do Grid Search (multiprocessado para velocidade).
2. Rodar a calibração para as 10 instâncias da SM1.
3. Rodar para as 6 instâncias da SM2.
4. Rodar para as 5 instâncias da SM3.
5. Rodar para as 4 instâncias da SM4.
6. Compilar o relatório final de parâmetros selecionados.
