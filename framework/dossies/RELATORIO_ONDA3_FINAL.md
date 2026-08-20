# Relatório Final — Onda 3 (SM8 Range Fader + SM9 Breakout Mode)

**Autores:** Manos e Fernando
**Data:** 01/08/2026
**Período de Backtest:** 6 Meses Representativos (13.824 barras M5 por ativo)
**Ativos:** WIN (Índice) e WDO (Dólar)

---

## 1. Resumo Executivo

Concluímos a calibração final das duas estratégias da **Onda 3** — SM8 (Range Fader) e SM9 (Breakout Mode) — com resultados excepcionais, especialmente no WDO.

A **SM8** opera o **failed breakout** em Trading Range: detecta zonas laterais (EMA flat + alto overlap + reversões frequentes), espera um rompimento falso do extremo, e entra na direção oposta (fade). Após calibração e teste de melhorias, o **trail BE agressivo (0.5R)** foi a melhoria que mais adicionou valor, elevando o PF de 1.36 para **1.82**.

A **SM9** opera o **breakout de compressão** com OCO bilateral: detecta zonas de compressão (range apertado < 1.2 ATR com alto overlap), arma ordens stop acima e abaixo, e entra na direção do rompimento com alvo de measured move. A SM9 WDO alcançou **PF=2.03** com 50 trades — o melhor resultado de todo o projeto.

Diferentemente das Ondas 1 e 2, a **Onda 3 brilhou no WDO** — o dólar futuro é ideal para operações de range e compressão.

---

## 2. Resultados Finais por Estratégia

### SM8 — Range Fader (Failed Breakout em Trading Range)
A SM8 captura reversões em zonas laterais. O trader espera o mercado "furar" o extremo do range e falhar, entrando na direção oposta com stop além do rompimento e alvo no extremo oposto.

| Instância | Profit Factor | Trades | Win Rate | Stop | Alvo | Melhoria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| WIN (Reprovado) | < 1.30 | — | — | — | — | — |
| **WDO (Aprovado)** | **1.82** | 45 | 35.6% | Estrutural + 0.2 ATR | 2.0× Risco | Trail BE 0.5R |

*Nota: O WR de 35.6% é compensado pelo payoff de 2:1 e pelo trail BE agressivo que protege lucros cedo. A SM8 funciona no WDO porque o dólar tem ranges laterais mais definidos e previsíveis que o índice.*

### SM9 — Breakout Mode (Compressão + OCO Bilateral)
A SM9 captura expansões de volatilidade após zonas de compressão. O modo OCO bilateral garante que entramos na direção certa independente de viés.

| Instância | Profit Factor | Trades | Win Rate | Stop | Alvo | Melhoria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **WIN (Aprovado)** | **1.64** | 39 | 71.8% | Estrutural (extremo oposto) | 1.0× Measured Move | Nenhuma |
| **WDO (Aprovado)** | **2.03** | 50 | 46.0% | Estrutural (extremo oposto) | 2.0× Measured Move | Hora 9h30-16h30 |

*Nota: A SM9 WIN tem WR excepcional de 71.8% porque o measured move 1.0× é conservador (alvo = altura da compressão). A SM9 WDO com MM 2.0× tem WR menor (46%) mas payoff muito superior, resultando em PF=2.03.*

---

## 3. Melhorias Testadas

Foram testadas **43 variações** (15 por instância aprovada) cobrindo 4 frentes:

| Frente | SM8 WDO | SM9 WIN | SM9 WDO |
| :--- | :--- | :--- | :--- |
| **Filtro de Horário** | Manhã melhorou PF mas cortou trades | Sem efeito | 9h30-16h30 melhorou (+4.6%) |
| **Target/MM** | RR 2.0 já é ótimo | MM 1.0 já é ótimo | MM 2.0 já é ótimo |
| **Time Stop** | TS=4 marginal | Sem efeito | TS=4 já é ótimo |
| **Trail BE** | **0.5R melhorou +33.8%** | Piorou | Sem efeito |

**Conclusão:** O trail BE agressivo (0.5R) na SM8 foi a grande descoberta — proteger lucros cedo em operações de fade é crucial. Na SM9, o baseline já é ótimo.

---

## 4. Projeção de Portfólio (10 Minis, 6 Meses)

| Estratégia | Ativo | Trades | Net | MaxDD | PF |
| :--- | :--- | :--- | :--- | :--- | :--- |
| SM8 Range Fader | WDO | 45 | R$ 10.547 | R$ 6.380 | 1.82 |
| SM9 Breakout Mode | WIN | 39 | R$ 3.446 | R$ 1.966 | 1.64 |
| SM9 Breakout Mode | WDO | 50 | R$ 11.498 | R$ 2.716 | 2.03 |
| **TOTAL Onda 3** | — | **134** | **R$ 25.492** | — | — |

**Retorno:** 18,2% sobre R$ 140k em 6 meses (~36,4% a.a.)
**Frequência:** ~22 trades/mês (volume excelente)

---

## 5. Comparativo com Ondas Anteriores

| Onda | Estratégias | Trades | Net (6m, 10 minis) | Retorno |
| :--- | :--- | :--- | :--- | :--- |
| Onda 1 | SM1, SM2, SM3, SM5 | 154 | R$ 16.348 | 11,7% |
| Onda 2 | SM6, SM7 | 77 | R$ 5.625 | 4,0% |
| **Onda 3** | **SM8, SM9** | **134** | **R$ 25.492** | **18,2%** |
| **TOTAL ACUMULADO** | **7 estratégias** | **365** | **R$ 47.465** | **33,9%** |

---

## 6. Conclusões e Próximos Passos

1. **A Onda 3 é a mais rentável do projeto:** R$ 25.492 em 6 meses com 134 trades — superando as Ondas 1 e 2 combinadas em net absoluto.
2. **O WDO finalmente encontrou edge:** SM8 e SM9 são ideais para o dólar (ranges definidos + compressões frequentes). Isso diversifica o portfólio que antes era 100% WIN.
3. **SM9 WDO é a melhor instância do projeto:** PF=2.03, 50 trades, WR=46% — edge robusto e consistente.
4. **Trail BE agressivo funciona para fades:** Proteger lucros em 0.5R é a chave para operações contra-tendência (SM8).
5. **Portfólio acumulado (7 estratégias):** 365 trades em 6 meses (~61/mês), R$ 47.465 de resultado — 33,9% sobre R$ 140k.

**Recomendação:** O portfólio está maduro para validação OOS. Com 7 estratégias gerando 61 trades/mês em 2 ativos, temos diversificação e volume adequados para operação real.
