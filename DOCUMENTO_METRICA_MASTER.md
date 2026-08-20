# DOCUMENTO DE MÉTRICA MASTER — CALIBRAÇÃO

> **Versão:** 2.0 (Final)
> **Data de Aprovação:** 20/07/2026
> **Autores:** Fernando e Manus AI
> **Status:** IMUTÁVEL — Este documento não pode ser alterado sem aprovação explícita do Fernando.

---

## REGRA DE OURO

> **Nenhuma execução de backtest, grid search ou calibração pode ser iniciada sem que este documento seja relido e seguido integralmente. Esta é a regra número 1 do projeto.**

---

## 1. PROPÓSITO

Este documento define, com rigor absoluto, toda a metodologia de calibração das estratégias de day trading do projeto. Ele responde a cinco perguntas fundamentais:

1. **Em quais dados calibramos?** (O Dataset)
2. **O que calibramos?** (Os Parâmetros)
3. **Como avaliamos?** (O Método de Robustez)
4. **Quando aprovamos?** (O Gate de Qualidade)
5. **Como executamos?** (O Protocolo)

Cada seção abaixo responde a uma dessas perguntas de forma exaustiva.

---

## 2. O DATASET DE CALIBRAÇÃO (O Laboratório)

### 2.1. Filosofia

A calibração será realizada em um dataset reduzido e **estritamente representativo** do mercado. A escolha de 6 meses específicos (ao invés dos 18 meses completos) permite iteração rápida sem sacrificar a representatividade, pois os meses foram selecionados para cobrir todos os regimes de mercado.

### 2.2. Os 6 Meses Representativos

| # | Mês | Regime WIN | Regime WDO | Justificativa da Escolha |
|:-:|:---:|:----------:|:----------:|--------------------------|
| 1 | **Dez/2024** | Tendência | Tendência | Único mês com tendência forte em ambos os ativos. Volatilidade relativa WIN=1.69%, WDO=1.69%. Direcionalidade alta (0.42-0.42). |
| 2 | **Ago/2024** | Tendência | Normal | Mês de alta volatilidade no WIN (vol=1.40%). Amplitude mensal de 499 pts no WDO. Dias explosivos: 18-22%. |
| 3 | **Fev/2025** | Consolidação | Consolidação | Único mês com consolidação clara em ambos os ativos. Direcionalidade baixa (0.08-0.08). Poucos dias explosivos (5%). |
| 4 | **Out/2024** | Consolidação | Normal | Consolidação no WIN (direcionalidade 0.10), range estreito no WDO. Dias explosivos: 4%. |
| 5 | **Mai/2024** | Normal | Normal | Mês de comportamento padrão. Volatilidade média (0.81% WIN, 0.81% WDO). Sem extremos. |
| 6 | **Jul/2025** | Normal | Normal | Mês de comportamento padrão recente (2025). Volatilidade média (1.10%). Garante que o dataset não é enviesado para 2024. |

### 2.3. Características do Dataset

| Métrica | Valor |
|---------|:-----:|
| Total de dias úteis | ~130 |
| Total de barras M5 por ativo | ~14.000 |
| Cobertura temporal | 2024 (4 meses) + 2025 (2 meses) |
| Regimes cobertos | 2 Tendência + 2 Consolidação + 2 Normal |
| Velocidade de processamento | ~1/3 do IS completo |

### 2.4. Regra de Expansão

As instâncias que passarem no laboratório de 6 meses serão posteriormente validadas nos **18 meses completos do In-Sample** (Jul/2023 a Dez/2024) para confirmar a robustez em escala maior. Somente depois disso avançam para o Out-of-Sample (Jan/2025 a Jul/2026).

### 2.5. Divisão IS/OOS (Regra Inviolável)

| Período | Função | Datas |
|---------|--------|-------|
| **In-Sample (IS)** | Calibração | Jul/2023 a Dez/2024 |
| **Out-of-Sample (OOS)** | Validação Cega | Jan/2025 a Jul/2026 |

> **O período OOS é INTOCÁVEL durante a calibração.** Se uma estratégia for bem no IS mas quebrar no OOS, ela será descartada — nunca recalibrada com dados do OOS.

