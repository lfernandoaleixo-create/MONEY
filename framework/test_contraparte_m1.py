"""
Simulação S/R WDO M1 com saída baseada em CONTRAPARTE (eficiência de movimento).

CONCEITO:
- O que move o preço é a FALTA de contraparte
- Se volume alto + preço não anda = contraparte apareceu = sair
- Se volume baixo + preço anda = contraparte fraca = ficar

ENTRADA: Zona + fluxo acumulado 5 barras >= 800
SAÍDA:
  1. Alvo (próxima zona)
  2. Stop técnico (zona rompida com corpo)
  3. Contraparte: volume alto + preço parou (absorção contra)
  4. Stop max (segurança 15 pts)

SEM saída por delta isolado ou fluxo revertido — deixa o trade respirar.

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


def run_sim_contraparte(df, start_date, end_date, absorcao_bars, absorcao_vol_mult, absorcao_range_max):
    """
    absorcao_bars: quantas barras consecutivas de absorção para considerar contraparte
    absorcao_vol_mult: volume >= X vezes a mediana para considerar absorção
    absorcao_range_max: range máximo da barra para considerar absorção (preço parou)
    
    Absorção = volume alto + range pequeno + preço contra a posição
    Se isso acontece N barras seguidas = contraparte forte = sair
    """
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
        absorcao_counter = 0  # Barras consecutivas de absorção contra
        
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
            
            # Gerenciar posição aberta
            if position:
                pos = position
                closed = False
                
                # Calcular eficiência: volume alto + range pequeno + contra posição
                vol_alto = volume >= MEDIANA_VOL_M1 * absorcao_vol_mult
                range_pequeno = bar_range <= absorcao_range_max
                
                # "Contra posição" = preço não avançou na direção do trade
                if pos['direction'] == 'long':
                    contra = bar['close'] <= bar['open']  # Barra fechou vermelha
                else:
                    contra = bar['close'] >= bar['open']  # Barra fechou verde
                
                # Detectar absorção (contraparte)
                if vol_alto and range_pequeno and contra:
                    absorcao_counter += 1
                else:
                    absorcao_counter = max(0, absorcao_counter - 1)  # Decai lentamente
                
                # STOP TÉCNICO (zona rompida com corpo)
                if pos['direction'] == 'long':
                    if bar['close'] < pos['entry_zone'] - 3.0 and bar['close'] < bar['open'] and bar_body >= 1.5:
                        pts = bar['close'] - pos['entry_price']
                        trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'stop', 'result': 'win' if pts > 0 else 'loss'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True; absorcao_counter = 0
                elif pos['direction'] == 'short':
                    if bar['close'] > pos['entry_zone'] + 3.0 and bar['close'] > bar['open'] and bar_body >= 1.5:
                        pts = pos['entry_price'] - bar['close']
                        trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'stop', 'result': 'win' if pts > 0 else 'loss'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True; absorcao_counter = 0
                
                if not closed:
                    # ALVO (próxima zona)
                    if pos['direction'] == 'long' and pos['target'] > 0:
                        if bar['high'] >= pos['target']:
                            pts = pos['target'] - pos['entry_price']
                            trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'alvo', 'result': 'win'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                            position = None; closed = True; absorcao_counter = 0
                    elif pos['direction'] == 'short' and pos['target'] > 0:
                        if bar['low'] <= pos['target']:
                            pts = pos['entry_price'] - pos['target']
                            trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'alvo', 'result': 'win'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                            position = None; closed = True; absorcao_counter = 0
                
                if not closed:
                    # CONTRAPARTE APARECEU (absorção consecutiva)
                    if absorcao_counter >= absorcao_bars:
                        pts = (bar['close'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - bar['close'])
                        trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': bar_num - entry_bar, 'exit': 'contraparte', 'result': 'win' if pts > 0 else 'loss'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
                        position = None; closed = True; absorcao_counter = 0
                
                if not closed:
                    # STOP MAX (segurança)
                    if (pos['direction'] == 'long' and (pos['entry_price'] - bar['low']) > 15) or \
                       (pos['direction'] == 'short' and (bar['high'] - pos['entry_price']) > 15):
                        trades.append({'date': current_date, 'pnl': -1500, 'pts': -15, 'duration': bar_num - entry_bar, 'exit': 'stop_max', 'result': 'loss'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(-1500)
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
                target = resistances[0]['price'] if resistances else current_price + 8
                dist_alvo = target - current_price
                dist_stop = current_price - closest_zone['price'] + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                position = {'direction': 'long', 'entry_price': current_price, 'entry_zone': closest_zone['price'], 'target': target}
                entry_bar = bar_num; trades_hoje += 1; cooldown_until = bar_num + 2
                absorcao_counter = 0
            elif proximity == 'na_zona_resistencia' and fluxo_recente <= -FLUXO_ENTRY:
                supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 2], key=lambda z: z['price'], reverse=True)
                target = supports[0]['price'] if supports else current_price - 8
                dist_alvo = current_price - target
                dist_stop = closest_zone['price'] - current_price + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                position = {'direction': 'short', 'entry_price': current_price, 'entry_zone': closest_zone['price'], 'target': target}
                entry_bar = bar_num; trades_hoje += 1; cooldown_until = bar_num + 2
                absorcao_counter = 0
        
        # Fechar no fim do dia
        if position:
            last = manha_df.iloc[-1]
            pts = (last['close'] - position['entry_price']) if position['direction'] == 'long' else (position['entry_price'] - last['close'])
            trades.append({'date': current_date, 'pnl': pts*100, 'pts': pts, 'duration': last['bar_number'] - entry_bar, 'exit': 'fim_dia', 'result': 'win' if pts > 0 else 'loss'})
            trades_por_mes[current_date.strftime('%Y-%m')].append(pts*100)
            position = None
    
    return trades, trades_por_mes, len(analysis_dates)


# ===== TESTAR CONFIGS =====
configs = [
    # (absorcao_bars, vol_mult, range_max, label)
    (2, 1.5, 2.0, "2 barras, vol 1.5x, range 2pts"),
    (3, 1.5, 2.0, "3 barras, vol 1.5x, range 2pts"),
    (3, 1.5, 1.5, "3 barras, vol 1.5x, range 1.5pts"),
    (2, 2.0, 2.0, "2 barras, vol 2.0x, range 2pts"),
    (3, 2.0, 2.0, "3 barras, vol 2.0x, range 2pts"),
    (0, 0, 0, "SEM saída contraparte (só stop+alvo)"),  # Baseline
]

print()
print("=" * 110)
print("  TESTE SAÍDA POR CONTRAPARTE (absorção) — Jul-Dez/2023, manhã 9-12")
print("  Entrada: Zona + fluxo 5 barras >= 800 | Novo Zone Engine M1")
print("=" * 110)
print()
print(f"  {'Config':<35} | {'Trades':>6} | {'T/dia':>5} | {'PnL':>10} | {'WR':>5} | {'PtsW':>5} | {'PtsL':>5} | {'RR':>4} | {'PF':>4} | {'M+':>3} | {'Dur':>4}")
print(f"  {'-'*35}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*4}-+-{'-'*4}-+-{'-'*3}-+-{'-'*4}")

for abs_bars, vol_mult, range_max, label in configs:
    if abs_bars == 0:
        # Baseline sem saída por contraparte — usar threshold impossível
        trades, trades_mes, dias = run_sim_contraparte(df_m1, start_date, end_date, 999, 999, 0)
    else:
        trades, trades_mes, dias = run_sim_contraparte(df_m1, start_date, end_date, abs_bars, vol_mult, range_max)
    
    if not trades or len(trades) < 20:
        print(f"  {label:<35} | {'<20':>6}")
        continue
    
    pnl = sum(t['pnl'] for t in trades)
    wins = [t for t in trades if t['result'] == 'win']
    losses = [t for t in trades if t['result'] == 'loss']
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

# Detalhe do baseline (só stop + alvo)
print()
print("  DETALHE BASELINE (só stop técnico + alvo, sem saída por fluxo/contraparte):")
trades, trades_mes, dias = run_sim_contraparte(df_m1, start_date, end_date, 999, 999, 0)
if trades:
    for exit_type in ['alvo', 'stop', 'contraparte', 'stop_max', 'fim_dia']:
        subset = [t for t in trades if t['exit'] == exit_type]
        if not subset: continue
        pnl_m = np.mean([t['pnl'] for t in subset])
        dur_m = np.mean([t['duration'] for t in subset])
        print(f"    {exit_type:<16}: {len(subset):>4} ({len(subset)/len(trades)*100:.1f}%) | PnL médio: R${pnl_m:>6,.0f} | Dur: {dur_m:.0f} min")
