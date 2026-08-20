# EXTRAÇÃO DE REQUISITOS — SM9 a SM12

## SM9 (Breakout Mode / Compressão) — 4 instâncias
### Requisitos para o Engine:
1. **Indicadores:** EMA20, VWAP, Prev Day High/Low, ATR, pattern_height
2. **Detecção de Padrão:** is_pattern_ii, is_pattern_ttr, is_pattern_triangle, is_opening_range, is_pullback(>=20), is_ledge
3. **REQUISITO CRÍTICO — OCO BILATERAL:** Duas ordens Stop simultâneas (compra e venda). Quando uma é executada, a outra é automaticamente cancelada
4. **4 Modos de Entrada:** BILATERAL_OCO, BREAKOUT_PULLBACK, BUY_SELL_THE_CLOSE, FRONT_RUNNING
5. **Stop:** Estrutural (extremo oposto da compressão) OU Apertado (extremo da barra de ignição) + Time Stop (3-5 barras)
6. **REQUISITO CRÍTICO — DOUBLE STOP (Reversão + Dobragem):** Se stop atingido rapidamente → reverter posição E dobrar lote
7. **Alvo:** Measured Move da compressão, 2x altura da compressão (opening range)
8. **Scale Out:** Parametrizável (50-80% no primário, restante no secundário)
9. **Gestão Especial:**
   - Lote reduzido pela metade no modo OCO (risco bilateral)
   - Trailing estrutural (abaixo do último higher low)
   - Regra Aranha (3-5 barras pequenas a favor + 1 grande contra → sair)
   - Regra "Limit Order Traders" (transição de volta para TR → sair)
   - Regra 80/50 da Abertura (aguentar pullback 5-10 barras)
10. **Vetos:** 11 condições (barb wire, espaço insuficiente, FT ruim, 2nd leg trap, exaustão, bull channel upside, estética ruim, vácuo, padrão pequeno, final flag, origem ruim)
11. **Conflitos de Portfólio:**
    - WINxWDO: Reduzir lote pela metade
    - SM7→SM9: Sequenciais (spike→compressão), sem conflito
    - SM8 vs SM9: Priorizar SM9 se origem boa, senão SM8
    - SM11 vs SM9: SM9 em tendência, SM11 em TR

## SM10 (Major Trend Reversal - MTR) — 6 instâncias
### Requisitos para o Engine:
1. **Indicadores:** EMA20, Trendlines, Swing Pivots, Daily Range
2. **Detecção de Padrão:** is_trend_exhausted, is_tl_break, is_test_of_extreme, is_signal_bar_strong, is_minor_reversal
3. **REQUISITO — MÁQUINA DE ESTADOS EXPANDIDA:** IDLE → TREND_EXHAUSTED → TL_BREAK_CONFIRMED → TEST_IN_PROGRESS → ARMED → POSITIONED → FINISHED
4. **3 Modos de Entrada:** CLASSIC (STOP), SECOND_ENTRY (STOP), ADVANCED (LIMIT com confluência dupla)
5. **REQUISITO — REARME AUTOMÁTICO:** Se ordem expirou (1 barra) mas premissa mantida → rearmar na próxima signal bar
6. **Stop:** 3 Camadas (Técnico, Estrutural, Emergência financeira)
7. **Alvo:** R:R mínimo OBRIGATÓRIO 2:1 (aborta se < 2:1), Scale Out 50/50
8. **Gestão Especial:**
   - Trailing atrás de Major Pivots
   - Saída por lateralização + PERMITIR REENTRADA se premissa viva
   - Proibição de Scale-in (MTR é baixa probabilidade)
   - Saída antecipada se flag forte contra posição
9. **Vetos:** 11 condições (tight channel, signal bar fraca, R:R inadequado, 1º toque EMA20, wedge sem TL break, sobreposição >75%, fim do dia, range do dia atingido, gaps entre legs, realização vs reversão, padrão curto)
10. **Conflitos de Portfólio:**
    - WINxWDO: Limitar exposição direcional
    - SM10 vs SM12: SM10 tem PRECEDÊNCIA sobre exaustão de canal
    - Complementaridade: SM7 opera TL Break, SM10 opera Teste do Extremo

