"""
Simulação HÍBRIDA: Entrada no M1, Gerenciamento no M2.

CONCEITO:
- M1 detecta o toque na zona e confirma fluxo (precisão na entrada)
- M2 gerencia o trade (stop técnico e alvo avaliados a cada 2 min)
- O balanço de 1 minuto dos HFTs não tira a posição

IMPLEMENTAÇÃO:
- A cada barra M1, verifica se há sinal de entrada
- Quando entra, marca a posição
- A cada barra M2 (a cada 2 barras M1), avalia stop e alvo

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

df_m2 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m2/WDO_2023_M2.parquet')
df_m2['_date'] = pd.to_datetime(df_m2['date']).dt.date
MEDIANA_VOL_M2 = df_m2[df_m2['volume'] > 0]['volume'].median()

print(f'Mediana volume M1: {MEDIANA_VOL_M1:.0f}')
print(f'Mediana volume M2: {MEDIANA_VOL_M2:.0f}')

start_date = date(2023, 7, 3)
end_date = date(2023, 12, 28)
BAR_MAX_M1 = 180  # Manhã M1
BAR_MAX_M2 = 90   # Manhã M2
VOL_T = 2.0
LOOKBACK = 5
STOP_MARGIN = 3.0
FLUXO_CONT = 1000


def run_hibrido(df_m1, df_m2, start_date, end_date, fluxo_entry):
    """Entrada no M1, gerenciamento no M2."""
    all_dates = sorted(df_m1['_date'].unique())
    pre_dates = [d for d in all_dates if d < start_date][-20:]
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    # Zone Engine alimentado com M1 (mais swings = mais preciso)
    engine = ZoneEngineM1V2(lookback_days=20, cluster_pts=5, min_days=3, min_weight=2.0)
    
    for d in pre_dates:
        day_df = df_m1[df_m1['_date'] == d].sort_values('bar_number')
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta'], 'bar_number': r['bar_number']} 
                    for _, r in day_df.iterrows()]
        engine.on_new_day(day_bars, day_date=d)
    
    trades = []
    trades_por_mes = defaultdict(list)
    
    for day_idx, current_date in enumerate(analysis_dates):
        # Dados M1 e M2 do dia
        day_m1 = df_m1[(df_m1['_date'] == current_date) & (df_m1['bar_number'] <= BAR_MAX_M1)].sort_values('bar_number')
        day_m2 = df_m2[(df_m2['_date'] == current_date) & (df_m2['bar_number'] <= BAR_MAX_M2)].sort_values('bar_number')
        if len(day_m1) == 0: continue
        
        # Alimentar engine com dia anterior (M1)
        if day_idx > 0:
            prev_date = analysis_dates[day_idx - 1]
            prev_df = df_m1[df_m1['_date'] == prev_date].sort_values('bar_number')
            if len(prev_df) > 0:
                prev_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                              'volume': r['volume'], 'delta': r['delta'], 'bar_number': r['bar_number']} 
                             for _, r in prev_df.iterrows()]
                engine.on_new_day(prev_bars, day_date=prev_date)
        
        position = None
        trades_hoje = 0
        cooldown_until_m1 = 0
        entry_bar_m1 = 0
        delta_buffer = deque(maxlen=10)
        trade_cum_delta = 0
        
        # Indexar M2 por bar_number para acesso rápido
        m2_dict = {r['bar_number']: r for _, r in day_m2.iterrows()}
        
        for _, bar_m1 in day_m1.iterrows():
            bar_num_m1 = bar_m1['bar_number']
            if bar_num_m1 < 2: continue
            
            current_price = bar_m1['close']
            delta = bar_m1.get('delta', 0)
            volume = bar_m1.get('volume', 0)
            delta_buffer.append(delta)
            
            # Calcular qual barra M2 corresponde
            bar_num_m2 = (bar_num_m1 - 1) // 2 + 1
            is_m2_close = (bar_num_m1 % 2 == 0)  # Barra M2 fecha nas barras M1 pares
            
            zones = engine.get_zones(current_price)
            proximity, closest_zone = engine.classify_proximity(current_price)
            
            # === GERENCIAMENTO: só avalia no fechamento da barra M2 ===
            if position and is_m2_close:
                pos = position
                closed = False
                
                # Pegar a barra M2 correspondente
                bar_m2 = m2_dict.get(bar_num_m2)
                if bar_m2 is None:
                    continue
                
                m2_close = bar_m2['close']
                m2_open = bar_m2['open']
                m2_high = bar_m2['high']
                m2_low = bar_m2['low']
                m2_body = abs(m2_close - m2_open)
                m2_delta = bar_m2['delta']
                
                # Acumular fluxo (no M2)
                if pos['direction'] == 'long':
                    trade_cum_delta += m2_delta
                else:
                    trade_cum_delta += (-m2_delta)
                
                # STOP TÉCNICO (avaliado no M2)
                if pos['direction'] == 'long':
                    if m2_close < pos['entry_zone'] - STOP_MARGIN and m2_close < m2_open and m2_body >= 1.5:
                        pts = m2_close - pos['entry_price']
                        trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 
                                      'duration': (bar_num_m1 - entry_bar_m1), 'exit': 'stop'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True
                elif pos['direction'] == 'short':
                    if m2_close > pos['entry_zone'] + STOP_MARGIN and m2_close > m2_open and m2_body >= 1.5:
                        pts = pos['entry_price'] - m2_close
                        trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts,
                                      'duration': (bar_num_m1 - entry_bar_m1), 'exit': 'stop'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True
                
                if not closed:
                    # ALVO 1 (avaliado no M2 — usa high/low da barra M2)
                    if not pos.get('passou_z1', False) and pos['target1'] > 0:
                        chegou = (pos['direction'] == 'long' and m2_high >= pos['target1']) or \
                                 (pos['direction'] == 'short' and m2_low <= pos['target1'])
                        if chegou:
                            if pos['target2'] > 0 and trade_cum_delta >= FLUXO_CONT:
                                pos['passou_z1'] = True
                                pos['entry_zone'] = pos['target1']
                            else:
                                pts = (pos['target1'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['target1'])
                                trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts,
                                              'duration': (bar_num_m1 - entry_bar_m1), 'exit': 'alvo1'})
                                trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                                position = None; closed = True
                
                if not closed:
                    # ALVO 2
                    if pos.get('passou_z1', False) and pos['target2'] > 0:
                        chegou = (pos['direction'] == 'long' and m2_high >= pos['target2']) or \
                                 (pos['direction'] == 'short' and m2_low <= pos['target2'])
                        if chegou:
                            pts = (pos['target2'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['target2'])
                            trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts,
                                          'duration': (bar_num_m1 - entry_bar_m1), 'exit': 'alvo2'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                            position = None; closed = True
                
                if not closed:
                    # STOP MAX
                    if (pos['direction'] == 'long' and (pos['entry_price'] - m2_low) > 15) or \
                       (pos['direction'] == 'short' and (m2_high - pos['entry_price']) > 15):
                        trades.append({'date': current_date, 'pnl': -1500, 'pts': -15,
                                      'duration': (bar_num_m1 - entry_bar_m1), 'exit': 'stop_max'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(-1500)
                        position = None; closed = True
                
                continue
            
            # Se tem posição mas não é fechamento M2, pula (não avalia saída)
            if position:
                continue
            
            # === ENTRADA: avaliada no M1 (precisão) ===
            if trades_hoje >= 10 or bar_num_m1 <= cooldown_until_m1: continue
            if proximity not in ('na_zona_suporte', 'na_zona_resistencia'): continue
            if closest_zone is None or closest_zone['weight'] < 2.0: continue
            volume_rel = volume / MEDIANA_VOL_M1 if MEDIANA_VOL_M1 > 0 else 0
            if volume_rel > VOL_T: continue
            if len(delta_buffer) < LOOKBACK: continue
            
            recent_deltas = list(delta_buffer)[-LOOKBACK:]
            fluxo_recente = sum(recent_deltas)
            
            if proximity == 'na_zona_suporte' and fluxo_recente >= fluxo_entry:
                resistances = sorted([z for z in zones if z['type'] == 'resistance' and z['price'] > current_price + 3], key=lambda z: z['price'])
                target1 = resistances[0]['price'] if len(resistances) >= 1 else current_price + 10
                target2 = resistances[1]['price'] if len(resistances) >= 2 else 0
                dist_alvo = target1 - current_price
                dist_stop = current_price - closest_zone['price'] + STOP_MARGIN
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                position = {'direction': 'long', 'entry_price': current_price, 'entry_zone': closest_zone['price'],
                           'target1': target1, 'target2': target2, 'passou_z1': False}
                entry_bar_m1 = bar_num_m1; trades_hoje += 1; cooldown_until_m1 = bar_num_m1 + 3
                trade_cum_delta = 0
                
            elif proximity == 'na_zona_resistencia' and fluxo_recente <= -fluxo_entry:
                supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 3], key=lambda z: z['price'], reverse=True)
                target1 = supports[0]['price'] if len(supports) >= 1 else current_price - 10
                target2 = supports[1]['price'] if len(supports) >= 2 else 0
                dist_alvo = current_price - target1
                dist_stop = closest_zone['price'] - current_price + STOP_MARGIN
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                position = {'direction': 'short', 'entry_price': current_price, 'entry_zone': closest_zone['price'],
                           'target1': target1, 'target2': target2, 'passou_z1': False}
                entry_bar_m1 = bar_num_m1; trades_hoje += 1; cooldown_until_m1 = bar_num_m1 + 3
                trade_cum_delta = 0
        
        # Fechar no fim do dia
        if position:
            last = day_m1.iloc[-1]
            pts = (last['close'] - position['entry_price']) if position['direction'] == 'long' else (position['entry_price'] - last['close'])
            trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts,
                          'duration': (last['bar_number'] - entry_bar_m1), 'exit': 'fim_dia'})
            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
            position = None
    
    return trades, trades_por_mes, len(analysis_dates)


# ===== TESTAR =====
fluxos = [800, 1000, 1200, 1500]

print()
print('=' * 105)
print('  SIMULAÇÃO HÍBRIDA: Entrada M1 + Gerenciamento M2')
print('  Zone Engine V2 (Cluster 5, 3 dias) | Jul-Dez/2023, manhã 9-12')
print('=' * 105)
print()
print(f'  {"Config":<25} | {"Trades":>6} | {"T/dia":>5} | {"PnL":>10} | {"WR":>5} | {"PtsW":>5} | {"PtsL":>5} | {"RR":>4} | {"PF":>4} | {"M+":>3} | {"Dur":>5}')
print(f'  {"-"*25}-+-{"-"*6}-+-{"-"*5}-+-{"-"*10}-+-{"-"*5}-+-{"-"*5}-+-{"-"*5}-+-{"-"*4}-+-{"-"*4}-+-{"-"*3}-+-{"-"*5}')

for fluxo in fluxos:
    trades, trades_mes, dias = run_hibrido(df_m1, df_m2, start_date, end_date, fluxo)
    if not trades or len(trades) < 10:
        print(f'  Fluxo {fluxo:<19} | {"<10":>6}')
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
    print(f'  {emoji}Híbrido fluxo {fluxo:<11} | {len(trades):>6} | {len(trades)/dias:>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {pts_w:>5.1f} | {pts_l:>5.1f} | {rr:>4.2f} | {pf:>4.2f} | {meses_pos}/6 | {avg_dur:>4.0f}m')

# Detalhe da melhor
print()
print('  DETALHE (melhor config):')
trades, trades_mes, dias = run_hibrido(df_m1, df_m2, start_date, end_date, 1000)
if trades:
    for exit_type in ['alvo1', 'alvo2', 'stop', 'stop_max', 'fim_dia']:
        subset = [t for t in trades if t['exit'] == exit_type]
        if not subset: continue
        pnl_m = np.mean([t['pnl'] for t in subset])
        pts_m = np.mean([t['pts'] for t in subset])
        dur_m = np.mean([t['duration'] for t in subset])
        print(f'    {exit_type:<12}: {len(subset):>4} ({len(subset)/len(trades)*100:.1f}%) | Pts: {pts_m:>+6.1f} | R$ {pnl_m:>+7,.0f} | Dur: {dur_m:.0f} min')
    
    print()
    print('  MÊS A MÊS:')
    for mes in ['2023-07', '2023-08', '2023-09', '2023-10', '2023-11', '2023-12']:
        pnl_mes = sum(trades_mes.get(mes, []))
        n_trades = len(trades_mes.get(mes, []))
        print(f'    {mes}: R$ {pnl_mes:>8,.0f} ({n_trades} trades)')

print()
print('  COMPARAÇÃO:')
print('    M1 puro (fluxo 1000):     590 trades | 4.76/dia | R$21.650 | WR 44.1% | PF 1.15 | 3/6')
print('    M2 puro (fluxo 1500):     392 trades | 3.16/dia | R$19.150 | WR 45.4% | PF 1.18 | 4/6')
