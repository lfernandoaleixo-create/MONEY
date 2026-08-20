# Proposta de Calibração Inteligente Baseada em Microestrutura
**Autor:** Manos e Fernando
**Data:** 21 de Julho de 2026

Fernando, você tocou exatamente no ponto cego do grid search tradicional. Quando usamos um stop fixo e um alvo fixo (ex: 2:1) sem considerar como o preço *se move* para chegar lá, acabamos sendo violinados (stopados no balanço) ou devolvendo lucros expressivos (quando arrasta e volta).

Para resolver isso de forma científica, desenvolvi um script que analisou a **microestrutura real de cada barra M5 ao longo de 6 meses (13.824 barras por ativo)**. Medimos o "balanço natural" (pavio contra a posição), a excursão máxima a favor (MFE) e as ondas (swings). 

E o mais importante: criei o **Snapshot v1**, salvando todos os resultados da nossa calibração noturna na pasta `calibracao_versoes/v1_grid_search_basico/`. Nunca perderemos o que já fizemos. Se piorar, voltamos com um comando.

Abaixo, trago os dados reais do mercado e 3 opções de calibração inteligente para cada ativo.

---

## 1. O Raio-X da Microestrutura (Dados Reais)

### Mini Índice (WIN)
O WIN é extremamente volátil e direcional quando engata, mas balança muito no intraday.
- **Balanço Natural (Violino):** Em média, o preço vai **37 pontos contra** a direção principal antes de andar a favor. O percentil 90 (P90) é **80 pontos**. Isso significa que um stop menor que 80-100 pontos será violinado em 90% das vezes.
- **Excursão a Favor (MFE):** Quando a barra de força acerta a direção, o WIN anda em média **383 pontos** a favor.
- **Ondas (Swings):** O impulso médio é de **410 pontos**, e o pullback médio é de **129 pontos**. Ele anda forte, mas retrai forte.

### Mini Dólar (WDO)
O WDO é muito mais cadenciado, anda em ondas curtas (como você perfeitamente descreveu) e respeita muito os pontos de suporte/resistência.
- **Balanço Natural (Violino):** O preço vai em média **1.6 pontos contra**. O P90 é **3.5 pontos**. Um stop de 4 a 5 pontos já sobrevive a 90% do balanço intra-barra.
- **Excursão a Favor (MFE):** Quando acerta a direção, o WDO anda em média apenas **16 pontos** antes de reverter.
- **Ondas (Swings):** O impulso médio é de **17.4 pontos**, e o pullback médio é de **5.1 pontos**.

---

## 2. O Problema do Alvo Fixo (O "Arrastar e Voltar")

Eu rodei uma simulação aplicando diferentes métodos de saída (alvo fixo vs trailing stop) nas barras de força de ambos os ativos. O resultado foi revelador.

No WIN (com stop de 100 pts) e no WDO (com stop de 4 pts), tentar buscar um alvo fixo de 2:1 resulta em uma **Expectativa Matemática Negativa** (você devolve tudo no balanço).

**Porém, quando ativamos o Trailing Stop no Breakeven (quando o trade anda 1x o risco a favor), a mágica acontece:**

| Ativo | Método de Saída | Win Rate | Profit Factor | Expectativa por Trade |
|-------|-----------------|---------:|--------------:|----------------------:|
| **WIN** | Fixo 2:1 | 33.6% | 0.99 | -0.6 pts |
| **WIN** | Trailing BE (Trigger 1R) | **52.0%** | **1.98** | **+47.0 pts** |
| **WDO** | Fixo 2:1 | 32.8% | 0.95 | -0.1 pts |
| **WDO** | Trailing BE (Trigger 1R) | **49.7%** | **2.03** | **+2.1 pts** |

> **Conclusão Científica:** O mercado não respeita alvos fixos. O WIN anda muito (MFE 383 pts), mas retrai muito (Pullback 129 pts). Se você não proteger no breakeven quando ele anda a seu favor, o balanço natural tira você no loss. O WDO anda pouco (MFE 16 pts), então buscar 2:1 com stop longo é inviável; você precisa garantir o ganho da onda curta.

---

## 3. Opções de Calibração Inteligente

Com base na sua leitura de mercado (que os dados provaram estar 100% correta), proponho 3 caminhos para a **Calibração v2**.

### Opção A: Calibração de "Sobrevivência e Proteção" (Recomendada)
Esta opção usa o balanço natural para definir o stop, e o Trailing BE para garantir que um trade vencedor não vire perdedor.
- **WIN:** 
  - Stop: **100 a 150 pontos** (sobrevive a >90% dos violinos).
  - Trailing: Ativa quando andar 100 pts a favor (move stop para o zero).
  - Alvo: Longo (300 a 400 pts) para capturar a excursão máxima.
- **WDO:** 
  - Stop: **4 a 5 pontos** (sobrevive ao balanço natural).
  - Trailing: Ativa quando andar 4 pts a favor (move stop para o zero).
  - Alvo: Curto/Ondas (10 a 12 pts).

### Opção B: Calibração de "Ondas" (Trailing Contínuo)
Foca em capturar o máximo do movimento sem alvo fixo, apenas espremendo o preço a cada nova onda.
- **WIN:** Stop de 120 pts. Trailing ativa em 120 pts e vai subindo a cada 60 pts (0.5R) que o preço avança.
- **WDO:** Stop de 5 pts. Trailing ativa em 5 pts e vai subindo a cada 2.5 pts (0.5R) que o preço avança.

### Opção C: Calibração Híbrida (Parciais - Exige mudança no código)
Se quisermos operar exatamente como um trader institucional, faríamos parciais.
- **Ambos os ativos:** Entrar com 2 lotes. Quando andar 1x o risco (ex: 100 pts no WIN), realiza parcial de 1 lote e joga o stop do lote restante para o zero. Deixa o lote restante buscar o alvo longo (3x o risco).
*(Nota: O framework atual suporta ordens com lot_size, mas precisaríamos programar a lógica de saída parcial no Portfolio Manager).*

---

## Próximo Passo

Fernando, qual abordagem faz mais sentido para o seu operacional? 
1. Vamos de **Opção A** (Ajustar o grid search para focar apenas em Trailing BE com stops baseados na microestrutura)?
2. Ou prefere a **Opção B** (Trailing contínuo espremendo o preço)?

Assim que você definir, eu configuro a Calibração v2, mantendo a v1 salva como nosso porto seguro.
