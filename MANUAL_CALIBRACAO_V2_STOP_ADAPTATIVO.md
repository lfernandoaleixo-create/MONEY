# MANUAL DE CALIBRAÇÃO v2 — STOP ADAPTATIVO + TRAILING BE

> **Versão:** 2.0
> **Data:** 21 de Julho de 2026
> **Autores:** Fernando e Manus AI
> **Status:** Documento de referência para a Calibração v2
> **Pré-requisito:** Este manual é complementar ao DOCUMENTO DE MÉTRICA MASTER v2.0. Todas as regras do Master (Platô Multivariado, Gate de Qualidade, divisão IS/OOS) continuam válidas e invioláveis.

---

## 1. CONTEXTO E MOTIVAÇÃO

### 1.1. O Problema da Calibração v1 (Stop Fixo)

Na Calibração v1, utilizamos um stop financeiro fixo (mesmo valor para todos os trades, independente do regime de mercado). Os resultados mostraram que:

| Ativo | Stop Fixo | Alvo Fixo 2:1 | Profit Factor | Win Rate | Resultado |
|:-----:|:---------:|:-------------:|:-------------:|:--------:|:---------:|
| WIN | 150 pts | 300 pts | 0.99 | 33.6% | Breakeven |
| WDO | 4 pts | 8 pts | 0.95 | 32.8% | Breakeven |

O problema fundamental é que o mercado não opera com volatilidade constante. O balanço natural (quanto o preço se move contra a posição antes de continuar na direção correta) varia drasticamente conforme a fase do mercado:

- Em dias de **alta volatilidade** (notícias, FOMC, payroll), o WIN balança 200-300 pts e o WDO 5-7 pts. Um stop fixo de 100 pts no WIN é violinado instantaneamente.
- Em dias de **baixa volatilidade** (consolidação, véspera de feriado), o WIN balança 30-50 pts e o WDO 1-2 pts. Um stop fixo de 150 pts no WIN desperdiça capital — quando stopa, perde demais.

### 1.2. A Descoberta Empírica

A análise de microestrutura realizada em 13.824 barras M5 por ativo (6 meses representativos) revelou que:

1. O **Trailing Stop com trigger em 1R (breakeven)** transforma setups de breakeven em setups com PF > 2.0.
2. O **stop ideal não é fixo** — ele deve se adaptar ao regime atual do mercado.
3. A combinação de **stop adaptativo + trailing BE** resolve simultaneamente os dois problemas que o Fernando identificou: ser stopado pelo balanço natural E devolver lucros quando o mercado arrasta.

---

## 2. A SOLUÇÃO: STOP ADAPTATIVO

### 2.1. Filosofia

O stop não é mais um valor fixo em pontos. Ele é calculado **dinamicamente no momento exato da entrada**, usando duas informações que refletem a volatilidade ATUAL do mercado:

1. **ATR (Average True Range) das últimas N barras** — mede o balanço médio recente do mercado.
2. **Range da barra gatilho** — mede a intensidade do candle que gerou o sinal de entrada.

O stop final é o **MAIOR** dos dois valores (com multiplicadores), garantindo que:
- O stop nunca seja menor que o balanço natural atual (evita violino).
- O stop nunca seja desproporcional ao tamanho do setup (evita perda excessiva em dias calmos).

### 2.2. A Fórmula

```
stop_dinamico = max(ATR_N × mult_atr, range_barra_gatilho × mult_range)
```

Onde:
- `ATR_N` = Average True Range das últimas N barras (N será calibrado)
- `mult_atr` = Multiplicador do ATR (será calibrado)
- `range_barra_gatilho` = High - Low da barra que gerou o sinal
- `mult_range` = Multiplicador do range (será calibrado)

### 2.3. Exemplos Práticos

Para ilustrar como o stop se adapta automaticamente a cada fase do mercado:

| Fase do Mercado | ATR_10 (WIN) | Barra Gatilho | Stop (mult_atr=1.0, mult_range=0.5) | Comportamento |
|:---------------:|:------------:|:-------------:|:------------------------------------:|:-------------:|
| Dia calmo (consolidação) | 80 pts | 120 pts | max(80, 60) = **80 pts** | Stop apertado — arrisca pouco |
| Dia normal | 140 pts | 200 pts | max(140, 100) = **140 pts** | Stop médio — equilibrado |
| Dia volátil (notícia) | 250 pts | 350 pts | max(250, 175) = **250 pts** | Stop largo — dá espaço para respirar |
| Explosão direcional | 180 pts | 400 pts | max(180, 200) = **200 pts** | Range da barra domina — setup forte |

