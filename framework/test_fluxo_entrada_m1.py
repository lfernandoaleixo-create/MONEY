"""
Simulação S/R WDO M1 com FLUXO ACUMULADO na ENTRADA e SAÍDA.

ENTRADA: Além do delta da barra atual >= threshold, exige que o fluxo
acumulado das últimas N barras esteja a favor (compradores acumulando
para compra, vendedores acumulando para venda).

SAÍDA: Reversão de fluxo acumulado desde a entrada (threshold 1500).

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
FLUXO_SAIDA = 1500  # Threshold de reversão na saída (melhor do teste anterior)


def run_sim_fluxo_entrada(df, start_date, end_date, lookback_bars, delta_entry, fluxo_entry_min):
    """
    lookback_bars: quantas barras olhar para trás para calcular fluxo acumulado
    delta_entry: delta mínimo da barra atual (confirmação imediata)
    fluxo_entry_min: fluxo acumulado mínimo das últimas N barras para confirmar tendência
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
        trade_cum_delta = 0
        trade_peak_delta = 0
        
        # Buffer de deltas recentes para calcular fluxo acumulado
        delta_buffer = deque(maxlen=max(lookback_bars, 10))
        
        for _, bar in manha_df.iterrows():
            bar_num = bar['bar_number']
            if bar_num < 2: continue
            
            current_price = bar['close']
            delta = bar.get('delta', 0)
            volume = bar.get('volume', 0)
            bar_body = abs(bar['close'] - bar['open'])
            
            # Adicionar ao buffer
            delta_buffer.append(delta)
            
            zones = engine.get_zones(current_price)
            proximity, closest_zone = engine.classify_proximity(current_price)
            
            # Gerenciar posição aberta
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
                
                # STOP TÉCNICO
                if pos['direction'] == 'long':
                    if bar['close'] < pos['entry_zone'] - 3.0 and bar['close'] < bar['open'] and bar_body >= 1.5:
                        pnl = (bar['close'] - pos['entry_price']) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'stop'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                elif pos['direction'] == 'short':
                    if bar['close'] > pos['entry_zone'] + 3.0 and bar['close'] > bar['open'] and bar_body >= 1.5:
                        pnl = (pos['entry_price'] - bar['close']) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'stop'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                
                if not closed:
                    # ALVO
                    if pos['direction'] == 'long' and pos['target'] > 0:
                        if bar['high'] >= pos['target']:
                            pnl = (pos['target'] - pos['entry_price']) * 100
                            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'alvo'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                            position = None; closed = True
                    elif pos['direction'] == 'short' and pos['target'] > 0:
                        if bar['low'] <= pos['target']:
                            pnl = (pos['entry_price'] - pos['target']) * 100
                            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'alvo'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                            position = None; closed = True
                
                if not closed:
                    # SAÍDA POR REVERSÃO DE FLUXO
                    fluxo_drawdown = trade_peak_delta - trade_cum_delta
                    if fluxo_drawdown >= FLUXO_SAIDA:
                        pnl = ((bar['close'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - bar['close'])) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'fluxo_reverteu'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                
                if not closed:
                    # STOP MAX
                    if (pos['direction'] == 'long' and (pos['entry_price'] - bar['low']) > 15) or \
                       (pos['direction'] == 'short' and (bar['high'] - pos['entry_price']) > 15):
                        trades.append({'date': current_date, 'pnl': -1500, 'result': 'loss', 'exit': 'stop_max'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(-1500)
                        position = None; closed = True
                
                continue
            
            # NOVA ENTRADA
            if trades_hoje >= 10 or bar_num <= cooldown_until: continue
            if proximity not in ('na_zona_suporte', 'na_zona_resistencia'): continue
            if closest_zone is None: continue
            if closest_zone['weight'] < 1.5: continue
            
            volume_rel = volume / MEDIANA_VOL_M1 if MEDIANA_VOL_M1 > 0 else 0
            if volume_rel > VOL_T: continue
            
            # Calcular fluxo acumulado das últimas N barras
            if len(delta_buffer) < lookback_bars:
                continue  # Não temos barras suficientes
            
            recent_deltas = list(delta_buffer)[-lookback_bars:]
            fluxo_recente = sum(recent_deltas)
            
            if proximity == 'na_zona_suporte' and delta >= delta_entry:
                # Exigir fluxo acumulado positivo (compradores dominando)
                if fluxo_recente < fluxo_entry_min: continue
                
                resistances = sorted([z for z in zones if z['type'] == 'resistance' and z['price'] > current_price + 2], key=lambda z: z['price'])
                target = resistances[0]['price'] if resistances else current_price + 8
                dist_alvo = target - current_price
                dist_stop = current_price - closest_zone['price'] + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                
                position = {'direction': 'long', 'entry_price': current_price, 
                           'entry_zone': closest_zone['price'], 'target': target}
                trades_hoje += 1
                cooldown_until = bar_num + 2
                trade_cum_delta = delta
                trade_peak_delta = delta
                
            elif proximity == 'na_zona_resistencia' and delta <= -delta_entry:
                # Exigir fluxo acumulado negativo (vendedores dominando)
                if fluxo_recente > -fluxo_entry_min: continue
                
                supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 2], key=lambda z: z['price'], reverse=True)
                target = supports[0]['price'] if supports else current_price - 8
                dist_alvo = current_price - target
                dist_stop = closest_zone['price'] - current_price + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                
                position = {'direction': 'short', 'entry_price': current_price,
                           'entry_zone': closest_zone['price'], 'target': target}
                trades_hoje += 1
                cooldown_until = bar_num + 2
                trade_cum_delta = abs(delta)
                trade_peak_delta = abs(delta)
        
        # Fechar no fim do dia
        if position:
            last = manha_df.iloc[-1]
            pnl = ((last['close'] - position['entry_price']) if position['direction'] == 'long' else (position['entry_price'] - last['close'])) * 100
            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'fim_dia'})
            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
            position = None
    
    return trades, trades_por_mes, len(analysis_dates)


