# Plano Estratégico Unificado: Caminho para R$ 600.000

**Data:** 05/08/2026
**Autores:** Manos e Fernando

---

## 1. A Matemática da Meta

Para atingir **R$ 600.000 em 18 meses**, precisamos entender exatamente o que isso significa no dia a dia. A matemática não aceita ilusões.

*   **Meta Total:** R$ 600.000
*   **Prazo:** 18 meses (aprox. 396 dias úteis)
*   **Meta Diária Necessária:** **R$ 1.515 por dia líquido**

### O que o mercado nos oferece (A Realidade)
A análise de 18 meses de dados reais (Jul/2023 a Dez/2024) revela:
*   **WIN (Mini Índice):** A amplitude média diária é de **1.598 pontos**.
*   **WDO (Mini Dólar):** A amplitude média diária é de **58.2 pontos**.

### O que precisamos capturar
Assumindo a operação com **10 minicontratos** (R$ 2,00/ponto no WIN e R$ 100,00/ponto no WDO) e dividindo o risco meio a meio:
*   **Meta WIN:** R$ 757,50 = **379 pontos por dia** (23,7% da amplitude diária)
*   **Meta WDO:** R$ 757,50 = **7.6 pontos por dia** (13,0% da amplitude diária)

Segundo o Al Brooks, um trader profissional consistente captura entre 15% e 20% da amplitude diária. Portanto, **a meta é matematicamente factível**, mas está no limite do que é possível extrair de forma consistente sem alavancagem excessiva.

---

## 2. O Diagnóstico do Sistema Atual

Atualmente, nosso sistema está gerando **-R$ 207.944** (com 30 instâncias sem filtro) e **R$ 53.717** (com 21 instâncias e filtro Matriz V4). Estamos a 11x de distância da meta.

### Onde está o Gargalo?
O problema não é o Risco/Retorno (RR). Nosso sistema acerta alvos longos (RR médio de 2.0 a 2.5).
O problema é o **Win Rate (Taxa de Acerto)**, que está travado em ~31%.

Para um sistema com RR de 2.0 dar lucro, o Win Rate de *breakeven* é 33%. Com 31%, estamos perdendo dinheiro lentamente. Para chegar aos R$ 600k, **precisamos de um Win Rate de 40% a 45% com RR de 2.0**.

### Por que o Win Rate está baixo?
1.  **Operando lixo:** O sistema entra em barras de sinal fracas (pavios longos, corpos pequenos). O João Homem e o Brooks vetariam essas entradas visualmente.
2.  **Forçando setups no WDO:** O WDO é um ativo lateral (83.7% de overlap). Setups de tendência longa (SM6, SM10, SM11) são massacrados nele.
3.  **Saídas engessadas:** Muitos trades chegam a dar 1.5:1 ou 2:1 e voltam para o stop cheio porque o alvo fixo era 2.5:1. Falta flexibilidade na gestão.

---

## 3. O Caminho Crítico (O Plano de Ação)

Para fechar o gap de R$ 550.000, não podemos mais ficar "enxugando gelo" calibrando instância por instância. Precisamos de **3 alavancas sistêmicas**:

### Alavanca 1: Filtro Universal de Qualidade de Sinal (O "Olho do Brooks")
*   **O que é:** Uma regra global no Cérebro que veta *qualquer* entrada se a barra de sinal não for perfeita.
*   **A Regra:** Corpo > 50% do range da barra AND Fechamento no terço a favor da operação AND Tamanho da barra > 0.5 ATR.
*   **Impacto Esperado:** Reduzir o número de trades em 40%, mas elevar o Win Rate global de 31% para **40%+**. Isso transforma o sistema de perdedor para vencedor consistente.

### Alavanca 2: Separação de Natureza (WIN = Tendência, WDO = Scalp/Lateral)
*   **O que é:** Parar de espelhar instâncias. Aceitar a natureza de cada ativo.
*   **No WIN:** Manter SM6, SM7, SM10, SM11. Alvos longos (2.0 a 3.0), stops técnicos.
*   **No WDO:** Desligar SM6, SM7, SM10, SM11. Focar apenas em SM8 (Range Fader), SM5 (Segunda Barra) e SM12.1 (Abertura). Alvos curtos (1.0 a 1.5), stops no breakeven rápidos.
*   **Impacto Esperado:** Estancar o sangramento massivo de R$ 250k que o WDO causou ao tentar operar tendência.

### Alavanca 3: Gestão de Posição Dinâmica (O "Pedala Robinho" Institucional)
*   **O que é:** Implementar parciais e trailing stops inteligentes, em vez de alvo fixo ou stop fixo.
*   **A Regra:** Atingiu 1:1 de RR? Realiza 50% do lote (parcial) e move o stop para o breakeven. Deixa o resto tentar buscar o alvo 2:1 ou 3:1.
*   **Impacto Esperado:** Aumentar o Win Rate real (trades que saem no 0 a 0 ou com lucro pequeno não contam mais como perda total). Isso protege o capital nos dias difíceis.

---

## 4. O Cronograma de Execução

Se seguirmos este plano, não precisaremos de 6 meses de calibração isolada.

*   **Fase 1 (Imediata):** Implementar o Filtro Universal de Qualidade de Sinal no `portfolio_manager.py`. Isso afeta todas as instâncias de uma vez.
*   **Fase 2:** Implementar a Lógica de Parcial (50% no 1:1) na `base_strategy.py`.
*   **Fase 3:** Desligar as instâncias de tendência do WDO e focar a expansão apenas no WIN.
*   **Fase 4:** Rodar o backtest dos 18 meses com essas 3 regras globais ativas.

Se a matemática do Brooks estiver correta, a combinação de **Sinal Forte + Parcial 1:1 + Separação WIN/WDO** vai jogar nosso Win Rate para a casa dos 45-50%, o que, com 10 minis, baterá a meta de R$ 600k.
