# CHECKLIST DE AUDITORIA — SM5 (SEGUNDA BARRA)

Este checklist garante que 100% da Apostila do SM5 seja traduzida para o Contrato de Interface.
Cada item deve ser marcado com `[x]` à medida que for implementado no pseudo-código.

## 1. MÁQUINA DE ESTADOS
- [x] IDLE
- [x] ARMED_SEGUNDA_BARRA
- [x] POSITIONED
- [x] ABORTED
- [x] FINISHED

## 2. CLASSIFICADOR E IDENTIFICAÇÃO (A TESE BASE)
- [x] LIGA: Início do dia (Abertura)
- [x] DESLIGA: Fora do horário da primeira/segunda barra
- [x] A Barra 1: Primeiro candle de 5 minutos (09:00-09:05)
- [x] Condição de Força: Barra 1 deve ser grande (cheia ou corpo grande, >= 150% da média)
- [x] Condição de Volume: Barra 1 deve ter "volume bom" (filtro financeiro/quantidade)
- [x] Barra Indecisa: Se fechar com 2 rabos e corpo mínimo, escalar para os 15min

## 3. GATILHOS DE ENTRADA
- [x] Gatilho Padrão: Abertura da Barra 2 (09:05) a favor da força da Barra 1
- [x] Gatilho Precoce: Último minuto da Barra 1, APENAS se ela já for uma barra de força inquestionável
- [x] Direção (Gap): Medir se a entrada é a favor ou contra o gap para ajustar a agressividade

## 4. VETOS (ABORTO NO DISPARO)
- [x] Veto 1: Barra Vazia (sem volume)
- [x] Veto 2: Payoff Ruim / Alvo Colado (Range curto até o próximo PR)
- [x] Veto 3: Barra Presa (2ª barra não rompe mínima/máxima e fica presa no pavio da 1ª)
- [x] Veto 4: Espinha de Peixe (Rabos opostos)
- [x] Veto 5: Megabarra (Barra gigante que estraga o payoff)
- [x] Veto 6: Notícia na Abertura

## 5. STOPS E RISCO
- [x] Ponto de Defesa: Meia-barra (50%) da Barra 1 OU VWAP da Barra 1
- [x] Encurtamento de Stop: Usar Ponto de Referência (PR) mais próximo se existir
- [x] Limite Financeiro: Risco medido não pode exceder o teto financeiro
- [x] Gap no Stop: Medir o risco com e sem o gap

## 6. ALVOS E GESTÃO
- [x] Alvo Padrão: Próximo Ponto de Referência (PR)
- [x] Alvo contra o Gap: Mais curto / conservador
- [x] Alvo a favor do Gap: Alongável (pode emendar uma Clássica)
- [x] Regra de Saída: Bateu no alvo, ou rompe ou sai no 0x0 (nunca deixar voltar ao vermelho)
- [x] Sizing e Divisão: Entrada pode ser dividida (ex: 30/20/50), com lote mais pesado na última fronteira (50%)

## 7. PORTFÓLIO E INTEGRAÇÃO (CÉREBRO)
- [x] Ajuste Cérebro: Volume mínimo aceitável
- [x] Ajuste Cérebro: Tamanho mínimo da barra
- [x] Filtro Macro M1 (Gap Macro): Concordância com EWZ (WIN) ou DXY (WDO) no pré-mercado

## 8. AS INSTÂNCIAS (O CONTRATO)
- [x] 5.1 Segunda Barra Pura [WIN]
- [x] 5.2 Segunda Barra Pura [WDO]
- [x] 5.3 Segunda Barra + Gap Macro M1 [WIN]
- [x] 5.4 Segunda Barra + Gap Macro M1 [WDO]
