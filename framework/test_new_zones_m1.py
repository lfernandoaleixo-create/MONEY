"""
Simulação S/R WDO M1 com NOVO Zone Engine vs Motor Anterior.
Período: Jul-Dez/2023, manhã 9-12.
Config: Delta 300, Volume 2.0x.
"""
import sys, numpy as np, pandas as pd
from datetime import date
from collections import defaultdict
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.zone_engine_m1 import ZoneEngineM1

# Carregar dados M1
df_m1 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m1/WDO_2023_M1.parquet')
df_m1['_date'] = pd.to_datetime(df_m1['date']).dt.date

MEDIANA_VOL_M1 = df_m1[df_m1['volume'] > 0]['volume'].median()
print(f"Mediana volume M1: {MEDIANA_VOL_M1:.0f}")

start_date = date(2023, 7, 3)
end_date = date(2023, 12, 28)
BAR_MAX = 180  # Manhã até 12:00
DELTA_T = 300
VOL_T = 2.0


def run_sim_new_zones(df, start_date, end_date):
    """Simulação com novo Zone Engine M1."""
    all_dates = sorted(df['_date'].unique())
    pre_dates = [d for d in all_dates if d < start_date][-20:]
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    # Inicializar Zone Engine
    engine = ZoneEngineM1(lookback_days=20)
    
    # Alimentar com dias de pré-aquecimento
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
        
        # Alimentar o engine com o dia anterior completo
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
        
        for _, bar in manha_df.iterrows():
            bar_num = bar['bar_number']
            if bar_num < 2: continue
            
            current_price = bar['close']
            delta = bar.get('delta', 0)
            volume = bar.get('volume', 0)
            bar_body = abs(bar['close'] - bar['open'])
            
            # Obter zonas do novo engine
            zones = engine.get_zones(current_price)
            proximity, closest_zone = engine.classify_proximity(current_price)
            
            # Gerenciar posição aberta
            if position:
                pos = position
                closed = False
                
                # STOP TÉCNICO
                if pos['direction'] == 'long':
                    if bar['close'] < pos['entry_zone'] - 3.0 and bar['close'] < bar['open'] and bar_body >= 1.5:
                        pnl = (bar['close'] - pos['entry_price']) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'stop', 'duration': bar_num - pos['entry_bar']})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                elif pos['direction'] == 'short':
                    if bar['close'] > pos['entry_zone'] + 3.0 and bar['close'] > bar['open'] and bar_body >= 1.5:
                        pnl = (pos['entry_price'] - bar['close']) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'stop', 'duration': bar_num - pos['entry_bar']})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                
                if not closed:
                    # ALVO: próxima zona oposta
                    if pos['direction'] == 'long' and pos['target'] > 0:
                        if bar['high'] >= pos['target']:
                            pnl = (pos['target'] - pos['entry_price']) * 100
                            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'alvo', 'duration': bar_num - pos['entry_bar']})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                            position = None; closed = True
                    elif pos['direction'] == 'short' and pos['target'] > 0:
                        if bar['low'] <= pos['target']:
                            pnl = (pos['entry_price'] - pos['target']) * 100
                            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'alvo', 'duration': bar_num - pos['entry_bar']})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                            position = None; closed = True
                
                if not closed:
                    # FLUXO CONTRA
                    if (pos['direction'] == 'long' and delta <= -1500) or (pos['direction'] == 'short' and delta >= 1500):
                        pnl = ((bar['close'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - bar['close'])) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'fluxo_contra', 'duration': bar_num - pos['entry_bar']})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                
                if not closed:
                    # STOP MAX
                    if (pos['direction'] == 'long' and (pos['entry_price'] - bar['low']) > 15) or \
                       (pos['direction'] == 'short' and (bar['high'] - pos['entry_price']) > 15):
                        trades.append({'date': current_date, 'pnl': -1500, 'result': 'loss', 'exit': 'stop_max', 'duration': bar_num - pos['entry_bar']})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(-1500)
                        position = None; closed = True
                
                continue
            
            # NOVA ENTRADA
            if trades_hoje >= 10 or bar_num <= cooldown_until: continue
            if proximity not in ('na_zona_suporte', 'na_zona_resistencia'): continue
            if closest_zone is None: continue
            if closest_zone['weight'] < 1.5: continue  # Zona precisa ser forte
            
            # Filtro de volume
            volume_rel = volume / MEDIANA_VOL_M1 if MEDIANA_VOL_M1 > 0 else 0
            if volume_rel > VOL_T: continue
            
            # Filtro de delta
            if proximity == 'na_zona_suporte' and delta >= DELTA_T:
                # Alvo = próxima resistência
                resistances = sorted([z for z in zones if z['type'] == 'resistance' and z['price'] > current_price + 2], key=lambda z: z['price'])
                target = resistances[0]['price'] if resistances else current_price + 8
                
                dist_alvo = target - current_price
                dist_stop = current_price - closest_zone['price'] + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                
                position = {'direction': 'long', 'entry_price': current_price, 
                           'entry_zone': closest_zone['price'], 'target': target, 'entry_bar': bar_num}
                trades_hoje += 1
                cooldown_until = bar_num + 2
                
            elif proximity == 'na_zona_resistencia' and delta <= -DELTA_T:
                # Alvo = próximo suporte
                supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 2], key=lambda z: z['price'], reverse=True)
                target = supports[0]['price'] if supports else current_price - 8
                
                dist_alvo = current_price - target
                dist_stop = closest_zone['price'] - current_price + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                
                position = {'direction': 'short', 'entry_price': current_price,
                           'entry_zone': closest_zone['price'], 'target': target, 'entry_bar': bar_num}
                trades_hoje += 1
                cooldown_until = bar_num + 2
        
        # Fechar posição no fim do dia
        if position:
            last = manha_df.iloc[-1]
            pnl = ((last['close'] - position['entry_price']) if position['direction'] == 'long' else (position['entry_price'] - last['close'])) * 100
            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'fim_dia', 'duration': last['bar_number'] - position['entry_bar']})
            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
            position = None
    
    return trades, trades_por_mes, len(analysis_dates)


