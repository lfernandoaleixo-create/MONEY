# Diagnóstico Definitivo SM4 Pedala Robinho em M15

**Data:** 31/Jul/2026

## Resultado: INVIÁVEL TAMBÉM EM M15

### Funil de Filtragem (WIN, 6 meses, 4608 barras M15)

| Etapa | Quantidade | Observação |
|:---|:---:|:---|
| Total barras M15 | 4.608 | 6 meses representativos |
| Pass is_candle_forca (limiar=1.5) | 29 | Barras extremas existem |
| Fail veto horário | 0 | — |
| Fail regime inválido | 0 | — |
| Fail PR rompido | 0 | Todas romperam um PR |
| Fail extremo range | 7 | Não estavam no terço extremo |
| **ARMED** | **22** | Prontas para descredenciamento |
| **Descredenciadas (max_falha=10)** | **3** | Apenas 3 de 22 reverteram! |

### O Problema Fundamental

O descredenciamento exige que o mercado **reverta completamente** e feche além do open da barra 10Q. Em M15, uma barra 10Q tem range de 300-1500 pontos. Para o mercado reverter 300+ pontos em 10 barras (2.5 horas), ele precisa de um movimento igualmente violento na direção oposta.

A realidade é que **quando o mercado faz uma barra 10Q, ele geralmente continua na mesma direção** (momentum). Das 22 armadas:
- 8 ocorrem no final do dia (dia acaba antes de reverter)
- 11 continuam na direção da 10Q (momentum, não exaustão)
- Apenas 3 realmente revertem

### Conclusão Matemática

Com apenas **3 trades em 6 meses**, a SM4 é estatisticamente irrelevante em qualquer timeframe com os critérios originais do João. O setup exige:
1. Barra extrema (raro)
2. No extremo do range (reduz mais)
3. Que rompeu um PR (ok, quase todas)
4. Que o mercado REVERTA completamente em poucas barras (rarissimo)

### Veredicto Final

A SM4 Pedala Robinho é um setup de **observação visual** que o João identifica em tempo real com contexto de book/fluxo. Não é mecanizável com regras puramente price-action em nenhum timeframe (M5, M15, ou M30) porque:
- A "exaustão" que o João vê depende de leitura de fluxo (absorção institucional)
- Sem essa confirmação, a barra 10Q é simplesmente momentum (não exaustão)
- O descredenciamento raramente acontece sem a pressão institucional contrária

### Recomendação

Manter a SM4 **SUSPENSA** definitivamente no framework automatizado. Ela só será viável quando:
1. Tivermos dados de book/fluxo (Times & Trades)
2. Implementarmos detecção de absorção institucional
3. Ou mudarmos o gatilho de entrada (ex: não exigir descredenciamento completo)
