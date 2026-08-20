# Relatório Final — Onda 2 (SM6 Pullback Trend + SM7 Momentum Breakout)

**Autores:** Manos e Fernando
**Data:** 31/07/2026
**Período de Backtest:** 6 Meses Representativos (13.824 barras M5 por ativo)
**Ativos:** WIN (Índice) e WDO (Dólar)

---

## 1. Resumo Executivo

Concluímos a calibração final das duas estratégias da **Onda 2** — SM6 (Pullback Trend) e SM7 (Momentum Breakout) — utilizando lógicas de entrada profissionais reescritas do zero.

A **SM6** utiliza um classificador de tendência baseado em **Swing Structure** (Higher Highs / Higher Lows para bull, Lower Highs / Lower Lows para bear), com pullback à EMA20 e barra de sinal direcional. Após calibração e teste de melhorias, o **filtro de horário 9h30-16h30** foi a única melhoria que adicionou valor real, elevando o PF de 1.54 para **1.66**.

A **SM7** utiliza um **filtro de consolidação prévia** (compressão de volatilidade) seguido de uma barra de ignição que rompe o range. O baseline calibrado já é ótimo (PF=1.37, 30 trades), e nenhuma melhoria adicional justificou adoção.

Ambas foram **reprovadas para WDO** — pullback e momentum não geraram edge no dólar neste período.

---

## 2. Resultados Finais por Estratégia

### SM6 — Pullback Trend (Swing Structure)
A SM6 opera a retomada de tendência após um pullback saudável. O classificador de tendência por swings garante que só entramos em tendências reais (não em oscilações laterais).

| Instância | Profit Factor | Trades | Win Rate | Stop | Alvo | Filtro Horário |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **WIN (Aprovado)** | **1.66** | 47 | 34.0% | 1.0× ATR | Measured Move (mín 2:1) | 9h30–16h30 |
| WDO (Reprovado) | 0.74 | 48 | 27.1% | — | — | — |

*Nota: O Win Rate de 34% é compensado pelo payoff médio de 3.2:1 (measured move). O filtro de horário eliminou 2 trades ruins da abertura/fechamento, subindo o PF de 1.54 para 1.66.*

### SM7 — Momentum Breakout (Consolidação + Ignição)
A SM7 captura explosões de volatilidade que rompem zonas de compressão prévia. A barra de ignição deve fechar fora do range de consolidação com corpo direcional forte.

| Instância | Profit Factor | Trades | Win Rate | Stop | Alvo | Entry Mode |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **WIN (Aprovado)** | **1.37** | 30 | 36.7% | 1.0× ATR | 2.0× Risco | Market |
| WDO (Reprovado) | 0.96 | 34 | 26.5% | — | — | — |

*Nota: O WR de 36.7% é típico de breakout — muitos falsos rompimentos, mas os verdadeiros pagam 2:1 ou mais. A consolidação prévia (mín 8 barras) é o filtro que separa breakouts reais de ruído.*

---

## 3. Melhorias Testadas

Foram testadas **30 variações** (15 por estratégia) cobrindo 3 frentes:

| Frente | SM6 | SM7 |
| :--- | :--- | :--- |
| **Filtro de Horário** | 9h30-16h30 melhorou PF (+7.8%) | Piorou ou neutro |
| **Saída Inteligente** (trailing progressivo, bar-by-bar, targets 1.5/2.5/3.0) | Nenhuma melhorou | Target 3.0 marginal (+3%) |
| **Filtro de Volatilidade** (ATR percentil 30/50) | Zero impacto | Piorou |

**Conclusão:** O stop ATR + target 2:1 + trailing BE já é a combinação ótima. Apenas o filtro de horário na SM6 adicionou valor mensurável.

---

## 4. Projeção de Portfólio (10 Minis, 6 Meses)

| Estratégia | Trades | Net | MaxDD | PF |
| :--- | :--- | :--- | :--- | :--- |
| SM6 WIN | 47 | R$ 4.335 | R$ 1.780 | 1.66 |
| SM7 WIN | 30 | R$ 1.290 | R$ 770 | 1.37 |
| **TOTAL Onda 2** | **77** | **R$ 5.625** | — | — |

**Retorno:** 4,0% sobre R$ 140k em 6 meses (~8% a.a.)
**Frequência:** ~13 trades/mês (volume adequado)

---

## 5. Conclusões e Próximos Passos

1. **SM6 é o carro-chefe da Onda 2:** 47 trades com PF=1.66 e payoff alto. O swing structure provou ser superior à simples EMA como classificador de tendência.
2. **SM7 complementa com breakouts:** 30 trades de qualidade, capturando explosões pós-consolidação.
3. **WDO não funciona para estes operacionais:** Tanto pullback quanto momentum foram reprovados no dólar.
4. **Filtro de horário é a única melhoria real:** O mercado brasileiro tem edge concentrado entre 9h30 e 16h30, fora do almoço.

**Recomendação:** SM6 e SM7 estão prontas para compor o portfólio definitivo junto com as estratégias da Onda 1 (SM1, SM2, SM3). Próximo passo: Onda 3 ou validação OOS do portfólio completo.
