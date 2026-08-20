# EXTRAÇÃO DE REQUISITOS — SM5 a SM8

## SM5 (Segunda Barra) — 4 instâncias
### Requisitos para o Engine:
1. **Indicadores:** Amplitude média dos últimos 5 dias de abertura, Volume financeiro, VWAP da barra 1
2. **Detecção de Padrão:** is_barra_abertura (time==09:05), is_barra_grande_e_com_volume, is_barra_indecisa
3. **Timeframe Múltiplo:** Escalonamento 5min→15min se barra 1 for indecisa (REQUISITO NOVO: engine precisa suportar agregação de barras M5 em M15 on-the-fly)
4. **Tipo de Ordem:** MARKET (no último minuto da barra 1 OU na abertura da barra 2)
5. **Stop:** VWAP da barra 1 OU meia-barra OU PR de proteção (o mais próximo da entrada)
6. **Alvo:** Próximo PR na direção do trade
7. **Gestão Especial:**
   - Divisão de Lotes 30/20/50 (opcional via Cérebro)
   - Regra 0x0 (tocou alvo sem romper → move stop para breakeven)
   - Gatilho precoce (último minuto) — REQUISITO INTRA-BARRA
8. **Vetos:** 5 condições (barra vazia/pequena, espinha de peixe, megabarra, notícia abertura, payoff colado)
9. **Gates Cérebro:** EWZ/DXY pré-mercado (gap macro)
10. **Janela Temporal Restrita:** Só opera na abertura (09:00-09:10 efetivamente)

### ⚠️ REQUISITOS ESPECIAIS:
- **Agregação M5→M15:** Se barra 1 for indecisa, o engine precisa agregar 3 barras M5 em 1 barra M15 e reavaliar
- **Gatilho no último minuto:** Outro caso intra-barra (como SM3), mas aqui é "último minuto da barra" — pode ser modelado como "entrada no close da barra" para simplificar

## SM6 (Pullback Trend) — 7 instâncias
### Requisitos para o Engine:
1. **Indicadores:** EMA20, EMA220 (filtro macro H1), ATR, Measured Move (projeção leg1=leg2)
2. **Detecção de Padrão:** H1/H2/H3/L1/L2/L3, pullback_bars, pullback_depth, wedge_shape (3 pushes)
3. **Tipo de Ordem:** STOP (signal_bar.high + 1 tick) com VALIDADE PARAMETRIZÁVEL (1-3 barras)
4. **Stop:** 3 Camadas (PA, Estrutural, Money Management) + Aperto dinâmico pós-entrada
5. **Alvo:** Measured Move OU Magneto diário, com R:R mínimo 2:1 (aborta se < 2:1)
6. **Scale Out:** 50/25/25 (alvo 2x risco, 3x risco, runner)
7. **Gestão Especial:**
   - Breakeven após alvo 1
   - Trailing estrutural (atrás de cada novo swing high/low)
   - Regra TBTL (Ten Bars Two Legs — ignora sinais fracos nas primeiras 10 barras)
   - Rebaixar Swing→Scalp se continuidade lenta
   - Truque de risco: dobrar posição no fundo duplo + apertar stop
   - Lotes Clonados (alvo curto → aumenta lote para manter risco financeiro)
   - Regra do 2º teste (stop testado 1x e voltou → move para BE)
   - Saída por mudança de regime (tendência→range)
   - Scale-in na primeira hora
   - Rearme: se ordem expirar mas premissa viva, rearmar na próxima signal bar
8. **Vetos:** 14 condições (TTR na EMA, setup errado, endless pullback, profundo demais, demorado demais, clímax, barra maior das 20, bandeira tardia, estrutura quebrada, stairs, armadilha 2ª perna, antecipação de fundo, inércia contra, horário, notícia, equação negativa)
9. **Conflitos de Portfólio:**
   - SM6 vs SM7: Se spike forte → SM7 tem prioridade; se broad channel → SM6 tem prioridade
   - WINxWDO: Não alavancar duplo (reduzir lote ou vetar)
10. **Parâmetros Otimizáveis:** PARAM_EXPIRACAO_BARRAS, PARAM_STOP_MODE, PARAM_RISCO_PCT, PARAM_PROFUNDIDADE_MAX

### ⚠️ REQUISITOS ESPECIAIS:
- **Validade de Ordens:** O engine precisa de um sistema de "ordens pendentes com expiração em N barras"
- **Rearme automático:** Se a ordem expirou mas a premissa (classificador) continua válida, rearmar na próxima signal bar
- **Comunicação entre instâncias:** Conflitos SM6 vs SM7 exigem que o engine tenha um "árbitro" de portfólio

