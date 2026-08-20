# Estado: Validação do Market Reader — 08/08/2026

## Contexto
Fernando pediu validação rigorosa do Market Reader antes de criar instâncias novas.
A meta é R$ 350k no WDO em 18 meses.

## O que foi feito hoje:
1. Cérebro 3 Camadas (Macro + Zonas + Fluxo) implementado em helpers/market_reader.py
2. Lógica de decisão WDO em helpers/cerebro_decision_wdo.py
3. Testamos relaxar filtros das instâncias — DESASTRE (de -R$3.894 para -R$78.448)
4. Conclusão: NÃO dá para forçar setups de tendência num ativo lateral
5. As 4 instâncias WDO que funcionam (SM1_2, SM5_2, SM12_1, SM12_3) dão apenas R$27.418 em 18 meses
6. Fernando: "é ridículo, tudo que fizemos não serve para nada"
7. Eu expliquei: o Cérebro está certo, faltam instâncias de REVERSÃO para o WDO
8. Fernando pediu: validar se a leitura de mercado está correta ANTES de criar instâncias

## Próximo passo:
Rodar etapa9_validacao_market_reader.py e analisar se as zonas e o fluxo estão corretos.

## Decisões fixas:
- 10 minis, regra 2x2
- WIN e WDO independentes
- Janela macro 20 dias
- 4 instâncias WDO ativas: SM1_2, SM5_2, SM12_1, SM12_3
- SM2_2, SM3_2, SM8_1, SM9_2, SM12_4 DESATIVADAS no WDO (sangram)
- Filtros relaxados NÃO funcionam — reverter para original

## Arquivos chave:
- /framework/helpers/market_reader.py — Market Reader 3 camadas
- /framework/helpers/cerebro_decision_wdo.py — Lógica de decisão WDO
- /framework/helpers/zonas_briga_engine.py — V1 (só max/min)
- /framework/helpers/zonas_briga_engine_v2.py — V2 (com swings)
- /framework/helpers/macro_context_engine.py — Contexto Macro 20d
- /framework/etapa9_validacao_market_reader.py — Script de validação em andamento