| Fase do Mercado | ATR_10 (WDO) | Barra Gatilho | Stop (mult_atr=1.0, mult_range=0.5) | Comportamento |
|:---------------:|:------------:|:-------------:|:------------------------------------:|:-------------:|
| Dia calmo | 3.5 pts | 5 pts | max(3.5, 2.5) = **3.5 pts** | Stop apertado |
| Dia normal | 6 pts | 8 pts | max(6, 4) = **6 pts** | Stop médio |
| Dia volátil | 10 pts | 14 pts | max(10, 7) = **10 pts** | Stop largo |

### 2.4. Por que o MAIOR dos dois?

O `max()` é fundamental porque protege contra dois cenários distintos:

- **ATR alto mas barra gatilho pequena:** O mercado está volátil (ATR alto), mas o sinal veio de uma barra relativamente pequena. O ATR garante que o stop respeita o balanço geral.
- **ATR baixo mas barra gatilho grande:** O mercado estava calmo, mas uma barra explosiva apareceu (notícia). O range da barra garante que o stop respeita a magnitude do evento.

---

## 3. O TRAILING STOP (BREAKEVEN)

### 3.1. Mecânica

O trailing stop é o mecanismo que resolve o problema de "devolver lucros quando o mercado arrasta":

1. **Entrada:** O trade é aberto com o stop_dinamico calculado pela fórmula acima.
2. **Trigger:** Quando o preço anda **N vezes o stop_dinamico** a favor da posição, o stop é movido para o **preço de entrada** (breakeven).
3. **Proteção:** A partir desse momento, o trade não pode mais dar prejuízo. No pior caso, sai no zero a zero.
4. **Continuação:** Se o preço continuar andando a favor, o trailing pode continuar subindo (configurável).

### 3.2. Exemplo Prático (WIN)

Suponha uma compra no WIN a 128.500 pts com stop_dinamico = 140 pts:
- Stop inicial: 128.500 - 140 = **128.360**
- Trigger do trailing: 1.0 × 140 = 140 pts a favor
- Quando o preço atinge **128.640** (128.500 + 140), o stop sobe para **128.500** (breakeven)
- Se o preço continuar subindo até 128.900, o trade captura +400 pts
- Se o preço voltar para 128.500 após ter atingido 128.640, o trade sai no **zero** (não no loss)

### 3.3. Exemplo Prático (WDO)

Suponha uma venda no WDO a 5.650 pts com stop_dinamico = 6 pts:
- Stop inicial: 5.650 + 6 = **5.656**
- Trigger do trailing: 1.0 × 6 = 6 pts a favor
- Quando o preço atinge **5.644** (5.650 - 6), o stop desce para **5.650** (breakeven)
- Se o preço continuar caindo até 5.635, o trade captura +15 pts
- Se o preço voltar para 5.650 após ter atingido 5.644, o trade sai no **zero**

### 3.4. Por que isso funciona?

Os dados empíricos mostram que:
- O WIN tem MFE médio de 383 pts (anda muito quando certo), mas pullback médio de 129 pts (retrai forte antes de continuar).
- O WDO tem MFE médio de 16 pts, mas pullback médio de 5.1 pts.

Sem trailing, o pullback natural do mercado transforma trades vencedores em perdedores. Com trailing BE, o pullback no máximo tira o trade no zero — nunca no loss.

---

## 4. PARÂMETROS CALIBRÁVEIS DA v2

### 4.1. Parâmetros de Saída (Novos — Substituem o stop fixo)

| Parâmetro | O que controla | Range de Teste | Steps | Justificativa |
|-----------|----------------|:--------------:|:-----:|---------------|
| `atr_period` | Período do ATR (quantas barras olhar para trás) | 5, 10, 14, 20 | 4 | Períodos curtos reagem mais rápido a mudanças de volatilidade |
| `mult_atr` | Multiplicador do ATR para definir o stop | 0.8, 1.0, 1.2, 1.5 | 4 | Controla quão conservador é o stop em relação ao balanço |
| `mult_range` | Multiplicador do range da barra gatilho | 0.4, 0.5, 0.6, 0.7 | 4 | Controla quanto da barra de força é "protegido" |
| `trail_trigger` | Em quantos R o trailing é ativado | 0.8, 1.0, 1.2, 1.5 | 4 | Trigger baixo protege mais cedo, trigger alto dá mais espaço |
| `time_stop` | Barras máximas no trade | 10, 15, 20, 30 | 4 | Libera capital se o trade não anda |

### 4.2. Parâmetros de Entrada (Mantidos do Documento Master)

Os parâmetros de entrada de cada estratégia (SM1 a SM4) permanecem exatamente como definidos no Documento de Métrica Master v2.0, Seção 3.1. Não há alteração nos filtros de sinal — apenas na gestão da posição após a entrada.