---

## 3. OS PARÂMETROS CALIBRÁVEIS

A calibração testa tanto os **gatilhos de entrada** quanto a **gestão da posição (saída)**. Esta é uma lição aprendida: a SM2 mostrou que trades com MFE alto (128 pts) mas lucro realizado baixo (46 pts) indicam que o edge existe na entrada, mas está sendo desperdiçado pela saída.

### 3.1. Parâmetros de Entrada (Específicos por Estratégia)

#### SM1 — A Clássica

| Parâmetro | O que controla | Range WIN | Range WDO | Steps |
|-----------|----------------|:---------:|:---------:|:-----:|
| `body_ratio_min` | % mínimo de corpo no candle de força | 55% a 85% | 55% a 85% | 5 |
| `range_multiplier` | Amplitude mínima vs média (quantas vezes maior que o ATR) | 1.0 a 2.0 | 1.0 a 2.0 | 5 |
| `min_range_forca` | Amplitude mínima absoluta em pontos | 80 a 200 pts | 3 a 12 pts | 5 |
| `zona_tolerancia` | Offset da zona de briga (distância da entrada ao PR) | 10 a 40 pts | 0.5 a 3 pts | 4 |

#### SM2 — Trade da Bunda

| Parâmetro | O que controla | Range | Steps |
|-----------|----------------|:-----:|:-----:|
| `min_payoff` | Risco:Retorno mínimo aceitável para entrar | 0.6 a 1.5 | 5 |
| `max_candles_bandeira` | Máximo de barras permitidas no recuo (paciência) | 3 a 8 barras | 4 |
| `max_depth_pct` | Profundidade máxima do recuo (% do candle de força) | 40% a 70% | 4 |
| `min_range_forca` | Amplitude mínima do candle de força | 80 a 200 pts (WIN), 3 a 12 pts (WDO) | 5 |

#### SM3 — Momentum

| Parâmetro | O que controla | Range WIN | Range WDO | Steps |
|-----------|----------------|:---------:|:---------:|:-----:|
| `limiar_assimetria` | Multiplicador para detectar assimetria de volume | 1.5 a 3.0 | 1.5 a 3.0 | 5 |
| `stop_financeiro` | Stop fixo em pontos | 80 a 250 pts | 3 a 15 pts | 5 |
| `max_voltadinha_pct` | % máximo de retração permitido (pavio contra) | 15% a 45% | 15% a 45% | 4 |

#### SM4 — Pedala Robinho

| Parâmetro | O que controla | Range | Steps |
|-----------|----------------|:-----:|:-----:|
| `range_multiplier_10q` | Multiplicador para detectar a isca (barra anormal) | 1.8 a 3.5 | 5 |
| `max_candles_falha` | Tempo máximo para confirmar a falha da isca | 1 a 4 barras | 4 |

### 3.2. Parâmetros de Saída (Universais — Todas as Estratégias)

Estes parâmetros controlam **como protegemos o lucro** e **quando desistimos de um trade**:

| Parâmetro | Valores no Grid | O que faz | Por que é importante |
|-----------|:---------------:|-----------|----------------------|
| **Trailing Stop** | OFF, 1R, 1.5R, 2R | Quando o trade atinge N vezes o risco a favor, o stop é movido para breakeven (ou para lucro mínimo). | Protege o MFE — impede que um trade que estava +128 pts volte e vire -38 pts de perda. |
| **Time Stop** | 10, 15, 20, 30 barras | Se o preço não atingiu o alvo após N barras, o trade é encerrado no preço atual. | Libera capital para o próximo setup. Trades que ficam "parados" consomem margem sem gerar retorno. |

**Explicação do Trailing Stop em detalhe:**

O trailing funciona assim: se o risco inicial do trade é de 50 pts (distância entry→stop), e o trailing está configurado em "1R":
- Quando o trade atinge +50 pts de lucro (1× o risco), o stop é movido para o preço de entrada (breakeven)
- A partir daí, o trade não pode mais dar prejuízo — no pior caso, sai no zero
- Se configurado em "1.5R": o stop só move quando o trade atinge +75 pts (1.5× o risco)
- Se configurado em "2R": o stop só move quando o trade atinge +100 pts (2× o risco)

