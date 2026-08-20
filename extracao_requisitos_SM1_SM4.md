# EXTRAÇÃO DE REQUISITOS — SM1 a SM4

## SM1 (A Clássica) — 10 instâncias
### Requisitos para o Engine:
1. **Indicadores:** VWAP Mensal, SMA200, Ajuste, VWAP Semanal, VWAP Diária, EMA21, Ponto Pivô, Max/Min/Close Anterior, Gap Abertura
2. **Detecção de Padrão:** is_candle_forca (body>=70%, range>=1.5x últimas 5, range>=150pts WIN/7pts WDO, cruza PR)
3. **Detecção de Regime:** is_broad_channel(), is_trading_range(), is_continuous_violent_spike(), is_micro_consolidation()
4. **Tipo de Ordem:** LIMIT na zona_de_briga (PR +/- 25pts WIN / 2pts WDO)
5. **Stop:** Meio da barra (50% do movimento total, incluindo gap se houver)
6. **Alvo:** Próximo PR na direção do trade
7. **Gestão Especial:**
   - Regra "Panguou" (tocou alvo mas não saiu, voltou ao entry → sai breakeven)
   - Trailing Stop por PR intermediário
   - Geometria 30/20/50 (3 ordens: MARKET 30%, LIMIT 20% no meio, LIMIT 50% na zona)
   - Clonada (STOP order no topo da barra se ordem 3 não executou)
   - Renegada (STOP no topo se rejeitou 50% e rompeu)
   - Emendada (adicionar lote se nova barra de força aparece estando posicionado)
8. **Vetos:** 8 condições (risco, exaustão, rejeição, VWAP contra, notícia, horário, recuo profundo, correlação SP500)
9. **Gates Cérebro:** EWZ/SP500 (WIN), DXY/Juros (WDO), Absorção passiva (fluxo)
10. **Moduladores:** VIX (reduz lote 50%), ATR (alarga/estreita zona de briga)

## SM2 (Trade da Bunda) — 6 instâncias
### Requisitos para o Engine:
1. **Indicadores:** Herda SM1 + detecção de trendline (linha de correção)
2. **Detecção de Padrão:** is_bandeira (>=2 candles de recuo, forma trendline, não viola 50%)
3. **Detecção de Regime:** is_extreme_volatility(), is_perfect_broad_channel()
4. **Tipo de Ordem:** STOP (rompimento da linha de correção)
5. **Stop:** Base da bandeira (extremo do recuo) — NÃO usa 50% da Clássica
6. **Alvo:** Mesmo da Clássica (próximo PR)
7. **Gestão Especial:**
   - Payoff mínimo aceita 1:1 (vs 2:1 da Clássica) — alta probabilidade
   - Lote cheio 100% (não divide 30/20/50)
8. **Vetos:** 4 condições (exaustão, horário, bandeira demorada, payoff colapsado)
9. **Gates Cérebro:** EWZ/SP500 (WIN), DXY/Juros (WDO)
10. **Moduladores:** PARAM_MIN_PAYOFF (1.0-1.5), PARAM_MAX_CANDLES_BANDEIRA (3-6)

## SM3 (Momentum) — 5 instâncias
### Requisitos para o Engine:
1. **Indicadores:** Amplitude média últimos 10 candles (para assimetria), PRs
2. **Detecção de Padrão:** is_assimetrico (amplitude > média*limiar), is_voltadinha_valida, score_4_tiques
3. **Tipo de Ordem:** MARKET (intra-barra na voltadinha OU no fechamento)
4. **CRÍTICO — Operação INTRA-BARRA:** A instância 3.1/3.2 opera DENTRO da barra M5 (não espera fechar). Isso é um desafio fundamental para dados M5.
5. **Stop:** FINANCEIRO FIXO (X pontos da entrada, não técnico)
6. **Alvo:** Matemático (2:1 do stop financeiro), com parcial em 1:1 (50%)
7. **Gestão Especial:**
   - Parcial 50% no 1:1
   - Breakeven após parcial
   - Lotes Clonados (adiciona posição se próxima barra continua forte)
   - Ajuste de stop médio ao clonar
8. **Vetos:** 4 condições (perdeu assimetria, climático, sem rompimento PR, voltadinha profunda)
9. **Moduladores:** PARAM_LIMIAR_ASSIMETRIA (2.0), PARAM_STOP_FINANCEIRO (150pts), PARAM_MAX_VOLTADINHA_PCT (30%), PARAM_MAX_AMPLITUDE_CLIMATICA (1000pts)

### ⚠️ PROBLEMA CRÍTICO IDENTIFICADO:
A SM3 (Voltadinha) opera INTRA-BARRA. Com dados M5, não temos a resolução temporal para saber se a "voltadinha" aconteceu. O engine precisa de uma DECISÃO DE DESIGN aqui:
- Opção A: Usar heurística OHLC (se high > PR e low < voltadinha → assumir que houve voltadinha)
- Opção B: Usar apenas SM3.3/3.4 (Susto, que opera no fechamento) e marcar SM3.1/3.2 como "não-testável em M5"
- Opção C: Usar dados tick-by-tick originais apenas para SM3.1/3.2

## SM4 (Pedala Robinho) — 4 instâncias
### Requisitos para o Engine:
1. **Indicadores:** Amplitude média últimos 10 (para isca), PRs
2. **Detecção de Padrão:** is_barra_10Q (candle de força + assimétrica + pavios pequenos), is_descredenciamento (engolfo), is_falso_rompimento
3. **Detecção de Regime:** is_extremo_de_range()
4. **Tipo de Ordem:** MARKET (no fechamento do candle de falha)
5. **Stop:** Técnico no extremo do falso rompimento + 1 tick (stop curto!)
6. **Alvo:** Próximo PR (geralmente extremo oposto do range)
7. **Gestão Especial:**
   - Critério de Kelly (lote máximo permitido — stop curto permite alavancagem)
   - PROIBIÇÃO de breakeven precoce (bloqueio_0x0 = TRUE)
   - Trava disciplinar (se tomou stop na Clássica E no Pedala no mesmo dia → desliga)
   - Payoff mínimo 1:1, target 2:1
8. **Vetos:** 5 condições (chop/espinha de peixe, isca fraca, volatilidade extrema, notícia, trava disciplinar)
9. **Gates Cérebro:** Absorção F1 (fluxo institucional)
10. **Moduladores:** PARAM_LIMIAR_ASSIMETRIA_ISCA (2.5x), PARAM_DISTANCIA_STOP_TICKS (1)

### ⚠️ REQUISITO ESPECIAL:
- **Trava Disciplinar Inter-Instância:** O engine precisa rastrear se SM1 E SM4 tomaram stop no MESMO DIA. Se ambos perderam, SM4 desliga. Isso exige comunicação entre instâncias (shared state por dia).
