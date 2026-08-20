"""Simulação M2 com Zone Engine V2."""
import sys, numpy as np, pandas as pd
from datetime import date
from collections import defaultdict, deque
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.zone_engine_m1_v2 import ZoneEngineM1V2

df_m2 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m2/WDO_2023_M2.parquet')
df_m2['_date'] = pd.to_datetime(df_m2['date']).dt.date
MEDIANA_VOL_M2 = df_m2[df_m2['volume'] > 0]['volume'].median()
print(f'Mediana volume M2: {MEDIANA_VOL_M2:.0f}')

start_date = date(2023, 7, 3)
end_date = date(2023, 12, 28)
BAR_MAX = 90
VOL_T = 2.0
STOP_MARGIN = 3.0
FLUXO_CONT = 1500

all_dates = sorted(df_m2['_date'].unique())
pre_dates = [d for d in all_dates if d < start_date][-20:]
analysis_dates = [d for d in all_dates if start_date <= d <= end_date]

configs = [
    (800, 3, 'Fluxo 800, 3 barras'),
    (1000, 3, 'Fluxo 1000, 3 barras'),
    (1200, 3, 'Fluxo 1200, 3 barras'),
    (1500, 3, 'Fluxo 1500, 3 barras'),
    (2000, 3, 'Fluxo 2000, 3 barras'),
    (1000, 5, 'Fluxo 1000, 5 barras'),
    (1500, 5, 'Fluxo 1500, 5 barras'),
    (2000, 5, 'Fluxo 2000, 5 barras'),
]

print()
print('=' * 100)
print('  SIMULAÇÃO M2 — Zone Engine V2 (Cluster 5, 3 dias)')
print('  Jul-Dez/2023, manhã 9-12 | Stop 3pts | Alvo zona forte')
print('=' * 100)
print()
print(f'  {"Config":<25} | {"Trades":>6} | {"T/dia":>5} | {"PnL":>10} | {"WR":>5} | {"PtsW":>5} | {"PtsL":>5} | {"RR":>4} | {"PF":>4} | {"M+":>3} | {"Dur":>5}')
print(f'  {"-"*25}-+-{"-"*6}-+-{"-"*5}-+-{"-"*10}-+-{"-"*5}-+-{"-"*5}-+-{"-"*5}-+-{"-"*4}-+-{"-"*4}-+-{"-"*3}-+-{"-"*5}')

