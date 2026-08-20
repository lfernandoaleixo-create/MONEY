# Etapa 6.5 — Design da Refatoração Contextual do Cérebro

## Estado Atual do PM (portfolio_manager.py)
- __init__: config com max_positions_win=1, max_positions_wdo=1, max_total=2, enable_precedence_rules, enable_correlation_reduction
- evaluate_orders(orders, context): 4 fases sequenciais
  - FASE 1: _apply_individual_filters (bloqueio, limite diário, já posicionada)
  - FASE 2: _apply_precedence_rules (menor SM vence, com exceções SM6/SM7, SM10/SM12, SM11/SM8)
  - FASE 3: _apply_correlation_reduction (mesma direção WIN+WDO → lote/2)
  - FASE 4: _apply_exposure_limits (max 1 WIN + 1 WDO)

## Context passado pelo DualAssetRunner
```python
context = {
    'current_bar_win': bar_win,      # Bar object
    'current_bar_wdo': bar_wdo,      # Bar object
    'indicators_win': ind_win,       # Indicators object
    'indicators_wdo': ind_wdo,       # Indicators object
    'current_bar': bar_win,          # Compatibilidade
    'indicators': ind_win,           # Compatibilidade
}
```
NOTA: O runner NÃO mantém um buffer de barras. Preciso adicionar isso.

## Classificador de Regime (helpers/regime_classifier.py)
- classify_regime(bars: List[Bar], indicators: Indicators) → RegimeResult
- Precisa de pelo menos 20 barras no buffer
- Retorna: MarketRegime (TREND_BULL, TREND_BEAR, CONSOLIDATION, TRANSITION, INVALID)
- Funções auxiliares: is_trend(), is_consolidation(), can_trade_trend_strategy(), can_trade_range_strategy()

## Design da Refatoração

### Mudança 1: Runner passa bars_buffer no context
No DualAssetRunner, manter um buffer circular de 30 barras para WIN e WDO.
Adicionar ao context: 'bars_buffer_win', 'bars_buffer_wdo'

### Mudança 2: Nova FASE 1.5 no PM — Gate de Regime
ANTES da precedência, o PM chama classify_regime para WIN e WDO.
Para cada ordem aprovada na fase 1, verifica se o regime é compatível com a tag da instância.
Se incompatível → rejeita com reason="Regime incompatível (tendência em dia lateral)"

### Mudança 3: Tags de regime na cerebro_factory
Cada instância recebe um campo 'regime_filter' no config:
- 'trend': só opera em TREND_BULL ou TREND_BEAR
- 'consolidation': só opera em CONSOLIDATION
- 'both': opera em tendência E consolidação (ex: SM5 que opera na abertura)
- None: sem filtro (mantém comportamento atual — para instâncias que já filtram internamente)

### Mudança 4: Prioridade Dinâmica
Na FASE 2 (_apply_precedence_rules), em vez de "menor SM vence sempre":
- Se regime = TREND → instâncias de tendência têm prioridade
- Se regime = CONSOLIDATION → instâncias de consolidação têm prioridade
- Dentro do mesmo grupo, menor SM vence (mantém regra atual)

### Classificação das 21 instâncias por regime:
| Instância | Regime Natural | Tag |
|-----------|---------------|-----|
| SM1_1 WIN (Clássica Trend) | Tendência | 'trend' |
| SM1_2 WDO (Clássica Trend) | Tendência | 'trend' |
| SM2_1 WIN (TDB Trend) | Tendência | 'trend' |
| SM2_2 WDO (TDB Trend) | Tendência | 'trend' |
| SM3_2 WDO (Voltadinha) | Ambos | 'both' |
| SM5_1 WIN (Segunda Barra) | Ambos (abertura) | 'both' |
| SM5_2 WDO (Segunda Barra) | Ambos (abertura) | 'both' |
| SM6_1 WIN (Pullback Trend) | Tendência | 'trend' |
| SM7_1 WIN (Momentum Breakout) | Tendência | 'trend' |
| SM8_1 WDO (Range Fader) | Consolidação | 'consolidation' |
| SM9_1 WIN (Breakout Mode) | Consolidação | 'consolidation' |
| SM9_2 WDO (Breakout Mode) | Consolidação | 'consolidation' |
| SM10_1 WIN (MTR) | Tendência (reversão) | 'trend' |
| SM11_1 WIN (Wedge) | Ambos | 'both' |
| SM12_1 TFO WIN | Ambos (abertura) | 'both' |
| SM12_1 TFO WDO | Ambos (abertura) | 'both' |
| SM12_3 SC WIN | Tendência | 'trend' |
| SM12_3 SC WDO | Tendência | 'trend' |
| SM12_6 RO WIN | Ambos | 'both' |
| SM12_2 MC WIN | Tendência | 'trend' |
| SM12_4 DL WDO | Tendência | 'trend' |

### Lógica da Prioridade Dinâmica:
```
Se regime = TREND:
  Grupo A (prioridade): instâncias com tag 'trend' ou 'both'
  Grupo B (rebaixado): instâncias com tag 'consolidation'
  → Grupo A entra primeiro. Grupo B só entra se sobrar vaga.

Se regime = CONSOLIDATION:
  Grupo A (prioridade): instâncias com tag 'consolidation' ou 'both'
  Grupo B (rebaixado): instâncias com tag 'trend'
  → Grupo A entra primeiro. Grupo B só entra se sobrar vaga.

Se regime = TRANSITION ou INVALID:
  → Todas rebaixadas. Só 'both' opera. INVALID = veto total.
```

### Resultado esperado:
- Em dia de tendência forte: SM8 (fader de range) e SM9 (breakout de compressão) são vetados
- Em dia lateral: SM1, SM6, SM7, SM10 são vetados
- O lucro dos trades que DEVERIAM ter sido aprovados será capturado
- Os trades que DEVERIAM ter sido vetados (regime errado) serão bloqueados

## Baseline para comparação:
- 771 trades, PnL = R$ 88.029 (PM atual)
- 1.029 trades, PnL = R$ 137.160 (sem PM)
- Meta: ficar ACIMA de R$ 88k com MENOS trades (melhor assertividade)
