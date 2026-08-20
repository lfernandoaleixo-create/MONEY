# Análise do Resultado SM1.1 — Grid Search Reduzido

## Resultado
- **Status:** REPROVADA_IS
- **Baseline:** PF=0.65, 147 trades, WR=18.4%, PnL=-R$551
- **Melhor do Grid:** PF=0.76 (ainda abaixo de 1.0)
- **Densidade:** 0% do grid com PF > 1.0

## Interpretação

A SM1.1 com parâmetros default tem PF=0.65 (perde dinheiro). Mesmo variando
os 4 parâmetros, NENHUMA combinação testada atingiu PF > 1.0.

## Possíveis Causas

1. **Grid muito estreito:** Testamos apenas 2 valores por parâmetro (16 combos).
   O grid completo tem 400 combinações com ranges mais amplos. Pode ser que
   valores mais relaxados (body_ratio=0.55, range_multiplier=1.2) gerem mais
   trades e melhorem o PF.

2. **Problema na lógica de saída:** A SM1 pode estar saindo muito cedo (time_stop)
   ou muito tarde (trailing por PR não funciona bem). WR=18.4% é muito baixo.

3. **Regime filter muito restritivo:** O classify_regime pode estar bloqueando
   muitos trades válidos.

4. **Problema real:** A SM1 Clássica pode simplesmente não ter edge no WIN
   neste período. Isso é um resultado válido — nem toda estratégia funciona.

## Próximo Passo

Rodar o grid COMPLETO (400 combinações) com ranges mais amplos antes de
concluir que a SM1.1 não tem edge. Se mesmo com o grid completo a densidade
for 0%, então a instância será oficialmente reprovada.

## Tempo de Execução

- 16 combinações levaram 285s (sequencial)
- 400 combinações levariam ~4.750s (~79 min) sequencial
- Com 2 workers paralelos: ~40 min por instância
- 6 instâncias SM1: ~4 horas total

## Decisão sobre Performance

O sandbox tem 2 cores. Cada backtest de 40.500 barras leva ~18s.
Para 400 combinações com 2 workers: ~3.600s (~60 min) por instância.
Para 6 instâncias: ~6 horas total.

Isso é viável mas demorado. Alternativa: reduzir o grid para 3 valores por
parâmetro (3x3x3x3 = 81 combinações) → ~12 min por instância → ~72 min total.
