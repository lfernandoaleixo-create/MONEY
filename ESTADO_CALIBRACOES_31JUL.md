# Estado das Calibrações — 31/Jul/2026 02:20

## SM3 v3 — Calibração de Entrada Inteligente
- **Status:** RODANDO (Fase 1 da Voltadinha WDO, 720 combos, 4 workers)
- **Voltadinha WIN (concluída):** PF=1.79, 11 trades, WR=36.4% → LUCRATIVA_NAO_APROVADA (trades < 15)
  - Melhor entrada: limiar=3.5, volt_pct=0.2, stop=200, ts=8, daily=1
  - Stop adaptativo: mult_atr=1.0-1.5, mult_range=0.5-0.7, trail=0.8-2.0 (todos dão o mesmo PF)
- **Voltadinha WDO:** Em andamento
- **Susto WIN/WDO:** Pendente
- **Script:** calibracao_sm3_v3_entrada_inteligente.py
- **Log:** calibracao_sm3_v3.log
- **PID principal:** 77346

## SM5 — Calibração de Entrada (Segunda Barra)
- **Status:** RODANDO (WIN, 1296 combos, 4+ workers)
- **Grid:** tamanho_min_mult=[0.8,1.0,1.2,1.5], body_ratio_min=[0.30,0.40,0.50], 
  stop_meia_barra_pct=[0.40,0.50,0.60], min_payoff_ratio=[0.8,1.0,1.2,1.5],
  max_amplitude_megabarra=[800,1000,1500], min_amplitude_absoluta=[100,150,200]
- **Parquet:** WIN_6MESES_REPRESENTATIVOS.parquet (IS)
- **Script:** calibracao_sm5_entrada.py
- **Log:** calibracao_sm5.log
- **PID principal:** 78988

## SM5 — Backtest Exploratório (com defaults)
- WIN: 3 trades, WR=66.7%, PnL=+R$17.50 (muito poucos trades)
- WDO: 7 trades, WR=85.7%, PnL=+R$701.53 (lucrativa, poucos trades)
- **Problema:** Filtros muito restritivos (payoff_ratio=1.5, tamanho_min_mult=1.5)

## SM5 — Implementação
- Código: strategies/sm5_segunda_barra.py (COMPLETO)
- Testes: tests/test_sm5_smoke.py (11/11 PASSANDO)
- Lógica: Barra 1 grande → arma → entra MARKET na Barra 2
- Vetos: barra vazia, megabarra, espinha de peixe, presa no rabo, payoff ruim
- Gestão: Regra 0x0 (breakeven ao tocar alvo)

## Notas
- SM3 e SM5 estão competindo por CPU (10 processos total, ~650% CPU)
- SM5 usa Pool.map que só escreve no log quando termina TODA a calibração
- SM3 usa flush por combo, então o log é atualizado em tempo real
- Estimativa: SM5 WIN deve terminar em ~15-20 min, depois roda WDO (~15-20 min)
- SM3 WDO pode levar mais ~20-30 min, depois Susto WIN e WDO
