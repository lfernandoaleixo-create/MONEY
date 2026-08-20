"""
Etapa 9 — Cálculo de Metas Realistas
======================================
Baseado em:
1. Dados reais do mercado brasileiro (18 meses)
2. Material do João Homem (Man Strategy)
3. Material do Al Brooks (Price Action)
4. Premissas: 10 minis por operação, até 2 posições por ativo

Calcula:
- Amplitude média disponível por dia (WIN e WDO)
- Quantos pontos/dia um trader precisa capturar
- Qual WR e RR necessários
- Meta diária, semanal e mensal realista
"""

import sys
import numpy as np
import pandas as pd
from datetime import date

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

# ============================================================
# CARREGAR DADOS REAIS
# ============================================================

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)

print("=" * 80)
print("CÁLCULO DE METAS REALISTAS — BASEADO NOS DADOS E NOS MESTRES")
print("=" * 80)

# Carregar dados
df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])

df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)]
df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)]

# ============================================================
# 1. AMPLITUDE DIÁRIA DISPONÍVEL (O que o mercado oferece)
# ============================================================

print("\n" + "=" * 80)
print("1. O QUE O MERCADO OFERECE (Amplitude Diária Real)")
print("=" * 80)

# WIN: amplitude diária = high do dia - low do dia
win_daily = df_win.groupby('_date').agg(
    high=('high', 'max'),
    low=('low', 'min'),
    open_price=('open', 'first'),
    close_price=('close', 'last'),
).reset_index()
win_daily['range_pts'] = win_daily['high'] - win_daily['low']
win_daily['body_pts'] = abs(win_daily['close_price'] - win_daily['open_price'])

# WDO: amplitude diária
wdo_daily = df_wdo.groupby('_date').agg(
    high=('high', 'max'),
    low=('low', 'min'),
    open_price=('open', 'first'),
    close_price=('close', 'last'),
).reset_index()
wdo_daily['range_pts'] = wdo_daily['high'] - wdo_daily['low']
wdo_daily['body_pts'] = abs(wdo_daily['close_price'] - wdo_daily['open_price'])

n_days = len(win_daily)

print(f"\n  Período: {START_DATE} a {END_DATE} ({n_days} dias úteis)")
print(f"\n  WIN (Mini Índice):")
print(f"    Amplitude média diária: {win_daily['range_pts'].mean():.0f} pontos")
print(f"    Amplitude mediana diária: {win_daily['range_pts'].median():.0f} pontos")
print(f"    Corpo médio diário (|open-close|): {win_daily['body_pts'].mean():.0f} pontos")
print(f"    P25 amplitude: {win_daily['range_pts'].quantile(0.25):.0f} pontos")
print(f"    P75 amplitude: {win_daily['range_pts'].quantile(0.75):.0f} pontos")
print(f"    Dias com amplitude > 2000 pts: {(win_daily['range_pts'] > 2000).sum()} ({(win_daily['range_pts'] > 2000).mean()*100:.0f}%)")
print(f"    Dias com amplitude > 1500 pts: {(win_daily['range_pts'] > 1500).sum()} ({(win_daily['range_pts'] > 1500).mean()*100:.0f}%)")

print(f"\n  WDO (Mini Dólar):")
print(f"    Amplitude média diária: {wdo_daily['range_pts'].mean():.1f} pontos")
print(f"    Amplitude mediana diária: {wdo_daily['range_pts'].median():.1f} pontos")
print(f"    Corpo médio diário (|open-close|): {wdo_daily['body_pts'].mean():.1f} pontos")
print(f"    P25 amplitude: {wdo_daily['range_pts'].quantile(0.25):.1f} pontos")
print(f"    P75 amplitude: {wdo_daily['range_pts'].quantile(0.75):.1f} pontos")

# ============================================================
# 2. METAS FINANCEIRAS (O que precisamos capturar)
# ============================================================

print("\n" + "=" * 80)
print("2. METAS FINANCEIRAS — O QUE PRECISAMOS CAPTURAR")
print("=" * 80)

meta_18m = 600000
meses = 18
dias_uteis_mes = 22
semanas_mes = 4.33

