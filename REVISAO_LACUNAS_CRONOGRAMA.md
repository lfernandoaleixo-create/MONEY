# Revisão Exaustiva — Lacunas Identificadas no Cronograma Definitivo

## Fontes Consultadas:
1. BLUEPRINT_FRAMEWORK_BACKTEST_V4.md (Cap. 6, 9, 10, 12, 13)
2. DOCUMENTO_METRICA_MASTER.md (Regra de Ouro, Dataset, Gate, Protocolo)
3. work_protocolo_calibracao.md (10 critérios, Monte Carlo, OOS)
4. CRONOGRAMA_CEREBRO.md (original — critérios de aceite e entregáveis)
5. MANUAL_IMPLEMENTACAO_INSTANCIAS_COMPLETO.md (Ondas, Helpers, Classificação)
6. ANALISE_SUFICIENCIA_CEREBRO.md (Lacunas identificadas)
7. DESCOBERTAS_HANNA_CONTEXTO.md (Hanna = Macro Gate + Fluxo Gate)

## Lacunas Encontradas no Cronograma Definitivo Atual:

### 1. SEQUÊNCIA METODOLÓGICA DO DOCUMENTO METRICA MASTER (GRAVE)
O Master define: 6 meses representativos → IS 18 meses completo → OOS 18 meses.
O cronograma atual pula direto de "6 meses representativos" para "OOS".
**FALTA:** Etapa intermediária de rodar IS completo (18 meses) antes do OOS.

### 2. MONTE CARLO NÃO É OPCIONAL (GRAVE)
O protocolo exige Monte Carlo com 10.000 simulações bootstrap para calcular P(Ruína).
O cronograma atual não menciona Monte Carlo em nenhuma etapa.
**FALTA:** Etapa explícita de Monte Carlo após o backtest final.

### 3. CRITÉRIOS DE ACEITE AUSENTES (MODERADO)
O cronograma original tinha critérios de aceite EXPLÍCITOS para cada etapa (ex: "PF global ≥ 1.30", "5 de 6 meses positivos"). O novo cronograma não tem.
**FALTA:** Critérios de aceite verificáveis em cada etapa.

### 4. ENTREGÁVEIS VERIFICÁVEIS AUSENTES (MODERADO)
O cronograma original listava scripts, relatórios e artefatos específicos. O novo não.
**FALTA:** Lista de entregáveis por etapa.

### 5. LOG DE DECISÕES DO PM (MODERADO)
O cronograma original exigia "log detalhado de cada decisão do PM (qual instância foi vetada e por quê)". O novo não menciona.
**FALTA:** Geração de log auditável do PM.

### 6. TESTES UNITÁRIOS DO DUALASSETRUNNER (MENOR)
O Blueprint V4 exige testes unitários. O cronograma original exigia test_dual_asset_runner.py.
**FALTA:** Menção a testes unitários na Fase I (já concluída — verificar se foram feitos).

### 7. EQUITY CURVE E BANDAS DE CONFIANÇA (MENOR)
O cronograma original exigia "Equity curve com bandas de confiança" e "Projeção anual com intervalo de confiança".
**FALTA:** Menção explícita a esses artefatos visuais.

### 8. PLANO DE CONTINGÊNCIA (MENOR)
O cronograma original exigia "Plano de contingência (o que fazer se o drawdown exceder X%)".
**FALTA:** Incluir no manual operacional.

### 9. VERSIONAMENTO/BACKUP (MENOR)
"Cada etapa concluída gera um ZIP de backup para que possamos reverter se necessário."
**FALTA:** Menção a backups por etapa.

### 10. DADOS OOS NÃO DISPONÍVEIS (BLOQUEANTE POTENCIAL)
O protocolo define OOS = Jan/2025 a Jul/2026. Mas os parquets atuais cobrem apenas 6 meses representativos (Mai/2024, Ago/2024, Out/2024, Dez/2024, Fev/2025, Jul/2025).
**VERIFICAR:** Temos os dados IS completos (18 meses Jul/2023-Dez/2024) e OOS completos (18 meses Jan/2025-Jul/2026)?
Se não temos, precisamos de uma etapa de aquisição de dados ANTES do OOS.
