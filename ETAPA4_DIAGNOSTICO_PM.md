# ETAPA 4 — Diagnóstico do Position Manager

## Resultado da Validação: ❌ REPROVADA (19 violações)

## Problemas Identificados

### 1. SM9 (Breakout Mode) está abrindo DUAS posições simultâneas no mesmo ativo
- A SM9 WIN e SM9 WDO aparecem DUPLICADAS no log de violações
- Ex: `['SM9_2_BREAKOUT_MODE_WDO', 'SM9_2_BREAKOUT_MODE_WDO']` — mesma instância com 2 posições!
- Isso indica que o PM está aprovando uma nova ordem da SM9 quando ela JÁ ESTÁ posicionada
- O filtro individual "Instância já posicionada" deveria barrar isso, mas não está funcionando

### 2. Causa raiz provável
- A SM9 tem modo OCO Bilateral (duas ordens simultâneas — uma compra e uma venda)
- O PM aprova ambas as ordens OCO na mesma barra
- Quando ambas são preenchidas (ou uma é preenchida e a outra fica pendente), gera 2 posições
- O filtro `strategy.is_positioned()` pode não estar retornando True no momento correto

### 3. Uma violação envolve SM9 WIN + SM12 SC WIN
- `2025-02-05: ['SM9_1_BREAKOUT_MODE_WIN', 'SM12_3_SC_WIN']`
- Isso é uma violação real do limite de 1 posição por ativo
- O PM deveria ter bloqueado a SM12 quando SM9 já estava posicionada

## Estatísticas
- Total de decisões: 1.187
- Aprovadas: 1.087 (91.6%)
- Rejeitadas: 100 (8.4%)
- Violações: 19 (16 da SM9 duplicada, 1 SM9+SM12, 2 mistas)
- Reduções por correlação: 60
- Total trades: 803
- PnL total: R$ 0.00 (BUG — o PnL não está sendo computado corretamente)

## Motivos de Rejeição (top)
- Precisa verificar o log completo em etapa4_pm_resultado.json

## Correções Necessárias
1. **SM9 OCO:** O PM precisa tratar as ordens OCO como um par — se uma é preenchida, a outra deve ser cancelada automaticamente ANTES de qualquer nova avaliação
2. **Filtro de posição existente:** O `_apply_exposure_limits` precisa verificar as posições ATUAIS (incluindo as que acabaram de ser abertas nesta mesma barra)
3. **PnL zerado:** O `_compile_results()` não está computando o PnL — verificar se `_all_trades` está sendo populado

## Regras do PM (Blueprint V4 Cap 6)
- Max 1 WIN + 1 WDO abertas simultaneamente (exceção: SM8 scalps)
- Conflito intra-ativo: menor SM vence
- Bloqueio alavancagem dupla: mesma direção WIN+WDO → lote /2
- Trava SM4: SM1+SM4 stop no dia → SM4 bloqueada
- SM9 OCO bilateral: lote = 50% do normal
- SM8 pode operar WIN e WDO simultaneamente (exceção ao limite)
