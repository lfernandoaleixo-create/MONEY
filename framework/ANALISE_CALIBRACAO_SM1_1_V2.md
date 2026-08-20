# Análise Detalhada — Calibração SM1.1 v2 (com proteção de 1 barra)

## Resultado Principal

O grid search rodou 400 combinações em 62 minutos. **37.8% do grid tem PF > 1.0** — uma melhoria ENORME vs os 3% anteriores (antes da proteção de 1 barra).

## O Problema: Teste de Vizinhança Falhou

O Top 5 do grid tem PFs de 1.34 a 1.37 — o que PASSARIA no gate de 1.30.
Porém, o teste de vizinhança classificou todos os parâmetros como "INSTÁVEIS".

### Por que?

O script de vizinhança verifica se os parâmetros vizinhos TAMBÉM são bons.
Quando um parâmetro é "instável", o script VOLTA AO DEFAULT ao invés de usar
o valor calibrado. Resultado: todos voltaram ao default → PF = 0.91 (baseline).

### O que isso significa?

Significa que os melhores resultados (PF 1.34-1.37) estão em "picos" isolados,
não em "platôs". Mas ATENÇÃO: com 37.8% de densidade, isso pode ser um problema
no CRITÉRIO DE VIZINHANÇA, não na estratégia.

## Hipótese: O critério de vizinhança está muito rígido

Se 37.8% do grid (151 combinações) tem PF > 1.0, e o Top 5 tem PF > 1.34,
é improvável que NENHUM parâmetro tenha vizinhos bons. O problema pode ser:

1. A definição de "vizinho" está muito estreita (só olha ±1 step)
2. O threshold de "bom" está muito alto (exige PF > 1.0 em 50%+ dos vizinhos)
3. A interação entre parâmetros está confundindo a análise

## Próximo Passo

1. Ler o JSON detalhado para ver QUAIS combinações deram PF > 1.30
2. Verificar manualmente se elas formam clusters (platôs)
3. Se sim: ajustar o critério de vizinhança
4. Se não: aceitar que SM1.1 WIN Trend não tem edge robusto

## Nota Importante

Mesmo que SM1.1 WIN Trend falhe, isso NÃO invalida as outras 24 instâncias.
Cada instância é independente. Precisamos rodar SM1.2 (WDO), SM2, SM3, SM4.
