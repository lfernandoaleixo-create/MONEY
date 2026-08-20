# PROTOCOLO DE CALIBRAÇÃO E CRITÉRIOS DE APROVAÇÃO/REPROVAÇÃO

## 1. DIVISÃO DE DADOS (WALK-FORWARD)

### Períodos Disponíveis:
- **WIN:** jul/2023 a jul/2026 (3 anos, ~750 dias úteis)
- **WDO:** jul/2023 a jul/2026 (3 anos, ~750 dias úteis)

### Divisão Proposta:

| Período | Função | Datas | Dias Úteis | Barras M5 (~108/dia) |
|---------|--------|-------|:----------:|:--------------------:|
| **In-Sample (IS)** | Calibração de parâmetros | jul/2023 a dez/2024 | ~375 | ~40.500 |
| **Out-of-Sample (OOS)** | Validação (não tocamos) | jan/2025 a jul/2026 | ~375 | ~40.500 |

**Regra Inviolável:** O período OOS (jan/2025 a jul/2026) NUNCA é usado para ajustar parâmetros. Ele existe APENAS para validar que a instância não está overfitada.

### Walk-Forward Anchored (Método Escolhido):
- Treinar no IS completo (jul/2023 a dez/2024)
- Testar no OOS completo (jan/2025 a jul/2026)
- Se a degradação IS→OOS for aceitável (< 30% no Profit Factor), a instância é APROVADA
- Se a degradação for > 30%, a instância é REPROVADA ou precisa de simplificação

**Por que NÃO usar Walk-Forward Rolling:**
Com apenas 3 anos de dados e instâncias que operam ~1x/dia, não temos amostra suficiente para dividir em múltiplas janelas rolling. O método anchored é mais robusto para amostras pequenas.

---

## 2. PARÂMETROS CALIBRÁVEIS POR FAMÍLIA

### O que é calibrável (e o que NÃO é):

**NÃO CALIBRÁVEL (fixo pela especificação):**
- Lógica de entrada (gatilho, vetos)
- Tipo de ordem (LIMIT/STOP/MARKET)
- Direção (compra/venda)
- Regras de gestão (trailing, parciais, S&R)

**CALIBRÁVEL (otimizável no IS):**
- Parâmetros numéricos de filtro (limiares, multiplicadores)
- Horários de corte (início/fim da janela de operação)
- Tamanho mínimo de padrão (amplitude mínima, número de barras)
- Payoff mínimo aceitável

### Tabela de Parâmetros Calibráveis por Família:

| Família | Parâmetros | Range de Busca |
|---------|-----------|----------------|
| SM1 | PARAM_BODY_PCT (60-80%), PARAM_RANGE_MULT (1.2-2.0), PARAM_MIN_RANGE_PTS (100-200 WIN / 5-10 WDO), PARAM_ZONA_OFFSET (15-40 WIN / 1-3 WDO) | 4 parâmetros |
| SM2 | PARAM_MIN_PAYOFF (0.8-1.5), PARAM_MAX_CANDLES_BANDEIRA (3-6), PARAM_RECUO_MAX_PCT (40-60%) | 3 parâmetros |
| SM3 | PARAM_LIMIAR_ASSIMETRIA (1.5-3.0), PARAM_STOP_FINANCEIRO (100-250 WIN / 5-15 WDO), PARAM_MAX_VOLTADINHA_PCT (20-40%) | 3 parâmetros |
| SM4 | PARAM_LIMIAR_ISCA (2.0-3.5), PARAM_STOP_TICKS (1-3) | 2 parâmetros |
| SM5 | PARAM_MIN_AMPLITUDE_ABERTURA (1.0-2.0x média), PARAM_VOLUME_MIN (1.5-3.0x média) | 2 parâmetros |
| SM6 | PARAM_EXPIRACAO_BARRAS (1-3), PARAM_PROFUNDIDADE_MAX (40-70%), PARAM_RISCO_PCT (1-3%), PARAM_TBTL_BARRAS (8-12) | 4 parâmetros |
| SM7 | PARAM_BREAKOUT_SCORE_MIN (4-6), PARAM_HARD_STOP (200-400 WIN / 10-20 WDO), PARAM_INVALIDACAO_RAPIDA (TRUE/FALSE) | 3 parâmetros |
| SM8 | PARAM_TIME_STOP_BARRAS (3-7), PARAM_MIN_RANGE_BARRAS (10-30), PARAM_OVERLAP_MIN (60-80%) | 3 parâmetros |
| SM9 | PARAM_PATTERN_MIN_HEIGHT (50-150 WIN / 3-8 WDO), PARAM_TIME_STOP (3-5), PARAM_DOUBLE_STOP (TRUE/FALSE) | 3 parâmetros |
| SM10 | PARAM_RR_MIN (1.5-3.0), PARAM_REARME_MAX (1-3), PARAM_LATERAL_BARRAS (15-30) | 3 parâmetros |
| SM11 | PARAM_MIN_PUSHES (3-5), PARAM_OVERLAP_MIN (50-80%), PARAM_GIVE_UP_BARRAS (2-4) | 3 parâmetros |
| SM12 | PARAM_SPIKE_MIN_SIZE (100-300 WIN / 5-15 WDO), PARAM_CHANNEL_MIN_BARRAS (5-15), PARAM_SCALE_IN_LEVELS (2-4) | 3 parâmetros |

