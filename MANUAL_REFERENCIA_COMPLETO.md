# MANUAL DE REFERÊNCIA COMPLETO — Projeto MONEY

> **Versão:** 1.0
> **Data:** 12/07/2026
> **Objetivo:** Documento autossuficiente que permite retomar o projeto de QUALQUER ponto, mesmo com perda total de contexto. Se você (Manus) está lendo isto sem memória anterior, este arquivo contém TUDO que precisa saber.

---

## PARTE I — O QUE É ESTE PROJETO

### 1.1 Objetivo Final

Construir um **sistema de trading algorítmico** para operar day trade no mini índice (WIN) e mini dólar (WDO) da B3, baseado em 12 setups-mãe (SM1 a SM12) com 63 instâncias testáveis.

### 1.2 Quem é o Fernando

Fernando é o dono do projeto. Ele é trader discricionário que quer automatizar sua operação. O conhecimento vem de 3 fontes:
- **João Homem (Man Strategy):** Curso de day trade com 5 setups operacionais (SM1-SM5)
- **Al Brooks:** Livros e curso de Price Action (Reading Price Charts Bar by Bar, Trading Price Action)
- **Felippe Aranha:** Trader brasileiro que aplica Brooks no mercado brasileiro (vídeos, recaps)

### 1.3 Estrutura do Projeto

```
PROJETO MONEY
├── Bloco 1 (João Homem): SM1-SM5 = 24 instâncias
│   ├── SM1 — A Clássica (8 instâncias)
│   ├── SM2 — Trade da Bunda (3 instâncias)
│   ├── SM3 — Momentum (5 instâncias)
│   ├── SM4 — Pedala Robinho (4 instâncias)
│   └── SM5 — Segunda Barra (4 instâncias)
│
├── Bloco 2 (Brooks/Aranha): SM6-SM12 = 39 instâncias
│   ├── SM6 — Pullback Trend (7 instâncias)
│   ├── SM7 — Momentum Breakout (6 instâncias)
│   ├── SM8 — Range Fader (4 instâncias)
│   ├── SM9 — Breakout Mode (4 instâncias)
│   ├── SM10 — Major Trend Reversal (6 instâncias)
│   ├── SM11 — Wedge (6 instâncias)
│   └── SM12 — Spike & Channel (6 instâncias)
│
└── Total: 12 setups-mãe, 63 instâncias
```

### 1.4 O que é uma "Instância"

Uma instância = setup × perfil de filtros × ativo. Exemplo:
- SM1 + Contexto Tendência + Sem Macro + Sem Fluxo + WIN = Instância 1.1
- SM1 + Contexto Tendência + Maré a Favor + Sem Fluxo + WDO = Instância 1.2

Eixos de filtro:
- **Contexto (C):** C1 Tendência, C2 Range, C3 Abertura
- **Macro (M):** M0 sem, M1 maré a favor, M2 pós-evento
- **Fluxo (F):** F0 sem, F1 absorção, F2 exaustão HFT
- **Ativo:** WIN ou WDO

---

## PARTE II — O QUE JÁ FOI FEITO (100% concluído)

### 2.1 Entregáveis no Drive do Fernando

| # | Arquivo | Conteúdo |
|---|---------|----------|
| 1 | PACOTE_JOAO_5_SETUPS.zip | Bloco 1: 5 setups × (Apostila + Gabarito Visual + Dossiê Evidências) em MD+PDF + imagens |
| 2 | BLOCO2_7_ESPECIFICACOES_TECNICAS.zip | Bloco 2: 7 especificações técnicas parametrizadas em MD+PDF |

### 2.2 Formato dos Entregáveis

**Bloco 1 (João):** Formato Apostila com 12 seções
- Identidade, Dicionário, Gatilhos, Stops, Alvos, Gestão, Vetos, Classificador, Instâncias, Interface Cérebro, Figuras, References

**Bloco 2 (Brooks/Aranha):** Formato Especificação Técnica com 10 seções
- Lógica-Mãe + Dicionário, Regras de Entrada, Stop, Alvos, Gestão + Sizing, Classificador, Vetos, Instâncias, Interface Cérebro (4 Perguntas + Estado + Knobs + Portfólio), Lacunas + References

### 2.3 Validação