meta_mensal = meta_18m / meses
meta_semanal = meta_mensal / semanas_mes
meta_diaria = meta_mensal / dias_uteis_mes

print(f"\n  Meta Total: R$ {meta_18m:,.0f} em {meses} meses")
print(f"  Meta Mensal: R$ {meta_mensal:,.0f}")
print(f"  Meta Semanal: R$ {meta_semanal:,.0f}")
print(f"  Meta Diária: R$ {meta_diaria:,.0f}")

# Traduzir para pontos
# WIN: 10 minis = R$ 2.00/ponto (cada mini = R$ 0.20/ponto)
# WDO: 10 minis = R$ 100.00/ponto (cada mini = R$ 10.00/ponto)
valor_ponto_win = 2.00  # 10 minis
valor_ponto_wdo = 100.00  # 10 minis

print(f"\n  Tradução para PONTOS (com 10 minis por ativo):")
print(f"  ─────────────────────────────────────────────────")

# Cenário 1: Só WIN
pts_dia_win = meta_diaria / valor_ponto_win
print(f"\n  Se operar SÓ WIN:")
print(f"    Precisa capturar: {pts_dia_win:.0f} pontos/dia")
print(f"    % da amplitude média: {pts_dia_win/win_daily['range_pts'].mean()*100:.1f}%")

# Cenário 2: Só WDO
pts_dia_wdo = meta_diaria / valor_ponto_wdo
print(f"\n  Se operar SÓ WDO:")
print(f"    Precisa capturar: {pts_dia_wdo:.1f} pontos/dia")
print(f"    % da amplitude média: {pts_dia_wdo/wdo_daily['range_pts'].mean()*100:.1f}%")

# Cenário 3: WIN + WDO (50/50)
meta_dia_win = meta_diaria * 0.5
meta_dia_wdo = meta_diaria * 0.5
pts_win_50 = meta_dia_win / valor_ponto_win
pts_wdo_50 = meta_dia_wdo / valor_ponto_wdo
print(f"\n  Se operar WIN + WDO (50/50):")
print(f"    WIN: {pts_win_50:.0f} pontos/dia ({pts_win_50/win_daily['range_pts'].mean()*100:.1f}% da amplitude)")
print(f"    WDO: {pts_wdo_50:.1f} pontos/dia ({pts_wdo_50/wdo_daily['range_pts'].mean()*100:.1f}% da amplitude)")

# ============================================================
# 3. CENÁRIOS DE WR x RR (O que é necessário matematicamente)
# ============================================================

print("\n" + "=" * 80)
print("3. CENÁRIOS MATEMÁTICOS — WR x RR NECESSÁRIOS")
print("=" * 80)

print(f"\n  Premissas: 10 minis, até 2 posições por ativo (WIN + WDO)")
print(f"  Meta diária: R$ {meta_diaria:,.0f}")
print(f"\n  Cenários para ATINGIR a meta diária:")
print(f"  {'Trades/Dia':>12} {'WR':>6} {'RR':>5} {'Stop WIN':>10} {'Alvo WIN':>10} {'Stop WDO':>10} {'Alvo WDO':>10} {'PnL/Dia':>12}")
print(f"  {'-'*12} {'-'*6} {'-'*5} {'-'*10} {'-'*10} {'-'*10} {'-'*10} {'-'*12}")

# Para cada cenário, calcular o PnL esperado
scenarios = [
    # (trades_dia, wr, rr, stop_win, stop_wdo)
    (2, 0.60, 2.0, 200, 8),
    (2, 0.55, 2.5, 200, 8),
    (3, 0.50, 2.0, 200, 8),
    (3, 0.45, 2.5, 200, 8),
    (4, 0.45, 2.0, 150, 6),
    (4, 0.40, 2.5, 150, 6),
    (5, 0.40, 2.0, 150, 6),
    (5, 0.35, 3.0, 150, 6),
    (6, 0.35, 2.0, 120, 5),
    (6, 0.40, 1.5, 120, 5),
    (8, 0.35, 2.0, 100, 4),
    (8, 0.40, 1.5, 100, 4),
]

