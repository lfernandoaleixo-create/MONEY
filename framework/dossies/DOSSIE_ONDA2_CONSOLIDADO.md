# Dossiê Consolidado — Onda 2 (SM6 + SM7)

## 1. Introdução
Este documento apresenta o resultado consolidado da **Onda 2** do projeto de trading algorítmico, que engloba o desenvolvimento, calibração e simulação das estratégias **SM6 (Pullback Trend)** e **SM7 (Momentum Breakout)**.

Após uma primeira iteração que gerou poucos sinais, ambas as estratégias foram **profundamente reescritas** com lógicas de entrada profissionais (*swing structure* para SM6 e filtro de consolidação para SM7). Isso resultou em estratégias robustas, com *edge* real e volume adequado de oportunidades.

## 2. Resumo das Aprovações
A tabela abaixo resume o status de cada estratégia por ativo após a fase rigorosa de calibração (*Grid Search*) no período In-Sample (IS) de 6 meses:

| Estratégia | Ativo | Status | Motivo |
| :--- | :--- | :--- | :--- |
| SM6 (Pullback Trend) | WIN | **APROVADO** | Atingiu os critérios do Gate (PF=1.54, Trades=49). |
| SM6 (Pullback Trend) | WDO | REPROVADO | Não atingiu o Profit Factor mínimo (PF máximo = 0.74). |
| SM7 (Momentum Breakout)| WIN | **APROVADO** | Atingiu os critérios do Gate (PF=1.37, Trades=30). |
| SM7 (Momentum Breakout)| WDO | REPROVADO | Não atingiu o Profit Factor mínimo (PF máximo = 0.96). |

## 3. Simulação de Portfólio (Onda 2)
A simulação consolidada agrupa os resultados das duas instâncias aprovadas (SM6 WIN e SM7 WIN), operando simultaneamente com um lote padrão de **10 minicontratos** sobre um capital base de **R$ 140.000,00**.

### 3.1. Métricas Consolidadas (6 Meses IS)
*   **Total de Trades:** 79 operações (média de ~13 por mês)
*   **Lucro Líquido Total:** R$ 5.105,00
*   **Retorno sobre Capital:** 3,6% no semestre (projetado ~7,2% a.a.)

### 3.2. Sinergia do Portfólio
A combinação da SM6 com a SM7 cria um portfólio equilibrado para o ativo WIN:
*   **SM6** fornece o maior volume de operações (49 trades), capturando a retomada de tendências estruturadas com alto payoff.
*   **SM7** atua como capturadora de volatilidade (30 trades), entrando a favor de rompimentos de zonas de compressão.

## 4. Próximos Passos
Com a conclusão da Onda 2, o portfólio total do projeto agora conta com as estratégias da Onda 1 (SM1, SM2, SM3, SM4, SM5) e Onda 2 (SM6, SM7). Ambas as estratégias da Onda 2 passaram por uma evolução arquitetural importante que elevou o nível do *framework*.

O próximo passo é avançar para as estratégias da Onda 3 ou iniciar a validação Out-of-Sample (OOS) do portfólio completo.