Ambos os blocos foram:
- ✅ Auditados com checklist de 17 itens
- ✅ Verificados cruzadamente contra fontes primárias (apostilas, garimpos, fichas)
- ✅ Corrigidos (falhas encontradas e resolvidas)
- ✅ Verificados em harmonia entre si (compatíveis para backtest)
- ✅ ZIPs verificados bit-a-bit (versão final confirmada)

---

## PARTE III — ONDE ESTAMOS AGORA (fase de BACKTEST)

### 3.1 Decisões Tomadas (11/07/2026)

1. **Escopo:** 63 instâncias (todas, incluindo SM11/SM12)
2. **Dados:** Base tick a tick da Nelogica, 3 anos (jul/2023 – jul/2026)
3. **Próximo passo:** BACKTEST individual (cada instância isolada)
4. **Cérebro:** Será especificado DEPOIS do backtest individual
5. **Framework:** Python (a definir: Backtrader, Vectorbt, ou custom)

### 3.2 Sequência do Backtest (6 etapas)

```
ETAPA 1: Parser dos dados (tick → barras M5 enriquecidas)
ETAPA 2: Contrato de Interface (63 instâncias em pseudo-código)
ETAPA 3: Arquitetura do framework de backtest
ETAPA 4: Backtest individual (cada instância isolada, sem Cérebro)
ETAPA 5: Especificação do Cérebro (com base nos resultados)
ETAPA 6: Backtest do sistema integrado (com Cérebro orquestrando)
```

### 3.3 Status Atual

- **ETAPA 1 (Parser):** EM ANDAMENTO
  - WDO_2023.zip já está no sandbox (descompactado e analisado)
  - Formato identificado (CSV, 11 colunas, tick a tick com flag de agressão)
  - Protocolo de processamento e validação criado
  - Falta: construir o script parser e processar os 8 ZIPs
- **ETAPA 2-6:** Não iniciadas

---

## PARTE IV — OS DADOS

### 4.1 Origem

- **Provedor:** Nelogica (DataExport)
- **Servidor FTP:** dataexport.nelogica.com.br:9999 (FTPS)
- **Credenciais:** luiz.aleixo / ep#DU\088`fC
- **Compra:** Base tick a tick, 3 anos

### 4.2 Arquivos Disponíveis (8 ZIPs, ~24.6 GB)

| # | Arquivo | Ativo | Período | Tamanho ZIP |
|---|---------|-------|---------|:-----------:|
| 1 | WDO_2023.zip | Mini Dólar | jul/2023 – dez/2023 | 596 MB |
| 2 | WDO_2024.zip | Mini Dólar | jan/2024 – dez/2024 | 1.2 GB |
| 3 | WDO_2025.zip | Mini Dólar | jan/2025 – dez/2025 | 1.1 GB |
| 4 | WDO_2026.zip | Mini Dólar | jan/2026 – jul/2026 | 500 MB |
| 5 | WIN_2023.zip | Mini Índice | jul/2023 – dez/2023 | 3.8 GB |
| 6 | WIN_2024.zip | Mini Índice | jan/2024 – dez/2024 | 7.0 GB |
| 7 | WIN_2025.zip | Mini Índice | jan/2025 – dez/2025 | 7.1 GB |
| 8 | WIN_2026.zip | Mini Índice | jan/2026 – jul/2026 | 4.7 GB |

### 4.3 Formato do CSV (dentro de cada ZIP)

- **Nome:** `{ATIVO}FUT_NA_BMF_T.csv`
- **Separador:** vírgula
- **Cabeçalho:** `<ticker>,<date>,<time>,<trade_number>,<price>,<qty>,<vol>,<buy_agent>,<sell_agent>,<trade_type>,<aft>`
- **Granularidade:** cada trade individual (milissegundos)
- **Exemplo:** `WDOFUT,20230703,090045881,10,4821.00000000,44,2121240.0000,XP,XP,Auction,N`

### 4.4 Colunas Detalhadas

| # | Coluna | Tipo | Descrição |
|---|--------|------|-----------|
| 1 | ticker | string | WDOFUT ou WINFUT |
| 2 | date | int | YYYYMMDD |
| 3 | time | int | HHMMSSmmm (9 dígitos, milissegundos) |
| 4 | trade_number | int | Sequencial no dia |
| 5 | price | float | Preço do trade |
| 6 | qty | int | Contratos negociados |
| 7 | vol | float | Volume financeiro |
| 8 | buy_agent | string | Corretora compradora |
| 9 | sell_agent | string | Corretora vendedora |
| 10 | trade_type | string | Tipo de agressão (ver abaixo) |
| 11 | aft | string | After-market (N = sessão normal) |

