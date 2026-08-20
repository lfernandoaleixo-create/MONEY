# Regras de Precedência Identificadas no PM

## Regras Específicas (Pares)

1. **Regra 1: SM10 vs SM12** — SM10 (MTR) SEMPRE tem precedência sobre SM12
2. **Regra 2/3: SM6 vs SM7** — Contexto determina (spike → SM7, pullback → SM6). Default: SM7 vence
3. **Regra 4: SM11 vs SM8** — SM11 (Wedge) tem precedência sobre SM8 (Range Fader)
4. **Regra 6: SM8 vs SM9** — SM9 (Breakout) tem precedência sobre SM8
5. **Regra 11: SM11 + SM10** — Confluência (ambos passam, lotes somados)

## Regras Gerais

6. **Default: Menor SM vence** — Se 2+ instâncias querem operar na mesma direção/ativo e nenhuma regra específica se aplica, a de menor número SM tem precedência
7. **Conflito de direção** — Se instâncias querem operar em direções opostas no mesmo ativo, a de menor SM vence

## Regras de Filtro Individual (Fase 1 do PM)

8. **Limite de exposição WIN** — Max 1 posição WIN aberta
9. **Limite de exposição WDO** — Max 1 posição WDO aberta
10. **Instância já posicionada** — Bloqueia se já está em trade
11. **Instância com ordens pendentes** — Bloqueia se já tem ordens no mercado (fix SM9)
12. **Redução por correlação WIN×WDO** — Se WIN e WDO abertos na mesma direção, reduz lote pela metade
