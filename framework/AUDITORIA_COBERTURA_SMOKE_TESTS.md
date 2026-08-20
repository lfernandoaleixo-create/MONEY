# AUDITORIA DE COBERTURA — Smoke Tests SM2/SM3/SM4

**Data:** 2026-07-19

---

## O QUE OS SMOKE TESTS COBREM (39 testes passando)

### Cobertura Atual

| Categoria | Testes | O que validam |
|---|---|---|
| Fábricas SM2 | 5 | Instanciação, IDs únicos, assets, regime_types, classe correta |
| Fábricas SM3 | 6 | Instanciação, IDs únicos, assets, entry_types, stop_financeiro, classe correta |
| Fábricas SM4 | 6 | Instanciação, IDs únicos, assets, gate_absorcao, max_daily_trades, classe correta |
| Lógica SM2 | 4 | on_bar sem crash (IDLE + sequência), candle de força arma, day_start reseta |
| Lógica SM3 | 7 | on_bar sem crash, detecção voltadinha, detecção susto, veto climático, day_start, config clonados |
| Lógica SM4 | 7 | on_bar sem crash, detecção 10Q, sequência descredenciamento, trava disciplinar, day_start, veto horário |
| Cruzados | 4 | Total instâncias (15), IDs globalmente únicos, instanciação sem crash, on_bar sem crash |

### O que ESTÁ coberto com certeza:
1. Nenhuma estratégia crashou com barras sintéticas normais.
2. Fábricas criam o número correto de instâncias com parâmetros corretos.
3. Máquina de estados transiciona sem erro (IDLE → ARMED para SM2/SM4).
4. Vetos funcionam (climático SM3, horário SM4, trava disciplinar SM4).
5. Day_start reseta corretamente.

---

## O QUE OS SMOKE TESTS NÃO COBREM (lacunas)

### Lacunas Críticas (devem ser testadas com dados reais)

| # | Cenário NÃO testado | Impacto | Quando testar |
|---|---|---|---|
| 1 | SM3 parcial 1:1 (breakeven) | Pode nunca executar parcial em produção | Com Parquets |
| 2 | SM3 lotes clonados (apenas próxima barra) | Pode clonar em barra errada | Com Parquets |
| 3 | SM4 stop = extremo + 1 tick (preço exato) | Stop pode estar errado | Com Parquets |
| 4 | SM4 alvo = próximo PR (preço exato) | Alvo pode estar errado | Com Parquets |
| 5 | SM2 bandeira → entrada STOP no rompimento | Pode nunca gerar trade | Com Parquets |
| 6 | Integração BaseStrategy ↔ Engine (update_stop, close_partial) | Incompatibilidade de assinatura (CORRIGIDA HOJE) | Com Parquets |
| 7 | Ordens MARKET executam na ABERTURA da próxima barra (não no close) | SM3/SM4 podem ter PnL deslocado | Com Parquets |
| 8 | SM4 instâncias 4.3/4.4 bloqueadas (gate_absorcao) | Devem gerar ZERO trades | Com Parquets |

### Lacunas Menores (aceitáveis para smoke tests)

| # | Cenário NÃO testado | Justificativa para aceitar |
|---|---|---|
| 9 | SM2 gate_macro (instâncias 2.5/2.6) | Gate desligado — stub retorna True |
| 10 | SM3 sizing dinâmico (Kelly) | Simplificação declarada — lote fixo |
| 11 | SM4 sizing máximo (Kelly) | Simplificação declarada — lote fixo |
| 12 | Interação entre SM1 e SM4 (trava cruzada) | Requer Portfolio Manager |

---

## BUGS ENCONTRADOS DURANTE AUDITORIA DE COBERTURA

| # | Bug | Onde | Impacto | Status |
|---|---|---|---|---|
| 1 | `BaseStrategy.update_stop()` passava Position ao invés de instance_id | base_strategy.py | TypeError em runtime com engine real | ✅ CORRIGIDO |
| 2 | `BaseStrategy.update_target()` passava Position ao invés de instance_id | base_strategy.py | TypeError em runtime com engine real | ✅ CORRIGIDO |
| 3 | `BaseStrategy.close_partial()` passava Position ao invés de instance_id + bar | base_strategy.py | TypeError em runtime com engine real | ✅ CORRIGIDO |

---

## CONCLUSÃO

Os smoke tests atuais são **suficientes para a fase de desenvolvimento** (Onda 1, Passo 8). Eles garantem:
- Zero crashes com dados sintéticos.
- Configuração correta de todas as instâncias.
- Máquina de estados funcional.
- Vetos operacionais.

As lacunas críticas (#1-#8) serão cobertas automaticamente quando os Parquets forem restaurados e os testes de dados reais rodarem (Passo 9/10).

**Veredicto: ✅ Cobertura ADEQUADA para a fase atual.**
