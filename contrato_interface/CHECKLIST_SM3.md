# CHECKLIST DE AUDITORIA — SM3 (MOMENTUM)

Este checklist garante que 100% da Apostila do SM3 seja traduzida para o Contrato de Interface.
Cada item deve ser marcado com `[x]` à medida que for implementado no pseudo-código.

## 1. MÁQUINA DE ESTADOS
- [x] IDLE
- [x] ARMED_MOMENTUM
- [x] POSITIONED
- [x] ABORTED
- [x] FINISHED

## 2. CLASSIFICADOR E IDENTIFICAÇÃO (A TESE BASE)
- [x] LIGA: Expansão súbita de range (quebra de padrão de tamanho de candle)
- [x] DESLIGA: Movimentos climáticos irracionais ou notícias (Payroll/CPI)
- [x] Definição da Barra: Candle assimétrico (tamanho se destaca do último momento)
- [x] Regra dos 4 Tiques: Assimetria, Rompimento, Fechamento, Preenchimento (avaliação contínua)

## 3. GATILHOS DE ENTRADA (INTRA-BARRA)
- [x] Gatilho 1 (A Voltadinha): Preço rompe PR, recua levemente formando pavio e retoma a força
- [x] Gatilho 2 (No Susto): Barra vai e volta rápido, fechando forte; entra no fechamento
- [x] Timing: Entrada ocorre ANTES da barra de 5 minutos fechar (no caso do Gatilho 1)

## 4. VETOS (ABORTO NO DISPARO)
- [x] Veto 1: Falta de Assimetria (barra não quebra o padrão de tamanho)
- [x] Veto 2: Barra Climática / Notícia (movimento esticado irracional sem estrutura)
- [x] Veto 3: Falta de Rompimento (barra presa dentro de um range vazio, sem romper PR)
- [x] Veto 4: Filtro dos 4 Tiques (< 3 tiques de qualidade = vetado)

## 5. STOPS E RISCO (RISCO DE LOTE)
- [x] Tipo de Stop: Stop Financeiro Fixo (NÃO usa ponto de referência técnico)
- [x] Execução: Ordem OCO fixa posicionada a X pontos da entrada
- [x] Racional: 100% de risco de lote, ZERO risco de range

## 6. ALVOS E GESTÃO
- [x] Alvo Fixo: NÃO há alvo técnico pré-definido (não usa PR como alvo)
- [x] Regra do Risco Primeiro: Parcial ou Breakeven quando atingir 1:1 (distância igual ao stop)
- [x] Payoff Mínimo: Alvo final posicionado a no mínimo 2:1 (2x o tamanho do stop)
- [x] Sizing: Lote Cheio na entrada, dimensionado pelo stop financeiro

## 7. PORTFÓLIO E INTEGRAÇÃO (CÉREBRO)
- [x] Ajuste Cérebro: `limiar_assimetria_multiplicador` (ex: 2.0x o ATR recente)
- [x] Ajuste Cérebro: `tamanho_stop_financeiro_pontos` (ex: 150 pts no WIN)
- [x] Ajuste Cérebro: `profundidade_max_voltadinha_percentual` (ex: 30% da amplitude)

## 8. AS INSTÂNCIAS (O CONTRATO)
- [x] 3.1 Momentum Reteste (Voltadinha) [WIN]
- [x] 3.2 Momentum Reteste (Voltadinha) [WDO]
- [x] 3.3 Momentum Fechamento (Susto) [WIN]
- [x] 3.4 Momentum Fechamento (Susto) [WDO]
- [x] 3.5 Momentum + Lotes Clonados (Susto Continuado) [WIN/WDO]