---

## 3. MÉTODO DE OTIMIZAÇÃO

### Grid Search Exaustivo (NÃO usar otimização genética)

**Justificativa:** Com 2-4 parâmetros por família e ranges pequenos, o grid search é computacionalmente viável e garante que encontramos o ótimo global (não local). Otimização genética é overkill e pode convergir para mínimos locais.

**Procedimento:**
1. Definir grid de valores para cada parâmetro
2. Rodar backtest IS para CADA combinação
3. Ranquear por Profit Factor (critério primário)
4. Selecionar o TOP 5 (não o #1 — evitar overfitting)
5. Verificar se os TOP 5 são VIZINHOS no grid (robustez)
6. Se vizinhos → parâmetro robusto, usar a mediana
7. Se dispersos → parâmetro instável, usar o default conservador

### Critério de Robustez (Anti-Overfitting):
> Um parâmetro é considerado **robusto** se pelo menos 60% dos valores no grid produzem PF > 1.0. Se apenas 1-2 valores produzem PF > 1.0, o parâmetro está overfitado e deve ser fixado no default.

---

## 4. CRITÉRIOS DE APROVAÇÃO (GATE DE QUALIDADE)

Uma instância é **APROVADA** para produção se atender TODOS os critérios abaixo:

### Critérios Obrigatórios (TODOS devem ser atendidos):

| # | Critério | Limiar Mínimo | Justificativa |
|:-:|----------|:-------------:|---------------|
| 1 | **Profit Factor (IS)** | ≥ 1.30 | Precisa gerar lucro líquido significativo no treino |
| 2 | **Profit Factor (OOS)** | ≥ 1.10 | Precisa ser positivo fora da amostra |
| 3 | **Degradação IS→OOS** | ≤ 30% | PF_OOS / PF_IS ≥ 0.70 (não pode cair mais que 30%) |
| 4 | **Número de Trades (IS)** | ≥ 30 | Significância estatística mínima |
| 5 | **Número de Trades (OOS)** | ≥ 20 | Amostra mínima para validação |
| 6 | **Max Drawdown (OOS)** | ≤ R$ 3.000 (1 lote) | Não pode ter DD catastrófico |
| 7 | **Sharpe Ratio (OOS)** | ≥ 0.50 | Retorno ajustado ao risco minimamente aceitável |
| 8 | **Win Rate (OOS)** | ≥ 25% | Evitar instâncias que dependem de 1 trade outlier |
| 9 | **Sequência Máx. de Perdas (OOS)** | ≤ 10 | Psicologicamente suportável |
| 10 | **Monte Carlo P(Ruína) (OOS)** | ≤ 5% | Probabilidade de perder 50% do capital < 5% |

### Classificação Final:

| Resultado | Condição | Ação |
|-----------|----------|------|
| **APROVADA** | Atende TODOS os 10 critérios | Vai para produção |
| **CONDICIONAL** | Atende 7-9 critérios | Revisão manual dos critérios falhados |
| **REPROVADA** | Atende < 7 critérios | Descartada ou simplificada |
| **INSUFICIENTE** | < 30 trades no IS | Amostra insuficiente — não pode ser avaliada |

---

## 5. PROTOCOLO DE CALIBRAÇÃO — PASSO A PASSO

### Para cada instância:

```
PASSO 1: BACKTEST BASELINE (parâmetros default)
  → Rodar IS com parâmetros default do CI
  → Se PF < 0.80 → instância provavelmente inviável, marcar para revisão
  → Se PF ≥ 0.80 → prosseguir para calibração

PASSO 2: GRID SEARCH (IS apenas)
  → Definir grid de parâmetros
  → Rodar todas as combinações no IS
  → Ranquear por PF
  → Verificar robustez (60% do grid com PF > 1.0?)
  → Selecionar parâmetros finais (mediana dos TOP 5 vizinhos)

PASSO 3: VALIDAÇÃO OOS
  → Rodar OOS com parâmetros selecionados no Passo 2
  → Calcular degradação IS→OOS
  → Verificar todos os 10 critérios de aprovação

PASSO 4: MONTE CARLO
  → 10.000 simulações bootstrap sobre os trades OOS
  → Calcular P(Ruína), DD percentis (50/95/99)
  → Verificar critério #10

PASSO 5: DECISÃO FINAL
  → APROVADA / CONDICIONAL / REPROVADA / INSUFICIENTE
  → Documentar resultado no relatório da instância
```

---

## 6. RELATÓRIO POR INSTÂNCIA (TEMPLATE)

Cada instância gera um relatório padronizado:

```markdown
# RELATÓRIO DE BACKTEST — Instância X.Y

## Identificação
- Setup-Mãe: SMX
- Instância: X.Y (Nome)
- Ativo: WIN/WDO
- Classificação: VERDE/AMARELO

## Parâmetros Finais
| Parâmetro | Default | Calibrado | Robusto? |
|-----------|:-------:|:---------:|:--------:|
| PARAM_A   | 2.0     | 1.8       | Sim (72% do grid PF>1) |
| PARAM_B   | 150     | 175       | Sim (65% do grid PF>1) |

## Resultados In-Sample (jul/2023 — dez/2024)
- Trades: XX
- Win Rate: XX%
- Profit Factor: X.XX
- Sharpe: X.XX
- Max DD: R$ X.XXX

## Resultados Out-of-Sample (jan/2025 — jul/2026)
- Trades: XX
- Win Rate: XX%
- Profit Factor: X.XX
- Sharpe: X.XX
- Max DD: R$ X.XXX

## Degradação IS→OOS
- PF: X.XX → X.XX (degradação: XX%)
- Sharpe: X.XX → X.XX

## Monte Carlo (OOS)
- DD Mediano: R$ XXX
- DD 95%: R$ X.XXX
- DD 99%: R$ X.XXX
- P(Ruína): X.X%

## Decisão Final: APROVADA / CONDICIONAL / REPROVADA

## Notas e Limitações
- [Observações específicas]
```

---

## 7. REGRAS ANTI-OVERFITTING

1. **Nunca otimizar mais de 4 parâmetros por instância** — quanto mais parâmetros, maior o risco de overfitting
2. **Nunca aceitar o #1 do grid** — sempre usar a mediana dos TOP 5 vizinhos
3. **Verificar robustez do grid** — se < 60% do grid é positivo, o parâmetro é instável
4. **Degradação máxima 30%** — se cair mais, está overfitado
5. **Mínimo de 30 trades no IS** — sem isso, não há significância estatística
6. **Nunca recalibrar usando OOS** — se falhou no OOS, simplificar a lógica (não ajustar parâmetros)
7. **Preferir parâmetros conservadores** — na dúvida, usar o default do CI (que vem da experiência do João/Brooks)

---

## 8. DECISÃO SOBRE INSTÂNCIAS REPROVADAS

Se uma instância é REPROVADA:

1. **Primeiro:** Verificar se o código está fiel ao CI (bug de implementação?)
2. **Segundo:** Verificar se o classificador de regime está correto (falsos positivos?)
3. **Terceiro:** Simplificar a lógica (remover filtros secundários, usar defaults)
4. **Quarto:** Se ainda reprovada após simplificação → DESCARTAR

> Uma instância descartada NÃO é um fracasso. Significa que aquele setup específico, com aqueles parâmetros, naquele ativo, naquele período, não tem edge estatístico. Isso é informação valiosa.

---

## 9. CRONOGRAMA DE CALIBRAÇÃO

| Onda | Instâncias | Grid Combinations (est.) | Tempo Estimado |
|:----:|:----------:|:------------------------:|:--------------:|
| 1 | 14 | ~500 por instância × 14 = 7.000 | 30 min |
| 2 | 11 | ~800 por instância × 11 = 8.800 | 45 min |
| 3 | 4 | ~600 por instância × 4 = 2.400 | 15 min |
| 4 | 14 | ~800 por instância × 14 = 11.200 | 60 min |
| 5 | 12 | ~500 por instância × 12 = 6.000 | 30 min |
| 6 | 2 | ~400 por instância × 2 = 800 | 5 min |
| **TOTAL** | **57** | **~36.200** | **~3 horas** |

**Nota:** Estimativa baseada em ~2.550 barras/segundo (medido no Sprint 1). Cada combinação roda ~81.000 barras (IS) em ~32 segundos. Total: ~36.200 × 32s = ~320 horas se sequencial. MAS com paralelização (multiprocessing), reduz para ~3 horas em 8 cores.
