# VEREDICTO FINAL — Instâncias Frágeis (Etapa 9)

## Data: 2026-08-05

## RESULTADO DO TESTE INDIVIDUAL (sem PM, sem conflitos)

Todas as 5 instâncias frágeis foram testadas INDIVIDUALMENTE nos 18 meses.
Se o PM estivesse causando o problema, elas teriam PF > 1.0 individualmente.
**RESULTADO: TODAS têm PF < 1.0 mesmo sozinhas. O PM NÃO é o problema.**

| Instância | Trades | WR | PF | Payoff | Meses + | Veredicto |
|-----------|--------|-----|-----|--------|---------|-----------|
| SM12_4_DL_WDO | 186 | 26.3% | 0.80 | 2.24 | 7/18 | SETUP FRACO |
| SM3_2_MOMENTUM_VOLTADINHA_WDO | 43 | 23.3% | 0.55 | 1.81 | 5/18 | SETUP FRACO |
| SM6_1_PULLBACK_TREND_WIN | 154 | 19.5% | 0.61 | 2.50 | 7/18 | SETUP FRACO |
| SM2_2_TDB_TREND_WDO | 36 | 27.8% | 0.63 | 1.63 | 5/17 | SETUP FRACO |
| SM2_1_TDB_TREND_WIN | 41 | 24.4% | 0.38 | 1.19 | 3/17 | SETUP FRACO |

## CONTROLE: Instâncias Robustas (individual, sem PM)

| Instância | Trades | WR | PF | Payoff |
|-----------|--------|-----|-----|--------|
| SM12_6_RO_WIN | 520 | 25.4% | 1.07 | 3.15 |
| SM5_1_SEGUNDA_BARRA_WIN | 62 | 54.8% | 1.99 | 1.64 |
| SM12_2_MC_WIN | 559 | 32.7% | 1.10 | 2.26 |

## ANÁLISE: POR QUE AS FRÁGEIS NÃO TÊM EDGE?

1. **SM2_1_TDB_TREND_WIN (PF 0.38):** Payoff de apenas 1.19 com WR 24%. 
   Matematicamente impossível lucrar. O setup "Trade da Bunda" no WIN 
   com esses parâmetros simplesmente não funciona em 18 meses.

2. **SM3_2_MOMENTUM_VOLTADINHA_WDO (PF 0.55):** Payoff 1.81 com WR 23%.
   Precisaria de WR 35%+ para empatar. O filtro de entrada é muito fraco.

3. **SM6_1_PULLBACK_TREND_WIN (PF 0.61):** WR de apenas 19.5%! 
   O setup entra em TUDO e perde na maioria. Filtro de entrada péssimo.

4. **SM2_2_TDB_TREND_WDO (PF 0.63):** Payoff 1.63 com WR 28%.
   Marginal. Precisaria de WR 38%+ para lucrar.

5. **SM12_4_DL_WDO (PF 0.80):** Payoff 2.24 com WR 26%.
   O mais próximo de ser recuperável. Precisaria de WR 31%+ para lucrar.
   Ou aumentar o payoff para 3.0+ mantendo WR 26%.

## CONCLUSÃO

As 5 instâncias frágeis NÃO são recuperáveis com recalibração simples.
Elas não têm edge estatístico nos 18 meses de dados.
Elas foram "aprovadas" na calibração dos 6 meses por SORTE (os 6 meses
tinham condições específicas que favoreciam esses setups).

## PORTFÓLIO SEM AS 5 FRÁGEIS (16 instâncias):
- Trades: 2145
- Win Rate: 30.7%
- Profit Factor: 1.19
- PnL Total: R$ 80.066
- Max Drawdown: R$ 16.798
- Meses Positivos: 11/18 (61%)
- Retorno/Risco: 4.8x

## PROBLEMA REMANESCENTE
Mesmo sem as frágeis, PF = 1.19 (abaixo da meta de 1.30).
As instâncias "robustas" SM12_6_RO (PF 1.07) e SM12_2_MC (PF 1.10) 
são marginais individualmente. Elas funcionam no portfólio porque 
o volume de trades compensa, mas o edge individual é fino.

## DECISÃO NECESSÁRIA (para Fernando):
1. Remover as 5 frágeis e aceitar 16 instâncias com PF 1.19?
2. Tentar recalibrar SM12_4_DL (a mais próxima de ser recuperável)?
3. Aceitar que PF 1.19 nos 18 meses é o resultado real e que PF 1.62 
   nos 6 meses do Lab era inflado por seleção de período?
4. Adicionar mais instâncias robustas (SM5, SM8 são as melhores)?

## NOTA IMPORTANTE
Os 6 meses do Lab incluem 2025-02 e 2025-07 que NÃO estão nos 18 meses 
do IS (que vai de Jul/2023 a Dez/2024). Então a comparação Lab vs IS não 
é 100% justa — o Lab tem 2 meses de dados OOS misturados.
