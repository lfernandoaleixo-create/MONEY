# Calibração Empírica — Amplitude Diária (Descobertas Críticas)

## Data: 2026-08-05

## DISTRIBUIÇÃO DE AMPLITUDE DIÁRIA (18 meses: Jul/2023 a Dez/2024)

### WIN (Índice Futuro)
- Média: 1.889 pts
- Mediana: 1.735 pts
- P25: 1.305 pts
- P33: 1.430 pts
- P67: 2.095 pts
- P75: 2.350 pts
- P90: 2.920 pts
- Min: 505 pts | Max: 5.050 pts

### WDO (Dólar Futuro)
- Média: 62.3 pts
- Mediana: 53.5 pts
- P25: 38.0 pts
- P33: 42.5 pts
- P67: 71.5 pts
- P75: 80.0 pts
- P90: 110.0 pts
- Min: 13.0 pts | Max: 199.5 pts

## PERFORMANCE POR FAIXA — DESCOBERTAS CHAVE

### WIN — Instâncias de TENDÊNCIA:
- **< 750 pts: PERDEM (R$ -16.261)** → Dia muito parado, tendência não se desenvolve
- **750-1000 pts: PERDEM (R$ -7.817)** → Ainda insuficiente
- **1000-1250 pts: PERDEM (R$ -16.283)** → Ainda insuficiente
- **1250-1500 pts: LUCRAM (R$ +5.498)** → Começa a funcionar
- **1500-1750 pts: LUCRAM (R$ +5.497)** → Funciona bem
- **1750-2000 pts: PERDEM (R$ -14.316)** → Paradoxo! Amplitude "normal" perde
- **2000-2250 pts: LUCRAM (R$ +9.174)** → Funciona
- **2250-2500 pts: LUCRAM (R$ +5.355)** → Funciona
- **> 2500 pts: LUCRAM (R$ +14.316)** → Tendência forte = melhor cenário

**INSIGHT WIN:** As instâncias de tendência PERDEM quando amplitude < 1250 pts.
O corte ótimo é ~1250-1375 pts. Abaixo disso, o mercado não tem "pernas" suficientes.

### WDO — Instâncias de TENDÊNCIA:
- **< 30 pts: PERDEM (R$ -12.121)** → Dia morto
- **30-40 pts: PERDEM (R$ -12.121)** → Muito parado
- **40-50 pts: PERDEM (R$ -24.007)** → Consolidação forte
- **50-60 pts: LUCRAM (R$ +24.007)** → Começa a funcionar!
- **60-70 pts: LUCRAM (R$ +14.069)** → Funciona
- **70-80 pts: PERDEM (R$ -1.804)** → Marginal
- **> 80 pts: LUCRAM (R$ +13.296)** → Tendência forte

**INSIGHT WDO:** Corte ótimo é ~50 pts. Abaixo disso, PERDE MUITO.

### WDO — Instâncias de CONSOLIDAÇÃO (SM8 Range Fader):
- **< 40 pts: LUCRA (R$ +778)** → Funciona em dia parado
- **40-60 pts: PERDE (R$ -6.404)** → Marginal
- **60-80 pts: PERDE (R$ -8.765)** → Perde em dia de tendência
- **> 90 pts: LUCRA MUITO (R$ +17.694)** → Paradoxo! Fader lucra em tendência forte!

**INSIGHT SM8:** A SM8 (fader) lucra nos EXTREMOS: dias muito parados (<40pts) 
E dias muito voláteis (>90pts). Isso faz sentido: em tendência forte o mercado 
estica e reverte intraday, e o fader captura a reversão.

## THRESHOLDS ÓTIMOS ENCONTRADOS

### WIN:
- **Consolidação: amplitude < 1.375 pts** (instâncias de tendência NÃO operam)
- **Normal: 1.375 a 1.625 pts** (todos operam)
- **Tendência: amplitude > 1.625 pts** (instâncias de consolidação NÃO operam)
- PnL ótimo: R$ 77.570

### WDO:
- **Consolidação: amplitude < 85 pts** (instâncias de tendência NÃO operam)
- **Normal: 85 a 200 pts** (todos operam)
- **Tendência: amplitude > 200 pts** (instâncias de consolidação NÃO operam)
- PnL ótimo: R$ 40.863

## PROBLEMA COM O WDO
O resultado ótimo do WDO diz "tendência > 200 pts" mas o MÁXIMO observado é 199.5 pts!
Isso significa que o otimizador está dizendo: **NUNCA vete a SM8 no WDO**.
A SM8 lucra em TODOS os cenários do WDO (exceto 40-80 pts).
Na verdade, o corte real para WDO deveria ser:
- Instâncias de TENDÊNCIA: só operam se amplitude >= 50 pts
- SM8 (consolidação): opera SEMPRE (nunca é vetada no WDO)

## NOTA SOBRE VIÉS DE OTIMIZAÇÃO
Os thresholds ótimos foram encontrados por grid search nos MESMOS dados (18 meses IS).
Para evitar overfitting, devemos:
1. Usar valores ARREDONDADOS (não 1.375, mas 1.250 ou 1.500)
2. Validar no OOS (2025-2026)
3. Preferir thresholds conservadores (vetar menos, não mais)

## PROPOSTA FINAL DE THRESHOLDS (CONSERVADORA):

### WIN:
- Amplitude < 1.250 pts → DIA DE CONSOLIDAÇÃO (robôs de tendência DESLIGADOS)
- Amplitude 1.250 a 2.500 pts → DIA NORMAL (todos operam)
- Amplitude > 2.500 pts → DIA DE TENDÊNCIA FORTE (SM8/faders desligados)

### WDO:
- Amplitude < 50 pts → DIA DE CONSOLIDAÇÃO (robôs de tendência DESLIGADOS)
- Amplitude >= 50 pts → TODOS OPERAM (SM8 nunca é vetada no WDO)