### 4.3. Grid Total

O grid de saída tem 4 × 4 × 4 × 4 × 4 = **256 combinações** de parâmetros de saída. Porém, como a calibração é feita em duas etapas (primeiro saída, depois entrada), o tempo total é gerenciável:

**Etapa 1 — Calibrar Saída (com entrada padrão):**
- Fixa os parâmetros de entrada nos valores default da apostila do João Homem.
- Roda as 256 combinações de saída.
- Aplica a Regra do Platô para encontrar a melhor gestão de posição.
- Resultado: 1 conjunto de parâmetros de saída por ativo.

**Etapa 2 — Calibrar Entrada (com saída já definida):**
- Fixa os parâmetros de saída no resultado da Etapa 1.
- Roda o grid de entrada (conforme Documento Master, ~300-400 combinações por instância).
- Aplica a Regra do Platô para encontrar os melhores filtros de sinal.
- Resultado: Parâmetros finais de entrada + saída.

---

## 5. IMPLEMENTAÇÃO NO CÓDIGO

### 5.1. Onde o Stop Adaptativo é Calculado

No momento em que a estratégia chama `submit_order()`, ao invés de passar um `stop_loss` fixo, ela calcula:

```python
def _calcular_stop_adaptativo(self, indicators, bar):
    """
    Calcula o stop dinâmico baseado no regime atual do mercado.
    
    Args:
        indicators: Objeto com ATR e outros indicadores calculados
        bar: Barra atual (a barra gatilho que gerou o sinal)
    
    Returns:
        stop_pts: Stop em pontos, adaptado à volatilidade atual
    """
    # Componente 1: ATR das últimas N barras
    atr_value = indicators.atr[self.ATR_PERIOD]  # ATR já calculado pelo DataEngine
    stop_atr = atr_value * self.MULT_ATR
    
    # Componente 2: Range da barra gatilho
    range_gatilho = bar.high - bar.low
    stop_range = range_gatilho * self.MULT_RANGE
    
    # Stop final: o MAIOR dos dois (garante proteção em ambos os cenários)
    stop_pts = max(stop_atr, stop_range)
    
    return stop_pts
```

### 5.2. Onde o Trailing é Gerenciado

No `ExecutionEngine`, após cada barra processada, verifica-se se o trade atingiu o trigger:

```python
def _check_trailing(self, trade, bar):
    """
    Verifica se o trade atingiu o trigger do trailing e move o stop.
    
    Args:
        trade: Trade ativo com entry_price, stop_price, direction
        bar: Barra atual
    """
    # Calcular excursão máxima a favor
    if trade.direction == 1:  # Long
        max_favorable = bar.high - trade.entry_price
    else:  # Short
        max_favorable = trade.entry_price - bar.low
    
    # Verificar trigger
    risco_original = abs(trade.entry_price - trade.initial_stop)
    trigger_pts = risco_original * self.TRAIL_TRIGGER
    
    if max_favorable >= trigger_pts:
        # Mover stop para breakeven
        trade.stop_price = trade.entry_price
```

### 5.3. O que Precisa ser Modificado no Framework

| Componente | Modificação | Complexidade |
|:----------:|-------------|:------------:|
| `DataEngine` | Garantir que ATR com período variável está disponível | Baixa (já calcula ATR) |
| `BaseStrategy` | Adicionar método `_calcular_stop_adaptativo()` | Média |
| `ExecutionEngine` | Adicionar lógica de trailing no `process_bar()` | Média |
| `SM1/SM2/SM3/SM4` | Substituir `self.STOP_LOSS` por chamada ao método adaptativo | Baixa |
| `calibracao_*.py` | Incluir parâmetros de saída no grid | Baixa |

---

## 6. PROTOCOLO DE EXECUÇÃO DA CALIBRAÇÃO v2

### 6.1. Pré-Requisitos (Checklist)

Antes de iniciar a Calibração v2, confirmar:

| # | Item | Status |
|:-:|------|:------:|
| 1 | Documento de Métrica Master relido | ☐ |
| 2 | Snapshot v1 salvo em `calibracao_versoes/v1_grid_search_basico/` | ☑ |
| 3 | Análise de microestrutura concluída (dados empíricos disponíveis) | ☑ |
| 4 | Código do stop adaptativo implementado e testado | ☐ |
| 5 | Código do trailing BE implementado e testado | ☐ |
| 6 | Dataset de 6 meses representativos carregado | ☑ |

### 6.2. Sequência de Execução

