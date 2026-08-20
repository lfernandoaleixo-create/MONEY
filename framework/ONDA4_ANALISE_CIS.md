# Análise dos CIs — Onda 4 (SM10, SM11, SM12)

## SM10 — Major Trend Reversal (MTR)
- **Conceito:** Opera reversões de tendência major. Detecta exaustão de tendência (clímax, wedge, parabólica), espera TL break + teste do extremo, e entra na reversão.
- **Instâncias:** 6 (10.1-10.6), sendo 10.1/10.2 puras (WIN/WDO), 10.3/10.4 com macro, 10.5/10.6 com tape reading.
- **Implementáveis sem dados externos:** 10.1 (WIN) e 10.2 (WDO) — as puras.
- **Instâncias 10.3-10.6:** Dependem de [GATE_CEREBRO_PENDENTE] (macro divergence, tape reading). NÃO implementáveis no backtest.
- **Complexidade:** ALTA — exige detecção de exaustão, TL break, teste de extremo, signal bar forte.
- **Vetos:** 11 vetos (tight channel, signal bar fraca, R:R inadequado, 1º toque EMA20, etc.)
- **Saída:** Scale out 50% em 1:1, runner até measured move. Trail atrás de major pivots.

## SM11 — Wedge / Cunha
- **Conceito:** Opera reversões/continuações em padrões de 3 pushes (cunha). Detecta 3 pushes com overlap, espera signal bar no push 3, entra contra a cunha.
- **Instâncias:** 6 (11.1-11.6) — Flag, Reversal, Parabolic, Nested, Failed, Triangle.
- **Implementáveis:** 11.1 (Wedge Flag), 11.2 (Wedge Reversal), 11.3 (Parabolic), 11.5 (Failed Wedge).
- **Complexidade:** ALTA — exige contagem de pushes, detecção de overlap, parabólica.
- **Vetos:** Tight channel, assimetria, breakout interno, always-in contra.
- **Saída:** Stop no extremo do push 3. Alvo = retorno ao início do canal (flag) ou measured move.

## SM12 — Spike & Channel
- **Conceito:** Opera continuações dentro de canais formados após spike inicial. Detecta spike (1-5 barras fortes), depois opera pullbacks dentro do canal resultante.
- **Instâncias:** 6 (12.1-12.6) — TFO, Micro Canal, Padrão, Dueling Lines, Fade Overshoot, Retorno.
- **Implementáveis:** 12.1 (TFO), 12.2 (Micro Canal), 12.3 (Padrão), 12.5 (Fade Overshoot).
- **Complexidade:** MÉDIA-ALTA — spike detection é relativamente simples, canal é mais complexo.
- **Vetos:** Canal sujo, 3 pushes, TL break, TTR, exaustão, 1ª reversão tight, breakout late, horário.
- **Saída:** Measured move (1.0× spike) ou EMA20 (scalp no overshoot).

## Decisão de Implementação

**Prioridade:** SM10 e SM11 são os mais complexos mas também os mais diferenciados (reversão e cunha). SM12 é mais parecido com SM6/SM7 (continuação em tendência).

**Plano:** Implementar SM10 (10.1/10.2) e SM11 (11.1/11.2) primeiro — são os mais diferentes do que já temos e diversificam o portfólio com operações de reversão.

**Observação:** As instâncias com [GATE_CEREBRO_PENDENTE] (macro, tape reading) ficam para quando tivermos dados de fluxo. Implementamos apenas as versões "puras" baseadas em price action.
