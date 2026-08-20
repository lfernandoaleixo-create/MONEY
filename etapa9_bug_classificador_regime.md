# BUG CRÍTICO ENCONTRADO — Classificador de Regime

## O PROBLEMA
O classify_regime() está retornando confiança = 0.000 para TODAS as classificações de CONSOLIDATION.
Isso significa que o Gate de Regime NUNCA pode vetar instâncias de TREND, porque:
- Gate veta "trend" quando regime = CONSOLIDATION com confiança >= 0.3
- Mas confiança de CONSOLIDATION é SEMPRE 0.000
- Logo: 0 vetos de instâncias de TREND em 12 meses

## DADOS CONCRETOS (WIN 2024)
| Regime | Ocorrências | % | Confiança Média | Mediana |
|--------|-------------|---|-----------------|---------|
| TRANSITION | 3.982 | 74.1% | 0.442 | 0.500 |
| CONSOLIDATION | 495 | 9.2% | **0.000** | **0.000** |
| TREND_BEAR | 483 | 9.0% | 0.569 | 0.533 |
| TREND_BULL | 404 | 7.5% | 0.582 | 0.545 |
| INVALID | 8 | 0.1% | 0.950 | 0.950 |

## CONSEQUÊNCIAS
1. O Gate NUNCA veta instâncias de TREND quando mercado está em consolidação
2. SM12_4_DL_WDO, SM2, SM3, SM6 operam livremente em consolidação → perdem dinheiro
3. O Gate SÓ veta SM8 (consolidation) quando regime = TREND com conf >= 0.3
4. Por isso tivemos apenas 16 vetos em 12 meses (todos SM8 em trend)

## OUTRO PROBLEMA: 74% das barras são TRANSITION
O classificador está indeciso 74% do tempo. Isso é DEMAIS.
Em TRANSITION, nenhuma instância é vetada nem rebaixada.
Resultado: o Gate está dormindo 74% do tempo.

## CAUSA RAIZ PROVÁVEL
O classify_regime() provavelmente calcula a confiança de CONSOLIDATION de forma errada.
Preciso ler o código do classify_regime para ver como a confiança é calculada.

## IMPACTO NO PROJETO
Isso explica TUDO:
- No Lab (6 meses bons): o Gate não fazia diferença porque os meses eram bons
- Nos 18 meses: o Gate deveria proteger contra meses ruins mas está INATIVO
- O Cérebro está basicamente cego para consolidação

## SOLUÇÃO NECESSÁRIA
1. Corrigir o cálculo de confiança para CONSOLIDATION no classify_regime
2. Reduzir a % de TRANSITION (74% é absurdo — o mercado não está 74% do tempo "indefinido")
3. Após correção, re-rodar os 18 meses para ver o impacto real

## ARQUIVOS RELEVANTES
- /home/ubuntu/projeto_trading/framework/helpers/regime_classifier.py (o bug está aqui)
- /home/ubuntu/projeto_trading/framework/engines/portfolio_manager.py (_classify_current_regime e _apply_regime_gate)