# ===== GRID: Lookback × Fluxo mínimo de entrada =====
configs = [
    # (lookback_bars, delta_entry, fluxo_entry_min, label)
    (3, 200, 300, "3 barras, delta 200, fluxo 300"),
    (3, 200, 500, "3 barras, delta 200, fluxo 500"),
    (5, 200, 500, "5 barras, delta 200, fluxo 500"),
    (5, 200, 800, "5 barras, delta 200, fluxo 800"),
    (5, 100, 500, "5 barras, delta 100, fluxo 500"),
    (5, 100, 800, "5 barras, delta 100, fluxo 800"),
    (7, 100, 500, "7 barras, delta 100, fluxo 500"),
    (7, 100, 1000, "7 barras, delta 100, fluxo 1000"),
    (5, 0, 500, "5 barras, sem delta, fluxo 500"),
    (5, 0, 800, "5 barras, sem delta, fluxo 800"),
]

print()
print("=" * 110)
print("  TESTE FLUXO ACUMULADO NA ENTRADA (Jul-Dez/2023, manhã 9-12)")
print("  Novo Zone Engine + Saída por reversão fluxo 1500")
print("=" * 110)
print()
print(f"  {'Config':<35} | {'Trades':>6} | {'T/dia':>5} | {'PnL':>10} | {'WR':>5} | {'PtsW':>5} | {'PtsL':>5} | {'RR':>4} | {'PF':>4} | {'M+':>3}")
print(f"  {'-'*35}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*4}-+-{'-'*4}-+-{'-'*3}")

for lookback, delta_e, fluxo_min, label in configs:
    trades, trades_mes, dias = run_sim_fluxo_entrada(df_m1, start_date, end_date, lookback, delta_e, fluxo_min)
    if not trades or len(trades) < 20:
        print(f"  {label:<35} | {'<20 trades':>6}")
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
    
    meses = ['2023-07', '2023-08', '2023-09', '2023-10', '2023-11', '2023-12']
    meses_pos = sum(1 for m in meses if sum(trades_mes.get(m, [])) > 0)
    
    emoji = '✅' if pnl > 0 else '❌'
    print(f"  {emoji}{label:<34} | {len(trades):>6} | {len(trades)/dias:>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {pts_w:>5.1f} | {pts_l:>5.1f} | {rr:>4.2f} | {pf:>4.2f} | {meses_pos}/6")

print()
print(f"  REFERÊNCIA (sem fluxo na entrada, delta 300, saída fluxo 1500):")
print(f"    1099 trades | 8.86/dia | R$23.650 | WR 41.9% | PF 1.16 | 4/6")
