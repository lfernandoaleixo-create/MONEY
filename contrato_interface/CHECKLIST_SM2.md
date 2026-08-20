# CHECKLIST DE AUDITORIA — SM2 (TRADE DA BUNDA)

Este checklist garante que 100% da Apostila do SM2 seja traduzida para o Contrato de Interface.
Cada item deve ser marcado com `[x]` à medida que for implementado no pseudo-código.

## 1. MÁQUINA DE ESTADOS
- [x] IDLE
- [x] ARMED_TDB
- [x] POSITIONED
- [x] ABORTED
- [x] FINISHED

## 2. CLASSIFICADOR E IDENTIFICAÇÃO (A TESE BASE)
- [x] LIGA: Clássica vetada (stop longo) ou regime de desconfiança
- [x] DESLIGA: Volatilidade extrema impedindo bandeira / Mercado liso Broad Channel
- [x] Herança SM1: Cálculos de PR e Candle de Força herdados da Clássica
- [x] Condição Primária: Candle de força rompeu PR, mas recuo formou bandeira em vez de pegar ordem no PR

## 3. A LINHA DE CORREÇÃO (BANDEIRA)
- [x] Definição: LTB/LTA de curtíssimo prazo formada por no mínimo 2 candles de recuo
- [x] Limite de Tempo (Cérebro): Bandeira deve romper em no máximo X candles (ex: 4), senão aborta

## 4. GATILHOS DE ENTRADA
- [x] Tipo de Ordem: MARKET (ou STOP) no rompimento da Linha de Correção
- [x] Direção: Rompimento a favor do movimento principal
- [x] Timing: Entrada ocorre "na meiuca" (entre o PR/50% e a máxima da barra de força)

## 5. VETOS (ABORTO NO DISPARO)
- [x] Veto 1: Movimento Esticado / Exaustão (recuo profundo demais invalidando a força)
- [x] Veto 2: Horário Proibido (09:55-10:15)
- [x] Veto 3: Timing / Payoff Colapsado (Payoff projetado < 1:1)

## 6. STOPS E RISCO
- [x] Stop Técnico: Invalidação da estrutura de correção (fundo/topo da bandeira)
- [x] Stop vs Clássica: NÃO usa os 50% da barra de força
- [x] Payoff Mínimo: Aceita >= 1:1 (menor que a Clássica, mas com maior winrate)

## 7. ALVOS E GESTÃO
- [x] Alvo Padrão: Próximo Ponto de Referência (O MESMO da Clássica)
- [x] Sizing: Lote Cheio (100%) na entrada (NÃO divide 30/20/50)

## 8. PORTFÓLIO E INTEGRAÇÃO (CÉREBRO)
- [x] Ajuste Cérebro: Modular Payoff Mínimo (1.5:1 ou 1:1 dependendo do dia)
- [x] Ajuste Cérebro: Modular Tolerância de Tempo (máx candles da bandeira)
- [x] Filtro Macro M1: Maré a Favor (EWZ/SP500 para WIN; DXY/Juros para WDO)

## 9. AS INSTÂNCIAS (O CONTRATO)
- [x] 2.1 TDB de Tendência [WIN]
- [x] 2.2 TDB de Tendência [WDO]
- [x] 2.3 TDB de Consolidação [WIN]
- [x] 2.4 TDB de Consolidação [WDO]
- [x] 2.5 TDB + Maré Macro M1 [WIN]
- [x] 2.6 TDB + Maré Macro M1 [WDO]
