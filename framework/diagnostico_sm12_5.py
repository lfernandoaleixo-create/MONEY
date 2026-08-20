"""
Diagnóstico detalhado SM12.5 FadeOvershoot — Por que zero trades?
Testa cada filtro individualmente para identificar o gargalo.
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import pandas as pd
from datetime import time as dtime
from core.models import Asset, Bar, Indicators, ContractSpecs

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'

# Carregar dados
df = pd.read_parquet(PARQUET_WIN)
print(f"Total barras WIN: {len(df)}")

# Simular indicadores simples
df['ema_20'] = df['close'].ewm(span=20).mean()
df['atr_14'] = (df['high'] - df['low']).rolling(14).mean()

# Parâmetros default
channel_min_bars = 12
channel_ema_side_pct = 0.65
overshoot_min_range_atr = 1.2
overshoot_body_pct = 0.55
overshoot_exceed_atr = 0.3
time_start = dtime(9, 30)
time_end = dtime(16, 30)

# Contadores de filtros
total_bars = 0
pass_time = 0
pass_lunch = 0
pass_channel = 0
pass_range_atr = 0
pass_body_pct = 0
pass_direction = 0
pass_exceed = 0

bars_list = df.to_dict('records')
buffer = []
BUFFER_SIZE = 60

for i, row in enumerate(bars_list):
    buffer.append(row)
    if len(buffer) > BUFFER_SIZE:
        buffer.pop(0)
    
    total_bars += 1
    
    # Filtro horário
    bar_time = row['time_start'] if isinstance(row.get('time_start'), dtime) else pd.Timestamp(row.get('time_start', row.get('time', ''))).time()
    
    try:
        if hasattr(row.get('time_start'), 'time'):
            bar_time = row['time_start'].time()
        elif isinstance(row.get('time_start'), dtime):
            bar_time = row['time_start']
        else:
            bar_time = pd.Timestamp(row.get('time_start', row.get('time', ''))).time()
    except:
        continue
    
    if bar_time < time_start or bar_time > time_end:
        continue
    pass_time += 1
    
    # Veto almoço
    if dtime(12, 0) <= bar_time <= dtime(13, 30):
        continue
    pass_lunch += 1
    
    # Precisa de buffer suficiente
    if len(buffer) < channel_min_bars + 2:
        continue
    
    ema = row.get('ema_20', 0)
    atr = row.get('atr_14', 0)
    if ema <= 0 or atr <= 0:
        continue
    
    # Detectar canal
    channel_bars = buffer[-(channel_min_bars + 1):-1]
    above_ema = sum(1 for b in channel_bars if b['close'] > ema)
    
    channel_dir = 0
    if above_ema / len(channel_bars) >= channel_ema_side_pct:
        channel_dir = 1
    elif (len(channel_bars) - above_ema) / len(channel_bars) >= channel_ema_side_pct:
        channel_dir = -1
    
    if channel_dir == 0:
        continue
    pass_channel += 1
    
    # Barra atual: range em ATRs
    bar_range = row['high'] - row['low']
    if bar_range <= 0:
        continue
    
    range_atr = bar_range / atr
    if range_atr < overshoot_min_range_atr:
        continue
    pass_range_atr += 1
    
    # Body pct
    body = abs(row['close'] - row['open'])
    body_pct_val = body / bar_range
    if body_pct_val < overshoot_body_pct:
        continue
    pass_body_pct += 1
    
    # Direção (barra na direção do canal)
    if channel_dir == 1 and row['close'] <= row['open']:
        continue
    if channel_dir == -1 and row['close'] >= row['open']:
        continue
    pass_direction += 1
    
    # Exceed
    channel_high = max(b['high'] for b in channel_bars)
    channel_low = min(b['low'] for b in channel_bars)
    
    if channel_dir == 1:
        exceed = row['high'] - channel_high
    else:
        exceed = channel_low - row['low']
    
    if exceed < overshoot_exceed_atr * atr:
        continue
    pass_exceed += 1

print(f"\n{'='*60}")
print(f"  DIAGNÓSTICO SM12.5 FADE OVERSHOOT — WIN")
print(f"{'='*60}")
print(f"  Total barras: {total_bars}")
print(f"  Passam filtro horário: {pass_time}")
print(f"  Passam veto almoço: {pass_lunch}")
print(f"  Canal detectado: {pass_channel}")
print(f"  Range >= {overshoot_min_range_atr} ATR: {pass_range_atr}")
print(f"  Body >= {overshoot_body_pct*100:.0f}%: {pass_body_pct}")
print(f"  Direção correta: {pass_direction}")
print(f"  Exceed >= {overshoot_exceed_atr} ATR: {pass_exceed}")
print(f"\n  SINAIS TOTAIS: {pass_exceed}")

# Testar com parâmetros mais relaxados
print(f"\n\n{'='*60}")
print(f"  TESTE COM PARÂMETROS RELAXADOS")
print(f"{'='*60}")

for test_range_atr in [1.0, 0.8, 0.6]:
    for test_body_pct in [0.50, 0.40, 0.30]:
        for test_exceed in [0.2, 0.1, 0.0]:
            count = 0
            buffer2 = []
            for i, row in enumerate(bars_list):
                buffer2.append(row)
                if len(buffer2) > BUFFER_SIZE:
                    buffer2.pop(0)
                
                try:
                    if hasattr(row.get('time_start'), 'time'):
                        bar_time = row['time_start'].time()
                    elif isinstance(row.get('time_start'), dtime):
                        bar_time = row['time_start']
                    else:
                        bar_time = pd.Timestamp(row.get('time_start', row.get('time', ''))).time()
                except:
                    continue
                
                if bar_time < time_start or bar_time > time_end:
                    continue
                if dtime(12, 0) <= bar_time <= dtime(13, 30):
                    continue
                if len(buffer2) < channel_min_bars + 2:
                    continue
                
                ema = row.get('ema_20', 0)
                atr = row.get('atr_14', 0)
                if ema <= 0 or atr <= 0:
                    continue
                
                channel_bars = buffer2[-(channel_min_bars + 1):-1]
                above_ema = sum(1 for b in channel_bars if b['close'] > ema)
                channel_dir = 0
                if above_ema / len(channel_bars) >= channel_ema_side_pct:
                    channel_dir = 1
                elif (len(channel_bars) - above_ema) / len(channel_bars) >= channel_ema_side_pct:
                    channel_dir = -1
                if channel_dir == 0:
                    continue
                
                bar_range = row['high'] - row['low']
                if bar_range <= 0:
                    continue
                range_atr_val = bar_range / atr
                if range_atr_val < test_range_atr:
                    continue
                
                body = abs(row['close'] - row['open'])
                body_pct_val = body / bar_range
                if body_pct_val < test_body_pct:
                    continue
                
                if channel_dir == 1 and row['close'] <= row['open']:
                    continue
                if channel_dir == -1 and row['close'] >= row['open']:
                    continue
                
                channel_high = max(b['high'] for b in channel_bars)
                channel_low = min(b['low'] for b in channel_bars)
                if channel_dir == 1:
                    exceed = row['high'] - channel_high
                else:
                    exceed = channel_low - row['low']
                if exceed < test_exceed * atr:
                    continue
                
                count += 1
            
            if count >= 15:
                print(f"  range_atr>={test_range_atr}, body>={test_body_pct}, exceed>={test_exceed}: {count} sinais ✓")
                break
        else:
            continue
        break
    else:
        continue
    break

# Teste mais amplo
print(f"\n  Tabela completa de sinais (range_atr, exceed):")
for test_range_atr in [1.2, 1.0, 0.8, 0.6]:
    for test_exceed in [0.3, 0.2, 0.1, 0.0]:
        count = 0
        buffer2 = []
        for i, row in enumerate(bars_list):
            buffer2.append(row)
            if len(buffer2) > BUFFER_SIZE:
                buffer2.pop(0)
            try:
                if hasattr(row.get('time_start'), 'time'):
                    bar_time = row['time_start'].time()
                elif isinstance(row.get('time_start'), dtime):
                    bar_time = row['time_start']
                else:
                    bar_time = pd.Timestamp(row.get('time_start', row.get('time', ''))).time()
            except:
                continue
            if bar_time < time_start or bar_time > time_end:
                continue
            if dtime(12, 0) <= bar_time <= dtime(13, 30):
                continue
            if len(buffer2) < channel_min_bars + 2:
                continue
            ema = row.get('ema_20', 0)
            atr = row.get('atr_14', 0)
            if ema <= 0 or atr <= 0:
                continue
            channel_bars = buffer2[-(channel_min_bars + 1):-1]
            above_ema = sum(1 for b in channel_bars if b['close'] > ema)
            channel_dir = 0
            if above_ema / len(channel_bars) >= channel_ema_side_pct:
                channel_dir = 1
            elif (len(channel_bars) - above_ema) / len(channel_bars) >= channel_ema_side_pct:
                channel_dir = -1
            if channel_dir == 0:
                continue
            bar_range = row['high'] - row['low']
            if bar_range <= 0:
                continue
            if bar_range / atr < test_range_atr:
                continue
            body = abs(row['close'] - row['open'])
            if body / bar_range < 0.40:
                continue
            if channel_dir == 1 and row['close'] <= row['open']:
                continue
            if channel_dir == -1 and row['close'] >= row['open']:
                continue
            channel_high = max(b['high'] for b in channel_bars)
            channel_low = min(b['low'] for b in channel_bars)
            if channel_dir == 1:
                exceed = row['high'] - channel_high
            else:
                exceed = channel_low - row['low']
            if exceed < test_exceed * atr:
                continue
            count += 1
        print(f"  range>={test_range_atr} ATR, exceed>={test_exceed} ATR, body>=40%: {count} sinais")
