"""
Simulação S/R WDO M1 com ZONE ENGINE V2 (zonas fortes, alvos distantes).
Config: Cluster 5 pts, mínimo 3 dias, peso mínimo 2.0
Entrada: Zona + fluxo 5 barras >= 800
Saída: Stop técnico (zona + 3 pts) + Alvo (próxima zona forte) + Continuação
Período: Jul-Dez/2023, manhã 9-12.
"""
import sys, numpy as np, pandas as pd
from datetime import date
from collections import defaultdict, deque
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.zone_engine_m1_v2 import ZoneEngineM1V2

df_m1 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m1/WDO_2023_M1.parquet')
df_m1['_date'] = pd.to_datetime(df_m1['date']).dt.date
MEDIANA_VOL_M1 = df_m1[df_m1['volume'] > 0]['volume'].median()
print(f"Mediana volume M1: {MEDIANA_VOL_M1:.0f}")

start_date = date(2023, 7, 3)
end_date = date(2023, 12, 28)
BAR_MAX = 180
VOL_T = 2.0
LOOKBACK = 5
FLUXO_ENTRY = 800
STOP_MARGIN = 3.0
FLUXO_CONT = 1000


def run_sim_v2(df, start_date, end_date, cluster_pts, min_days, min_weight):
    """Simulação com Zone Engine V2."""
    all_dates = sorted(df['_date'].unique())
    pre_dates = [d for d in all_dates if d < start_date][-20:]
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    engine = ZoneEngineM1V2(lookback_days=20, cluster_pts=cluster_pts, 
                            min_days=min_days, min_weight=min_weight)
    
    for d in pre_dates:
        day_df = df[df['_date'] == d].sort_values('bar_number')
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta'], 'bar_number': r['bar_number']} 
                    for _, r in day_df.iterrows()]
        engine.on_new_day(day_bars, day_date=d)
    
    trades = []
    trades_por_mes = defaultdict(list)
    
    for day_idx, current_date in enumerate(analysis_dates):
        day_df = df[(df['_date'] == current_date)].sort_values('bar_number')
        manha_df = day_df[day_df['bar_number'] <= BAR_MAX]
        if len(day_df) == 0: continue
        
        if day_idx > 0:
            prev_date = analysis_dates[day_idx - 1]
            prev_df = df[df['_date'] == prev_date].sort_values('bar_number')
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
                
                # Acumular fluxo
                if pos['direction'] == 'long':
                    trade_cum_delta += delta
                else:
                    trade_cum_delta += (-delta)
                
                # STOP TÉCNICO
                if pos['direction'] == 'long':
                    if bar['close'] < pos['entry_zone'] - STOP_MARGIN and bar['close'] < bar['open'] and bar_body >= 1.5:
                        pts = bar['close'] - pos['entry_price']
                        trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'stop'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True
                elif pos['direction'] == 'short':
                    if bar['close'] > pos['entry_zone'] + STOP_MARGIN and bar['close'] > bar['open'] and bar_body >= 1.5:
                        pts = pos['entry_price'] - bar['close']
                        trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'stop'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True
                
                if not closed:
                    # ALVO 1
                    if not pos.get('passou_z1', False) and pos['target1'] > 0:
                        chegou = (pos['direction'] == 'long' and bar['high'] >= pos['target1']) or \
                                 (pos['direction'] == 'short' and bar['low'] <= pos['target1'])
                        if chegou:
                            if pos['target2'] > 0 and trade_cum_delta >= FLUXO_CONT:
                                pos['passou_z1'] = True
                                pos['entry_zone'] = pos['target1']
                            else:
                                pts = (pos['target1'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['target1'])
                                trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'alvo1'})
                                trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                                position = None; closed = True
                
                if not closed:
                    # ALVO 2
                    if pos.get('passou_z1', False) and pos['target2'] > 0:
                        chegou = (pos['direction'] == 'long' and bar['high'] >= pos['target2']) or \
                                 (pos['direction'] == 'short' and bar['low'] <= pos['target2'])
                        if chegou:
                            pts = (pos['target2'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['target2'])
                            trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'alvo2'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                            position = None; closed = True
                
                if not closed:
                    # STOP MAX
                    if (pos['direction'] == 'long' and (pos['entry_price'] - bar['low']) > 15) or \
                       (pos['direction'] == 'short' and (bar['high'] - pos['entry_price']) > 15):
                        trades.append({'date': current_date, 'pnl': -1500, 'pts': -15, 'duration': bar_num - entry_bar, 'exit': 'stop_max'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(-1500)
                        position = None; closed = True
                
                continue
            
            # ENTRADA
            if trades_hoje >= 10 or bar_num <= cooldown_until: continue
            if proximity not in ('na_zona_suporte', 'na_zona_resistencia'): continue
            if closest_zone is None or closest_zone['weight'] < 2.0: continue
            volume_rel = volume / MEDIANA_VOL_M1 if MEDIANA_VOL_M1 > 0 else 0
            if volume_rel > VOL_T: continue
            if len(delta_buffer) < LOOKBACK: continue
            
            recent_deltas = list(delta_buffer)[-LOOKBACK:]
            fluxo_recente = sum(recent_deltas)
            
            if proximity == 'na_zona_suporte' and fluxo_recente >= FLUXO_ENTRY:
                resistances = sorted([z for z in zones if z['type'] == 'resistance' and z['price'] > current_price + 3], key=lambda z: z['price'])
                target1 = resistances[0]['price'] if len(resistances) >= 1 else current_price + 10
                target2 = resistances[1]['price'] if len(resistances) >= 2 else 0
                dist_alvo = target1 - current_price
                dist_stop = current_price - closest_zone['price'] + STOP_MARGIN
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                position = {'direction': 'long', 'entry_price': current_price, 'entry_zone': closest_zone['price'],
                           'target1': target1, 'target2': target2, 'passou_z1': False}
                entry_bar = bar_num; trades_hoje += 1; cooldown_until = bar_num + 2
                trade_cum_delta = 0
                
            elif proximity == 'na_zona_resistencia' and fluxo_recente <= -FLUXO_ENTRY:
                supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 3], key=lambda z: z['price'], reverse=True)
                target1 = supports[0]['price'] if len(supports) >= 1 else current_price - 10
                target2 = supports[1]['price'] if len(supports) >= 2 else 0
                dist_alvo = current_price - target1
                dist_stop = closest_zone['price'] - current_price + STOP_MARGIN
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                position = {'direction': 'short', 'entry_price': current_price, 'entry_zone': closest_zone['price'],
                           'target1': target1, 'target2': target2, 'passou_z1': False}
                entry_bar = bar_num; trades_hoje += 1; cooldown_until = bar_num + 2
                trade_cum_delta = 0
        
        if position:
            last = manha_df.iloc[-1]
            pts = (last['close'] - position['entry_price']) if position['direction'] == 'long' else (position['entry_price'] - last['close'])
            trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': last['bar_number'] - entry_bar, 'exit': 'fim_dia'})
            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
            position = None
    
    return trades, trades_por_mes, len(analysis_dates)


# ===== TESTAR AS 3 CONFIGS IDEAIS =====
configs_test = [
    (5, 3, 2.0, "Cluster 5, 3 dias, peso 2.0"),
    (6, 2, 2.0, "Cluster 6, 2 dias, peso 2.0"),
    (6, 3, 2.0, "Cluster 6, 3 dias, peso 2.0"),
]

print()
print("=" * 110)
print("  SIMULAÇÃO COM ZONE ENGINE V2 — Jul-Dez/2023, manhã 9-12")
print("  Entrada: Zona forte + fluxo 5 barras >= 800 | Stop técnico 3 pts | Alvo = próxima zona forte")
print("=" * 110)
print()
print(f"  {'Config':<30} | {'Trades':>6} | {'T/dia':>5} | {'PnL':>10} | {'WR':>5} | {'PtsW':>5} | {'PtsL':>5} | {'RR':>4} | {'PF':>4} | {'M+':>3} | {'Dur':>4}")
print(f"  {'-'*30}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*4}-+-{'-'*4}-+-{'-'*3}-+-{'-'*4}")

for cluster, min_d, min_w, label in configs_test:
    trades, trades_mes, dias = run_sim_v2(df_m1, start_date, end_date, cluster, min_d, min_w)
    if not trades or len(trades) < 10:
        print(f"  {label:<30} | {'<10 trades':>6}")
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
    meses_pos = sum(1 for m in meses if sum(trades_mes.get(m, [])) > 0)
    
    emoji = '✅' if pnl > 0 else '❌'
    print(f"  {emoji}{label:<29} | {len(trades):>6} | {len(trades)/dias:>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {pts_w:>5.1f} | {pts_l:>5.1f} | {rr:>4.2f} | {pf:>4.2f} | {meses_pos}/6 | {avg_dur:>3.0f}m")

# Detalhe da melhor
print()
best_cluster, best_days, best_weight = 5, 3, 2.0
trades, trades_mes, dias = run_sim_v2(df_m1, start_date, end_date, best_cluster, best_days, best_weight)
if trades:
    print(f"  DETALHE (Cluster 5, 3 dias):")
    for exit_type in ['alvo1', 'alvo2', 'stop', 'stop_max', 'fim_dia']:
        subset = [t for t in trades if t['exit'] == exit_type]
        if not subset: continue
        pnl_m = np.mean([t['pnl'] for t in subset])
        pts_m = np.mean([t['pts'] for t in subset])
        dur_m = np.mean([t['duration'] for t in subset])
        print(f"    {exit_type:<12}: {len(subset):>4} ({len(subset)/len(trades)*100:.1f}%) | Pts: {pts_m:>+6.1f} | R$ {pnl_m:>+7,.0f} | Dur: {dur_m:.0f} min")
    
    print()
    print(f"  MÊS A MÊS:")
    for mes in ['2023-07', '2023-08', '2023-09', '2023-10', '2023-11', '2023-12']:
        pnl_mes = sum(trades_mes.get(mes, []))
        n_trades = len(trades_mes.get(mes, []))
        print(f"    {mes}: R$ {pnl_mes:>8,.0f} ({n_trades} trades)")
