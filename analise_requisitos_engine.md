# ANÁLISE DE REQUISITOS DO ENGINE — EXTRAÍDA DOS 12 CIs

## 1. TIPOS DE ORDEM NECESSÁRIOS
| Tipo | Usado em | Descrição |
|------|----------|-----------|
| LIMIT | SM1 (zona de briga), SM6 (geometria 30/20/50) | Preenchida se preço toca o nível |
| STOP | SM6, SM7, SM9, SM10, SM11, SM12 (signal bar +1 tick) | Preenchida se preço cruza o gatilho |
| MARKET | SM2, SM3, SM4, SM5 (abertura, fechamento, intra-barra) | Preenchida no preço atual/abertura próxima barra |
| OCO (One-Cancels-Other) | SM3 (stop financeiro + alvo 2:1) | Stop e Alvo simultâneos, um cancela o outro |

## 2. MODOS DE ENTRADA
- **No fechamento da barra atual** (SM2, SM4, SM5): Preço = close da barra
- **Na abertura da próxima barra** (SM5 padrão): Preço = open da próxima barra
- **Intra-barra (antes de fechar)** (SM3 Momentum): Preço estimado entre open e close
- **Stop Order pendente** (SM6-SM12): Preço = signal_bar.high + 1 tick
- **Limit Order pendente** (SM1): Preço = zona_de_briga

## 3. TIPOS DE STOP
- **Stop Técnico (PA):** 1 tick além de um nível (signal bar, pullback, etc.)
- **Stop Estrutural:** Abaixo/acima do último pivô relevante
- **Stop Financeiro Fixo:** X pontos da entrada (SM3 Momentum)
- **Stop de Meia-Barra (50%):** Meio do candle de força (SM1, SM5)
- **Stop VWAP:** Na VWAP da barra (SM5)
- **Stop Dinâmico (Trailing):** Move para cada novo pivô (SM6)
- **Breakeven:** Move para preço de entrada após alvo 1 (SM6, SM1)

## 4. TIPOS DE ALVO
- **Próximo Ponto de Referência (PR):** SM1, SM2, SM4, SM5
- **Measured Move (Projeção):** SM6, SM10, SM11, SM12
- **Múltiplo do Risco (2:1, 3:1):** SM3, SM6
- **Magneto (nível diário):** SM6, SM7
- **Extremo oposto do range:** SM4, SM8

## 5. GESTÃO DE POSIÇÃO (COMPLEXIDADE)
- **Scale Out (Parciais):** SM6 (50/25/25), SM1 (geometria 30/20/50)
- **Trailing Stop Estrutural:** SM6, SM7, SM10
- **Breakeven após Alvo 1:** SM3, SM6
- **Regra "Panguou" (voltou ao entry):** SM1
- **Lotes Clonados (Add-on):** SM1, SM3
- **Emendada (encadear trades):** SM1
- **Proibição de Breakeven precoce:** SM4
- **Trava Disciplinar (para o dia):** SM4
- **Regra TBTL (Ten Bars Two Legs):** SM6
- **Rebaixar Swing→Scalp:** SM6

## 6. INDICADORES TÉCNICOS NECESSÁRIOS
- EMA 20 (SM6, SM7, SM10, SM11, SM12)
- EMA 220 (SM6 — filtro macro H1)
- VWAP Diária (SM1, SM5)
- VWAP Semanal, Mensal (SM1 — lista de PRs)
- SMA 200 (SM1 — lista de PRs)
- ATR (SM3, SM7 — limiar de assimetria)
- Máxima/Mínima do dia anterior (SM1 — PRs)
- Gap de abertura (SM1, SM5)
- Pivô (SM1 — PRs)
- Volume financeiro (SM5 — filtro de barra vazia)

## 7. DADOS NECESSÁRIOS DO PARQUET
Todos os 21 campos já existem nos Parquets:
- OHLCV padrão ✅
- Volume financeiro (financial_vol) ✅
- Delta (aggressor buy - sell) ✅
- VWAP da barra e cumulativa ✅
- Trades count ✅
- Max single trade ✅
- Bar number (posição no dia) ✅
- Empty bar flag ✅

## 8. LÓGICAS ESPECIAIS (EDGE CASES)
- **Validade de Ordens Pendentes:** SM6 usa 1-3 barras de validade para ordens Stop
- **Múltiplas instâncias simultâneas:** O engine precisa suportar N instâncias rodando em paralelo
- **Conflito de direção:** SM4 (Pedala) pode entrar contra SM1 (Clássica) — o Cérebro resolve isso na Etapa 6
- **Horários proibidos:** Vários SMs vetam 09:55-10:15 e 10:25-10:35
- **Fim do dia:** Todas as posições devem ser encerradas até 17:55 (5 min antes do fim)
- **Barra vazia (empty_bar=True):** Ignorar para cálculos de indicadores
- **Primeiro dia de dados:** Não há "dia anterior" para calcular PRs — pular