for trades, wr, rr, stop_w, stop_d in scenarios:
    # Metade WIN, metade WDO
    trades_win = trades / 2
    trades_wdo = trades / 2
    
    alvo_w = stop_w * rr
    alvo_d = stop_d * rr
    
    # PnL esperado por trade
    pnl_win_trade = (wr * alvo_w * valor_ponto_win) - ((1-wr) * stop_w * valor_ponto_win)
    pnl_wdo_trade = (wr * alvo_d * valor_ponto_wdo) - ((1-wr) * stop_d * valor_ponto_wdo)
    
    pnl_dia = (pnl_win_trade * trades_win) + (pnl_wdo_trade * trades_wdo)
    
    mark = "✅" if pnl_dia >= meta_diaria else "❌"
    print(f"  {mark} {trades:>5}       {wr*100:>4.0f}%  {rr:>4.1f}  {stop_w:>6} pts  {alvo_w:>6.0f} pts  {stop_d:>6} pts  {alvo_d:>6.1f} pts  R$ {pnl_dia:>8,.0f}")

# ============================================================
# 4. O QUE OS MESTRES DIZEM (Referências)
# ============================================================

print("\n" + "=" * 80)
print("4. O QUE OS MESTRES DIZEM")
print("=" * 80)

print("""
  JOÃO HOMEM (Man Strategy):
  ─────────────────────────────────────────────────────────
  • Opera na primeira hora (9h-10h) e pós-abertura à vista (10h-10:30)
  • Faz 1-3 trades por dia (qualidade > quantidade)
  • Stop: 50% da barra de força (tipicamente 100-200 pts no WIN)
  • Alvo: próximo ponto de referência (tipicamente 200-500 pts no WIN)
  • RR típico: 2:1 a 3:1
  • Win Rate estimado: 55-65% (pela seletividade extrema)
  • Usa lotes clonados em trades de alta convicção (multiplica ganho)
  
  AL BROOKS (Price Action):
  ─────────────────────────────────────────────────────────
  • Opera o dia todo, mas foca em "Always In" moments
  • Faz 3-5 trades por dia no ES (equivalente ao WIN)
  • Stop: 2 pontos no ES (equivalente a ~150-200 pts no WIN)
  • Alvo: Measured Move (tipicamente 2:1 a 3:1)
  • Win Rate: 40-50% (compensa com RR alto)
  • Scalps: 60% WR com RR 1:1 (volume alto)
  • Swings: 40% WR com RR 3:1 (volume baixo, alto impacto)
  
  FELIPPE ARANHA (Brooks Brasil):
  ─────────────────────────────────────────────────────────
  • Adapta Brooks para o índice brasileiro
  • Foca em setups de alta probabilidade (H2/L2, Wedge, MTR)
  • Stop técnico (abaixo/acima da barra de sinal)
  • Alvo: EMA20 ou Measured Move
  • Estilo mais conservador que Brooks original
""")

# ============================================================
# 5. META REALISTA FINAL (Cruzando dados + mestres)
# ============================================================

print("\n" + "=" * 80)
print("5. META REALISTA FINAL — CRUZANDO DADOS COM MESTRES")
print("=" * 80)

# Amplitude média disponível
amp_win = win_daily['range_pts'].mean()
amp_wdo = wdo_daily['range_pts'].mean()

# Regra do Brooks: um bom trader captura 20-30% da amplitude diária
captura_pct_conservador = 0.10  # 10% = muito conservador
captura_pct_realista = 0.15    # 15% = realista para sistema automatizado
captura_pct_otimista = 0.20    # 20% = otimista (trader manual experiente)

print(f"\n  Amplitude média diária: WIN = {amp_win:.0f} pts | WDO = {amp_wdo:.1f} pts")
print(f"\n  Regra de Captura (% da amplitude que um sistema pode capturar):")
print(f"  ─────────────────────────────────────────────────────────────────")

