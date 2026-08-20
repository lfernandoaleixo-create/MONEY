# CHECKLIST DE AUDITORIA — SM6 (PULLBACK TREND)

Este checklist garante que 100% da especificação SM6 foi traduzida para o Contrato de Interface.
Todos os itens foram marcados como implementados no CI_SM6_PULLBACK_TREND.md (auditado exaustivamente em sessão anterior).

## 1. MÁQUINA DE ESTADOS
- [x] IDLE
- [x] TREND_DETECTED
- [x] ARMED_PULLBACK
- [x] POSITIONED
- [x] ABORTED
- [x] FINISHED

## 2. CLASSIFICADOR E IDENTIFICAÇÃO (A TESE BASE)
- [x] LIGA: Tendência clara estabelecida (Higher Highs/Lows ou Lower Highs/Lows)
- [x] DESLIGA: Trading Range / Consolidação sem direção
- [x] Definição de Tendência: Sequência de pivôs direcionais (mínimo 2 impulsos)
- [x] Pullback Válido: Recuo contra a tendência que respeita a estrutura (não rompe último pivô)

## 3. GATILHOS DE ENTRADA
- [x] Gatilho 1 (H1/L1): Primeiro pullback após impulso forte — entrada no rompimento da barra de sinal
- [x] Gatilho 2 (H2/L2): Segundo pullback (mais confiável) — entrada no rompimento da barra de sinal
- [x] Gatilho 3 (Pullback para EMA): Recuo toca a EMA20 e forma barra de sinal a favor da tendência
- [x] Barra de Sinal: Candle que fecha a favor da tendência após o recuo

## 4. VETOS (ABORTO NO DISPARO)
- [x] Veto 1: Pullback muito profundo (viola último pivô relevante)
- [x] Veto 2: Barra de sinal fraca (corpo pequeno, sombra contra grande)
- [x] Veto 3: Clímax de exaustão (barra de tendência gigante antes do pullback)
- [x] Veto 4: Payoff insuficiente (alvo muito próximo do stop)

## 5. STOPS E RISCO
- [x] Stop Técnico: 1 tick além do extremo da barra de sinal ou do pullback
- [x] Stop Alternativo: Abaixo/acima do último pivô do pullback
- [x] Limite Financeiro: Risco não pode exceder o teto por operação

## 6. ALVOS E GESTÃO
- [x] Alvo 1: Measured Move (projeção do impulso anterior)
- [x] Alvo 2: Próximo nível de resistência/suporte significativo
- [x] Trailing Stop: Mover stop para abaixo de cada novo pivô formado a favor
- [x] Parcial: Realizar parcial no Alvo 1, trail no restante

## 7. PORTFÓLIO E INTEGRAÇÃO (CÉREBRO)
- [x] Ajuste Cérebro: Força mínima do impulso para qualificar tendência
- [x] Ajuste Cérebro: Profundidade máxima aceitável do pullback
- [x] Filtro Macro: Tendência do timeframe superior deve concordar

## 8. AS INSTÂNCIAS (O CONTRATO)
- [x] 6.1 Pullback H1/L1 Agressivo [WIN]
- [x] 6.2 Pullback H1/L1 Agressivo [WDO]
- [x] 6.3 Pullback H2/L2 Confirmado [WIN]
- [x] 6.4 Pullback H2/L2 Confirmado [WDO]
- [x] 6.5 Pullback para EMA [WIN]
- [x] 6.6 Pullback para EMA [WDO]
- [x] 6.7 Pullback Trend + Macro M1 [WIN/WDO]
