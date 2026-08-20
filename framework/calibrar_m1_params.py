"""
Calibração de parâmetros M1 — Grid Search
Testa combinações de delta e volume para achar o ponto ótimo.
Período: Jul-Dez/2023 (6 meses), manhã (9:00-12:00).
"""
import sys, numpy as np, pandas as pd
from datetime import date
from collections import defaultdict
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.market_reader import MarketReader, ProximidadeZona

# Carregar dados M1
df_m1 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m1/WDO_2023_M1.parquet')
df_m1['_date'] = pd.to_datetime(df_m1['date']).dt.date

MEDIANA_VOL_M1 = df_m1[df_m1['volume'] > 0]['volume'].median()
print(f"Mediana volume M1: {MEDIANA_VOL_M1:.0f}")

start_date = date(2023, 7, 3)
end_date = date(2023, 12, 28)
BAR_MAX = 180  # Manhã até 12:00


def run_sim_m1(df, start_date, end_date, delta_threshold, volume_threshold, rr_min=1.0):
    """Simulação M1 com parâmetros variáveis."""
    all_dates = sorted(df['_date'].unique())
    pre_dates = [d for d in all_dates if d < start_date][-20:]
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    reader = MarketReader(asset='WDO')
    for d in pre_dates:
        day_df = df[df['_date'] == d]
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta']} for _, r in day_df.iterrows()]
        day_data = {'date': d, 'open': day_df.iloc[0]['open'], 'high': day_df['high'].max(),
                    'low': day_df['low'].min(), 'close': day_df.iloc[-1]['close']}
        reader.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
    
    trades = []
    trades_por_mes = defaultdict(list)
    
    for day_idx, current_date in enumerate(analysis_dates):
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= BAR_MAX)].sort_values('bar_number')
        if len(day_df) == 0: continue
        
        if day_idx > 0:
            prev_date = analysis_dates[day_idx - 1]
            prev_df = df[df['_date'] == prev_date]
            if len(prev_df) > 0:
                day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                             'volume': r['volume'], 'delta': r['delta']} for _, r in prev_df.iterrows()]
                day_data = {'date': prev_date, 'open': prev_df.iloc[0]['open'],
                            'high': prev_df['high'].max(), 'low': prev_df['low'].min(),
                            'close': prev_df.iloc[-1]['close']}
                reader.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
        
        position = None
        trades_hoje = 0
        cooldown_until = 0
        
        for _, bar in day_df.iterrows():
            bar_num = bar['bar_number']
            if bar_num < 2: continue
            
            bar_dict = {'open': bar['open'], 'high': bar['high'], 'low': bar['low'], 'close': bar['close'],
                        'volume': bar.get('volume', 0), 'delta': bar.get('delta', 0),
                        'cum_delta': bar.get('cum_delta', 0),
                        'vwap_cumulative': bar.get('vwap_cumulative', bar['close']),
                        'max_single_trade': bar.get('max_single_trade', 300),
                        'trades_count': bar.get('trades_count', 5000)}
            state = reader.read(bar_dict)
            delta = bar.get('delta', 0)
            bar_body = abs(bar['close'] - bar['open'])
            
            # Gerenciar posição
            if position:
                pos = position
                closed = False
                
                if pos['direction'] == 'long':
                    if bar['close'] < pos['entry_zone'] - 3.0 and bar['close'] < bar['open'] and bar_body >= 1.5:
                        pnl = (bar['close'] - pos['entry_price']) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                elif pos['direction'] == 'short':
                    if bar['close'] > pos['entry_zone'] + 3.0 and bar['close'] > bar['open'] and bar_body >= 1.5:
                        pnl = (pos['entry_price'] - bar['close']) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                
                if not closed:
                    if not pos['passed_z1'] and pos['target_z1'] > 0:
                        chegou = (pos['direction'] == 'long' and bar['high'] >= pos['target_z1']) or \
                                 (pos['direction'] == 'short' and bar['low'] <= pos['target_z1'])
                        if chegou:
                            fluxo_forte = (pos['direction'] == 'long' and delta >= 300) or \
                                          (pos['direction'] == 'short' and delta <= -300)
                            zona_fraca = state.zona_mais_proxima_peso < 2.5
                            if fluxo_forte and pos['target_z2'] > 0 and zona_fraca:
                                pos['passed_z1'] = True
                                pos['entry_zone'] = pos['target_z1']
                            else:
                                pnl = ((pos['target_z1'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['target_z1'])) * 100
                                trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss'})
                                trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                                position = None; closed = True
                
                if not closed:
                    if pos['passed_z1'] and pos['target_z2'] > 0:
                        chegou = (pos['direction'] == 'long' and bar['high'] >= pos['target_z2']) or \
                                 (pos['direction'] == 'short' and bar['low'] <= pos['target_z2'])
                        if chegou:
                            pnl = ((pos['target_z2'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - pos['target_z2'])) * 100
                            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                            position = None; closed = True
                
                if not closed:
                    if (pos['direction'] == 'long' and delta <= -1500) or (pos['direction'] == 'short' and delta >= 1500):
                        pnl = ((bar['close'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - bar['close'])) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                
                if not closed:
                    if (pos['direction'] == 'long' and (pos['entry_price'] - bar['low']) > 15) or \
                       (pos['direction'] == 'short' and (bar['high'] - pos['entry_price']) > 15):
                        trades.append({'date': current_date, 'pnl': -15*100, 'result': 'loss'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(-15*100)
                        position = None; closed = True
                
                continue
            
            # NOVA ENTRADA
            if trades_hoje >= 10 or bar_num <= cooldown_until: continue
            if state.proximidade_zona not in (ProximidadeZona.NA_ZONA_SUPORTE, ProximidadeZona.NA_ZONA_RESISTENCIA): continue
            if state.zona_mais_proxima_peso < 1.5: continue
            
            # Filtro de volume
            if volume_threshold is not None:
                volume_rel = bar.get('volume', 0) / MEDIANA_VOL_M1 if MEDIANA_VOL_M1 > 0 else 0
                if volume_rel > volume_threshold: continue
            
            # Filtro de delta
            if state.proximidade_zona == ProximidadeZona.NA_ZONA_SUPORTE and delta >= delta_threshold:
                zonas_acima = sorted([z for z in reader._zones if z['type'] == 'resistance' and z['price'] > bar['close'] + 2], key=lambda z: z['price'])
                tz1 = zonas_acima[0]['price'] if len(zonas_acima) >= 1 else bar['close'] + 8
                tz2 = zonas_acima[1]['price'] if len(zonas_acima) >= 2 else 0
                ez = state.zona_mais_proxima_preco
                dist_alvo = tz1 - bar['close']
                dist_stop = bar['close'] - ez + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < rr_min: continue
                position = {'direction': 'long', 'entry_price': bar['close'], 'entry_zone': ez, 'target_z1': tz1, 'target_z2': tz2, 'passed_z1': False}
                trades_hoje += 1
                cooldown_until = bar_num + 2
            elif state.proximidade_zona == ProximidadeZona.NA_ZONA_RESISTENCIA and delta <= -delta_threshold:
                zonas_abaixo = sorted([z for z in reader._zones if z['type'] == 'support' and z['price'] < bar['close'] - 2], key=lambda z: z['price'], reverse=True)
                tz1 = zonas_abaixo[0]['price'] if len(zonas_abaixo) >= 1 else bar['close'] - 8
                tz2 = zonas_abaixo[1]['price'] if len(zonas_abaixo) >= 2 else 0
                ez = state.zona_mais_proxima_preco
                dist_alvo = bar['close'] - tz1
                dist_stop = ez - bar['close'] + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < rr_min: continue
                position = {'direction': 'short', 'entry_price': bar['close'], 'entry_zone': ez, 'target_z1': tz1, 'target_z2': tz2, 'passed_z1': False}
                trades_hoje += 1
                cooldown_until = bar_num + 2
        
        # Fechar posição no fim do dia
        if position:
            last = day_df.iloc[-1]
            pnl = ((last['close'] - position['entry_price']) if position['direction'] == 'long' else (position['entry_price'] - last['close'])) * 100
            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss'})
            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
            position = None
    
    return trades, trades_por_mes, len(analysis_dates)


# ===== GRID SEARCH =====
deltas = [50, 100, 150, 200, 300, 500]
volumes = [1.5, 2.0, 2.5, None]  # None = sem filtro

print()
print("=" * 110)
print("  GRID SEARCH M1 — Delta × Volume (Jul-Dez/2023, manhã 9-12)")
print("=" * 110)
print()
print(f"  {'Delta':>5} | {'Vol':>5} | {'Trades':>6} | {'T/dia':>5} | {'PnL':>10} | {'WR':>5} | {'PtsW':>5} | {'PtsL':>5} | {'RR':>4} | {'PF':>4} | {'Meses+':>6}")
print(f"  {'-'*5}-+-{'-'*5}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*4}-+-{'-'*4}-+-{'-'*6}")

best_pnl = -999999
best_config = None
all_results = []

for delta_t in deltas:
    for vol_t in volumes:
        trades, trades_mes, dias = run_sim_m1(df_m1, start_date, end_date, delta_t, vol_t)
        if not trades or len(trades) < 20:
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
        
        vol_label = f"{vol_t:.1f}x" if vol_t else "None"
        emoji = '✅' if pnl > 0 else '❌'
        
        print(f"  {emoji}{delta_t:>4} | {vol_label:>5} | {len(trades):>6} | {len(trades)/dias:>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {pts_w:>5.1f} | {pts_l:>5.1f} | {rr:>4.2f} | {pf:>4.2f} | {meses_pos}/6")
        
        all_results.append({
            'delta': delta_t, 'volume': vol_t, 'trades': len(trades),
            'tdia': len(trades)/dias, 'pnl': pnl, 'wr': wr, 'pf': pf,
            'rr': rr, 'meses_pos': meses_pos, 'pts_w': pts_w, 'pts_l': pts_l
        })
        
        if pnl > best_pnl:
            best_pnl = pnl
            best_config = (delta_t, vol_t)

print()
print(f"  MELHOR CONFIG: Delta={best_config[0]}, Volume={best_config[1]}")
print(f"  PnL: R$ {best_pnl:,.0f}")

# Top 5 por PF (com mínimo de trades)
print()
print("  TOP 5 POR PROFIT FACTOR (mínimo 2 trades/dia):")
filtered = [r for r in all_results if r['tdia'] >= 2.0 and r['pf'] > 0]
filtered.sort(key=lambda x: x['pf'], reverse=True)
for i, r in enumerate(filtered[:5]):
    vol_label = f"{r['volume']:.1f}x" if r['volume'] else "None"
    print(f"    #{i+1}: Delta={r['delta']:>3}, Vol={vol_label:>5} | T/dia={r['tdia']:.2f} | PnL=R${r['pnl']:>8,.0f} | WR={r['wr']:.1f}% | PF={r['pf']:.2f} | {r['meses_pos']}/6 meses+")
