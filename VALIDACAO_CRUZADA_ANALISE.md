# Validação Cruzada: DualAssetRunner vs BacktestRunner Individual

## Resultado

| Instância | Integ.Tr | Indiv.Tr | ΔTr | Integ.PnL | Indiv.PnL | ΔPnL |
|---|---|---|---|---|---|---|
| SM1 WIN | 33 | 35 | -2 | R$ +1.701 | R$ +1.668 | R$ +32 |
| SM1 WDO | 28 | 29 | -1 | R$ +6.218 | R$ +6.144 | R$ +74 |
| SM2 WIN | 10 | 12 | -2 | R$ +852 | R$ +719 | R$ +133 |
| SM2 WDO | 13 | 13 | 0 | R$ +2.392 | R$ +1.955 | R$ +437 |
| SM3 WDO | 14 | 15 | -1 | R$ +5.014 | R$ +3.890 | R$ +1.124 ⚠️ |
| SM5 WIN | 35 | 38 | -3 | R$ +14.591 | R$ +13.955 | R$ +635 ⚠️ |
| SM5 WDO | 27 | 29 | -2 | R$ +3.531 | R$ +3.270 | R$ +261 |
| SM6 WIN | 43 | 47 | -4 | R$ +3.198 | R$ +4.335 | R$ -1.138 ⚠️ |
| SM7 WIN | 24 | 30 | -6 | R$ +1.490 | R$ +1.410 | R$ +80 ⚠️ |
| SM8 WDO | 43 | 45 | -2 | R$ +8.295 | R$ +10.547 | R$ -2.252 ⚠️ |
| SM9 WIN | 37 | 39 | -2 | R$ +5.010 | R$ +3.446 | R$ +1.565 ⚠️ |
| SM9 WDO | 51 | 51 | 0 | R$ +11.886 | R$ +11.062 | R$ +824 ⚠️ |
| SM10 WIN | 43 | 48 | -5 | R$ +2.785 | R$ +4.510 | R$ -1.725 ⚠️ |
| SM11 WIN | 66 | 71 | -5 | R$ +6.928 | R$ +10.165 | R$ -3.238 ⚠️ |
| **TOTAL** | **467** | **502** | **-35** | **R$ +73.890** | **R$ +77.077** | **R$ -3.187** |

## Diagnóstico

O DualAssetRunner perde 35 trades e R$ 3.187 vs individual. Isso ocorre porque:

1. **max_daily_trades compartilhado por ativo**: No DualAssetRunner, quando múltiplas estratégias WIN operam no mesmo dia, elas competem pelo mesmo pool de barras. Uma estratégia que entra primeiro pode "bloquear" a barra para outra.

2. **Interferência de posição**: O DualAssetRunner pode ter lógica de "uma posição por vez por ativo" que impede duas estratégias de operar simultaneamente no mesmo ativo.

3. **Padrão**: Quase todas as instâncias perdem trades no integrado (ΔTr negativo), exceto SM2 WDO e SM9 WDO que mantêm o mesmo número.

## Decisão

O relatório oficial foi gerado com **BacktestRunner individual** (cada instância isolada). O DualAssetRunner é como o Cérebro REAL opera em produção. Temos duas opções:

### Opção A: Usar resultados INDIVIDUAIS (BacktestRunner)
- Vantagem: Reproduz exatamente o que cada estratégia pode fazer isoladamente
- Desvantagem: Não reflete a realidade operacional (onde há competição por slots)
- Total SM1-SM11: R$ 77.077 + SM12: R$ 61.735 = **R$ 138.812**

### Opção B: Usar resultados INTEGRADOS (DualAssetRunner)
- Vantagem: Reflete a realidade operacional do Cérebro em produção
- Desvantagem: Resultado menor por interferência entre instâncias
- Total SM1-SM11: R$ 73.890 + SM12: R$ 61.735 = **R$ 135.625**

### Nota: O relatório OFICIAL anterior usou BacktestRunner individual
Confirmado pela análise dos scripts originais das ondas — cada instância foi rodada isoladamente.
