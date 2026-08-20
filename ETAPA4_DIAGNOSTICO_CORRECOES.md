# Etapa 4 — Diagnóstico e Correções do Position Manager

## Bug 1: SM9 re-armava OCO sem transicionar para ARMED (CORRIGIDO)
- **Causa**: `_submit_oco()` não setava `self.state = State.ARMED`
- **Efeito**: SM9 ficava em IDLE e detectava nova compressão na barra seguinte, submetendo NOVO par OCO
- **Fix**: Adicionado `self.state = State.ARMED` ao final de `_submit_oco()` (linha 366)
- **Resultado**: 19 violações → 1 violação

## Bug 2: PM não verificava ordens pendentes (CORRIGIDO)
- **Causa**: `_apply_individual_filters()` verificava `is_positioned()` mas não `has_pending_orders()`
- **Efeito**: Instância com ordens pendentes no engine podia submeter novas ordens
- **Fix**: Adicionado check `has_pending_orders()` no filtro individual (linhas 242-249)

## Violação restante (1): SM9 WIN + SM12 WIN abertas ao mesmo tempo
- **Data**: 2025-02-05, bar 957
- **Instâncias**: SM9_1_BREAKOUT_MODE_WIN + SM12_3_SC_WIN
- **Causa provável**: SM9 tem ordem pendente (stop order) que preenche na mesma barra em que SM12 abre
  - O PM verifica `self.state.win_positions` na Fase 4
  - SM9 preenche via ExecutionEngine.process_bar() → on_position_opened() registra no PM
  - SM12 é avaliada pelo PM DEPOIS do process_bar? Ou ANTES?
  - Fluxo no DualAssetRunner:
    1. process_bar (fills) → on_position_opened (SM9 registrada)
    2. _check_order_expirations
    3. on_bar (strategies geram novas ordens)
    4. evaluate_orders (PM avalia SM12)
  - Se SM9 preenche no passo 1 e SM12 submete no passo 3, o PM no passo 4 DEVERIA ver SM9 em win_positions
  - MAS: SM12 roda mês a mês com BacktestRunner separado! A violação pode ser do tracker que combina resultados

## Resultado após correções:
- De 19 violações → 1 violação
- 772 trades (vs 932 sem PM — PM rejeitou ~160 trades por conflitos/limites)
- PnL = R$ 0.00 (bug no _compile_results — precisa corrigir)

## Próximos passos:
1. Investigar a 1 violação restante (SM9+SM12 no mesmo ativo)
2. Corrigir o cálculo de PnL no DualAssetRunner
3. Re-rodar e confirmar zero violações
