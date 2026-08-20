# ORDEM DE IMPLEMENTAÇÃO — JUSTIFICATIVA DETALHADA

## CRITÉRIOS PARA DEFINIR A ORDEM

1. **Complexidade crescente** — começar pelas mais simples para validar o framework progressivamente
2. **Reuso de código** — implementar primeiro as que criam infraestrutura reutilizável
3. **Independência de dados** — priorizar VERDE sobre AMARELO sobre VERMELHO
4. **Valor informacional** — priorizar famílias que testam capacidades novas do engine
5. **Dependências entre famílias** — respeitar a cadeia SM1→SM2→SM4

---

## ONDAS DE IMPLEMENTAÇÃO

### ONDA 1: "BLOCO JOÃO — FUNDAÇÃO" (14 instâncias VERDES)
**Justificativa:** São as mais simples, já temos SM1 como referência, e testam o fluxo básico do framework (LIMIT, STOP, MARKET, trailing, parciais).

| Ordem | Família | Instâncias | Capacidade Nova Testada |
|:-----:|---------|:----------:|-------------------------|
| 1 | SM1 (ajustes) | 1.1-1.4, 1.9-1.10 | Regime consolidação, emendada (já existe, precisa calibrar) |
| 2 | SM2 | 2.1-2.4 | Bandeira, trendline de recuo, payoff 1:1 |
| 3 | SM4 | 4.1-4.2 | Falso rompimento, trava disciplinar inter-SM, Kelly |
| 4 | SM3 | 3.3-3.5 | Stop financeiro fixo, assimetria, lotes clonados |

**Total Onda 1:** 14 instâncias (6 SM1 + 4 SM2 + 2 SM4 + 2 SM3 Susto + SM3.5 Clonados = 15... mas SM1 já existe, então é ajuste + 9 novas)
**Entregável:** Relatório de backtest do Bloco 1 completo (instâncias VERDES)
**Tempo estimado:** 2-3 sessões

---

### ONDA 2: "BLOCO BROOKS — PULLBACK & BREAKOUT" (17 instâncias VERDES)
**Justificativa:** SM6 e SM7 são as famílias mais ricas do Bloco 2 e testam capacidades avançadas (rearme, handoff, hard stop, invalidação rápida). Implementá-las cedo permite validar o Portfolio Manager.

| Ordem | Família | Instâncias | Capacidade Nova Testada |
|:-----:|---------|:----------:|-------------------------|
| 5 | SM6 | 6.1-6.4, 6.7 | Rearme automático, TBTL, measured move, scale-out 50/25/25, truque de risco |
| 6 | SM7 | 7.1-7.6 | 4 regimes, 3 modos entrada, hard stop, invalidação rápida, handoff |

**Total Onda 2:** 11 instâncias (5 SM6 + 6 SM7)
**Entregável:** Relatório SM6+SM7, teste do conflito SM6 vs SM7 no Portfolio Manager
**Tempo estimado:** 2-3 sessões

---

### ONDA 3: "BLOCO BROOKS — RANGE & COMPRESSÃO" (4 instâncias VERDES)
**Justificativa:** SM8 e SM9 testam mecanismos únicos (stop-and-reverse, OCO bilateral, time stop, terços do range). Precisam ser implementadas antes de SM11 (que também usa S&R).

| Ordem | Família | Instâncias | Capacidade Nova Testada |
|:-----:|---------|:----------:|-------------------------|
| 7 | SM8 | 8.1-8.2 | Stop-and-reverse, time stop, terços do range, fade |
| 8 | SM9 | 9.1-9.2 | OCO bilateral, double stop, reversão com dobragem |

**Total Onda 3:** 4 instâncias
**Entregável:** Relatório SM8+SM9, validação do mecanismo S&R e OCO
**Tempo estimado:** 1-2 sessões

---

### ONDA 4: "BLOCO BROOKS — REVERSÃO & ESTRUTURA" (14 instâncias VERDES)
**Justificativa:** SM10, SM11 e SM12 são as mais complexas (máquinas de estado expandidas, contagem de pushes, ciclo transversal). Precisam de SM7 pronta (handoff) e SM8 pronta (S&R).

| Ordem | Família | Instâncias | Capacidade Nova Testada |
|:-----:|---------|:----------:|-------------------------|
| 9 | SM10 | 10.1-10.2 | Máquina expandida (5 estados), rearme, reentrada |
| 10 | SM11 | 11.1-11.6 | Estado COUNTING, 6 subtipos, failed wedge S&R |
| 11 | SM12 | 12.1-12.6 | Ciclo transversal, scale-in escalonado, handoff SM7→SM12 |