---

## 4. O MÉTODO DE AVALIAÇÃO (Anti-Overfitting)

### 4.1. A Métrica Primária

O **Profit Factor (PF)** é a métrica primária para ranquear combinações de parâmetros:

> **PF = Soma de todos os lucros ÷ Soma de todas as perdas**

Um PF de 1.30 significa: para cada R$ 1,00 que o sistema perde, ele ganha R$ 1,30.

### 4.2. A Regra do Platô Multivariado (Anti-Overfitting)

O melhor PF isolado **nunca** será escolhido cegamente. O processo é:

1. **Rodar o grid completo** — todas as combinações de parâmetros.
2. **Isolar o Top 10** — as 10 combinações com maior Profit Factor.
3. **Analisar concentração por parâmetro:**
   - Se **≥ 70% do Top 10** usa o mesmo valor para um parâmetro → **PLATÔ CONFIRMADO**. Esse valor é robusto e será adotado.
   - Se o Top 10 está disperso (valores diferentes sem padrão) → **RUÍDO**. O parâmetro será mantido no valor padrão conservador da apostila do João Homem.
4. **Verificar estabilidade:** Dentro do platô, a variação de PF entre as combinações deve ser ≤ 15%. Se a variação for maior, o platô é falso.

### 4.3. O que é um Platô (Explicação Visual)

Imagine um mapa de calor onde o eixo X é `body_ratio` e o eixo Y é `range_multiplier`, e a cor é o PF:

- **Agulha (ruim):** Apenas 1 ponto vermelho (PF alto) cercado de azul (PF baixo). Isso é overfitting — funciona apenas com parâmetros exatos que provavelmente não se repetirão no futuro.
- **Platô (bom):** Uma região inteira vermelha (PF alto). Mesmo que o parâmetro erre um pouco para cima ou para baixo, o sistema continua lucrativo. Isso é edge real.

### 4.4. Critério de Densidade

Pelo menos **30% das combinações testadas** no grid devem ter PF > 1.0 (breakeven). Se uma estratégia só dá lucro em 2-3 combinações específicas e perde em todas as outras, ela não tem edge real — é apenas ruído estatístico.

---

## 5. O GATE DE QUALIDADE (Critérios de Aprovação)

### 5.1. As Duas Faixas de Aprovação

Para que uma instância seja classificada, ela deve atender simultaneamente a três métricas. A classificação determina quanto capital o Portfolio Manager alocará na Onda 2:

| Classificação | Profit Factor | Win Rate | Trades (6 meses) | Alocação futura |
|:-------------:|:-------------:|:--------:|:-----------------:|:---------------:|
| **APROVADA — Prioridade Alta** | **≥ 1.40** | **≥ 30%** | **≥ 15** | Capital máximo (o PM prioriza estas) |
| **APROVADA — Prioridade Normal** | **≥ 1.30** | **≥ 30%** | **≥ 15** | Capital padrão |
| **REPROVADA** | < 1.30 | ou < 30% | ou < 15 | Zero alocação (não opera) |

### 5.2. Explicação de Cada Métrica

**Profit Factor ≥ 1.30 (mínimo) / ≥ 1.40 (prioridade alta):**
Representa a eficiência do sistema. O valor 1.30 é a margem de segurança para absorver custos reais (slippage, corretagem, degradação). O valor 1.40 indica um edge mais forte que sobrevive mesmo em condições adversas.

**Win Rate ≥ 30%:**
Representa a frequência de acerto. Com WR=30%, a cada 10 trades, 3 são vencedores. Isso é psicologicamente sustentável — sequências de 7 perdas seguidas são possíveis mas raras (8.2% de probabilidade). Com trailing stop calibrado, 30% é um piso realista e saudável.

**Trades ≥ 15 (em 6 meses):**
Representa a significância estatística. Com menos de 15 trades, não é possível distinguir entre edge real e sorte. Equivale a ~2.5 trades por mês, o que é o mínimo para justificar alocação de capital.

