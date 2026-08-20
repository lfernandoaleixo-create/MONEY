# Changelog de Calibrações

## v1 — Grid Search Básico (21/07/2026 ~06:50 UTC)
- **Método:** Grid search com parâmetros fixos de entrada + saída
- **Stop:** Financeiro fixo (mesmo para WIN e WDO)
- **Alvo:** 2:1 do stop (fixo)
- **Trailing:** Sem trailing (ou trailing simples por R-múltiplo)
- **Resultado:** SM1 quase aprovada (PF 1.77-3.13, WR 25-30%). SM3 marginal (PF 1.06). SM2/SM4 sem trades suficientes.
- **Problema identificado pelo Fernando:** Stop/alvo não respeitam a microestrutura de cada ativo
- **Diretório:** `calibracao_versoes/v1_grid_search_basico/`

## v2 — Stop Adaptativo + Trailing BE (21/07/2026 15:15 UTC)
- **Método:** Stop = max(ATR_10 × mult_atr, range_barra_gatilho × mult_range) + Trailing BE
- **Achados-chave:**
  - SM1 precisa de stop CURTO (0.5×ATR): PF=1.59 WIN, PF=2.35 WDO
  - SM3 precisa de stop LARGO (1.5×ATR): PF=1.13 Susto WIN
  - Trailing BE funciona (protege no zero, wins saem por time stop com lucro)
  - SM2 e SM4 não geraram trades suficientes → investigação de sinal necessária
- **Status:** Pausado para investigar SM2/SM4. Retomar calibração fina após corrigir sinais.
- **Diretório:** `calibracao_versoes/v2_stop_adaptativo/`