### 4.5 Valores de trade_type (flag de agressão)

| Valor | Significado | % do volume |
|-------|-------------|:-----------:|
| AggressorBuyer | Comprador agrediu (comprou a mercado) | ~36% |
| AggressorSeller | Vendedor agrediu (vendeu a mercado) | ~36% |
| RLP | Retail Liquidity Provider (internalização) | ~28% |
| Auction | Leilão de abertura/fechamento | <0.1% |
| CrossTrade | Operação cruzada | <0.1% |

### 4.6 O que os dados permitem

- ✅ Agregar em qualquer timeframe (M1, M5, M15, etc.)
- ✅ Calcular agressão (F1 Absorção, F2 Exaustão HFT)
- ✅ Identificar fluxo institucional vs varejo (corretoras)
- ✅ VWAP, Volume Profile, Delta
- ✅ Precisão de milissegundos para trades de abertura

### 4.7 O que NÃO temos (pendente)

- ❌ Dados macro (EWZ, DXY, DI1F) — fonte: Yahoo Finance API
- ❌ Book de ofertas (bid/ask) — apenas trades executados
- ❌ S&P 500 Futures — fonte: Yahoo Finance API

---

## PARTE V — PROCESSAMENTO DOS DADOS (tick → M5)

### 5.1 Estratégia

O sandbox tem 40 GB de disco (23 GB livres). Os dados descompactados ocupam ~322 GB. **NÃO CABEM.**

**Solução:** Processar 1 ZIP por vez:
1. Fernando envia ZIP
2. Manus descompacta, processa (tick → M5), valida
3. Salva Parquet M5 (~5-30 MB por arquivo)
4. Apaga CSV original (libera espaço)
5. Repete para o próximo ZIP

**Resultado final:** ~120 MB de Parquets M5 (cabe no sandbox).

### 5.2 Formato de Saída (Parquet M5 — 20 campos)

Para cada barra de 5 minutos:

| # | Campo | Cálculo |
|---|-------|---------|
| 1 | date | Data do pregão |
| 2 | time_start | Início da barra (ex: 09:00:00) |
| 3 | time_end | Fim da barra (ex: 09:04:59.999) |
| 4 | open | Primeiro trade da barra |
| 5 | high | max(price) |
| 6 | low | min(price) |
| 7 | close | Último trade da barra |
| 8 | volume | Σ(qty) todos os trades |
| 9 | trades_count | count(*) |
| 10 | financial_vol | Σ(vol) |
| 11 | aggressor_buy_qty | Σ(qty) onde trade_type = AggressorBuyer |
| 12 | aggressor_sell_qty | Σ(qty) onde trade_type = AggressorSeller |
| 13 | delta | buy_qty - sell_qty |
| 14 | rlp_qty | Σ(qty) onde trade_type = RLP |
| 15 | auction_qty | Σ(qty) onde trade_type = Auction |
| 16 | vwap_bar | Σ(price × qty) / Σ(qty) na barra |
| 17 | vwap_cumulative | Σ(price × qty) / Σ(qty) desde abertura |
| 18 | max_single_trade | max(qty) na barra |
| 19 | cum_delta | Σ(delta) desde abertura |
| 20 | bar_number | Sequencial no dia (1, 2, 3...) |

### 5.3 Regras de Processamento

- **Sessão regular:** 09:00 – 17:59 (Brasília)
- **Leilão:** incluir na 1ª barra
- **After-market (aft=Y):** EXCLUIR
- **RLP:** incluir em OHLCV, EXCLUIR do delta
- **Barras vazias:** OHLC = close anterior, volume = 0
- **Barras por dia:** 108 (9h × 12 barras/hora)
- **Precisão:** WDO = 2 decimais (tick 0.50); WIN = 0 decimais (tick 5)

### 5.4 Checklist de Validação (12 + 5 testes)

