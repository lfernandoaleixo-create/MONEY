"""
Instância SUPORTE/RESISTÊNCIA/PARCIAL — WDO
=============================================
Base: Instância Suporte/Resistência (Híbrida M1/M2)
Diferença: 15 minis com realizações parciais (5+5+5)

Lógica:
- Entrada: 15 minis (idêntica à S/R original)
- Alvo 1: Realiza 5 minis (fica com 10)
- Alvo 2: Realiza mais 5 minis (fica com 5)
- Últimos 5: Gerencia até sinal forte (fluxo inverteu consistentemente)
- Stop: Idêntico (técnico, zona + 3 pts) — estopa o que restar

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
VOL_T = 2.0; LOOKBACK = 5; STOP_MARGIN = 3.0; FLUXO_ENTRY = 1000; FLUXO_CONT = 1000

# Para a saída dos últimos 5 minis: fluxo acumulado inverteu forte
FLUXO_SAIDA_FINAL = 2000  # delta acumulado contra >= 2000 para sair os últimos 5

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

# ===== SIMULAÇÃO PARCIAL =====
trades_parcial = []
trades_original = []
trades_parcial_mes = defaultdict(list)
trades_original_mes = defaultdict(list)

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
    
    # Estado para PARCIAL
    pos_p = None; trades_hoje_p = 0; cooldown_p = 0; entry_bar_p = 0
    delta_buffer_p = deque(maxlen=10); trade_cum_delta_p = 0
    pnl_parciais_p = 0  # Lucro acumulado das parciais já realizadas
    lotes_restantes_p = 0
    fase_p = 0  # 0=sem posição, 1=15 minis, 2=10 minis (após parcial 1), 3=5 minis (após parcial 2)
    
    # Estado para ORIGINAL (referência)
    pos_o = None; trades_hoje_o = 0; cooldown_o = 0; entry_bar_o = 0
    delta_buffer_o = deque(maxlen=10); trade_cum_delta_o = 0
    
    m2_dict = {r['bar_number']: r for _, r in day_m2.iterrows()}
    
    for _, bar_m1 in day_m1.iterrows():
        bar_num_m1 = bar_m1['bar_number']
        if bar_num_m1 < 2: continue
        current_price = bar_m1['close']; delta = bar_m1.get('delta', 0)
        volume = bar_m1.get('volume', 0)
        delta_buffer_p.append(delta); delta_buffer_o.append(delta)
        bar_num_m2 = (bar_num_m1 - 1) // 2 + 1
        is_m2_close = (bar_num_m1 % 2 == 0)
        zones = engine.get_zones(current_price)
        proximity, closest_zone = engine.classify_proximity(current_price)
        
        # ============ GERENCIAMENTO PARCIAL (M2) ============
        if pos_p and is_m2_close:
            bar_m2 = m2_dict.get(bar_num_m2)
            if bar_m2 is None: continue
            m2_close = bar_m2['close']; m2_open = bar_m2['open']
            m2_high = bar_m2['high']; m2_low = bar_m2['low']
            m2_body = abs(m2_close - m2_open); m2_delta = bar_m2['delta']
            if pos_p['direction'] == 'long': trade_cum_delta_p += m2_delta
            else: trade_cum_delta_p += (-m2_delta)
            closed = False
            
            # STOP TÉCNICO (estopa tudo que restar)
            if pos_p['direction'] == 'long':
                if m2_close < pos_p['entry_zone'] - STOP_MARGIN and m2_close < m2_open and m2_body >= 1.5:
                    pts = m2_close - pos_p['entry_price']
                    pnl_stop = pts * 10 * lotes_restantes_p  # R$ por lote restante
                    pnl_total = pnl_parciais_p + pnl_stop
                    trades_parcial.append({'pnl': pnl_total, 'pts_final': pts, 'exit': 'stop', 'duration': bar_num_m1 - entry_bar_p, 'fase': fase_p})
                    trades_parcial_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                    pos_p = None; closed = True; fase_p = 0; pnl_parciais_p = 0
            elif pos_p['direction'] == 'short':
                if m2_close > pos_p['entry_zone'] + STOP_MARGIN and m2_close > m2_open and m2_body >= 1.5:
                    pts = pos_p['entry_price'] - m2_close
                    pnl_stop = pts * 10 * lotes_restantes_p
                    pnl_total = pnl_parciais_p + pnl_stop
                    trades_parcial.append({'pnl': pnl_total, 'pts_final': pts, 'exit': 'stop', 'duration': bar_num_m1 - entry_bar_p, 'fase': fase_p})
                    trades_parcial_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                    pos_p = None; closed = True; fase_p = 0; pnl_parciais_p = 0
            
            if not closed and fase_p == 1:
                # ALVO 1: Realiza 5 minis
                chegou = (pos_p['direction'] == 'long' and m2_high >= pos_p['targets'][0]) or \
                         (pos_p['direction'] == 'short' and m2_low <= pos_p['targets'][0])
                if chegou:
                    pts_parcial = (pos_p['targets'][0] - pos_p['entry_price']) if pos_p['direction'] == 'long' else (pos_p['entry_price'] - pos_p['targets'][0])
                    pnl_parciais_p += pts_parcial * 10 * 5  # 5 minis × R$10/pt
                    lotes_restantes_p = 10
                    fase_p = 2
                    pos_p['entry_zone'] = pos_p['targets'][0]  # Move stop para zona 1
            
            if not closed and fase_p == 2:
                # ALVO 2: Realiza mais 5 minis
                if len(pos_p['targets']) >= 2:
                    chegou = (pos_p['direction'] == 'long' and m2_high >= pos_p['targets'][1]) or \
                             (pos_p['direction'] == 'short' and m2_low <= pos_p['targets'][1])
                    if chegou:
                        pts_parcial = (pos_p['targets'][1] - pos_p['entry_price']) if pos_p['direction'] == 'long' else (pos_p['entry_price'] - pos_p['targets'][1])
                        pnl_parciais_p += pts_parcial * 10 * 5  # 5 minis × R$10/pt
                        lotes_restantes_p = 5
                        fase_p = 3
                        pos_p['entry_zone'] = pos_p['targets'][1]  # Move stop para zona 2
            
            if not closed and fase_p == 3:
                # ÚLTIMOS 5: Sai quando fluxo inverte forte OU alvo 3
                # Sinal forte: fluxo acumulado contra >= FLUXO_SAIDA_FINAL
                if trade_cum_delta_p <= -FLUXO_SAIDA_FINAL:  # Fluxo inverteu
                    pts_final = (m2_close - pos_p['entry_price']) if pos_p['direction'] == 'long' else (pos_p['entry_price'] - m2_close)
                    pnl_final = pts_final * 10 * 5
                    pnl_total = pnl_parciais_p + pnl_final
                    trades_parcial.append({'pnl': pnl_total, 'pts_final': pts_final, 'exit': 'fluxo_final', 'duration': bar_num_m1 - entry_bar_p, 'fase': 3})
                    trades_parcial_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                    pos_p = None; closed = True; fase_p = 0; pnl_parciais_p = 0
                # Ou alvo 3 se existir
                elif len(pos_p['targets']) >= 3:
                    chegou = (pos_p['direction'] == 'long' and m2_high >= pos_p['targets'][2]) or \
                             (pos_p['direction'] == 'short' and m2_low <= pos_p['targets'][2])
                    if chegou:
                        pts_final = (pos_p['targets'][2] - pos_p['entry_price']) if pos_p['direction'] == 'long' else (pos_p['entry_price'] - pos_p['targets'][2])
                        pnl_final = pts_final * 10 * 5
                        pnl_total = pnl_parciais_p + pnl_final
                        trades_parcial.append({'pnl': pnl_total, 'pts_final': pts_final, 'exit': 'alvo3', 'duration': bar_num_m1 - entry_bar_p, 'fase': 3})
                        trades_parcial_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                        pos_p = None; closed = True; fase_p = 0; pnl_parciais_p = 0
            
            if not closed:
                # STOP MAX
                if (pos_p['direction'] == 'long' and (pos_p['entry_price'] - m2_low) > 15) or \
                   (pos_p['direction'] == 'short' and (m2_high - pos_p['entry_price']) > 15):
                    pnl_stop = -15 * 10 * lotes_restantes_p
                    pnl_total = pnl_parciais_p + pnl_stop
                    trades_parcial.append({'pnl': pnl_total, 'pts_final': -15, 'exit': 'stop_max', 'duration': bar_num_m1 - entry_bar_p, 'fase': fase_p})
                    trades_parcial_mes[current_date.strftime('%Y-%m')].append(pnl_total)
                    pos_p = None; closed = True; fase_p = 0; pnl_parciais_p = 0
        
        # ============ GERENCIAMENTO ORIGINAL (M2) — referência ============
        if pos_o and is_m2_close:
            bar_m2 = m2_dict.get(bar_num_m2)
            if bar_m2 is None: continue
            m2_close = bar_m2['close']; m2_open = bar_m2['open']
            m2_high = bar_m2['high']; m2_low = bar_m2['low']
            m2_body = abs(m2_close - m2_open); m2_delta = bar_m2['delta']
            if pos_o['direction'] == 'long': trade_cum_delta_o += m2_delta
            else: trade_cum_delta_o += (-m2_delta)
            closed_o = False
            if pos_o['direction'] == 'long':
                if m2_close < pos_o['entry_zone'] - STOP_MARGIN and m2_close < m2_open and m2_body >= 1.5:
                    pts = m2_close - pos_o['entry_price']
                    trades_original.append({'pnl': pts*100, 'exit': 'stop'})
                    trades_original_mes[current_date.strftime('%Y-%m')].append(pts*100)
                    pos_o = None; closed_o = True
            elif pos_o['direction'] == 'short':
                if m2_close > pos_o['entry_zone'] + STOP_MARGIN and m2_close > m2_open and m2_body >= 1.5:
                    pts = pos_o['entry_price'] - m2_close
                    trades_original.append({'pnl': pts*100, 'exit': 'stop'})
                    trades_original_mes[current_date.strftime('%Y-%m')].append(pts*100)
                    pos_o = None; closed_o = True
            if not closed_o:
                if not pos_o.get('passou_z1') and pos_o['targets']:
                    chegou = (pos_o['direction'] == 'long' and m2_high >= pos_o['targets'][0]) or \
                             (pos_o['direction'] == 'short' and m2_low <= pos_o['targets'][0])
                    if chegou:
                        if len(pos_o['targets']) >= 2 and trade_cum_delta_o >= FLUXO_CONT:
                            pos_o['passou_z1'] = True; pos_o['entry_zone'] = pos_o['targets'][0]
                        else:
                            pts = (pos_o['targets'][0] - pos_o['entry_price']) if pos_o['direction'] == 'long' else (pos_o['entry_price'] - pos_o['targets'][0])
                            trades_original.append({'pnl': pts*100, 'exit': 'alvo1'})
                            trades_original_mes[current_date.strftime('%Y-%m')].append(pts*100)
                            pos_o = None; closed_o = True
            if not closed_o and pos_o and pos_o.get('passou_z1') and len(pos_o['targets']) >= 2:
                chegou = (pos_o['direction'] == 'long' and m2_high >= pos_o['targets'][1]) or \
                         (pos_o['direction'] == 'short' and m2_low <= pos_o['targets'][1])
                if chegou:
                    pts = (pos_o['targets'][1] - pos_o['entry_price']) if pos_o['direction'] == 'long' else (pos_o['entry_price'] - pos_o['targets'][1])
                    trades_original.append({'pnl': pts*100, 'exit': 'alvo2'})
                    trades_original_mes[current_date.strftime('%Y-%m')].append(pts*100)
                    pos_o = None; closed_o = True
        
        if pos_p: continue
        if pos_o: pass  # Original pode ter posição independente
        
        # ============ ENTRADA (M1) — idêntica para ambas ============
        if bar_num_m1 > ENTRY_MAX_M1: continue
        if proximity not in ('na_zona_suporte', 'na_zona_resistencia'): continue
        if closest_zone is None or closest_zone['weight'] < 2.0: continue
        volume_rel = volume / MEDIANA_VOL_M1 if MEDIANA_VOL_M1 > 0 else 0
        if volume_rel > VOL_T: continue
        if len(delta_buffer_p) < LOOKBACK: continue
        recent_deltas = list(delta_buffer_p)[-LOOKBACK:]
        fluxo_recente = sum(recent_deltas)
        
        can_enter_p = (trades_hoje_p < 10 and bar_num_m1 > cooldown_p and pos_p is None)
        can_enter_o = (trades_hoje_o < 10 and bar_num_m1 > cooldown_o and pos_o is None)
        
        if proximity == 'na_zona_suporte' and fluxo_recente >= FLUXO_ENTRY:
            resistances = sorted([z for z in zones if z['type'] == 'resistance' and z['price'] > current_price + 3], key=lambda z: z['price'])
            targets = [r['price'] for r in resistances[:3]]
            if not targets: targets = [current_price + 10]
            dist_alvo = targets[0] - current_price
            dist_stop = current_price - closest_zone['price'] + STOP_MARGIN
            if dist_stop <= 0 or dist_alvo / dist_stop < 1.0: continue
            
            if can_enter_p:
                pos_p = {'direction': 'long', 'entry_price': current_price, 'entry_zone': closest_zone['price'], 'targets': targets}
                entry_bar_p = bar_num_m1; trades_hoje_p += 1; cooldown_p = bar_num_m1 + 3
                trade_cum_delta_p = 0; pnl_parciais_p = 0; lotes_restantes_p = 15; fase_p = 1
            if can_enter_o:
                pos_o = {'direction': 'long', 'entry_price': current_price, 'entry_zone': closest_zone['price'], 'targets': targets, 'passou_z1': False}
                entry_bar_o = bar_num_m1; trades_hoje_o += 1; cooldown_o = bar_num_m1 + 3; trade_cum_delta_o = 0
                
        elif proximity == 'na_zona_resistencia' and fluxo_recente <= -FLUXO_ENTRY:
            supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 3], key=lambda z: z['price'], reverse=True)
            targets = [s['price'] for s in supports[:3]]
            if not targets: targets = [current_price - 10]
            dist_alvo = current_price - targets[0]
            dist_stop = closest_zone['price'] - current_price + STOP_MARGIN
            if dist_stop <= 0 or dist_alvo / dist_stop < 1.0: continue
            
            if can_enter_p:
                pos_p = {'direction': 'short', 'entry_price': current_price, 'entry_zone': closest_zone['price'], 'targets': targets}
                entry_bar_p = bar_num_m1; trades_hoje_p += 1; cooldown_p = bar_num_m1 + 3
                trade_cum_delta_p = 0; pnl_parciais_p = 0; lotes_restantes_p = 15; fase_p = 1
            if can_enter_o:
                pos_o = {'direction': 'short', 'entry_price': current_price, 'entry_zone': closest_zone['price'], 'targets': targets, 'passou_z1': False}
                entry_bar_o = bar_num_m1; trades_hoje_o += 1; cooldown_o = bar_num_m1 + 3; trade_cum_delta_o = 0
    
    # Fim do dia — fecha posições abertas
    if pos_p:
        last = day_m1.iloc[-1]
        pts = (last['close'] - pos_p['entry_price']) if pos_p['direction'] == 'long' else (pos_p['entry_price'] - last['close'])
        pnl_final = pts * 10 * lotes_restantes_p
        pnl_total = pnl_parciais_p + pnl_final
        trades_parcial.append({'pnl': pnl_total, 'pts_final': pts, 'exit': 'limite_16h', 'duration': last['bar_number'] - entry_bar_p, 'fase': fase_p})
        trades_parcial_mes[current_date.strftime('%Y-%m')].append(pnl_total)
        pos_p = None; fase_p = 0; pnl_parciais_p = 0
    if pos_o:
        last = day_m1.iloc[-1]
        pts = (last['close'] - pos_o['entry_price']) if pos_o['direction'] == 'long' else (pos_o['entry_price'] - last['close'])
        trades_original.append({'pnl': pts*100, 'exit': 'limite_16h'})
        trades_original_mes[current_date.strftime('%Y-%m')].append(pts*100)
        pos_o = None


# ===== RESULTADOS =====
print('=' * 80)
print('  SUPORTE/RESISTÊNCIA vs SUPORTE/RESISTÊNCIA/PARCIAL')
print('  Jul-Dez/2023, manhã 9-12, trades fluem até 16h')
print('=' * 80)
print()

# Original (10 minis)
pnl_o = sum(t['pnl'] for t in trades_original)
wins_o = [t for t in trades_original if t['pnl'] > 0]
wr_o = len(wins_o)/len(trades_original)*100 if trades_original else 0
print(f'  ORIGINAL (10 minis):')
print(f'    Trades: {len(trades_original)} | PnL: R$ {pnl_o:,.0f} | WR: {wr_o:.1f}%')
meses = ['2023-07', '2023-08', '2023-09', '2023-10', '2023-11', '2023-12']
for m in meses:
    print(f'      {m}: R$ {sum(trades_original_mes.get(m, [])):>+8,.0f}')

print()

# Parcial (15 minis)
pnl_p = sum(t['pnl'] for t in trades_parcial)
wins_p = [t for t in trades_parcial if t['pnl'] > 0]
wr_p = len(wins_p)/len(trades_parcial)*100 if trades_parcial else 0
avg_pnl_p = np.mean([t['pnl'] for t in trades_parcial]) if trades_parcial else 0
print(f'  PARCIAL (15 minis, 5+5+5):')
print(f'    Trades: {len(trades_parcial)} | PnL: R$ {pnl_p:,.0f} | WR: {wr_p:.1f}% | Média/trade: R$ {avg_pnl_p:,.0f}')
for m in meses:
    print(f'      {m}: R$ {sum(trades_parcial_mes.get(m, [])):>+8,.0f}')

print()
print(f'  SAÍDAS PARCIAL:')
for exit_type in ['stop', 'fluxo_final', 'alvo3', 'stop_max', 'limite_16h']:
    subset = [t for t in trades_parcial if t['exit'] == exit_type]
    if not subset: continue
    pnl_m = np.mean([t['pnl'] for t in subset])
    fase_m = np.mean([t['fase'] for t in subset])
    dur_m = np.mean([t['duration'] for t in subset])
    print(f'    {exit_type:<12}: {len(subset):>4} ({len(subset)/len(trades_parcial)*100:.1f}%) | PnL médio: R$ {pnl_m:>+7,.0f} | Fase média: {fase_m:.1f} | Dur: {dur_m:.0f} min')

print()
print(f'  COMPARAÇÃO:')
print(f'    Original (10 minis): R$ {pnl_o:,.0f}')
print(f'    Parcial (15 minis):  R$ {pnl_p:,.0f}')
print(f'    Diferença:           R$ {pnl_p - pnl_o:+,.0f} ({(pnl_p/pnl_o - 1)*100:+.0f}% vs original)')