## SM11 (Wedge / Cunha) — 6 instâncias
### Requisitos para o Engine:
1. **Indicadores:** Contagem de pushes, overlap de barras, TCL (Trend Channel Line)
2. **Detecção de Padrão:** is_three_pushes, is_overlap, is_wedge, is_parabolic_wedge, is_nested_wedge, is_triangle_wedge
3. **REQUISITO — ESTADO "COUNTING":** A instância conta pushes progressivamente (1→2→3) antes de armar
4. **Tipo de Ordem:** STOP (padrão) ou LIMIT (na TCL para parabolic wedge)
5. **Stop:** Extremo do push 3 + 1 tick (Camada 1) ou extremo da micro-wedge (Camada 2 reduzido)
6. **Alvo:** Retorno ao extremo da tendência antes do wedge, Measured Move
7. **Scale Out:** 50/50
8. **Gestão Especial:**
   - Saída por wedge a favor (se forma wedge na direção do lucro → realizar no push 3)
   - Gestão agressiva para reversão (se entry bar fecha contra → sair BE/small loss)
   - Give-up bars: Se não aparecem em 3 barras → abortar (parabolic wedge)
   - STOP-AND-REVERSE (Failed Wedge 11.5): Se 11.2 falhou → virar a mão
   - Reinício de contagem: Se breakout forte dentro do wedge → zera contagem de pushes
9. **Vetos:** 4 condições base + 6 adicionais para reversão (tight channel, assimetria, breakout interno, always in contra, sem TL break, trend day forte, sem fraqueza, tamanho insuficiente, barras fortes contra, horário)
10. **Conflitos de Portfólio:**
    - WINxWDO: Limitar exposição
    - SM11 + SM10: Confluência máxima (wedge + MTR)
    - SM11 vs SM8: SM11 tem precedência para rompimento em extremo de TR

## SM12 (Spike & Channel) — 6 instâncias
### Requisitos para o Engine:
1. **Indicadores:** EMA20, Trendlines, spike_size, count_pushes, TCL
2. **Detecção de Padrão:** is_spike, is_micro_channel, is_tight_channel, is_broad_channel, is_overshoot
3. **REQUISITO — MÁQUINA DE ESTADOS TRANSVERSAL (CICLO DE VIDA):** IDLE → SPIKE_DETECTED → CHANNEL_TIGHT → CHANNEL_BROAD → EXHAUSTION_WARNING
4. **Tipo de Ordem por Fase:** STOP em tight channel, LIMIT em broad channel (H2/L2 na EMA20 ou Trendline)
5. **Stop por Fase:** Minor low (tight), Major low (broad)
6. **Alvo:** Measured Move (1x spike_size), retorno à EMA20 (fade overshoot)
7. **Scale In (Broad Channel):** 30% na EMA20, 70% na Trendline (REQUISITO: múltiplas ordens LIMIT escalonadas)
8. **Gestão Especial:**
   - Handoff SM7→SM12: SM7 opera o spike, SM12 assume o canal
   - Saída quando canal vira TR (channel_becomes_TR)
   - Fade the Overshoot: Scalp LIMIT até EMA20, máximo 3 barras (time stop)
   - Trend from the Open: Entrada agressiva nas primeiras 1-3 barras do dia
   - Retorno à Origem: Alvo magnético = origem do canal (mínima do 1º pullback)
9. **Vetos:** 11 condições (canal sujo, three pushes/exaustão, TL break, TTR, give-up bar, 1ª reversão tight, breakout late, vira TR, horário)
10. **Conflitos de Portfólio:**
    - WINxWDO: Limitar exposição
    - SM12 vs SM10: SM10 tem precedência em exaustão
    - SM12 vs SM7: SM12 tem precedência em overshoot; SM7 em ignição com volume

---

# CONSOLIDAÇÃO: LACUNAS DO BLUEPRINT V2

