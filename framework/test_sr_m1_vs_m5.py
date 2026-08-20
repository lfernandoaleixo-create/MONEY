"""
Simulação S/R WDO em M1 vs M5 — Jul-Dez/2023
Testa a mesma lógica em ambos os timeframes para comparar frequência e resultado.
No M1: permite reteste (até 3 trades na mesma zona por dia).
Testa manhã (9:00-12:00) e dia inteiro (9:00-18:00).
"""
import sys, numpy as np, pandas as pd
from datetime import date
from collections import defaultdict
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.market_reader import MarketReader, ProximidadeZona

# Carregar dados
df_m1 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m1/WDO_2023_M1.parquet')
df_m5 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet')

# Preparar M1
df_m1['_date'] = pd.to_datetime(df_m1['date']).dt.date
# Barras M1 até 12:00 = barras 1 a 180 (9:00 a 11:59)
# Barras M1 dia inteiro = barras 1 a 540

# Preparar M5
if 'bar_number' not in df_m5.columns:
    df_m5['_date_tmp'] = pd.to_datetime(df_m5['date']).dt.date
    df_m5['bar_number'] = df_m5.groupby('_date_tmp').cumcount() + 1
    df_m5 = df_m5.drop(columns=['_date_tmp'])
df_m5['_date'] = pd.to_datetime(df_m5['date']).dt.date

MEDIANA_VOL_M5 = 19878
# Mediana M1 = M5/5 aproximadamente
MEDIANA_VOL_M1 = df_m1[df_m1['volume'] > 0]['volume'].median()
print(f"Mediana volume M1: {MEDIANA_VOL_M1:.0f} contratos/barra")

start_date = date(2023, 7, 3)
end_date = date(2023, 12, 28)


def run_simulation_generic(df, start_date, end_date, mediana_vol, bar_max, 
                           timeframe_label, allow_retest=False, max_retests=3):
    """
    Simulação genérica S/R WDO.
    bar_max: última barra permitida (180 para manhã M1, 540 para dia M1, 37 para manhã M5)
    """
    all_dates = sorted(df['_date'].unique())
    pre_dates = [d for d in all_dates if d < start_date][-20:]
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    reader = MarketReader(asset='WDO')
    for d in pre_dates:
        day_df = df[df['_date'] == d]
        # Para o Market Reader, precisamos alimentar com dados diários
        # Agregar o dia em uma barra diária
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta']} for _, r in day_df.iterrows()]
        day_data = {'date': d, 'open': day_df.iloc[0]['open'], 'high': day_df['high'].max(),
                    'low': day_df['low'].min(), 'close': day_df.iloc[-1]['close']}
        reader.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
    
    trades = []
    trades_por_mes = defaultdict(list)
    
    for day_idx, current_date in enumerate(analysis_dates):
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= bar_max)].sort_values('bar_number')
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
        zonas_usadas = defaultdict(int)  # zona_preco → contagem de trades
        
        for _, bar in day_df.iterrows():
            bar_num = bar['bar_number']
            if bar_num < 2: continue  # Pular primeira barra (leilão)
            
            bar_dict = {'open': bar['open'], 'high': bar['high'], 'low': bar['low'], 'close': bar['close'],
                        'volume': bar.get('volume', 0), 'delta': bar.get('delta', 0),
                        'cum_delta': bar.get('cum_delta', 0), 
                        'vwap_cumulative': bar.get('vwap_cumulative', bar['close']),
                        'max_single_trade': bar.get('max_single_trade', 300), 
                        'trades_count': bar.get('trades_count', 5000)}
            state = reader.read(bar_dict)
            delta = bar.get('delta', 0)
            bar_body = abs(bar['close'] - bar['open'])
            
            # Gerenciar posição aberta
            if position:
                pos = position
                closed = False
                
                # STOP TÉCNICO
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
            
            # Filtro de volume (adaptado ao timeframe)
            volume_rel = bar.get('volume', 0) / mediana_vol if mediana_vol > 0 else 0
            if volume_rel > 1.5: continue
            
            # Filtro de reteste: máximo 3 trades na mesma zona por dia
            zona_key = round(state.zona_mais_proxima_preco, 1)
            if allow_retest:
                if zonas_usadas[zona_key] >= max_retests: continue
            else:
                if zonas_usadas[zona_key] >= 1: continue
            
            # Filtro de delta (500 para M5, proporcional para M1)
            delta_threshold = 500 if mediana_vol > 10000 else 100  # M1 tem delta menor por barra
            
            if state.proximidade_zona == ProximidadeZona.NA_ZONA_SUPORTE and delta >= delta_threshold:
                zonas_acima = sorted([z for z in reader._zones if z['type'] == 'resistance' and z['price'] > bar['close'] + 2], key=lambda z: z['price'])
                tz1 = zonas_acima[0]['price'] if len(zonas_acima) >= 1 else bar['close'] + 8
                tz2 = zonas_acima[1]['price'] if len(zonas_acima) >= 2 else 0
                ez = state.zona_mais_proxima_preco
                dist_alvo = tz1 - bar['close']
                dist_stop = bar['close'] - ez + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                position = {'direction': 'long', 'entry_price': bar['close'], 'entry_zone': ez, 'target_z1': tz1, 'target_z2': tz2, 'passed_z1': False}
                trades_hoje += 1
                cooldown_until = bar_num + 2
                zonas_usadas[zona_key] += 1
            elif state.proximidade_zona == ProximidadeZona.NA_ZONA_RESISTENCIA and delta <= -delta_threshold:
                zonas_abaixo = sorted([z for z in reader._zones if z['type'] == 'support' and z['price'] < bar['close'] - 2], key=lambda z: z['price'], reverse=True)
                tz1 = zonas_abaixo[0]['price'] if len(zonas_abaixo) >= 1 else bar['close'] - 8
                tz2 = zonas_abaixo[1]['price'] if len(zonas_abaixo) >= 2 else 0
                ez = state.zona_mais_proxima_preco
                dist_alvo = bar['close'] - tz1
                dist_stop = ez - bar['close'] + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                position = {'direction': 'short', 'entry_price': bar['close'], 'entry_zone': ez, 'target_z1': tz1, 'target_z2': tz2, 'passed_z1': False}
                trades_hoje += 1
                cooldown_until = bar_num + 2
                zonas_usadas[zona_key] += 1
        
        # Fechar posição no fim do dia
        if position:
            last = day_df.iloc[-1]
            pnl = ((last['close'] - position['entry_price']) if position['direction'] == 'long' else (position['entry_price'] - last['close'])) * 100
            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss'})
            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
            position = None
    
    return trades, trades_por_mes, len(analysis_dates)


