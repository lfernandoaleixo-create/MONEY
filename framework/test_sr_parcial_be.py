"""
Instância SUPORTE/RESISTÊNCIA/PARCIAL — com BREAKEVEN progressivo
==================================================================
- Entrada: 15 minis
- Alvo 1: Realiza 5 minis. Stop sobe para ENTRADA (breakeven)
- Alvo 2: Realiza 5 minis. Stop sobe para ALVO 1 (lucro garantido)
- Últimos 5: Stop no alvo 1, deixa correr até sinal forte ou alvo 3

Período: Jul-Dez/2023.
"""
import sys, numpy as np, pandas as pd
from datetime import date
from collections import defaultdict, deque
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.zone_engine_m1_v2 import ZoneEngineM1V2

df_m1 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m1/WDO_2023_M1.parquet')
df_m1['_date'] = pd.to_datetime(df_m1['date']).dt.date
MEDIANA_VOL_M1 = df_m1[df_m1['volume'] > 0]['volume'].median()

df_m2 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m2/WDO_2023_M2.parquet')
df_m2['_date'] = pd.to_datetime(df_m2['date']).dt.date

start_date = date(2023, 7, 3)
end_date = date(2023, 12, 28)
ENTRY_MAX_M1 = 180; MANAGE_MAX_M1 = 420; MANAGE_MAX_M2 = 210
VOL_T = 2.0; LOOKBACK = 5; STOP_MARGIN = 3.0; FLUXO_ENTRY = 1000
FLUXO_SAIDA_FINAL = 2500

all_dates = sorted(df_m1['_date'].unique())
pre_dates = [d for d in all_dates if d < start_date][-20:]
analysis_dates = [d for d in all_dates if start_date <= d <= end_date]

engine = ZoneEngineM1V2(lookback_days=20, cluster_pts=5, min_days=3, min_weight=2.0)
for d in pre_dates:
    day_df = df_m1[df_m1['_date'] == d].sort_values('bar_number')
    day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                 'volume': r['volume'], 'delta': r['delta'], 'bar_number': r['bar_number']} 
                for _, r in day_df.iterrows()]
    engine.on_new_day(day_bars, day_date=d)

trades = []
trades_mes = defaultdict(list)

