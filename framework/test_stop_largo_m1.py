"""
Simulação S/R WDO M1 com STOP LARGO (8 pts) + saída inteligente.

CONCEITO:
- Stop máximo: 8 pontos (proteção catástrofe)
- Saída antecipada quando o trade PERDE O SENTIDO:
  1. Rompimento técnico: zona rompeu com corpo >= 1.5 pts
  2. Contraparte: 3 barras consecutivas com volume alto + range pequeno + contra
  3. Fluxo inverteu: fluxo acumulado do trade caiu do pico mais de 2000

O trade tem ESPAÇO para respirar no balanço dos HFTs.

Período: Jul-Dez/2023, manhã 9-12.
"""
import sys, numpy as np, pandas as pd
from datetime import date
from collections import defaultdict, deque
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.zone_engine_m1 import ZoneEngineM1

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


def run_sim_stop_largo(df, start_date, end_date, stop_max_pts, 
                       use_rompimento, rompimento_margem,
                       use_contraparte, contraparte_bars,
                       use_fluxo_inv, fluxo_inv_threshold,
                       allow_continuation, fluxo_cont_min):
    """Stop largo com saídas inteligentes."""
    all_dates = sorted(df['_date'].unique())
    pre_dates = [d for d in all_dates if d < start_date][-20:]
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    engine = ZoneEngineM1(lookback_days=20)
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
        trade_peak_delta = 0
        absorcao_counter = 0
        
        for _, bar in manha_df.iterrows():
            bar_num = bar['bar_number']
            if bar_num < 2: continue
            
            current_price = bar['close']
            delta = bar.get('delta', 0)
            volume = bar.get('volume', 0)
            bar_body = abs(bar['close'] - bar['open'])
            bar_range = bar['high'] - bar['low']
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
                if trade_cum_delta > trade_peak_delta:
                    trade_peak_delta = trade_cum_delta
                
                # Contraparte (absorção contra)
                vol_alto = volume >= MEDIANA_VOL_M1 * 1.5
                range_pequeno = bar_range <= 2.0
                contra = (pos['direction'] == 'long' and bar['close'] <= bar['open']) or \
                         (pos['direction'] == 'short' and bar['close'] >= bar['open'])
                if vol_alto and range_pequeno and contra:
                    absorcao_counter += 1
                else:
                    absorcao_counter = max(0, absorcao_counter - 1)
                
                # === SAÍDAS (em ordem de prioridade) ===
                
                # 1. STOP MÁXIMO (catástrofe)
                if pos['direction'] == 'long' and (pos['entry_price'] - bar['low']) >= stop_max_pts:
                    pts = -stop_max_pts
                    trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'stop_max'})
                    trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                    position = None; closed = True; absorcao_counter = 0
                elif pos['direction'] == 'short' and (bar['high'] - pos['entry_price']) >= stop_max_pts:
                    pts = -stop_max_pts
                    trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'stop_max'})
                    trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                    position = None; closed = True; absorcao_counter = 0
                
                # 2. ROMPIMENTO TÉCNICO (zona rompeu com corpo)
                if not closed and use_rompimento:
                    if pos['direction'] == 'long':
                        if bar['close'] < pos['entry_zone'] - rompimento_margem and bar['close'] < bar['open'] and bar_body >= 1.5:
                            pts = bar['close'] - pos['entry_price']
                            trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'rompimento'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                            position = None; closed = True; absorcao_counter = 0
                    elif pos['direction'] == 'short':
                        if bar['close'] > pos['entry_zone'] + rompimento_margem and bar['close'] > bar['open'] and bar_body >= 1.5:
                            pts = pos['entry_price'] - bar['close']
                            trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'rompimento'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                            position = None; closed = True; absorcao_counter = 0
                
                # 3. CONTRAPARTE (absorção consecutiva)
                if not closed and use_contraparte and absorcao_counter >= contraparte_bars:
                    pts = (bar['close'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - bar['close'])
                    trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'contraparte'})
                    trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                    position = None; closed = True; absorcao_counter = 0
                
                # 4. FLUXO INVERTEU (momentum perdido)
                if not closed and use_fluxo_inv:
                    fluxo_dd = trade_peak_delta - trade_cum_delta
                    if fluxo_dd >= fluxo_inv_threshold:
                        pts = (bar['close'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - bar['close'])
                        trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'fluxo_inv'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True; absorcao_counter = 0
                
                # 5. ALVO 1 (ou continuação)
                if not closed:
                    if not pos.get('passou_z1', False) and pos['target1'] > 0:
                        chegou = (pos['direction'] == 'long' and bar['high'] >= pos['target1']) or \
                                 (pos['direction'] == 'short' and bar['low'] <= pos['target1'])
                        if chegou:
                            if allow_continuation and pos['target2'] > 0 and trade_cum_delta >= fluxo_cont_min:
                                pos['passou_z1'] = True
                                pos['entry_zone'] = pos['target1']  # Mover stop
                            else:
                                pts = (pos['target1'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['target1'])
                                trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'alvo1'})
                                trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                                position = None; closed = True; absorcao_counter = 0
                
                # 6. ALVO 2
                if not closed and pos.get('passou_z1', False) and pos['target2'] > 0:
                    chegou = (pos['direction'] == 'long' and bar['high'] >= pos['target2']) or \
                             (pos['direction'] == 'short' and bar['low'] <= pos['target2'])
                    if chegou:
                        pts = (pos['target2'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['target2'])
                        trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'alvo2'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True; absorcao_counter = 0
                
                continue
            
            # ENTRADA
            if trades_hoje >= 10 or bar_num <= cooldown_until: continue
            if proximity not in ('na_zona_suporte', 'na_zona_resistencia'): continue
            if closest_zone is None or closest_zone['weight'] < 1.5: continue
            volume_rel = volume / MEDIANA_VOL_M1 if MEDIANA_VOL_M1 > 0 else 0
            if volume_rel > VOL_T: continue
            if len(delta_buffer) < LOOKBACK: continue
            
            recent_deltas = list(delta_buffer)[-LOOKBACK:]
            fluxo_recente = sum(recent_deltas)
            
            if proximity == 'na_zona_suporte' and fluxo_recente >= FLUXO_ENTRY:
                resistances = sorted([z for z in zones if z['type'] == 'resistance' and z['price'] > current_price + 2], key=lambda z: z['price'])
                target1 = resistances[0]['price'] if len(resistances) >= 1 else current_price + 8
                target2 = resistances[1]['price'] if len(resistances) >= 2 else 0
                dist_alvo = target1 - current_price
                dist_stop = stop_max_pts
                if dist_alvo / dist_stop < 0.5: continue  # RR mínimo 0.5 com stop largo
                position = {'direction': 'long', 'entry_price': current_price, 'entry_zone': closest_zone['price'],
                           'target1': target1, 'target2': target2, 'passou_z1': False}
                entry_bar = bar_num; trades_hoje += 1; cooldown_until = bar_num + 2
                trade_cum_delta = 0; trade_peak_delta = 0; absorcao_counter = 0
                
            elif proximity == 'na_zona_resistencia' and fluxo_recente <= -FLUXO_ENTRY:
                supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 2], key=lambda z: z['price'], reverse=True)
                target1 = supports[0]['price'] if len(supports) >= 1 else current_price - 8
                target2 = supports[1]['price'] if len(supports) >= 2 else 0
                dist_alvo = current_price - target1
                dist_stop = stop_max_pts
                if dist_alvo / dist_stop < 0.5: continue
                position = {'direction': 'short', 'entry_price': current_price, 'entry_zone': closest_zone['price'],
                           'target1': target1, 'target2': target2, 'passou_z1': False}
                entry_bar = bar_num; trades_hoje += 1; cooldown_until = bar_num + 2
                trade_cum_delta = 0; trade_peak_delta = 0; absorcao_counter = 0
        
        if position:
            last = manha_df.iloc[-1]
            pts = (last['close'] - position['entry_price']) if position['direction'] == 'long' else (position['entry_price'] - last['close'])
            trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': last['bar_number'] - entry_bar, 'exit': 'fim_dia'})
            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
            position = None
    
    return trades, trades_por_mes, len(analysis_dates)


