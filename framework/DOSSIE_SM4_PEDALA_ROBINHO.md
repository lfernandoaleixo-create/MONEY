# Dossiê de Diagnóstico: SM4 — Pedala Robinho (Reversão de Exaustão)

**Autores:** Manos e Fernando  
**Data do Diagnóstico:** Julho/2025  
**Status:** SUSPENSA no timeframe M5 (Incompatível estruturalmente)  

Este dossiê documenta o diagnóstico completo da estratégia SM4, explicando matematicamente por que ela não performa no gráfico de 5 minutos (M5) e deixando um roadmap claro para retomada futura em timeframes maiores.

---

## 1. Visão Geral da Estratégia

A **SM4 (Pedala Robinho)** é um setup de reversão extrema. A premissa é identificar um movimento de exaustão absoluta (representado por uma "Barra 10Q" rompendo bandas de Bollinger) seguido por um engolfo rápido na direção contrária (o "descredenciamento"). O objetivo é capturar a reversão violenta de um mercado que esticou demais.

### 1.1. Os Critérios Originais do Setup
1.  **Condição de Armação:** Surgimento de uma Barra 10Q (candle com range no percentil 90 histórico) fechando fora da Banda de Bollinger.
2.  **Descredenciamento:** O mercado deve romper a mínima (em caso de compra) da Barra 10Q em até 3 barras subsequentes.
3.  **Filtro de Risco:** O stop (distância entre a entrada e a máxima da Barra 10Q) não pode exceder um limite financeiro predefinido.

---

## 2. O Diagnóstico Matemático (O Problema do M5)

Durante a calibração de 6 meses (13.824 barras analisadas por ativo), a SM4 gerou **ZERO trades** com os parâmetros originais. O diagnóstico detalhado revelou um "funil" estruturalmente incompatível com o timeframe M5:

### 2.1. A Raridade da Barra 10Q no M5
A Barra 10Q é definida como um candle excepcionalmente grande. No M5, candles dessa magnitude ocorrem quase exclusivamente durante eventos de altíssima volatilidade (Payroll, CPI, discursos de Banco Central). Esses eventos não representam exaustão natural do mercado, mas sim reprecificação institucional imediata.

### 2.2. A Falha do Descredenciamento Rápido
O setup exige que o descredenciamento (reversão) ocorra em até 3 barras (15 minutos). No M5, após uma barra de notícia gigantesca, o mercado raramente reverte imediatamente. Ele tende a consolidar no topo/fundo ou continuar o movimento. Em 6 meses, houve **apenas 1 caso** em que a barra foi descredenciada no tempo limite.

### 2.3. O Problema do Risco (Stop Gigante)
Mesmo quando relaxamos o tempo de descredenciamento para 10 barras (50 minutos), os poucos sinais gerados esbarravam no filtro de risco. Como a Barra 10Q no M5 é enorme (ex: 600 pontos no WIN), colocar o stop na extremidade dessa barra gera um risco financeiro inaceitável para o modelo de gestão.

---

## 3. Tentativas de Relaxamento (Testes Realizados)

Para tentar salvar o setup no M5, realizamos um backtest relaxando todos os parâmetros ao máximo:
*   Multiplicador da Barra 10Q reduzido de 1.5 para 1.2 (para aceitar barras menores)
*   Tempo de descredenciamento aumentado de 3 para 10 barras
*   Risco máximo tolerado aumentado de 300 para 600 pontos no WIN

**Resultado do Teste Relaxado:** Apenas 8 ordens submetidas em 6 meses, com Win Rate negativo. Conclusão: Forçar a SM4 no M5 resulta em sinais de baixa qualidade.

---

## 4. Roadmap para o Futuro (O que fazer quando reativar)

A SM4 não é um setup ruim, ela apenas exige um contexto de exaustão natural que não se forma em 5 minutos. Quando decidirmos reativar esta estratégia, o caminho validado é:

1.  **Mudar o Timeframe:** Migrar a SM4 exclusivamente para o **M15 ou M30**. Nesses gráficos, uma Barra 10Q representa 15 a 30 minutos de exaustão contínua, o que atrai players de reversão de forma muito mais confiável.
2.  **Ajustar a Métrica de Risco:** Em timeframes maiores, o stop será naturalmente mais caro em pontos. A estratégia precisará operar com posição reduzida (ex: 2 minis ao invés de 10 minis) para manter o risco financeiro equalizado com o resto do portfólio.
3.  **Gatilho de Entrada Diferenciado:** Ao invés de exigir o rompimento da mínima da Barra 10Q (o que deixa o stop gigante), testar a entrada no fechamento de um candle de reversão (ex: Estrela Cadente) que ocorra *dentro* do range da Barra 10Q.

---
*Fim do Dossiê. Documento gerado para arquivamento definitivo e retomada futura.*