## LACUNAS IDENTIFICADAS (O que o Blueprint V2 NÃO cobria):

### 1. ORDENS OCO BILATERAIS (SM9)
O engine precisa suportar DUAS ordens Stop simultâneas (compra e venda) com cancelamento automático da oposta. O Blueprint V2 não mencionava isso.

### 2. STOP-AND-REVERSE (SM8, SM9, SM11)
Três SMs exigem que o engine feche uma posição perdedora E abra uma nova na direção oposta automaticamente, às vezes dobrando o lote. O Blueprint V2 não cobria.

### 3. REARME AUTOMÁTICO DE ORDENS (SM6, SM10)
Se uma ordem Stop expira (validade de 1-3 barras) mas a premissa (classificador) continua válida, o engine deve rearmar automaticamente na próxima signal bar. O Blueprint V2 não cobria.

### 4. REENTRADA APÓS SAÍDA (SM10)
Se o trade foi encerrado por lateralização (0x0) mas a premissa permanece viva, o engine deve permitir reentrada. O Blueprint V2 não cobria.

### 5. COMUNICAÇÃO INTER-INSTÂNCIAS (SM4, SM6, SM7, SM8, SM9, SM10, SM11, SM12)
O engine precisa de um "Árbitro de Portfólio" que:
- Resolve conflitos de direção (SM6 vs SM7, SM8 vs SM9, SM10 vs SM12)
- Impede exposição dupla (SM8 vs SM4 = mesmo trade)
- Aplica trava disciplinar (SM4 desliga se SM1 E SM4 perderam no dia)
- Limita exposição WINxWDO (não alavancar duplo)
- Gerencia handoffs (SM7→SM12, SM12→SM10)
O Blueprint V2 mencionava vagamente "o Cérebro resolve na Etapa 6" mas não especificava o mecanismo.

### 6. MÁQUINAS DE ESTADO EXPANDIDAS (SM10, SM11, SM12)
Além do fluxo básico IDLE→ARMED→POSITIONED→FINISHED, existem estados intermediários:
- SM10: TREND_EXHAUSTED, TL_BREAK_CONFIRMED, TEST_IN_PROGRESS
- SM11: COUNTING (conta pushes progressivamente)
- SM12: SPIKE_DETECTED, CHANNEL_TIGHT, CHANNEL_BROAD, EXHAUSTION_WARNING
O Blueprint V2 só cobria 5 estados.

### 7. SCALE-IN (SM6, SM7, SM8, SM12)
Além de Scale-Out (parciais de saída), vários SMs exigem Scale-In (adicionar lote após entrada). O engine precisa suportar adição de lote com recálculo de preço médio e stop médio.

### 8. TIME STOP (SM8, SM9, SM12)
Saída forçada após N barras sem atingir alvo (diferente do "fim do dia"). O Blueprint V2 não diferenciava.

### 9. TIMEFRAME ADAPTATIVO (SM5, SM7)
SM5 agrega M5→M15 se barra indecisa. SM7 cai para M2 se ATR alto. O Blueprint V2 não cobria.

### 10. OPERAÇÃO INTRA-BARRA (SM3, SM5)
SM3.1/3.2 opera DENTRO da barra M5 (voltadinha). SM5 opera no "último minuto" da barra 1. O Blueprint V2 mencionava a heurística OHLC mas não declarava a limitação explicitamente.

### 11. DADOS EXTERNOS AUSENTES (SM1, SM2, SM5, SM6, SM9, SM10)
Vários Gates Cérebro dependem de EWZ, SP500, DXY, DI1F, VIX — dados que NÃO existem nos Parquets. O Blueprint V2 não declarava essa limitação.

### 12. LEITURA DE FLUXO/ABSORÇÃO (SM1, SM4, SM8, SM10)
Instâncias com [GATE_CEREBRO_PENDENTE] dependem de leitura de book/times&trades (absorção passiva, iceberg). Isso é IMPOSSÍVEL com dados M5 OHLCV. O Blueprint V2 não declarava.