# ===== TESTAR CONFIGS =====
configs = [
    # (stop_max, rompimento, romp_marg, contraparte, cont_bars, fluxo_inv, fluxo_inv_th, continuacao, cont_fluxo, label)
    (8, True, 3.0, False, 0, False, 0, True, 1000, "8pts + romp 3.0 + cont"),
    (8, True, 4.0, False, 0, False, 0, True, 1000, "8pts + romp 4.0 + cont"),
    (8, True, 5.0, False, 0, False, 0, True, 1000, "8pts + romp 5.0 + cont"),
    (8, True, 3.0, True, 3, False, 0, True, 1000, "8pts + romp 3 + contrap + cont"),
    (8, True, 4.0, True, 3, False, 0, True, 1000, "8pts + romp 4 + contrap + cont"),
    (8, True, 3.0, False, 0, True, 3000, True, 1000, "8pts + romp 3 + fluxo 3k + cont"),
    (8, True, 4.0, False, 0, True, 3000, True, 1000, "8pts + romp 4 + fluxo 3k + cont"),
    (8, False, 0, False, 0, False, 0, True, 1000, "8pts SÓ + cont (sem saída antecip)"),
]

print()
print("=" * 120)
print("  TESTE STOP LARGO 8 PTS + SAÍDAS INTELIGENTES — Jul-Dez/2023, manhã 9-12")
print("=" * 120)
print()
print(f"  {'Config':<35} | {'Trades':>6} | {'T/dia':>5} | {'PnL':>10} | {'WR':>5} | {'PtsW':>5} | {'PtsL':>5} | {'RR':>4} | {'PF':>4} | {'M+':>3} | {'Dur':>4}")
print(f"  {'-'*35}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*4}-+-{'-'*4}-+-{'-'*3}-+-{'-'*4}")

