"""
S/R PARCIAL OTIMIZADA — Melhorar entradas + stop mais curto
=============================================================
Testes:
A) Entrada mais seletiva: fluxo mais alto, zona mais forte, RR mais alto
B) Stop mais curto: 2 pts, 2.5 pts em vez de 3 pts
C) Combinações

Objetivo: subir WR para >55% e reduzir perda no stop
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
VOL_T = 2.0; LOOKBACK = 5; FLUXO_SAIDA_FINAL = 2500

all_dates = sorted(df_m1['_date'].unique())
pre_dates = [d for d in all_dates if d < start_date][-20:]
analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
dias = len(analysis_dates)

engine = ZoneEngineM1V2(lookback_days=20, cluster_pts=5, min_days=3, min_weight=2.0)
for d in pre_dates:
    day_df = df_m1[df_m1['_date'] == d].sort_values('bar_number')
    day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                 'volume': r['volume'], 'delta': r['delta'], 'bar_number': r['bar_number']} 
                for _, r in day_df.iterrows()]
    engine.on_new_day(day_bars, day_date=d)


def run_parcial(fluxo_entry, stop_margin, rr_min, zona_peso_min):
    """Roda a parcial com parâmetros variáveis."""
    # Reset engine state (re-use pre-loaded)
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
        pnl_parciais = 0; lotes = 0; fase = 0; stop_price = 0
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
            
            # GERENCIAMENTO (M2)
            if pos and is_m2_close:
                bar_m2 = m2_dict.get(bar_num_m2)
                if bar_m2 is None: continue
                m2_close = bar_m2['close']; m2_open = bar_m2['open']
                m2_high = bar_m2['high']; m2_low = bar_m2['low']
                m2_body = abs(m2_close - m2_open); m2_delta = bar_m2['delta']
                if pos['direction'] == 'long': trade_cum_delta += m2_delta
                else: trade_cum_delta += (-m2_delta)
                closed = False
                
                # STOP
                if pos['direction'] == 'long' and m2_low <= stop_price:
                    pts_stop = stop_price - pos['entry_price']
                    pnl_total = pnl_parciais + pts_stop * 10 * lotes
                    exit_l = 'stop_orig' if fase == 1 else ('be' if fase == 2 else 'stop_a1')
                    trades.append({'pnl': pnl_total, 'exit': exit_l, 'fase': fase})
                    trades_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                    pos = None; closed = True; fase = 0; pnl_parciais = 0
                elif pos['direction'] == 'short' and m2_high >= stop_price:
                    pts_stop = pos['entry_price'] - stop_price
                    pnl_total = pnl_parciais + pts_stop * 10 * lotes
                    exit_l = 'stop_orig' if fase == 1 else ('be' if fase == 2 else 'stop_a1')
                    trades.append({'pnl': pnl_total, 'exit': exit_l, 'fase': fase})
                    trades_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                    pos = None; closed = True; fase = 0; pnl_parciais = 0
                
                if not closed and fase == 1:
                    chegou = (pos['direction'] == 'long' and m2_high >= pos['targets'][0]) or \
                             (pos['direction'] == 'short' and m2_low <= pos['targets'][0])
                    if chegou:
                        pts_p = (pos['targets'][0] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['targets'][0])
                        pnl_parciais += pts_p * 10 * 5
                        lotes = 10; fase = 2
                        stop_price = pos['entry_price']  # BE
                
                if not closed and fase == 2 and len(pos['targets']) >= 2:
                    chegou = (pos['direction'] == 'long' and m2_high >= pos['targets'][1]) or \
                             (pos['direction'] == 'short' and m2_low <= pos['targets'][1])
                    if chegou:
                        pts_p = (pos['targets'][1] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['targets'][1])
                        pnl_parciais += pts_p * 10 * 5
                        lotes = 5; fase = 3
                        stop_price = pos['targets'][0] if pos['direction'] == 'long' else pos['targets'][0]
                
                if not closed and fase == 3:
                    saiu = False
                    if trade_cum_delta <= -FLUXO_SAIDA_FINAL:
                        pts_f = (m2_close - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - m2_close)
                        pnl_total = pnl_parciais + pts_f * 10 * 5
                        trades.append({'pnl': pnl_total, 'exit': 'fluxo', 'fase': 3})
                        trades_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                        pos = None; closed = True; fase = 0; pnl_parciais = 0; saiu = True
                    if not saiu and len(pos['targets']) >= 3:
                        chegou = (pos['direction'] == 'long' and m2_high >= pos['targets'][2]) or \
                                 (pos['direction'] == 'short' and m2_low <= pos['targets'][2])
                        if chegou:
                            pts_f = (pos['targets'][2] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['targets'][2])
                            pnl_total = pnl_parciais + pts_f * 10 * 5
                            trades.append({'pnl': pnl_total, 'exit': 'alvo3', 'fase': 3})
                            trades_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                            pos = None; closed = True; fase = 0; pnl_parciais = 0
                continue
            
            if pos: continue
            
            # ENTRADA
            if bar_num_m1 > ENTRY_MAX_M1 or trades_hoje >= 10 or bar_num_m1 <= cooldown: continue
            if proximity not in ('na_zona_suporte', 'na_zona_resistencia'): continue
            if closest_zone is None or closest_zone['weight'] < zona_peso_min: continue
            volume_rel = volume / MEDIANA_VOL_M1 if MEDIANA_VOL_M1 > 0 else 0
            if volume_rel > VOL_T: continue
            if len(delta_buffer) < LOOKBACK: continue
            recent_deltas = list(delta_buffer)[-LOOKBACK:]
            fluxo_recente = sum(recent_deltas)
            
            if proximity == 'na_zona_suporte' and fluxo_recente >= fluxo_entry:
                resistances = sorted([z for z in zones if z['type'] == 'resistance' and z['price'] > current_price + 3], key=lambda z: z['price'])
                targets = [r['price'] for r in resistances[:3]]
                if not targets: continue
                dist_alvo = targets[0] - current_price
                dist_stop = current_price - closest_zone['price'] + stop_margin
                if dist_stop <= 0 or dist_alvo / dist_stop < rr_min: continue
                pos = {'direction': 'long', 'entry_price': current_price, 'targets': targets}
                stop_price = closest_zone['price'] - stop_margin
                entry_bar = bar_num_m1; trades_hoje += 1; cooldown = bar_num_m1 + 3
                trade_cum_delta = 0; pnl_parciais = 0; lotes = 15; fase = 1
            elif proximity == 'na_zona_resistencia' and fluxo_recente <= -fluxo_entry:
                supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 3], key=lambda z: z['price'], reverse=True)
                targets = [s['price'] for s in supports[:3]]
                if not targets: continue
                dist_alvo = current_price - targets[0]
                dist_stop = closest_zone['price'] - current_price + stop_margin
                if dist_stop <= 0 or dist_alvo / dist_stop < rr_min: continue
                pos = {'direction': 'short', 'entry_price': current_price, 'targets': targets}
                stop_price = closest_zone['price'] + stop_margin
                entry_bar = bar_num_m1; trades_hoje += 1; cooldown = bar_num_m1 + 3
                trade_cum_delta = 0; pnl_parciais = 0; lotes = 15; fase = 1
        
        if pos:
            last = day_m1.iloc[-1]
            pts = (last['close'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - last['close'])
            pnl_total = pnl_parciais + pts * 10 * lotes
            trades.append({'pnl': pnl_total, 'exit': 'fim', 'fase': fase})
            trades_mes[current_date.strftime('%Y-%m')].append(pnl_total)
            pos = None; fase = 0; pnl_parciais = 0
    
    return trades, trades_mes


# ===== GRID DE CONFIGS =====
configs = [
    # (fluxo, stop_margin, rr_min, zona_peso_min, label)
    (1000, 3.0, 1.0, 2.0, "Base (atual)"),
    (1000, 2.0, 1.0, 2.0, "Stop 2.0"),
    (1000, 2.5, 1.0, 2.0, "Stop 2.5"),
    (1000, 1.5, 1.0, 2.0, "Stop 1.5"),
    (1200, 2.0, 1.0, 2.0, "Fluxo 1200 + Stop 2.0"),
    (1500, 2.0, 1.0, 2.0, "Fluxo 1500 + Stop 2.0"),
    (1200, 2.5, 1.0, 2.0, "Fluxo 1200 + Stop 2.5"),
    (1500, 2.5, 1.0, 2.0, "Fluxo 1500 + Stop 2.5"),
    (1000, 2.0, 1.5, 2.0, "Stop 2.0 + RR 1.5"),
    (1200, 2.0, 1.5, 2.0, "Fluxo 1200 + Stop 2.0 + RR 1.5"),
    (1000, 2.0, 1.0, 3.0, "Stop 2.0 + Zona forte 3.0"),
    (1200, 2.0, 1.0, 3.0, "Fluxo 1200 + Stop 2.0 + Zona 3.0"),
]

print('=' * 110)
print('  S/R PARCIAL OTIMIZADA — Melhorar entrada + Stop mais curto')
print('  15 minis (5+5+5) | Breakeven progressivo | Jul-Dez/2023')
print('=' * 110)
print()
print(f'  {"Config":<35} | {"Trades":>6} | {"T/dia":>5} | {"PnL":>10} | {"WR":>5} | {"Stop%":>5} | {"G med":>7} | {"P med":>7}')
print(f'  {"-"*35}-+-{"-"*6}-+-{"-"*5}-+-{"-"*10}-+-{"-"*5}-+-{"-"*5}-+-{"-"*7}-+-{"-"*7}')

for fluxo, stop_m, rr, zona_p, label in configs:
    trades, trades_mes = run_parcial(fluxo, stop_m, rr, zona_p)
    if not trades or len(trades) < 10:
        print(f'  {label:<35} | {"<10":>6}')
        continue
    pnl = sum(t['pnl'] for t in trades)
    wins = [t for t in trades if t['pnl'] > 0]
    losses = [t for t in trades if t['pnl'] <= 0]
    wr = len(wins)/len(trades)*100
    stop_orig = [t for t in trades if t['exit'] == 'stop_orig']
    stop_pct = len(stop_orig)/len(trades)*100
    avg_w = np.mean([t['pnl'] for t in wins]) if wins else 0
    avg_l = np.mean([abs(t['pnl']) for t in losses]) if losses else 0
    emoji = '✅' if pnl > 0 else '❌'
    print(f'  {emoji}{label:<34} | {len(trades):>6} | {len(trades)/dias:>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {stop_pct:>4.1f}% | R${avg_w:>5,.0f} | R${avg_l:>5,.0f}')
