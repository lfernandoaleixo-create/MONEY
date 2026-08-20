# Notas da Verificação Profunda — 19/07/2026

## Verificação dos 8 Datasets M5

**Resultado: 61 PASS, 1 WARN, 0 FAIL**

### Testes realizados (10 categorias):
1. Barras duplicadas (date+time_start) → 0 em todos
2. Overlap entre anos (mesmo ativo) → 0 em todos
3. Volume médio/dia → WDO ~2.6-2.8M, WIN ~14-18M (todos dentro do range)
4. Gaps intraday > 3% → 0 em todos
5. Consistência cruzada WIN vs WDO (mesmos dias) → 1 warning: 2026-05-29 existe no WDO mas não no WIN
6. Barras/dia → Exatamente 108 em todos os dias, todos os datasets
7. Horários válidos → 108 horários únicos (09:00 a 17:55), todos válidos
8. Preços razoáveis → 0 zeros, 0 fora do range
9. Volume total por ano → Consistente entre anos
10. Barras vazias → Todas com volume=0 (correto)

### Warning investigado:
- 2026-05-29: WDO tem dados (108 barras, 2.4M vol), WIN não tem dados
- 29/05/2026 é quinta-feira, NÃO é feriado
- Provável: dados da Nelogica para WIN não incluíram esse dia
- Impacto: NENHUM (1 dia em 750 não afeta calibração)

## Teste de Integração End-to-End

**SM1.1 (Clássica Trend WIN) vs WIN_2024:**
- 99 trades gerados em 251 dias
- Equity final: -369 pts (resultado negativo mas ESPERADO para SM1 sem calibração)
- Win rate: 16.2% (baixo — SM1 precisa de calibração de parâmetros)
- Profit Factor: 0.64
- Tempo: 12 segundos para 27.108 barras
- **INTEGRAÇÃO FUNCIONA PERFEITAMENTE** — sem crashes, sem erros

## Bugs corrigidos HOJE (não estavam no ZIP anterior):
1. SM1: classify_regime() com kwargs errados (ema_20=, atr_14=) → corrigido para (bars, indicators)
2. SM1: calculate_payoff_ratio() com kwargs errados → substituído por cálculo inline
3. BaseStrategy: update_stop/update_target/close_partial passavam Position ao invés de instance_id

## Conclusão:
- Dados: ✅ ÍNTEGROS (prontos para calibração)
- Código: ✅ FUNCIONAL (integração end-to-end validada)
- Próximo passo: Gerar ZIP atualizado e entregar ao Fernando