for fluxo_e, lookback, label in configs:
    engine = ZoneEngineM1V2(lookback_days=20, cluster_pts=5, min_days=3, min_weight=2.0)
    
    for d in pre_dates:
        day_df = df_m2[df_m2['_date'] == d].sort_values('bar_number')
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta'], 'bar_number': r['bar_number']} 
                    for _, r in day_df.iterrows()]
        engine.on_new_day(day_bars, day_date=d)
    
    trades = []
    trades_por_mes = defaultdict(list)
    
    for day_idx, current_date in enumerate(analysis_dates):
        day_df = df_m2[(df_m2['_date'] == current_date)].sort_values('bar_number')
        manha_df = day_df[day_df['bar_number'] <= BAR_MAX]
        if len(day_df) == 0: continue
        
        if day_idx > 0:
            prev_date = analysis_dates[day_idx - 1]
            prev_df = df_m2[df_m2['_date'] == prev_date].sort_values('bar_number')
            if len(prev_df) > 0:
                prev_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                              'volume': r['volume'], 'delta': r['delta'], 'bar_number': r['bar_number']} 
                             for _, r in prev_df.iterrows()]
                engine.on_new_day(prev_bars, day_date=prev_date)
        
        position = None
        trades_hoje = 0
        cooldown_until = 0
        entry_bar = 0
        delta_buffer = deque(maxlen=10)
        trade_cum_delta = 0
        
        for _, bar in manha_df.iterrows():
            bar_num = bar['bar_number']
            if bar_num < 2: continue
            
            current_price = bar['close']
            delta = bar.get('delta', 0)
            volume = bar.get('volume', 0)
            bar_body = abs(bar['close'] - bar['open'])
            delta_buffer.append(delta)
            
            zones = engine.get_zones(current_price)
            proximity, closest_zone = engine.classify_proximity(current_price)
            
            if position:
                pos = position
                closed = False
                if pos['direction'] == 'long': trade_cum_delta += delta
                else: trade_cum_delta += (-delta)
                
                if pos['direction'] == 'long':
                    if bar['close'] < pos['entry_zone'] - STOP_MARGIN and bar['close'] < bar['open'] and bar_body >= 1.5:
                        pts = bar['close'] - pos['entry_price']
                        trades.append({'pnl': pts*100, 'pts': pts, 'duration': (bar_num - entry_bar)*2, 'exit': 'stop'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True
                elif pos['direction'] == 'short':
                    if bar['close'] > pos['entry_zone'] + STOP_MARGIN and bar['close'] > bar['open'] and bar_body >= 1.5:
                        pts = pos['entry_price'] - bar['close']
                        trades.append({'pnl': pts*100, 'pts': pts, 'duration': (bar_num - entry_bar)*2, 'exit': 'stop'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True
                
                if not closed:
                    if not pos.get('passou_z1', False) and pos['target1'] > 0:
                        chegou = (pos['direction'] == 'long' and bar['high'] >= pos['target1']) or \
                                 (pos['direction'] == 'short' and bar['low'] <= pos['target1'])
                        if chegou:
                            if pos['target2'] > 0 and trade_cum_delta >= FLUXO_CONT:
                                pos['passou_z1'] = True; pos['entry_zone'] = pos['target1']
                            else:
                                pts = (pos['target1'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['target1'])
                                trades.append({'pnl': pts*100, 'pts': pts, 'duration': (bar_num - entry_bar)*2, 'exit': 'alvo1'})
                                trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                                position = None; closed = True
                
                if not closed:
                    if pos.get('passou_z1', False) and pos['target2'] > 0:
                        chegou = (pos['direction'] == 'long' and bar['high'] >= pos['target2']) or \
                                 (pos['direction'] == 'short' and bar['low'] <= pos['target2'])
                        if chegou:
                            pts = (pos['target2'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['target2'])
                            trades.append({'pnl': pts*100, 'pts': pts, 'duration': (bar_num - entry_bar)*2, 'exit': 'alvo2'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                            position = None; closed = True
                
                if not closed:
                    if (pos['direction'] == 'long' and (pos['entry_price'] - bar['low']) > 15) or \
                       (pos['direction'] == 'short' and (bar['high'] - pos['entry_price']) > 15):
                        trades.append({'pnl': -1500, 'pts': -15, 'duration': (bar_num - entry_bar)*2, 'exit': 'stop_max'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(-1500)
                        position = None; closed = True
                continue
            
            # ENTRADA
            if trades_hoje >= 10 or bar_num <= cooldown_until: continue
            if proximity not in ('na_zona_suporte', 'na_zona_resistencia'): continue
            if closest_zone is None or closest_zone['weight'] < 2.0: continue
            volume_rel = volume / MEDIANA_VOL_M2 if MEDIANA_VOL_M2 > 0 else 0
            if volume_rel > VOL_T: continue
            if len(delta_buffer) < lookback: continue
            
            recent_deltas = list(delta_buffer)[-lookback:]
            fluxo_recente = sum(recent_deltas)
            
            if proximity == 'na_zona_suporte' and fluxo_recente >= fluxo_e:
                resistances = sorted([z for z in zones if z['type'] == 'resistance' and z['price'] > current_price + 3], key=lambda z: z['price'])
                target1 = resistances[0]['price'] if len(resistances) >= 1 else current_price + 10
                target2 = resistances[1]['price'] if len(resistances) >= 2 else 0
                dist_alvo = target1 - current_price
                dist_stop = current_price - closest_zone['price'] + STOP_MARGIN
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                position = {'direction': 'long', 'entry_price': current_price, 'entry_zone': closest_zone['price'],
                           'target1': target1, 'target2': target2, 'passou_z1': False}
                entry_bar = bar_num; trades_hoje += 1; cooldown_until = bar_num + 1
                trade_cum_delta = 0
            elif proximity == 'na_zona_resistencia' and fluxo_recente <= -fluxo_e:
                supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 3], key=lambda z: z['price'], reverse=True)
                target1 = supports[0]['price'] if len(supports) >= 1 else current_price - 10
                target2 = supports[1]['price'] if len(supports) >= 2 else 0
                dist_alvo = current_price - target1
                dist_stop = closest_zone['price'] - current_price + STOP_MARGIN
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                position = {'direction': 'short', 'entry_price': current_price, 'entry_zone': closest_zone['price'],
                           'target1': target1, 'target2': target2, 'passou_z1': False}
                entry_bar = bar_num; trades_hoje += 1; cooldown_until = bar_num + 1
                trade_cum_delta = 0
        
        if position:
            last = manha_df.iloc[-1]
            pts = (last['close'] - position['entry_price']) if position['direction'] == 'long' else (position['entry_price'] - last['close'])
            trades.append({'pnl': pts*100, 'pts': pts, 'duration': (last['bar_number'] - entry_bar)*2, 'exit': 'fim_dia'})
            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
            position = None
    
    if not trades or len(trades) < 10:
        print(f'  {label:<25} | {"<10":>6}')
        continue
    
    pnl = sum(t['pnl'] for t in trades)
    wins = [t for t in trades if t['pnl'] > 0]
    losses = [t for t in trades if t['pnl'] <= 0]
    wr = len(wins)/len(trades)*100
    avg_w = np.mean([t['pnl'] for t in wins]) if wins else 0
    avg_l = np.mean([abs(t['pnl']) for t in losses]) if losses else 0
    pts_w = avg_w / 100
    pts_l = avg_l / 100
    rr = pts_w / pts_l if pts_l > 0 else 0
    gross_w = sum(t['pnl'] for t in wins)
    gross_l = sum(abs(t['pnl']) for t in losses)
    pf = gross_w / gross_l if gross_l > 0 else 0
    avg_dur = np.mean([t['duration'] for t in trades])
    meses = ['2023-07', '2023-08', '2023-09', '2023-10', '2023-11', '2023-12']
    meses_pos = sum(1 for m in meses if sum(trades_por_mes.get(m, [])) > 0)
    
    emoji = '✅' if pnl > 0 else '❌'
    print(f'  {emoji}{label:<24} | {len(trades):>6} | {len(trades)/len(analysis_dates):>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {pts_w:>5.1f} | {pts_l:>5.1f} | {rr:>4.2f} | {pf:>4.2f} | {meses_pos}/6 | {avg_dur:>4.0f}m')

print()
print('  REFERÊNCIA M1 (Fluxo 1000, 5 barras):')
print('    590 trades | 4.76/dia | R$21.650 | WR 44.1% | PtsW 6.5 | PtsL 4.4 | RR 1.46 | PF 1.15 | 3/6')
