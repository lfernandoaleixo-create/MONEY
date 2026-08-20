# Cérebro Rigoroso — Achados Completos

**Data:** 08/08/2026

---

## ACHADO PRINCIPAL: A amplitude do dia é o fator decisivo, mas de forma DIFERENTE para WIN e WDO

### WIN — Amplitude FINAL do Dia
| Amplitude | Trades | WR | PnL/Trade | PnL Total |
|-----------|--------|-----|-----------|-----------|
| < 600 | 6 | 16.7% | -R$ 197 | -R$ 1.180 |
| 600-800 | 67 | 11.9% | -R$ 167 | -R$ 11.213 |
| 800-1000 | 183 | 25.1% | -R$ 51 | -R$ 9.243 |
| 1000-1250 | 451 | 29.7% | -R$ 31 | -R$ 13.903 |
| **1250-1500** | **414** | **31.2%** | **+R$ 28** | **+R$ 11.661** |
| **1500-2000** | **802** | **32.8%** | **+R$ 45** | **+R$ 35.936** |
| **2000-2500** | **313** | **31.6%** | **+R$ 44** | **+R$ 13.842** |
| **2500-3000** | **95** | **35.8%** | **+R$ 60** | **+R$ 5.665** |
| **>3000** | **80** | **36.2%** | **+R$ 72** | **+R$ 5.747** |

**CONCLUSÃO WIN:** O sistema só é lucrativo quando a amplitude do dia é >= 1.250 pts. Abaixo disso, PERDE R$ 35.539 (707 trades).

### WDO — Amplitude FINAL do Dia
| Amplitude | Trades | WR | PnL/Trade | PnL Total |
|-----------|--------|-----|-----------|-----------|
| < 20 | 7 | 42.9% | -R$ 53 | -R$ 372 |
| 20-30 | 27 | 7.4% | -R$ 386 | -R$ 10.428 |
| 30-40 | 85 | 23.5% | -R$ 162 | -R$ 13.798 |
| 40-50 | 128 | 25.8% | -R$ 243 | -R$ 31.162 |
| 50-60 | 104 | 30.8% | -R$ 140 | -R$ 14.510 |
| 60-80 | 134 | 32.1% | -R$ 111 | -R$ 14.838 |
| **80-100** | **74** | **41.9%** | **+R$ 356** | **+R$ 26.360** |
| **100-150** | **41** | **41.5%** | **+R$ 283** | **+R$ 11.608** |
| **>150** | **19** | **73.7%** | **+R$ 1.887** | **+R$ 35.848** |

**CONCLUSÃO WDO:** O sistema só é lucrativo quando a amplitude do dia é >= 80 pts. Abaixo disso, PERDE R$ 85.108 (485 trades).

---

## O PROBLEMA FUNDAMENTAL

O WDO é o nosso MAIOR sangramento. Em 485 trades com amplitude < 80 pts, perdemos R$ 85.108. Isso é CATASTRÓFICO.

Mas aqui está o dilema: **não sabemos a amplitude FINAL do dia às 9:00 da manhã**. Precisamos usar um PROXY.

### Amplitude do Dia ANTERIOR como proxy:
- **WDO amp_prev >= 50:** Veta 264 trades → PnL sobe de R$ 26.022 para R$ 49.077 (+R$ 23.055)
- **WDO amp_prev >= 40:** Veta 117 trades → PnL sobe para R$ 34.009 (+R$ 7.988)

O proxy do dia anterior funciona PARCIALMENTE no WDO, mas não resolve tudo.

---

## ACHADO CRÍTICO POR INSTÂNCIA

### Instâncias que SÓ funcionam em TENDÊNCIA (amplitude alta):
- SM5_1 (Segunda Barra WIN): WR 55.6% em tendência vs 27.8% em normal
- SM5_2 (Segunda Barra WDO): WR 63.2% em tendência vs 50% em normal
- SM12_4 (Dueling Lines WDO): WR 36.7% em tendência vs 14.3% em consolidado
- SM12_6 (Retorno Origem WIN): WR 31.1% em tendência vs 19.2% em consolidado
- SM12_2 (MicroCanal WIN): WR 33.1% em tendência vs 20.5% em consolidado

### Instância que funciona MELHOR em CONSOLIDAÇÃO:
- SM12_5 (Fade Overshoot WIN): WR 56.8% em consolidação vs 31.7% em tendência!

### Instâncias que NÃO funcionam em NENHUM contexto:
- SM6_1 (Pullback Trend WIN): WR 0% em consolidado, 24% normal, 19.4% tendência — PERDE EM TUDO
- SM2_1 (Trade da Bunda WIN): WR 12.5% em tendência (deveria ser o melhor contexto!)
- SM3_2 (Momentum WDO): WR 7.7% em normal — CATASTRÓFICO
- SM9_1 (Breakout WIN): WR 51.2% mas PnL negativo em TODOS os regimes

---

## SIMULAÇÃO DO CÉREBRO RIGOROSO

| Regra | Trades | Vetados | WR | PnL | Delta |
|-------|--------|---------|-----|-----|-------|
| BASELINE | 3.030 | 0 | 31.0% | R$ 26.022 | — |
| WDO amp_prev >= 50 | 2.766 | 264 | 31.3% | R$ 49.077 | +R$ 23.055 |
| WDO amp_prev >= 40 | 2.913 | 117 | 31.0% | R$ 34.009 | +R$ 7.988 |
| WIN amp_prev >= 1000 | 2.736 | 294 | 31.2% | R$ 22.581 | -R$ 3.441 |

**NOTA:** O filtro de amplitude do dia anterior NÃO funciona bem para o WIN. Isso porque a amplitude do dia anterior não prediz bem a amplitude do dia atual no WIN (o índice é mais volátil e imprevisível).

---

## CONCLUSÃO ESTRATÉGICA

1. O WDO precisa de um filtro BRUTAL: só operar em dias de amplitude >= 80 pts (onde o WR sobe para 42-74%)
2. O WIN precisa de um filtro diferente: amplitude >= 1.250 pts para ser lucrativo
3. O proxy do dia anterior funciona parcialmente, mas não é suficiente
4. Precisamos de um classificador INTRADAY que detecte a amplitude em tempo real e "ligue" os robôs quando o mercado começar a andar
5. Algumas instâncias (SM6, SM2, SM3, SM9) têm problemas ESTRUTURAIS que nenhum filtro de amplitude resolve — elas perdem em TODOS os contextos