### 5.3. Regra de Reprovação

Instâncias que não atingirem o Gate de Qualidade após a calibração exaustiva de entrada E saída serão marcadas como **REPROVADAS**. Elas:
- Não serão deletadas do código (podem ser revisitadas no futuro com mais dados)
- Não receberão alocação do Portfolio Manager na Onda 2
- Não avançarão para a validação OOS

---

## 6. O PROTOCOLO DE EXECUÇÃO

### 6.1. Antes de Cada Rodada de Calibração

Obrigatoriamente:
1. **Reler este Documento de Métrica Master** (regra inviolável).
2. Confirmar que o dataset de 6 meses representativos está carregado corretamente.
3. Confirmar que o `grid_search_engine.py` implementa a busca por Platô Multivariado.
4. Confirmar que os parâmetros de saída (trailing + time stop) estão incluídos no grid.

### 6.2. Durante a Execução

1. Rodar o grid search com **todas as combinações** (entrada × saída).
2. Salvar o JSON completo com todos os resultados (nunca descartar dados).
3. Aplicar a Regra do Platô Multivariado para selecionar parâmetros.
4. Aplicar o Gate de Qualidade para classificar a instância.

### 6.3. Após Cada Rodada

1. Registrar o resultado no log de calibração (instância, parâmetros, PF, WR, trades, classificação).
2. Se APROVADA: marcar para expansão ao IS completo (18 meses).
3. Se REPROVADA: documentar o motivo e seguir para a próxima instância.

### 6.4. Ordem de Execução das Estratégias

| Ordem | Estratégia | Instâncias | Estimativa de tempo |
|:-----:|------------|:----------:|:-------------------:|
| 1 | SM1 — A Clássica | 6 | ~2 horas |
| 2 | SM2 — Trade da Bunda | 4 (excluindo 2.5 e 2.6 que dependem de gate_macro) | ~1.5 horas |
| 3 | SM3 — Momentum | 5 | ~2 horas |
| 4 | SM4 — Pedala Robinho | 4 | ~1.5 horas |

---

## 7. GLOSSÁRIO

| Termo | Definição |
|-------|-----------|
| **Profit Factor (PF)** | Soma dos lucros ÷ Soma das perdas. PF > 1.0 = lucrativo. |
| **Win Rate (WR)** | % de trades que terminaram em lucro. |
| **Platô** | Região do grid onde múltiplas combinações de parâmetros geram PF similar (variação ≤ 15%). Indica robustez. |
| **Agulha** | Ponto isolado no grid com PF alto cercado de PF baixo. Indica overfitting. |
| **Trailing Stop** | Mecanismo que move o stop para breakeven (ou lucro) após o trade atingir N× o risco a favor. |
| **Time Stop** | Encerramento forçado do trade após N barras sem atingir o alvo. |
| **MFE** | Maximum Favorable Excursion — o máximo de lucro que o trade atingiu antes de fechar. |
| **MAE** | Maximum Adverse Excursion — a máxima perda que o trade sofreu antes de fechar. |
| **IS (In-Sample)** | Período de dados usado para calibrar parâmetros. |
| **OOS (Out-of-Sample)** | Período de dados reservado para validação cega (nunca usado na calibração). |
| **Gate de Qualidade** | Conjunto de critérios mínimos que uma instância deve atingir para ser aprovada. |
| **Densidade** | % de combinações no grid com PF > 1.0. Indica se o edge é real ou ruído. |

---

## 8. HISTÓRICO DE VERSÕES

| Versão | Data | Alteração |
|:------:|:----:|-----------|
| 1.0 | 20/07/2026 | Criação inicial |
| 2.0 | 20/07/2026 | WR elevado de 25% para 30%. Adicionadas duas faixas de aprovação (Prioridade Alta ≥ 1.40, Normal ≥ 1.30). Adicionados parâmetros de saída (trailing + time stop). |

---

> **Este documento é a base imutável do projeto. Qualquer dúvida durante a execução deve ser resolvida consultando este documento primeiro.**
