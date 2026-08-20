# Grid Search M1 — Resultados (Jul-Dez/2023, manhã 9-12)

## GRID COMPLETO:

| Delta | Vol | Trades | T/dia | PnL | WR | PtsW | PtsL | RR | PF | Meses+ |
|-------|-----|--------|-------|-----|-----|------|------|-----|-----|--------|
| 50 | 1.5x | 809 | 6.52 | -R$5.816 | 37.8% | 3.9 | 2.5 | 1.57 | 0.95 | 2/6 |
| 50 | 2.0x | 998 | 8.05 | +R$12.035 | 40.2% | 4.1 | 2.5 | 1.61 | 1.08 | 3/6 |
| 50 | 2.5x | 1075 | 8.67 | +R$3.674 | 39.7% | 4.1 | 2.6 | 1.55 | 1.02 | 3/6 |
| 50 | None | 1138 | 9.18 | +R$191 | 40.1% | 4.1 | 2.8 | 1.50 | 1.00 | 3/6 |
| 100 | 1.5x | 796 | 6.42 | -R$2.539 | 38.4% | 3.9 | 2.5 | 1.57 | 0.98 | 2/6 |
| 100 | 2.0x | 989 | 7.98 | +R$11.530 | 40.3% | 4.1 | 2.6 | 1.59 | 1.08 | 4/6 |
| 100 | 2.5x | 1074 | 8.66 | +R$1.333 | 39.6% | 4.1 | 2.6 | 1.54 | 1.01 | 2/6 |
| 150 | 1.5x | 767 | 6.19 | +R$688 | 39.0% | 4.0 | 2.5 | 1.57 | 1.01 | 2/6 |
| **150** | **2.0x** | **970** | **7.82** | **+R$16.237** | **40.7%** | **4.1** | **2.5** | **1.62** | **1.11** | **4/6** |
| 150 | 2.5x | 1062 | 8.56 | +R$3.257 | 39.6% | 4.1 | 2.6 | 1.55 | 1.02 | 2/6 |
| 200 | 2.0x | 949 | 7.65 | +R$13.421 | 40.4% | 4.1 | 2.5 | 1.62 | 1.09 | 3/6 |
| **300** | **2.0x** | **913** | **7.36** | **+R$20.248** | **41.4%** | **4.1** | **2.5** | **1.63** | **1.15** | **3/6** |
| 300 | 2.5x | 1035 | 8.35 | +R$6.407 | 40.6% | 4.1 | 2.7 | 1.52 | 1.04 | 3/6 |
| 500 | 1.5x | 596 | 4.81 | +R$4.788 | 40.3% | 3.9 | 2.5 | 1.56 | 1.05 | 3/6 |
| **500** | **2.0x** | **829** | **6.69** | **+R$15.722** | **40.9%** | **4.1** | **2.5** | **1.63** | **1.13** | **4/6** |
| 500 | 2.5x | 985 | 7.94 | +R$4.364 | 39.9% | 4.1 | 2.6 | 1.55 | 1.03 | 2/6 |

## TOP 5 POR PROFIT FACTOR (mínimo 2 trades/dia):
1. Delta=300, Vol=2.0x | T/dia=7.36 | PnL=R$20.248 | WR=41.4% | PF=1.15 | 3/6 meses+
2. Delta=500, Vol=2.0x | T/dia=6.69 | PnL=R$15.722 | WR=40.9% | PF=1.13 | 4/6 meses+
3. Delta=150, Vol=2.0x | T/dia=7.82 | PnL=R$16.237 | WR=40.7% | PF=1.11 | 4/6 meses+
4. Delta=200, Vol=2.0x | T/dia=7.65 | PnL=R$13.421 | WR=40.4% | PF=1.09 | 3/6 meses+
5. Delta=50, Vol=2.0x | T/dia=8.05 | PnL=R$12.035 | WR=40.2% | PF=1.08 | 3/6 meses+

## CONCLUSÕES:
- **Volume 2.0x é o sweet spot** — consistentemente o melhor em todas as combinações de delta
- **Delta 300 + Volume 2.0x** = melhor PnL absoluto (R$20.248) e melhor PF (1.15)
- **Delta 500 + Volume 2.0x** = melhor consistência (4/6 meses positivos) com PF 1.13
- **Delta 150 + Volume 2.0x** = mais trades (7.82/dia) com 4/6 meses positivos
- Volume 1.5x é restritivo demais no M1 (veta bons sinais)
- Volume 2.5x e sem filtro diluem a qualidade

## COMPARAÇÃO M1 vs M5:
- M5 (config atual): 1.09 trades/dia, PF 2.31, R$26.342 em 6 meses (Jan-Jun/2025)
- M1 (melhor config): 7.36 trades/dia, PF 1.15, R$20.248 em 6 meses (Jul-Dez/2023)
- M1 tem 7x mais trades mas PF menor — precisa validar em outros períodos