**Fase 1: Implementação (estimativa: 1 hora)**
1. Implementar `_calcular_stop_adaptativo()` na BaseStrategy
2. Implementar trailing no ExecutionEngine
3. Testar com 1 backtest individual (SM1_1 WIN Trend) para confirmar que funciona
4. Verificar que o stop varia conforme esperado (dias calmos vs voláteis)

**Fase 2: Backtest Exploratório (estimativa: 40 minutos)**
1. Rodar cada estratégia (SM1 a SM4) com parâmetros default de entrada + stop adaptativo (mult_atr=1.0, mult_range=0.5, trail_trigger=1.0)
2. Comparar lado a lado com os resultados da v1
3. Apresentar ao Fernando para validação

**Fase 3: Calibração Fina — Saída (estimativa: 2 horas)**
1. Grid search dos 256 combos de saída (com entrada fixa)
2. Aplicar Regra do Platô
3. Definir parâmetros de saída ótimos por ativo

**Fase 4: Calibração Fina — Entrada (estimativa: 3-4 horas)**
1. Grid search dos parâmetros de entrada (com saída já definida)
2. Aplicar Regra do Platô
3. Aplicar Gate de Qualidade
4. Classificar instâncias (APROVADA / REPROVADA)

**Fase 5: Validação e Relatório**
1. Comparar v2 vs v1 em todas as métricas
2. Se v2 for superior: avançar para IS completo (18 meses)
3. Se v2 for inferior: voltar para v1 (snapshot salvo)
4. Gerar relatório final para o Fernando

### 6.3. Critério de Rollback

Se em qualquer momento a Calibração v2 produzir resultados **piores** que a v1, voltamos imediatamente para o snapshot salvo:

```bash
# Comando para restaurar v1
cp -r calibracao_versoes/v1_grid_search_basico/* calibracao_resultados_6meses/
```

Nenhum trabalho será perdido. A v1 está preservada integralmente.

---

## 7. MÉTRICAS DE SUCESSO DA v2

Para considerarmos a Calibração v2 um sucesso, ela deve demonstrar melhoria em relação à v1 em pelo menos 2 das 3 métricas abaixo:

| Métrica | v1 (Referência) | v2 (Meta Mínima) | v2 (Meta Ideal) |
|---------|:---------------:|:-----------------:|:---------------:|
| Profit Factor | 0.95 - 1.77 | ≥ 1.30 | ≥ 1.50 |
| Win Rate | 25% - 43% | ≥ 30% | ≥ 40% |
| Expectativa por Trade | -0.6 a +5.4 pts | > 0 (positiva) | > 10 pts (WIN) / > 1 pt (WDO) |

---

## 8. VERSIONAMENTO E HISTÓRICO

| Versão | Data | Conteúdo | Diretório |
|:------:|:----:|----------|-----------|
| v1 | 21/07/2026 | Grid search com stop fixo + alvo fixo 2:1 | `calibracao_versoes/v1_grid_search_basico/` |
| v2 | 21/07/2026 | Stop adaptativo (ATR + range) + Trailing BE | `calibracao_resultados_6meses/` (ativo) |

Cada nova versão de calibração será salva como snapshot antes de ser sobrescrita. O histórico completo está em `calibracao_versoes/CHANGELOG.md`.

---

## 9. GLOSSÁRIO ADICIONAL (Termos Novos na v2)

| Termo | Definição |
|-------|-----------|
| **ATR (Average True Range)** | Média do True Range (max(High-Low, abs(High-PrevClose), abs(Low-PrevClose))) das últimas N barras. Mede a volatilidade recente. |
| **Stop Adaptativo** | Stop que se ajusta automaticamente à volatilidade atual do mercado, usando ATR e range da barra gatilho. |
| **Trailing BE (Breakeven)** | Mecanismo que move o stop para o preço de entrada quando o trade atinge N× o risco a favor. Elimina a possibilidade de loss após o trigger. |
| **Trigger** | Nível de lucro (em múltiplos do risco) que ativa o trailing. Ex: trigger=1.0 significa que o trailing ativa quando o lucro = 1× o stop. |
| **Balanço Natural** | Movimento contra a posição causado pela microestrutura do mercado (não por mudança de direção). É o "ruído" que viola stops apertados. |
| **Regime de Mercado** | Fase em que o mercado se encontra (Tendência, Consolidação, Normal). Cada regime tem volatilidade e balanço natural diferentes. |
| **Snapshot** | Cópia completa dos resultados de uma versão de calibração, salva para permitir rollback seguro. |

---

> **Este manual define a metodologia completa da Calibração v2. Ele deve ser consultado em conjunto com o Documento de Métrica Master v2.0 antes de qualquer execução.**