**Total Onda 4:** 14 instâncias (2 SM10 + 6 SM11 + 6 SM12)
**Entregável:** Relatório SM10+SM11+SM12, validação do handoff SM7→SM12 e precedência SM10>SM12
**Tempo estimado:** 3-4 sessões

---

### ONDA 5: "DADOS EXTERNOS — MACRO" (12 instâncias AMARELAS → VERDES)
**Justificativa:** Só pode ser feita DEPOIS de obter dados macro via Yahoo Finance. Implementa o `macro_gate.py` e ativa as instâncias que dependem de EWZ/SP500/DXY/Juros.

| Ordem | Família | Instâncias | Capacidade Nova Testada |
|:-----:|---------|:----------:|-------------------------|
| 12 | fetch_macro_data.py | — | Script de download Yahoo Finance (EWZ, DXY, DI1F, SP500) |
| 13 | SM1 Macro | 1.5-1.6 | Gate macro WIN/WDO |
| 14 | SM2 Macro | 2.5-2.6 | Gate macro TDB |
| 15 | SM5 | 5.1-5.4 | Abertura + gap macro + agregação M15 |
| 16 | SM6 Macro | 6.5-6.6 | Gate macro pullback |
| 17 | SM9 Direcional | 9.3-9.4 | OCO direcional com macro |
| 18 | SM10 Macro | 10.3-10.4 | Gate macro MTR |

**Total Onda 5:** 12 instâncias
**Entregável:** Relatório comparativo (com macro vs sem macro)
**Tempo estimado:** 1-2 sessões

---

### ONDA 6: "INTRA-BARRA — LIMITAÇÃO DECLARADA" (2 instâncias AMARELAS)
**Justificativa:** SM3.1/3.2 (Voltadinha) operam intra-barra. Implementamos com heurística OHLC e declaramos margem de erro de ~15%.

| Ordem | Família | Instâncias | Capacidade Nova Testada |
|:-----:|---------|:----------:|-------------------------|
| 19 | SM3 Voltadinha | 3.1-3.2 | Heurística OHLC para operação intra-barra |

**Total Onda 6:** 2 instâncias
**Entregável:** Relatório com nota de limitação
**Tempo estimado:** 0.5 sessão

---

### ONDA 7: "BLOQUEADAS — ABSORÇÃO" (10 instâncias VERMELHAS)
**Justificativa:** Estas instâncias dependem de leitura de book/absorção que é IMPOSSÍVEL em M5. Serão documentadas como "não-testáveis na rodada atual" e reservadas para quando/se tivermos dados de book.

| Ordem | Família | Instâncias | Decisão |
|:-----:|---------|:----------:|---------|
| — | SM1 Absorção | 1.7-1.8 | ADIADA — sem proxy confiável |
| — | SM4 Absorção | 4.3-4.4 | ADIADA — sem proxy confiável |
| — | SM8 Absorção | 8.3-8.4 | ADIADA — sem proxy confiável |
| — | SM10 Absorção | 10.5-10.6 | ADIADA — sem proxy confiável |

**Total Onda 7:** 10 instâncias (NÃO IMPLEMENTADAS)
**Entregável:** Documento declarando a limitação e condições para desbloqueio futuro

---

## RESUMO DA ORDEM

| Onda | Foco | Instâncias | Acumulado |
|:----:|------|:----------:|:---------:|
| 1 | Bloco João (fundação) | 14 | 14 |
| 2 | Brooks Pullback & Breakout | 11 | 25 |
| 3 | Brooks Range & Compressão | 4 | 29 |
| 4 | Brooks Reversão & Estrutura | 14 | 43 |
| 5 | Dados Externos (Macro) | 12 | 55 |
| 6 | Intra-Barra (Limitação) | 2 | 57 |
| 7 | Bloqueadas (Absorção) | 10 | 58* |
| **TOTAL IMPLEMENTÁVEL** | | **58** | |

*Nota: 10 instâncias da Onda 7 são ADIADAS, não implementadas. Total real = 58 implementáveis.

---

## HELPERS — ORDEM DE CRIAÇÃO

Os helpers devem ser criados ANTES das famílias que os usam:

| Helper | Criado ANTES de | Usado por |
|--------|-----------------|-----------|
| `pattern_detection.py` | Onda 1 | SM1, SM2, SM4, SM7, SM8, SM9 |
| `regime_classifier.py` | Onda 1 | Todas |
| `pr_calculator.py` | Onda 1 | SM1, SM2, SM3, SM4, SM5 |
| `trendline_engine.py` | Onda 2 | SM6, SM7, SM10, SM11, SM12 |
| `macro_gate.py` | Onda 5 | SM1, SM2, SM5, SM6, SM9, SM10 |
