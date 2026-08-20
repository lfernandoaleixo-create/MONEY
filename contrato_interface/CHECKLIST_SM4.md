# CHECKLIST DE AUDITORIA — SM4 (PEDALA ROBINHO)

Este checklist garante que 100% da Apostila do SM4 seja traduzida para o Contrato de Interface.
Cada item deve ser marcado com `[x]` à medida que for implementado no pseudo-código.

## 1. MÁQUINA DE ESTADOS
- [x] IDLE
- [x] ARMED_PEDALA
- [x] POSITIONED
- [x] ABORTED
- [x] FINISHED

## 2. CLASSIFICADOR E IDENTIFICAÇÃO (A TESE BASE)
- [x] LIGA: Extremos de Range (C2) / Falso Rompimento de PR
- [x] DESLIGA: Abertura (C3 - para não conflitar com SM5)
- [x] A Barra 10Q (A Isca): Barra anterior deve ser extremamente assimétrica e ticar todos os checkboxes da Clássica
- [x] O Descredenciamento: Barra(s) seguinte(s) engolfa(m) a força da 10Q, retornando para dentro da defesa

## 3. GATILHOS DE ENTRADA
- [x] Gatilho 1 (Intra-candle): Barra 10Q rompe, mas o mesmo candle ou o imediatamente seguinte engolfa e perde a região
- [x] Gatilho 2 (Progressivo): Leva 2 ou 3 barras fortes para engolfar a 10Q; entra no fechamento da falha
- [x] Regra Anti-Espinha: Exige que rompa um PR e não devolva no mesmo candle sem estrutura

## 4. VETOS (ABORTO NO DISPARO)
- [x] Veto 1: Espinha de Peixe (reversões no meio de consolidações curtas/chop)
- [x] Veto 2: Barra Isca Fraca (se a 10Q não era cheia ou assimétrica, o setup é vetado)
- [x] Veto 3: Volatilidade Extrema / Mercado errático
- [x] Veto 4: Candle Climático / Notícia (Breaking news)
- [x] Veto 5: Trava Disciplinar (Se a Clássica stopou E o Pedala stopou = trava o robô no dia)

## 5. STOPS E RISCO
- [x] Ponto de Defesa Técnico: Stop posicionado 1 tick além do extremo do falso rompimento (NÃO usa os 50%)
- [x] Limite de Risco: Stop técnico não pode ultrapassar o stop financeiro máximo

## 6. ALVOS E GESTÃO
- [x] Alvo Técnico: Próximo Ponto de Referência no sentido da reversão (extremo oposto do range)
- [x] Payoff Mínimo: Aceita 1:1 (piso), mas o sistema busca >= 2:1
- [x] Sizing (Kelly): Mão Máxima permitida (devido ao stop curto e alta probabilidade)
- [x] Gestão do Risco: Proibido mover para o 0x0 (breakeven) cedo demais

## 7. PORTFÓLIO E INTEGRAÇÃO (CÉREBRO)
- [x] Ajuste Cérebro: `limiar_assimetria_isca` (O quão grande a barra 10Q precisa ser)
- [x] Ajuste Cérebro: Filtro de Absorção F1 (para instâncias 4.3 e 4.4)
- [x] Filtro de Fluxo: Exige divergência agressão vs deslocamento (para 4.3 e 4.4)

## 8. AS INSTÂNCIAS (O CONTRATO)
- [x] 4.1 Pedala Robinho em Range [WIN]
- [x] 4.2 Pedala Robinho em Range [WDO]
- [x] 4.3 Pedala Robinho + Absorção F1 [WIN]
- [x] 4.4 Pedala Robinho + Absorção F1 [WDO]
