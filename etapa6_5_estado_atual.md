# Etapa 6.5 — Estado Atual da Implementação

## O que foi implementado

### 1. Buffer de Barras no DualAssetRunner
- Arquivo: `/home/ubuntu/projeto_trading/framework/engines/dual_asset_runner.py`
- Adicionado `_bars_buffer_win` e `_bars_buffer_wdo` (30 barras circular)
- Passado no `context` para o PM como `bars_buffer_win` e `bars_buffer_wdo`

### 2. Gate de Regime no Portfolio Manager
- Arquivo: `/home/ubuntu/projeto_trading/framework/engines/portfolio_manager.py`
- Novo método `_classify_current_regime()` — classifica regime WIN e WDO a cada barra
- Novo método `_apply_regime_gate()` — veta instâncias incompatíveis com regime atual
- Novo método `_get_regime_priority_group()` — retorna grupo de prioridade (0=compatível, 1=incompatível)
- Nova config: `enable_regime_gate` (default True)
- Lógica CONSERVADORA (v2):
  - Só veta com confiança >= 0.5
  - trend → vetada APENAS em CONSOLIDATION confirmada
  - consolidation → vetada APENAS em TREND confirmada
  - both → nunca vetada (exceto INVALID)
  - None → não filtrada (instância filtra internamente)
  - INVALID → veto total para todas

### 3. Prioridade Dinâmica na FASE 2
- O `_resolve_same_direction()` agora usa `_get_regime_priority_group()` para desempate
- Grupo 0 (compatível com regime) vence Grupo 1 (incompatível)
- Dentro do mesmo grupo, menor SM vence (regra original mantida)

### 4. Tags de Regime na cerebro_factory
- Arquivo: `/home/ubuntu/projeto_trading/framework/strategies/cerebro_factory.py`
- Todas as 21 instâncias agora têm `regime_filter` nos params:
  - SM1 WIN/WDO: None (já filtra internamente)
  - SM2 WIN/WDO: 'trend'
  - SM3 WDO: 'trend'
  - SM5 WIN/WDO: 'trend'
  - SM6 WIN: 'trend'
  - SM7 WIN: 'trend'
  - SM8 WDO: 'consolidation'
  - SM9 WIN/WDO: 'consolidation'
  - SM10 WIN: 'trend'
  - SM11 WIN: 'trend'
  - SM12 TFO WIN/WDO: 'both'
  - SM12 SC WIN/WDO: 'trend'
  - SM12 RO WIN: 'trend'
  - SM12 MC WIN: 'both'
  - SM12 DL WDO: 'trend'

## Resultados do Backtest Comparativo

### Baseline (sem gate de regime):
- Trades: 768
- PnL (soma instâncias): ~R$ 87.708
- PF: 1.49
- Max DD: R$ 9.300

### Novo Cérebro v2 (gate conservador, confidence >= 0.5):
- Trades: 766 (-2)
- PnL (soma instâncias): ~R$ 89.041 (+R$ 1.333)
- PF: 1.50 (+0.01)
- Max DD: R$ 9.300 (igual)
- Vetos por regime: 9

### Impacto por instância:
- SM8 WDO (consolidation): +R$ 1.024 ✓ (veto correto em tendência)
- SM9 WIN (consolidation): +R$ 1.014 ✓ (veto correto em tendência)
- SM12 MC WIN (both): -R$ 705 ✗ (precisa investigar)
- Todas as outras: R$ 0 (sem mudança)

## Bug Conhecido
- O campo `result['total_pnl']` retorna R$ 0 — precisa verificar como o runner retorna o PnL total

## Próximos Passos
1. Corrigir bug do total_pnl
2. Investigar SM12_MC perdendo R$ 705
3. Testar com confidence threshold 0.3 para capturar mais ganhos
4. Considerar aumentar o buffer de barras (30 → 50)
5. Documentar e entregar