for day_idx, current_date in enumerate(analysis_dates):
    day_m1 = df_m1[(df_m1['_date'] == current_date) & (df_m1['bar_number'] <= MANAGE_MAX_M1)].sort_values('bar_number')
    day_m2 = df_m2[(df_m2['_date'] == current_date) & (df_m2['bar_number'] <= MANAGE_MAX_M2)].sort_values('bar_number')
    if len(day_m1) == 0: continue
    
    if day_idx > 0:
        prev_date = analysis_dates[day_idx - 1]
        prev_df = df_m1[df_m1['_date'] == prev_date].sort_values('bar_number')
        if len(prev_df) > 0:
            prev_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                          'volume': r['volume'], 'delta': r['delta'], 'bar_number': r['bar_number']} 
                         for _, r in prev_df.iterrows()]
            engine.on_new_day(prev_bars, day_date=prev_date)
    
    pos = None; trades_hoje = 0; cooldown = 0; entry_bar = 0
    delta_buffer = deque(maxlen=10); trade_cum_delta = 0
    pnl_parciais = 0; lotes = 0; fase = 0
    stop_price = 0  # Preço do stop atual
    
    m2_dict = {r['bar_number']: r for _, r in day_m2.iterrows()}
    
    for _, bar_m1 in day_m1.iterrows():
        bar_num_m1 = bar_m1['bar_number']
        if bar_num_m1 < 2: continue
        current_price = bar_m1['close']; delta = bar_m1.get('delta', 0)
        volume = bar_m1.get('volume', 0); delta_buffer.append(delta)
        bar_num_m2 = (bar_num_m1 - 1) // 2 + 1
        is_m2_close = (bar_num_m1 % 2 == 0)
        zones = engine.get_zones(current_price)
        proximity, closest_zone = engine.classify_proximity(current_price)
        
        # ============ GERENCIAMENTO (M2) ============
        if pos and is_m2_close:
            bar_m2 = m2_dict.get(bar_num_m2)
            if bar_m2 is None: continue
            m2_close = bar_m2['close']; m2_open = bar_m2['open']
            m2_high = bar_m2['high']; m2_low = bar_m2['low']
            m2_body = abs(m2_close - m2_open); m2_delta = bar_m2['delta']
            if pos['direction'] == 'long': trade_cum_delta += m2_delta
            else: trade_cum_delta += (-m2_delta)
            closed = False
            
            # STOP (usa stop_price que é progressivo)
            if pos['direction'] == 'long':
                if m2_low <= stop_price:
                    # Estopou no stop_price
                    pts_stop = stop_price - pos['entry_price']
                    pnl_stop = pts_stop * 10 * lotes
                    pnl_total = pnl_parciais + pnl_stop
                    exit_label = 'stop_original' if fase == 1 else ('breakeven' if fase == 2 else 'stop_alvo1')
                    trades.append({'pnl': pnl_total, 'exit': exit_label, 'duration': bar_num_m1 - entry_bar, 'fase': fase})
                    trades_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                    pos = None; closed = True; fase = 0; pnl_parciais = 0
            elif pos['direction'] == 'short':
                if m2_high >= stop_price:
                    pts_stop = pos['entry_price'] - stop_price
                    pnl_stop = pts_stop * 10 * lotes
                    pnl_total = pnl_parciais + pnl_stop
                    exit_label = 'stop_original' if fase == 1 else ('breakeven' if fase == 2 else 'stop_alvo1')
                    trades.append({'pnl': pnl_total, 'exit': exit_label, 'duration': bar_num_m1 - entry_bar, 'fase': fase})
                    trades_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                    pos = None; closed = True; fase = 0; pnl_parciais = 0
            
            if not closed and fase == 1:
                # ALVO 1: Realiza 5 minis, stop sobe para entrada
                chegou = (pos['direction'] == 'long' and m2_high >= pos['targets'][0]) or \
                         (pos['direction'] == 'short' and m2_low <= pos['targets'][0])
                if chegou:
                    pts_p = (pos['targets'][0] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['targets'][0])
                    pnl_parciais += pts_p * 10 * 5  # 5 minis realizados
                    lotes = 10
                    fase = 2
                    # STOP SOBE PARA ENTRADA (breakeven)
                    stop_price = pos['entry_price']
            
            if not closed and fase == 2:
                # ALVO 2: Realiza mais 5 minis, stop sobe para alvo 1
                if len(pos['targets']) >= 2:
                    chegou = (pos['direction'] == 'long' and m2_high >= pos['targets'][1]) or \
                             (pos['direction'] == 'short' and m2_low <= pos['targets'][1])
                    if chegou:
                        pts_p = (pos['targets'][1] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['targets'][1])
                        pnl_parciais += pts_p * 10 * 5  # 5 minis realizados
                        lotes = 5
                        fase = 3
                        # STOP SOBE PARA ALVO 1
                        stop_price = pos['targets'][0] if pos['direction'] == 'long' else pos['targets'][0]
            
            if not closed and fase == 3:
                # ÚLTIMOS 5: Sai no alvo 3 ou fluxo inverteu forte
                if trade_cum_delta <= -FLUXO_SAIDA_FINAL:
                    pts_f = (m2_close - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - m2_close)
                    pnl_final = pts_f * 10 * 5
                    pnl_total = pnl_parciais + pnl_final
                    trades.append({'pnl': pnl_total, 'exit': 'fluxo_final', 'duration': bar_num_m1 - entry_bar, 'fase': 3})
                    trades_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                    pos = None; closed = True; fase = 0; pnl_parciais = 0
                elif len(pos['targets']) >= 3:
                    chegou = (pos['direction'] == 'long' and m2_high >= pos['targets'][2]) or \
                             (pos['direction'] == 'short' and m2_low <= pos['targets'][2])
                    if chegou:
                        pts_f = (pos['targets'][2] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['targets'][2])
                        pnl_final = pts_f * 10 * 5
                        pnl_total = pnl_parciais + pnl_final
                        trades.append({'pnl': pnl_total, 'exit': 'alvo3', 'duration': bar_num_m1 - entry_bar, 'fase': 3})
                        trades_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                        pos = None; closed = True; fase = 0; pnl_parciais = 0
            continue
        
        if pos: continue
        
        # ============ ENTRADA (M1) ============
        if bar_num_m1 > ENTRY_MAX_M1: continue
        if trades_hoje >= 10 or bar_num_m1 <= cooldown: continue
        if proximity not in ('na_zona_suporte', 'na_zona_resistencia'): continue
        if closest_zone is None or closest_zone['weight'] < 2.0: continue
        volume_rel = volume / MEDIANA_VOL_M1 if MEDIANA_VOL_M1 > 0 else 0
        if volume_rel > VOL_T: continue
        if len(delta_buffer) < LOOKBACK: continue
        recent_deltas = list(delta_buffer)[-LOOKBACK:]
        fluxo_recente = sum(recent_deltas)
        
        if proximity == 'na_zona_suporte' and fluxo_recente >= FLUXO_ENTRY:
            resistances = sorted([z for z in zones if z['type'] == 'resistance' and z['price'] > current_price + 3], key=lambda z: z['price'])
            targets = [r['price'] for r in resistances[:3]]
            if not targets: targets = [current_price + 10]
            dist_alvo = targets[0] - current_price
            dist_stop = current_price - closest_zone['price'] + STOP_MARGIN
            if dist_stop <= 0 or dist_alvo / dist_stop < 1.0: continue
            pos = {'direction': 'long', 'entry_price': current_price, 'targets': targets}
            stop_price = closest_zone['price'] - STOP_MARGIN  # Stop original na zona
            entry_bar = bar_num_m1; trades_hoje += 1; cooldown = bar_num_m1 + 3
            trade_cum_delta = 0; pnl_parciais = 0; lotes = 15; fase = 1
        elif proximity == 'na_zona_resistencia' and fluxo_recente <= -FLUXO_ENTRY:
            supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 3], key=lambda z: z['price'], reverse=True)
            targets = [s['price'] for s in supports[:3]]
            if not targets: targets = [current_price - 10]
            dist_alvo = current_price - targets[0]
            dist_stop = closest_zone['price'] - current_price + STOP_MARGIN
            if dist_stop <= 0 or dist_alvo / dist_stop < 1.0: continue
            pos = {'direction': 'short', 'entry_price': current_price, 'targets': targets}
            stop_price = closest_zone['price'] + STOP_MARGIN
            entry_bar = bar_num_m1; trades_hoje += 1; cooldown = bar_num_m1 + 3
            trade_cum_delta = 0; pnl_parciais = 0; lotes = 15; fase = 1
    
    # Fim do dia
    if pos:
        last = day_m1.iloc[-1]
        pts = (last['close'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - last['close'])
        pnl_final = pts * 10 * lotes
        pnl_total = pnl_parciais + pnl_final
        trades.append({'pnl': pnl_total, 'exit': 'limite_16h', 'duration': last['bar_number'] - entry_bar, 'fase': fase})
        trades_mes[current_date.strftime('%Y-%m')].append(pnl_total)
        pos = None; fase = 0; pnl_parciais = 0


# ===== RESULTADOS =====
print('=' * 75)
print('  SUPORTE/RESISTÊNCIA/PARCIAL — Breakeven Progressivo')
print('  15 minis: 5 no alvo 1, 5 no alvo 2, 5 gerenciados')
print('  Stop: original → breakeven → alvo 1')
print('=' * 75)
print()

pnl = sum(t['pnl'] for t in trades)
wins = [t for t in trades if t['pnl'] > 0]
losses = [t for t in trades if t['pnl'] <= 0]
zeros = [t for t in trades if t['pnl'] == 0]
wr = len(wins)/len(trades)*100 if trades else 0
avg_win = np.mean([t['pnl'] for t in wins]) if wins else 0
avg_loss = np.mean([abs(t['pnl']) for t in losses]) if losses else 0

print(f'  Trades: {len(trades)} | T/dia: {len(trades)/len(analysis_dates):.2f}')
print(f'  PnL TOTAL: R$ {pnl:,.0f}')
print(f'  WR: {wr:.1f}% | Ganho médio: R$ {avg_win:,.0f} | Perda média: R$ {avg_loss:,.0f}')
print()

print(f'  SAÍDAS:')
for exit_type in ['stop_original', 'breakeven', 'stop_alvo1', 'alvo3', 'fluxo_final', 'limite_16h']:
    subset = [t for t in trades if t['exit'] == exit_type]
    if not subset: continue
    pnl_m = np.mean([t['pnl'] for t in subset])
    dur_m = np.mean([t['duration'] for t in subset])
    pnl_t = sum(t['pnl'] for t in subset)
    print(f'    {exit_type:<14}: {len(subset):>4} ({len(subset)/len(trades)*100:.1f}%) | PnL médio: R$ {pnl_m:>+7,.0f} | PnL total: R$ {pnl_t:>+9,.0f} | Dur: {dur_m:.0f} min')

print()
print(f'  MÊS A MÊS:')
meses = ['2023-07', '2023-08', '2023-09', '2023-10', '2023-11', '2023-12']
for m in meses:
    pnl_m = sum(trades_mes.get(m, []))
    n = len(trades_mes.get(m, []))
    print(f'    {m}: R$ {pnl_m:>+9,.0f} ({n} trades)')

print()
print(f'  COMPARAÇÃO:')
print(f'    S/R Original (10 minis):  R$ 34.750 em 6 meses')
print(f'    S/R Parcial (15 minis):   R$ {pnl:,.0f} em 6 meses')
print(f'    Diferença:                R$ {pnl - 34750:+,.0f}')