**Integridade (DEVE passar 100%):**
- V1: Dias M5 = dias CSV
- V2: Volume total M5 = volume total CSV (sessão regular)
- V3: Trades total M5 = linhas CSV (sessão regular)
- V4: High do dia M5 = max(price) CSV por dia
- V5: Low do dia M5 = min(price) CSV por dia
- V6: Open do dia M5 = 1º trade do dia
- V7: Close do dia M5 = último trade do dia
- V8: Delta total M5 = delta total CSV por dia
- V9: Barras por dia entre 1 e 108
- V10: Sem NaN em OHLCV
- V11: low ≤ open ≤ high E low ≤ close ≤ high
- V12: Sequência temporal monotonicamente crescente

**Estatístico (sanity check):**
- S1: Preço médio razoável (WDO: 4500-6500; WIN: 90000-150000)
- S2: Volume médio/dia razoável
- S3: AggressorBuyer + AggressorSeller > 60% do volume
- S4: Sem sábados/domingos
- S5: Sem gaps > 5% entre barras (exceto abertura)

### 5.5 Certificado JSON

Após validação, gerar certificado com: MD5 do ZIP, total de linhas, dias, volume, preço min/max, resultado de cada teste.

---

## PARTE VI — CONTRATO DE INTERFACE (63 instâncias → pseudo-código)

### 6.1 O que é

Documento que traduz TODAS as 63 instâncias em formato padronizado consumível pelo código do backtest. Para cada instância:

```
INSTÂNCIA X.Y:
  CLASSIFICADOR_LIGA: [condições booleanas]
  CLASSIFICADOR_DESLIGA: [condições booleanas]
  VETOS: [lista de condições que impedem entrada]
  GATILHO_ENTRADA: [condição exata + modo (stop/limit/market)]
  STOP_INICIAL: [fórmula]
  STOP_TRAILING: [regra de ajuste]
  ALVO_1: [fórmula + % do lote]
  ALVO_2: [fórmula + % do lote]
  GESTAO: [regras de BE, aborto, tempo máximo]
  SIZING: [fórmula de lotes]
  PARAMETROS_OTIMIZAVEIS: [nome, range, step]
```

### 6.2 Fonte

- Bloco 1: ESPECIFICACAO_TECNICA_BLOCO1_JOAO.md + apostilas individuais
- Bloco 2: 7 especificações técnicas (SM6-SM12)

### 6.3 Status

NÃO INICIADO. É a Etapa 2 da sequência.

---

## PARTE VII — FRAMEWORK DE BACKTEST

### 7.1 Requisitos

- Processar 63 instâncias × 3 anos de dados M5
- Suportar ordens stop, limit e market
- Suportar trailing stop dinâmico
- Suportar scale out (realização parcial)
- Calcular métricas: Sharpe, Expectância, Max DD, Win Rate, Kelly, Profit Factor
- Gerar relatório por instância
- Permitir otimização de parâmetros

### 7.2 Opções

| Framework | Prós | Contras |
|-----------|------|---------|
| Backtrader | Maduro, documentado | Lento, API complexa |
| Vectorbt | Rápido (vetorizado) | Menos flexível para lógica complexa |
| Custom (Python puro) | Controle total | Mais trabalho |

### 7.3 Métricas de Avaliação

| Métrica | Fórmula | Critério de Aprovação |
|---------|---------|----------------------|
| Win Rate | Trades vencedores / Total | > 50% |
| Expectância | (WR × Gain médio) - ((1-WR) × Loss médio) | > 0 |
| Profit Factor | Σ(ganhos) / Σ(perdas) | > 1.5 |
| Max Drawdown | Maior queda do equity peak | < 20% |
| Sharpe Ratio | (Retorno - Rf) / σ | > 1.0 |
| Kelly | WR - (1-WR)/(Gain/Loss) | > 0 |
| Trades/mês | Contagem | > 10 (relevância estatística) |

### 7.4 Status

NÃO INICIADO. É a Etapa 3 da sequência.

---

## PARTE VIII — ARQUIVOS NO SANDBOX

### 8.1 Documentos de Governança

```
/home/ubuntu/projeto_trading/
├── DIARIO_PROJETO.md                         ← Cronologia completa
├── RETOMADA_PROXIMA_SESSAO.md                ← Guia de retomada rápida
├── CONTEXTO_COMPLETO_SESSAO.md               ← Contexto detalhado
├── MANUAL_REFERENCIA_COMPLETO.md             ← ESTE ARQUIVO
├── CATALOGO_DEFINITIVO_SETUPS_CONTAGEM.md    ← Escopo fechado (51 inst)
├── MANUAL_PROCESSO_ESPECIFICACOES_TECNICAS.md ← Método 10 passos
├── TEMPLATE_ESPECIFICACAO_TECNICA.md         ← Template 10 seções
├── _contagem_variacoes.md                    ← Lógica perfil × ativo
├── ESPECIFICACAO_TECNICA_BLOCO1_JOAO.md      ← Bloco 1 parametrizado
└── INVENTARIO_ARQUIVOS.md                    ← Lista completa
```