for label, pct in [("Conservador (10%)", 0.10), ("Realista (15%)", 0.15), ("Otimista (20%)", 0.20)]:
    cap_win = amp_win * pct
    cap_wdo = amp_wdo * pct
    
    # Com 10 minis e até 2 posições por ativo
    # Se fizer 2 trades WIN e 2 trades WDO por dia (média)
    pnl_win_dia = cap_win * valor_ponto_win * 2  # 2 trades WIN
    pnl_wdo_dia = cap_wdo * valor_ponto_wdo * 2  # 2 trades WDO
    pnl_total_dia = pnl_win_dia + pnl_wdo_dia
    
    pnl_mes = pnl_total_dia * dias_uteis_mes
    pnl_18m = pnl_mes * meses
    
    print(f"\n  {label}:")
    print(f"    WIN: {cap_win:.0f} pts/trade × 2 trades = {cap_win*2:.0f} pts/dia = R$ {pnl_win_dia:,.0f}/dia")
    print(f"    WDO: {cap_wdo:.1f} pts/trade × 2 trades = {cap_wdo*2:.1f} pts/dia = R$ {pnl_wdo_dia:,.0f}/dia")
    print(f"    TOTAL: R$ {pnl_total_dia:,.0f}/dia | R$ {pnl_mes:,.0f}/mês | R$ {pnl_18m:,.0f}/18 meses")

# ============================================================
# 6. CONCLUSÃO — META RECOMENDADA
# ============================================================

print("\n" + "=" * 80)
print("6. CONCLUSÃO — META RECOMENDADA")
print("=" * 80)

# Meta baseada no cenário realista (15% de captura)
# Mas ajustada para considerar dias ruins (drawdown)
# Fator de ajuste: 0.7 (30% dos dias são ruins ou sem oportunidade)
fator_ajuste = 0.70
cap_win_real = amp_win * 0.15
cap_wdo_real = amp_wdo * 0.15

# Trades por dia: 3 WIN + 2 WDO (baseado no João: 1-3 trades, Brooks: 3-5)
trades_win_dia = 3
trades_wdo_dia = 2

pnl_bruto_dia = (cap_win_real * valor_ponto_win * trades_win_dia) + (cap_wdo_real * valor_ponto_wdo * trades_wdo_dia)
pnl_liquido_dia = pnl_bruto_dia * fator_ajuste

pnl_liquido_semana = pnl_liquido_dia * 5
pnl_liquido_mes = pnl_liquido_dia * dias_uteis_mes
pnl_liquido_18m = pnl_liquido_mes * meses

print(f"""
  PREMISSAS:
  • 10 minis por operação
  • Até 2 posições simultâneas por ativo
  • 3 trades WIN/dia + 2 trades WDO/dia (média)
  • Captura de 15% da amplitude por trade (realista)
  • Fator de ajuste 0.70 (30% dias ruins/sem oportunidade)
  
  METAS RECOMENDADAS:
  ┌─────────────────────────────────────────────────────────┐
  │  META DIÁRIA:   R$ {pnl_liquido_dia:>8,.0f}                          │
  │  META SEMANAL:  R$ {pnl_liquido_semana:>8,.0f}                          │
  │  META MENSAL:   R$ {pnl_liquido_mes:>8,.0f}                          │
  │  META 18 MESES: R$ {pnl_liquido_18m:>8,.0f}                          │
  └─────────────────────────────────────────────────────────┘
  
  EM PONTOS (o que precisa capturar por trade):
  • WIN: {cap_win_real:.0f} pontos/trade (stop ~{cap_win_real/2:.0f} pts, alvo ~{cap_win_real:.0f} pts, RR 2:1)
  • WDO: {cap_wdo_real:.1f} pontos/trade (stop ~{cap_wdo_real/2:.1f} pts, alvo ~{cap_wdo_real:.1f} pts, RR 2:1)
  
  PARA ATINGIR R$ 600.000 EM 18 MESES:
  • Precisa de R$ {600000/meses/dias_uteis_mes:,.0f}/dia
  • Com cenário realista (acima): R$ {pnl_liquido_18m:,.0f} em 18 meses
  • Gap para R$ 600k: R$ {600000 - pnl_liquido_18m:,.0f}
  • Para fechar o gap: aumentar trades/dia OU aumentar % captura OU usar lotes clonados
""")

print("=" * 80)
print("ANÁLISE CONCLUÍDA")
print("=" * 80)
