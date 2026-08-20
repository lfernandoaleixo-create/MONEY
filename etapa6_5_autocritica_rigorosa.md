# Etapa 6.5 — Autocrítica Rigorosa

## PROBLEMAS ENCONTRADOS NA REVISÃO

### PROBLEMA 1: O `_decision_log` é resetado a cada dia (on_day_start)
- Linha 205 do PM: `self._decision_log = []`
- Isso significa que o script de validação final, quando tenta ler `pm._decision_log` após o backtest de 6 meses, só vê as decisões do ÚLTIMO DIA de trading.
- O contador `_regime_gate_rejections` NÃO é resetado, então o total de 26 vetos está correto.
- MAS: não conseguimos auditar QUAIS foram os 26 vetos (instância, data, motivo) porque o log é descartado.
- **IMPACTO**: Não é um bug funcional (o gate funciona), mas é uma falha de auditoria.
- **CORREÇÃO**: Não resetar o `_decision_log` no `on_day_start`, ou criar um log separado para vetos de regime.

### PROBLEMA 2: Prioridade Dinâmica atua SEM threshold de confiança
- O `_get_regime_priority_group()` (linha 413-444) classifica instâncias em Grupo 0 ou 1 baseado no regime.
- MAS ele NÃO verifica a confiança do regime. Se o regime é CONSOLIDATION com confiança 0.1, uma instância de trend AINDA recebe Grupo 1 (prioridade rebaixada).
- Isso é INCONSISTENTE com o Gate de Regime que exige confiança >= 0.3 para vetar.
- **IMPACTO**: A prioridade dinâmica pode estar rebaixando instâncias de tendência mesmo quando o classificador tem baixa certeza. Isso pode explicar por que SM12_MC perdeu R$ 705.
- **CORREÇÃO**: Aplicar o mesmo threshold de confiança no `_get_regime_priority_group()`.

### PROBLEMA 3: Rejeição silenciosa no DualAssetRunner._process_fills
- Linhas 274-325 do runner: quando uma ordem é preenchida mas o PM já tem 1 posição WIN, a posição é CANCELADA silenciosamente.
- Isso NÃO gera um OrderDecision no log do PM.
- **IMPACTO**: Pode haver trades "fantasma" que são rejeitados sem aparecer na auditoria.
- **CORREÇÃO**: Registrar essas rejeições no log do PM ou num log separado.

### PROBLEMA 4: Validação 4 (regressão por instância) não é incluída no veredicto final
- No script `etapa6_5_validacao_final.py`, `all_pass = v1_pass and v2_pass and v3_pass` (sem v4_pass).
- Isso significa que o script pode dar "APROVADO" mesmo com regressões de 26% em instâncias individuais.
- De fato, SM12_MC_WIN perdeu 26.1% e SM9_2_WDO perdeu 25.7%, mas o veredicto foi APROVADO.
- **IMPACTO**: Falsa sensação de segurança na validação.
- **CORREÇÃO**: Incluir v4_pass no veredicto, ou documentar que regressões individuais são aceitáveis se o portfólio global melhora.

### PROBLEMA 5: Tags de regime podem estar ERRADAS para algumas instâncias
- SM9 (Breakout Mode) foi classificada como `'consolidation'` — a lógica é que ela rompe consolidações.
- MAS: um breakout pode acontecer em qualquer contexto. Se o mercado está em tendência e faz uma pausa (micro-consolidação), a SM9 deveria poder operar.
- SM7 (Momentum Breakout) foi classificada como `'trend'` — mas breakouts de momentum também podem iniciar tendências a partir de consolidações.
- **IMPACTO**: Classificação rígida pode vetar trades bons.
- **CORREÇÃO**: Considerar mudar SM9 e SM7 para `'both'` (operam em qualquer regime).

### PROBLEMA 6: O classificador de regime tem confiança MÍNIMA de 0.3 para Broad Channel
- Linha 185: `confidence = slope_strength * 0.7 + 0.3` — ou seja, se é Broad Channel, a confiança NUNCA é menor que 0.3.
- Com threshold de 0.3, isso significa que QUALQUER classificação de Broad Channel vai ativar o veto.
- Para Consolidation, a confiança pode ser 0.0 (quando amplitude_atr = tr_max_amplitude_atr).
- **IMPACTO**: O gate é assimétrico — veta instâncias de consolidação em tendência (sempre), mas raramente veta instâncias de tendência em consolidação (porque a confiança da consolidação pode ser baixa).
- Isso explica por que SM8 e SM9 ganharam (+R$ 2.038) mas nenhuma instância de tendência perdeu significativamente.

### PROBLEMA 7: Falta de teste com dados out-of-sample
- Todo o backtest foi feito nos mesmos 6 meses usados para calibração.
- Não há validação em dados novos (ex: H1/2025).
- **IMPACTO**: Risco de overfitting.
- **CORREÇÃO**: Rodar em H1/2025 quando os dados estiverem disponíveis (Etapa 9 do cronograma).

## CLASSIFICAÇÃO DOS PROBLEMAS

| # | Severidade | Impacto no Go-Live | Correção Necessária |
|---|-----------|-------------------|---------------------|
| 1 | Baixa | Nenhum (funcional ok, auditoria ruim) | Sim — manter log completo |
| 2 | ALTA | Pode rebaixar instâncias indevidamente | Sim — aplicar threshold |
| 3 | Média | Trades fantasma não auditáveis | Sim — registrar no log |
| 4 | Baixa | Script de validação enganoso | Sim — corrigir script |
| 5 | ALTA | Pode vetar SM9/SM7 em momentos bons | Investigar com dados |
| 6 | Média | Assimetria no gate (veta mais consolidation) | Aceitar ou ajustar |
| 7 | Baixa | Risco de overfitting | Etapa 9 resolve |

## CORREÇÕES PRIORITÁRIAS (fazer agora)
1. Corrigir Problema 2: Aplicar threshold de confiança no `_get_regime_priority_group()`
2. Corrigir Problema 1: Não resetar `_decision_log` (ou criar log separado para regime)
3. Investigar Problema 5: Testar SM9 e SM7 com `'both'` em vez de `'consolidation'`/`'trend'`
4. Corrigir Problema 4: Incluir v4 no veredicto ou documentar a exceção