### 8.2 Especificações Técnicas (Bloco 2)

```
/home/ubuntu/projeto_trading/
├── ESPECIFICACAO_TECNICA_SM6_PULLBACK_TREND.md + .pdf
├── ESPECIFICACAO_TECNICA_SM7_MOMENTUM_BREAKOUT.md + .pdf
├── ESPECIFICACAO_TECNICA_SM8_RANGE_FADER.md + .pdf
├── ESPECIFICACAO_TECNICA_SM9_BREAKOUT_MODE.md + .pdf
├── ESPECIFICACAO_TECNICA_SM10_MTR.md + .pdf
├── ESPECIFICACAO_TECNICA_SM11_WEDGE.md + .pdf
├── ESPECIFICACAO_TECNICA_SM12_SPIKE_AND_CHANNEL.md + .pdf
└── BLOCO2_7_ESPECIFICACOES_TECNICAS.zip
```

### 8.3 Fontes Primárias

```
/home/ubuntu/projeto_trading/apostilas/
├── SM1-SM5 (apostilas João)
├── SM6-SM12 (apostilas Brooks/Aranha)
├── notas_sm*_garimpo.md (garimpos de cada setup)
└── sm*_auditoria*.md (auditorias de lacunas)

/home/ubuntu/projeto_trading/acervo_bloco2/
└── aranha/conhecimento_textual/fichas_conhecimento/ (fichas individuais)
```

### 8.4 Dados

```
/home/ubuntu/projeto_trading/dados/
├── FORMATO_DADOS_NELOGICA.md              ← Análise do formato
├── PROTOCOLO_PROCESSAMENTO_VALIDACAO.md   ← Protocolo de validação
├── WDO_2023/WDOFUT_NA_BMF_T.csv          ← Dados brutos (7.4 GB)
└── m5/ (diretório para Parquets processados — a criar)
```

---

## PARTE IX — REGRAS INVIOLÁVEIS DO PROJETO

1. **Nunca afirmar "está perfeito" sem verificar** — sempre reabrir fontes e confrontar
2. **Nunca omitir dados** — se algo não cabe, processar em chunks, nunca descartar
3. **Nunca ter pressa** — qualidade > velocidade
4. **Sempre rastrear** — toda decisão tem [FONTE], todo processamento tem certificado
5. **Sempre validar** — checklist obrigatório após cada entregável
6. **Sempre registrar** — atualizar diário e retomada a cada sessão
7. **Perguntar quando houver dúvida** — não inventar, não assumir

---

## PARTE X — COMO RETOMAR DE QUALQUER PONTO

### Se perdeu contexto e recebeu este arquivo:

1. **Leia este manual inteiro** (é autossuficiente)
2. **Verifique o que existe no sandbox:**
   - `ls /home/ubuntu/projeto_trading/dados/m5/` → quais Parquets já foram processados?
   - `ls /home/ubuntu/projeto_trading/dados/*.json` → quais certificados existem?
3. **Identifique onde parou:**
   - Se não há Parquets → está na Etapa 1 (parser)
   - Se há Parquets mas não há Contrato de Interface → está na Etapa 2
   - Se há Contrato mas não há resultados de backtest → está na Etapa 4
4. **Peça ao Fernando o que falta:**
   - ZIPs não processados → pedir envio
   - Decisões pendentes → perguntar
5. **Siga o protocolo** (Parte V) para processar cada ZIP

### Se o Fernando diz "releia tudo":

Ler nesta ordem:
1. Este arquivo (MANUAL_REFERENCIA_COMPLETO.md)
2. RETOMADA_PROXIMA_SESSAO.md
3. DIARIO_PROJETO.md
4. PROTOCOLO_PROCESSAMENTO_VALIDACAO.md (se estiver na fase de dados)

---

*Este documento é a "bíblia" do projeto. Atualizá-lo a cada mudança significativa.*
