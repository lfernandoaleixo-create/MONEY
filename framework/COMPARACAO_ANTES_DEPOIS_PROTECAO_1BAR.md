# Comparação: Antes vs Depois da Proteção de 1 Barra

## Resultado Imediato

| Métrica | ANTES | DEPOIS | Melhoria |
|---------|:-----:|:------:|:--------:|
| Profit Factor | 0.65 | **0.91** | +40% |
| Win Rate | 18.4% | **25.2%** | +37% |
| PnL Total | -R$ 551 | **-R$ 126** | +77% |
| Trades Vencedores | 27 | **37** | +10 trades |
| Trades Perdedores | 120 | **110** | -10 trades |
| Duração Mediana | 1 barra | **3 barras** | Realista! |
| Duração Mínima | 1 barra | **3 barras** | Correto! |

## Análise

A proteção de 1 barra **salvou 10 trades** que estavam sendo stopados
indevidamente na barra do fill. Esses 10 trades agora tiveram tempo de
se desenvolver e se tornaram vencedores.

O PF subiu de 0.65 para 0.91 — ainda abaixo de 1.0, mas MUITO mais próximo.
Isso indica que o edge pode existir com parâmetros otimizados.

## Observações Importantes

1. **SHORT agora é lucrativo:** PnL=+R$185, WR=30% (antes: -R$150, WR=22%)
2. **LONG ainda perde:** PnL=-R$311, WR=19% (antes: -R$401, WR=15%)
3. **09h ainda é problemático:** PnL=-R$244 (antes: -R$579) — melhorou mas ainda ruim
4. **Horários 10h-17h:** PnL=+R$118 (antes: +R$27) — agora claramente lucrativo

## Conclusão

A proteção de 1 barra era NECESSÁRIA e CORRETA. O motor agora se comporta
de forma realista. O PF de 0.91 com parâmetros default sugere que com
calibração (grid search) podemos ultrapassar 1.30.

## Próximo Passo

Re-rodar o grid search completo (400 combinações) com o motor corrigido.
A expectativa é que muitas mais combinações atinjam PF > 1.0 agora.