# ===== RODAR TESTES =====
configs = [
    # (df, mediana, bar_max, label, allow_retest, max_retests)
    (df_m5, MEDIANA_VOL_M5, 37, "M5 manhã (9-12)", False, 1),
    (df_m1, MEDIANA_VOL_M1, 180, "M1 manhã (9-12) sem reteste", False, 1),
    (df_m1, MEDIANA_VOL_M1, 180, "M1 manhã (9-12) reteste 3x", True, 3),
    (df_m1, MEDIANA_VOL_M1, 540, "M1 dia inteiro (9-18) reteste 3x", True, 3),
]

print()
print("=" * 100)
print("  COMPARAÇÃO M1 vs M5 — Instância S/R WDO (Jul-Dez/2023)")
print("=" * 100)
print()
print(f"  {'Config':<35} | {'Trades':>6} | {'T/dia':>5} | {'PnL':>10} | {'WR':>5} | {'PtsW':>5} | {'PtsL':>5} | {'RR':>4} | {'PF':>4}")
print(f"  {'-'*35}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*4}-+-{'-'*4}")

results = {}
for df_data, mediana, bar_max, label, allow_retest, max_retests in configs:
    trades, trades_mes, dias = run_simulation_generic(
        df_data, start_date, end_date, mediana, bar_max, label, allow_retest, max_retests
    )
    if not trades:
        print(f"  {label:<35} | {'N/A':>6}")
        continue
    
    pnl = sum(t['pnl'] for t in trades)
    wins = [t for t in trades if t['result'] == 'win']
    losses = [t for t in trades if t['result'] == 'loss']
    wr = len(wins)/len(trades)*100 if trades else 0
    avg_w = np.mean([t['pnl'] for t in wins]) if wins else 0
    avg_l = np.mean([abs(t['pnl']) for t in losses]) if losses else 0
    pts_w = avg_w / 100
    pts_l = avg_l / 100
    rr = pts_w / pts_l if pts_l > 0 else 0
    gross_w = sum(t['pnl'] for t in wins)
    gross_l = sum(abs(t['pnl']) for t in losses)
    pf = gross_w / gross_l if gross_l > 0 else 0
    
    emoji = '✅' if pnl > 0 else '❌'
    print(f"  {emoji} {label:<32} | {len(trades):>6} | {len(trades)/dias:>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {pts_w:>5.1f} | {pts_l:>5.1f} | {rr:>4.2f} | {pf:>4.2f}")
    results[label] = {'trades': trades, 'trades_mes': trades_mes, 'pnl': pnl, 'wr': wr, 'dias': dias}

print()
print("=" * 100)
print("  MÊS A MÊS:")
print("=" * 100)
print()

meses = ['2023-07', '2023-08', '2023-09', '2023-10', '2023-11', '2023-12']
header = f"  {'Mês':<8}"
for _, _, _, label, _, _ in configs:
    header += f" | {label[:18]:>18}"
print(header)
print(f"  {'-'*8}" + ("-+-" + "-"*18) * len(configs))

for mes in meses:
    row = f"  {mes:<8}"
    for _, _, _, label, _, _ in configs:
        if label in results:
            pnl_mes = sum(results[label]['trades_mes'].get(mes, []))
            row += f" | R${pnl_mes:>14,.0f}"
        else:
            row += f" | {'N/A':>18}"
    print(row)

row = f"  {'TOTAL':<8}"
for _, _, _, label, _, _ in configs:
    if label in results:
        row += f" | R${results[label]['pnl']:>14,.0f}"
    else:
        row += f" | {'N/A':>18}"
print(f"  {'-'*8}" + ("-+-" + "-"*18) * len(configs))
print(row)
