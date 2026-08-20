# Auditoria do Cérebro — Gap entre Intenção e Realidade

## O que o Cérebro DEVERIA fazer (Visão Original)

Conforme Blueprint V4 (Cap. 6) e Manual de Implementação Completo (Cap. 2.3):

1. **Classificador de Regime Compartilhado** (`regime_classifier.py`): Determina se o mercado está em Tendência, Consolidação, Transição ou Inválido. Cada família de estratégia deveria ser ligada/desligada com base nesse regime:
   - Tendência: SM1.1/1.2, SM6, SM7, SM10, SM11, SM12
   - Consolidação: SM1.3/1.4, SM2, SM4, SM8, SM9
   - Transição: NENHUMA opera
   - Inválido (spike violento / micro consolidação): NENHUMA opera

2. **Gate Macro** (`macro_gate.py`): Filtros EWZ/DXY/SP500/Juros para ativar/desativar instâncias com base em contexto macro. Planejado para Onda 5 (instâncias AMARELAS: SM1.5/1.6, SM2.5/2.6, SM5.3/5.4, SM6.5/6.6, SM9.3/9.4, SM10.3/10.4).

3. **Regras de Precedência Contextuais**: SM6 vs SM7 deveria ser decidida pelo CONTEXTO (spike vs pullback), não por número fixo.

## O que o Cérebro FAZ hoje (Realidade)

### No Portfolio Manager (PM):
O PM tem 4 fases:
1. **Filtros individuais**: Bloqueio por instância (limite diário, já posicionada, pendentes, trava SM4) — GESTÃO DE RISCO BÁSICA
2. **Precedência**: Menor SM vence (com exceções SM6/SM7, SM10/SM12, SM11/SM8) — SEMI-INTELIGENTE (a regra SM6/SM7 usa contexto da barra)
3. **Correlação WIN×WDO**: Reduz lote pela metade se mesma direção — GESTÃO DE RISCO BÁSICA
4. **Exposure limits**: Max 1 WIN + 1 WDO — GESTÃO DE RISCO BÁSICA

### Nas Estratégias (quem realmente usa regime):
- **SM1**: USA classify_regime (regime_type='trend', gate_macro=False) ✅
- **SM2**: USA classify_regime (regime_type='trend', gate_macro=False) ✅
- **SM3**: Importa classify_regime, usa parcialmente ⚠️
- **SM5**: NÃO usa regime (macro_gate_enabled=False, marcado como PENDENTE) ❌
- **SM6**: USA classify_regime (veta consolidação e inválido) ✅
- **SM7**: USA classify_regime (veta inválido apenas) ⚠️
- **SM8**: USA classify_regime (detecção própria de TR) ✅
- **SM9**: USA classify_regime (veta inválido, gate_macro=False) ⚠️
- **SM10**: USA classify_regime (exige tendência) ✅
- **SM11**: NÃO usa regime ❌
- **SM12**: Importa mas NÃO chama classify_regime ❌

### Na cerebro_factory (configs):
- SM1 WIN/WDO: `regime_filter: None` (desabilitado!)
- SM2 WDO: `regime_type: 'trend'`, `gate_macro: False`
- SM9 WIN/WDO: `gate_macro: False`
- Nenhuma instância tem gate_macro=True

## O Diagnóstico

### O que é "Inteligência" no PM atual:
- Regra SM6 vs SM7 (usa bar.range e delta para decidir) — ÚNICA decisão contextual real
- Regra SM10 > SM12 (MTR > canal) — semi-inteligente (baseada em design, não em dados ao vivo)
- Regra SM11 > SM8 (wedge > fader) — semi-inteligente

### O que é "Gestão de Risco Básica" no PM:
- Max 1 posição por ativo (exposure limit)
- Redução de lote por correlação
- Trava SM4
- Limite diário de trades
- "Menor SM vence" (default genérico, sem contexto)

## Conclusão do Gap

O Cérebro hoje é **90% gestão de risco + 10% inteligência contextual**.
A inteligência contextual que EXISTE está DENTRO de cada estratégia (SM1, SM6, SM10 verificam regime internamente), mas NÃO está centralizada no PM.

O PM não sabe se é dia de tendência ou consolidação. Ele simplesmente bloqueia quem chegar por último.

## O que FALTA para o Cérebro ser inteligente:
1. **Gate de Regime CENTRALIZADO no PM**: Antes de avaliar ordens, o PM deveria classificar o regime e VETAR instâncias incompatíveis (ex: SM8 em dia de tendência forte, SM6 em dia lateral)
2. **Gate Macro**: Integrar dados EWZ/DXY/SP500 para filtrar contexto diário
3. **Seleção Dinâmica**: Em vez de "menor SM vence", o PM deveria escolher a instância com MELHOR edge no contexto atual
4. **Regime_filter ativado**: Na cerebro_factory, `regime_filter: None` deveria ser `regime_filter: 'trend'` ou `'consolidation'`

## Impacto Quantitativo
- 204 trades bloqueados pelo PM (20.9% do total)
- R$ 45.000 em lucro teórico suprimido
- Destes, MUITOS poderiam ser trades bons que foram bloqueados apenas por "falta de vaga" (exposure limit), quando o PM deveria ter VETADO os trades ruins por contexto e APROVADO os bons