# ===== RODAR =====
print("\nRodando simulação com NOVO Zone Engine M1...")
trades, trades_mes, dias = run_sim_new_zones(df_m1, start_date, end_date)

if trades:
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
    
    durations = [t['duration'] for t in trades]
    win_dur = [t['duration'] for t in wins]
    loss_dur = [t['duration'] for t in losses]
    
    print()
    print("=" * 80)
    print("  RESULTADO: NOVO ZONE ENGINE M1 (Jul-Dez/2023, manhã 9-12)")
    print("  Config: Delta 300, Volume 2.0x, Cluster 2pts, Zonas por reversão+volume")
    print("=" * 80)
    print()
    print(f"  Trades: {len(trades)} | T/dia: {len(trades)/dias:.2f}")
    print(f"  PnL: R$ {pnl:,.0f}")
    print(f"  WR: {wr:.1f}% | PtsW: {pts_w:.1f} | PtsL: {pts_l:.1f} | RR: {rr:.2f} | PF: {pf:.2f}")
    print()
    print(f"  TEMPO:")
    print(f"    Média: {np.mean(durations):.1f} min | Mediana: {np.median(durations):.0f} min")
    print(f"    Win: {np.mean(win_dur):.1f} min | Loss: {np.mean(loss_dur):.1f} min")
    print()
    print(f"  SAÍDAS:")
    for exit_type in set(t['exit'] for t in trades):
        subset = [t for t in trades if t['exit'] == exit_type]
        pnl_medio = np.mean([t['pnl'] for t in subset])
        print(f"    {exit_type:<15}: {len(subset):>4} ({len(subset)/len(trades)*100:.1f}%) | PnL médio: R$ {pnl_medio:>6,.0f}")
    
    print()
    print(f"  MÊS A MÊS:")
    meses = ['2023-07', '2023-08', '2023-09', '2023-10', '2023-11', '2023-12']
    meses_pos = 0
    for mes in meses:
        pnl_mes = sum(trades_mes.get(mes, []))
        n_trades = len(trades_mes.get(mes, []))
        emoji = '+' if pnl_mes >= 0 else '-'
        if pnl_mes > 0: meses_pos += 1
        print(f"    {mes}: R$ {pnl_mes:>8,.0f} ({n_trades} trades)")
    print(f"    Meses positivos: {meses_pos}/6")
    
    print()
    print(f"  COMPARAÇÃO COM MOTOR ANTERIOR (mesma config Delta 300, Vol 2.0x):")
    print(f"    Motor anterior: 913 trades | 7.36/dia | R$20.248 | WR 41.4% | PF 1.15")
    print(f"    Novo engine:    {len(trades)} trades | {len(trades)/dias:.2f}/dia | R${pnl:,.0f} | WR {wr:.1f}% | PF {pf:.2f}")
else:
    print("  NENHUM TRADE GERADO!")