## SM7 (Momentum/Breakout Trader) — 6 instâncias
### Requisitos para o Engine:
1. **Indicadores:** EMA20, ATR(14), breakout_score (0-8 pontos), spike_size, bars_since_breakout
2. **Detecção de Padrão:** is_breakout_bar (body>=70%, tail<=15%, breaks level), has_follow_through, is_climax, is_final_flag, is_barb_wire, is_2nd_leg_trap
3. **4 Regimes de Contexto:** Tendência Forte, Breakout de Compressão, Gap Spike Abertura, Tendência Fraca
4. **3 Modos de Entrada:** MARKET no fechamento, STOP com validade 1 barra, STOP após pullback com validade 1 barra
5. **Stop:** 3 Camadas + Stop de Emergência (300pts WIN / 15pts WDO) + Invalidação Rápida (sair a mercado se próxima barra é reversão forte)
6. **Alvo:** Measured Move do spike, Measured Move do range, 2x Risco, Scalp (em tendência fraca)
7. **Scale Out:** 50/25/25 (2x risco, 3x risco ou MM, runner)
8. **Gestão Especial:**
   - Lote reduzido 50% para entrada MARKET (stop longo)
   - Lote reduzido 50% se stop atípico (> 2x média)
   - Trailing bar-by-bar em spike vertical
   - Trailing por swing em canal
   - Trailing progressivo em degraus (BE após alvo 1, +80pts, +500pts)
   - Regra dos 3 Pushes (apertar stop)
   - Saída por lateralização (>20 barras sem novo extremo)
   - Scale-In (adicionar lote em nova trend bar, sair BE se decepcionar)
   - Handoff SM7→SM12 (se canal longo, transfere gestão)
   - Timeframe adaptativo: cai para M2 se ATR > 2x normal
9. **Vetos:** 13 condições (clímax, rubber band, final flag, falha FT, 2nd leg trap, barb wire, lateral, contexto ruim, BO fraco, triângulo tardio, S/R sem espaço, horário >15h, decaimento temporal)
10. **Conflitos de Portfólio:**
    - WINxWDO: Não permitir mesma direção simultânea
    - SM7 vs SM6: Lotes independentes se exposição ok
    - SM7→SM12: Handoff quando canal se estabelece

### ⚠️ REQUISITOS ESPECIAIS:
- **Stop de Emergência (Hard Cap):** O engine precisa de um stop financeiro ABSOLUTO que sobrescreve qualquer stop técnico
- **Invalidação Rápida:** Sair a mercado ANTES do stop ser atingido se a próxima barra for reversão forte (is_strong_reversal). Isso é uma "saída discricionária" que precisa ser codificada como regra
- **Timeframe Adaptativo:** Em dias de alta volatilidade, o engine deveria usar barras M2 em vez de M5 para SM7. DECISÃO: Isso é viável? Temos dados M2? Se não, marcar como limitação
- **Handoff entre SMs:** O engine precisa de um mecanismo para "transferir" a gestão de uma posição de uma instância para outra (SM7→SM12)

## SM8 (Range Fader) — 4 instâncias
### Requisitos para o Engine:
1. **Indicadores:** EMA20 (para detectar flat), range_height, bar_overlap, avg_bar_size
2. **Detecção de Padrão:** is_TR, is_TTR, is_broad_TR, failed_breakout, is_second_entry (micro DT/DB)
3. **Detecção de Localização:** is_in_upper_third, is_in_lower_third, is_in_middle_third (REQUISITO NOVO: engine precisa calcular terços do range)
4. **Tipo de Ordem:** LIMIT (em TTR) OU STOP (em TR/Broad TR) com validade 1-2 barras
5. **Stop:** Técnico (extremo do falso rompimento + 1 tick) OU Wide (para scale-in) + Invalidação por tempo/energia (3 dojis → sair 0x0)
6. **Alvo:** Scalp 1:1, Magneto (meio do range/EMA20), Extremo oposto (para Broad TR)
7. **Scale Out:** 70/30 (scalp, runner)
8. **Gestão Especial:**
   - Time Stop: Sair se > 5 barras sem atingir alvo (scalps devem ser rápidos)
   - Contingência de Reversão: Se fade falhou e preço retoma breakout → REVERTER POSIÇÃO (virar a mão!)
   - Scale-in opcional (adicionar lote 2pts abaixo)
   - Anulação de premissa (outside bar ou doji → sair 0x0)
   - R:R máximo 2:1 (nunca alongar swing em TR)
   - Saída antecipada por hesitação (sombra contra ou doji antes do alvo)
9. **Vetos:** 11 condições (tendência forte, microcanal, meio do range, barb wire, fim de dia, small pullback, 2nd leg trap, give-up bar, breakout forte de TTR, canal estreito, horário almoço)
10. **Conflitos de Portfólio:**
    - SM8 vs SM7: Executar a que acionar gatilho primeiro
    - SM8 vs SM4: Mesmo trade → vetar exposição dupla
    - WINxWDO: Permitir ambos (scalps curtos)

### ⚠️ REQUISITOS ESPECIAIS:
- **REVERSÃO DE POSIÇÃO (Stop-and-Reverse):** Se o fade falhou, o engine precisa fechar a posição E abrir uma nova na direção oposta automaticamente. Isso é um mecanismo novo que nenhum dos SMs anteriores exigia.
- **Time Stop (Saída por Tempo):** O engine precisa contar barras desde a entrada e forçar saída se N barras passaram sem lucro. Diferente do "fim do dia" — é um timer por trade.
- **Localização no Range:** O engine precisa calcular dinamicamente os terços do range atual para permitir/vetar trades.
