# Resultados Consolidados da Calibração — 21/07/2026

## Tempos de Execução
- SM1 (Clássica): 116.7 min
- SM2 (Trade da Bunda): 29.4 min
- SM3 (Momentum): 15.1 min
- SM4 (Pedala Robinho): 5.2 min
- **Total: 166.4 min (2h46)**

## SM1 — A Clássica (6 instâncias)

| Instância | Status | PF | Trades | WR |
|-----------|--------|---:|-------:|---:|
| SM1_1 Trend WIN | REPROVADA_WR | 1.77 | 54 | 29.6% |
| SM1_2 Trend WDO | REPROVADA_WR | 3.13 | 24 | 25.0% |
| SM1_3 Consol WIN | REPROVADA_WR | 0.10 | 18 | 11.1% |
| SM1_4 Consol WDO | REPROVADA_POUCOS_TRADES | inf | 1 | 100% |
| SM1_9 Emendada WIN | REPROVADA_WR | 1.77 | 54 | 29.6% |
| SM1_10 Emendada WDO | REPROVADA_WR | 2.58 | 24 | 25.0% |

**Análise:** PFs bons (1.77-3.13) mas WR consistentemente <30%. Estratégia gera poucos trades com alto payoff.
SM1_1 e SM1_9 (Emendada) deram resultado idêntico — emendada não diferenciou.

## SM2 — Trade da Bunda (4 instâncias)

| Instância | Status | PF | Trades | WR |
|-----------|--------|---:|-------:|---:|
| SM2_1 TDB Trend WIN | REPROVADA_POUCOS_TRADES | inf | 1 | 100% |
| SM2_2 TDB Trend WDO | REPROVADA_POUCOS_TRADES | 8.92 | 2 | 50% |
| SM2_3 TDB Consol WIN | ERRO | - | 0 | - |
| SM2_4 TDB Consol WDO | REPROVADA_POUCOS_TRADES | inf | 1 | 100% |

**Análise:** Praticamente zero trades gerados. A estratégia SM2 não está encontrando setups no dataset.

## SM3 — Momentum (5 instâncias)

| Instância | Status | PF | Trades | WR |
|-----------|--------|---:|-------:|---:|
| SM3_1 Voltadinha WIN | ERRO (0 válidos) | - | 0 | - |
| SM3_2 Voltadinha WDO | ERRO (0 válidos) | - | 0 | - |
| SM3_3 Susto WIN | ERRO (0 válidos) | - | 0 | - |
| SM3_4 Susto WDO | ERRO (0 válidos) | - | 0 | - |
| SM3_5 Clonados WIN | ERRO (0 válidos) | - | 0 | - |

**Análise:** Zero trades em todas as instâncias. A estratégia SM3 não está gerando sinais.
Possível causa: parâmetros não estão sendo passados corretamente para a estratégia,
ou a lógica de detecção de setup não funciona com o dataset gerado.

## SM4 — Pedala Robinho (4 instâncias)

| Instância | Status | PF | Trades | WR |
|-----------|--------|---:|-------:|---:|
| SM4_1 Range WIN | ERRO (0 válidos) | - | 0 | - |
| SM4_2 Range WDO | ERRO (0 válidos) | - | 0 | - |
| SM4_3 Absorcao WIN | ERRO (0 válidos) | - | 0 | - |
| SM4_4 Absorcao WDO | ERRO (0 válidos) | - | 0 | - |

**Análise:** Zero trades em todas as instâncias. Mesma situação da SM3.

## Diagnóstico Geral

1. **SM1 funciona** mas com WR baixo (próximo ao gate de 30%)
2. **SM2 quase não gera trades** — setup muito restritivo ou bug na detecção
3. **SM3 e SM4 não geram nenhum trade** — provável problema na interface entre o script de calibração e as classes de estratégia (parâmetros não reconhecidos, ou lógica de setup não compatível com o dataset)

## Próximos Passos
1. Investigar por que SM3 e SM4 não geram trades (testar com verbose=True)
2. Verificar se os parâmetros estão sendo passados corretamente para as estratégias
3. Considerar relaxar o gate de WR para SM1 (de 30% para 25%)
4. Investigar SM2 — por que tão poucos trades