for stop_max, use_romp, romp_m, use_cont, cont_b, use_fi, fi_th, cont, cont_f, label in configs:
    trades, trades_mes, dias = run_sim_stop_largo(df_m1, start_date, end_date, 
                                                   stop_max, use_romp, romp_m, use_cont, cont_b, use_fi, fi_th, cont, cont_f)
    if not trades or len(trades) < 20:
        print(f"  {label:<35} | {'<20':>6}")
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
    print(f"  {emoji}{label:<34} | {len(trades):>6} | {len(trades)/dias:>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {pts_w:>5.1f} | {pts_l:>5.1f} | {rr:>4.2f} | {pf:>4.2f} | {meses_pos}/6 | {avg_dur:>3.0f}m")

# Detalhe da melhor
print()
print("  DETALHE SAÍDAS (8pts + romp 4.0 + cont):")
trades, _, _ = run_sim_stop_largo(df_m1, start_date, end_date, 8, True, 4.0, False, 0, False, 0, True, 1000)
if trades:
    for exit_type in ['alvo1', 'alvo2', 'rompimento', 'contraparte', 'fluxo_inv', 'stop_max', 'fim_dia']:
        subset = [t for t in trades if t['exit'] == exit_type]
        if not subset: continue
        pnl_m = np.mean([t['pnl'] for t in subset])
        pts_m = np.mean([t['pts'] for t in subset])
        dur_m = np.mean([t['duration'] for t in subset])
        wr_s = len([t for t in subset if t['pnl'] > 0]) / len(subset) * 100
        print(f"    {exit_type:<14}: {len(subset):>4} ({len(subset)/len(trades)*100:.1f}%) | WR {wr_s:.0f}% | Pts: {pts_m:>+5.1f} | R$ {pnl_m:>+6,.0f} | Dur: {dur_m:.0f} min")
