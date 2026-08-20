# Etapa 5 — Notas de Análise dos Resultados

## Descoberta Principal

A ordem das strategies no runner já é por SM number (menor primeiro: SM1 → SM2 → SM5 → ... → SM12). Quando `enable_precedence_rules=False`, a exposure limit (max 1 WIN) simplesmente aprova a **primeira** da lista — que é exatamente a de menor SM number. Resultado: idêntico ao cenário COM precedência.

Para revelar o impacto REAL, testamos com ordem **INVERTIDA** (SM12 primeiro).

## Resultados dos 10 Cenários

| Cenário | Trades | PnL (R$) | ΔPnL | WR% | PF | MaxDD |
|---------|--------|-----------|------|-----|-----|-------|
| 1. BASELINE | 771 | 88.028,56 | 0 | 35,1% | 1,49 | 10.668 |
| 2. INVERTIDO SEM precedência | 782 | 76.590,64 | -11.438 | 33,8% | 1,42 | 11.244 |
| 3. INVERTIDO COM precedência | 778 | 87.073,56 | -955 | 34,8% | 1,48 | 11.083 |
| 4. SEM Regra SM10>SM12 | 771 | 88.028,56 | 0 | 35,1% | 1,49 | 10.668 |
| 5. SEM Regra SM6 vs SM7 | 771 | 88.028,56 | 0 | 35,1% | 1,49 | 10.668 |
| 6. SEM Regra SM11>SM8 | 771 | 88.028,56 | 0 | 35,1% | 1,49 | 10.668 |
| 7. SEM Regra SM9>SM8 | 771 | 88.028,56 | 0 | 35,1% | 1,49 | 10.668 |
| 8. SEM confluência SM10+SM11 | 771 | 88.028,56 | 0 | 35,1% | 1,49 | 10.668 |
| 9. SEM regra default | 771 | 88.028,56 | 0 | 35,1% | 1,49 | 10.668 |
| 10. SEM redução correlação | 771 | 88.225,76 | +197 | 35,1% | 1,48 | 10.668 |

## Análise

### 1. Precedência PROTEGE o portfólio (R$ 11.438)
- Sem precedência + ordem invertida (worst case): R$ 76.591 (-R$ 11.438 vs baseline)
- A precedência garante que as SMs de menor número (mais testadas, mais robustas) tenham prioridade

### 2. PM COM precedência é quase determinístico
- Cenário 3 (invertido COM precedência): R$ 87.074 (apenas -R$ 955 vs baseline)
- A diferença de R$ 955 vem de efeitos cascata: quando a ordem muda, os fills ocorrem em barras diferentes, gerando uma cadeia de eventos ligeiramente diferente
- Isso é aceitável e esperado (< 1,1% de diferença)

### 3. Regras específicas NÃO têm impacto isolado (cenários 4-9)
- Nenhuma regra específica (SM10>SM12, SM6 vs SM7, SM11>SM8, SM9>SM8, confluência, default) muda o resultado
- Razão: como a ordem natural já é por SM number, a exposure limit já implementa o mesmo efeito
- As regras são REDUNDANTES com a ordem de iteração — mas são NECESSÁRIAS como safety net caso a ordem mude

### 4. Redução por correlação WIN×WDO tem impacto mínimo (+R$ 197)
- Desativar a redução de lote por correlação gera apenas +R$ 197 (0,2% do PnL)
- Impacto negligenciável — a regra pode ser mantida como proteção sem custo significativo

### 5. Instâncias mais afetadas pela inversão de ordem
- **SM5_1_SEGUNDA_BARRA_WIN**: -R$ 15.299 (de R$ 14.591 para -R$ 708) — MAIOR IMPACTO
- **SM12_1_TFO_WIN**: +R$ 5.912 (de -R$ 1.648 para R$ 4.265)
- **SM11_1_WEDGE_WIN**: -R$ 3.560 (de R$ 8.785 para R$ 5.225)
- **SM9_2_BREAKOUT_MODE_WDO**: +R$ 2.626 (de R$ 1.557 para R$ 4.183)
- **SM12_6_RO_WIN**: +R$ 2.232 (de R$ 7.018 para R$ 9.250)

## Conclusão

As regras de precedência funcionam como uma **safety net** que garante determinismo independente da ordem de iteração. No cenário atual (ordem natural por SM number), elas são redundantes com a exposure limit. Porém, em produção, a ordem de chegada dos sinais pode variar (latência, threading), tornando as regras essenciais.

**Veredicto: MANTER todas as regras de precedência como estão.** Custo zero no cenário atual, proteção de R$ 11.438 no worst case.
