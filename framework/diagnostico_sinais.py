"""
Diagnóstico de Sinais — SM6 e SM7
==================================
Identifica ONDE os sinais estão sendo bloqueados.
Roda barra a barra com contadores em cada estágio do pipeline.
"""

import sys
import pandas as pd
from datetime import time, date
from collections import Counter

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Bar, Indicators, Asset

# Carregar dados
df = pd.read_parquet('calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet')
print(f"Total barras: {len(df)}")
print(f"Total dias: {df['date'].nunique()}")
print(f"Período: {df['date'].min()} a {df['date'].max()}")

# ================================================================
# DIAGNÓSTICO SM6 — Onde os sinais morrem?
# ================================================================

print("\n" + "="*60)
print("DIAGNÓSTICO SM6 — PIPELINE DE SINAIS")
print("="*60)

# Simular o pipeline manualmente
sm6_stats = {
    'total_bars': 0,
    'horario_valido': 0,
    'tendencia_detectada': 0,
    'pullback_detectado': 0,
    'signal_bar_valida': 0,
    'vetos_passaram': 0,
    'entradas_armadas': 0,
}

# Contar por dia
daily_trend_count = Counter()
daily_pullback_count = Counter()
daily_signal_count = Counter()

# Parâmetros relaxados para diagnóstico
EMA_PERIOD = 20
MACRO_EMA = 220

# Calcular EMAs
df['ema20'] = df['close'].ewm(span=20, adjust=False).mean()
df['ema220'] = df['close'].ewm(span=220, adjust=False).mean()
df['atr14'] = df['close'].diff().abs().rolling(14).mean()  # Simplificado

for day, day_df in df.groupby('date'):
    if len(day_df) < 10:
        continue
    
    bars_buffer = []
    bars_one_side = 0
    last_side = 0
    pullback_started = False
    pullback_bars = 0
    pullback_legs = 0
    
    for idx, row in day_df.iterrows():
        sm6_stats['total_bars'] += 1
        
        bar_time = row.get('time', None)
        if bar_time is not None:
            if isinstance(bar_time, str):
                h, m = int(bar_time.split(':')[0]), int(bar_time.split(':')[1])
            else:
                h, m = bar_time.hour, bar_time.minute
        else:
            h, m = 10, 0  # default
        
        # Horário válido (9:15 - 17:00, excluindo 12:00-13:30)
        if h < 9 or (h == 9 and m < 15) or h >= 17:
            continue
        if 12 <= h < 13 or (h == 13 and m <= 30):
            continue
        sm6_stats['horario_valido'] += 1
        
        bars_buffer.append(row)
        
        ema20 = row['ema20']
        ema220 = row['ema220']
        close = row['close']
        high = row['high']
        low = row['low']
        open_ = row['open']
        
        if len(bars_buffer) < 10:
            continue
        
        # === TENDÊNCIA ===
        # Macro: close vs ema220
        if close > ema220:
            macro = 1
        elif close < ema220:
            macro = -1
        else:
            continue
        
        # Micro: 6/10 barras do mesmo lado da ema20
        recent = bars_buffer[-10:]
        above = sum(1 for b in recent if b['close'] > b['ema20'])
        below = 10 - above
        
        if above >= 6:
            micro = 1
        elif below >= 6:
            micro = -1
        else:
            continue
        
        # Consistência
        if macro != micro:
            continue
        
        trend = macro
        sm6_stats['tendencia_detectada'] += 1
        daily_trend_count[day] += 1
        
        # === PULLBACK ===
        # Preço se aproxima da EMA20?
        distance_to_ema20 = abs(close - ema20)
        atr = row['atr14'] if row['atr14'] > 0 else 100
        
        # Pullback = preço dentro de 0.5% da EMA20 ou cruzou
        near_ema20 = distance_to_ema20 < ema20 * 0.005
        
        if not pullback_started:
            if near_ema20:
                pullback_started = True
                pullback_bars = 1
                pullback_legs = 1
        else:
            pullback_bars += 1
            if pullback_bars > 25:
                pullback_started = False
                pullback_bars = 0
                continue
        
        if not pullback_started:
            continue
        
        if pullback_bars < 3:
            continue
        
        sm6_stats['pullback_detectado'] += 1
        daily_pullback_count[day] += 1
        
        # === BARRA DE SINAL ===
        body = abs(close - open_)
        range_size = high - low
        if range_size <= 0:
            continue
        
        body_ratio = body / range_size
        is_bullish = close > open_
        is_bearish = close < open_
        
        # Fecha a favor
        if trend == 1 and not is_bullish:
            continue
        if trend == -1 and not is_bearish:
            continue
        
        # Corpo >= 40%
        if body_ratio < 0.40:
            continue
        
        # Fecha na metade a favor
        midpoint = (high + low) / 2
        if trend == 1 and close < midpoint:
            continue
        if trend == -1 and close > midpoint:
            continue
        
        sm6_stats['signal_bar_valida'] += 1
        daily_signal_count[day] += 1
        
        # Reset pullback
        pullback_started = False
        pullback_bars = 0

print(f"\nPipeline SM6 (diagnóstico simplificado):")
print(f"  Total barras:          {sm6_stats['total_bars']}")
print(f"  Horário válido:        {sm6_stats['horario_valido']} ({sm6_stats['horario_valido']/max(1,sm6_stats['total_bars'])*100:.1f}%)")
print(f"  Tendência detectada:   {sm6_stats['tendencia_detectada']} ({sm6_stats['tendencia_detectada']/max(1,sm6_stats['horario_valido'])*100:.1f}%)")
print(f"  Pullback detectado:    {sm6_stats['pullback_detectado']} ({sm6_stats['pullback_detectado']/max(1,sm6_stats['tendencia_detectada'])*100:.1f}%)")
print(f"  Signal bar válida:     {sm6_stats['signal_bar_valida']} ({sm6_stats['signal_bar_valida']/max(1,sm6_stats['pullback_detectado'])*100:.1f}%)")

print(f"\n  Dias com tendência:    {len(daily_trend_count)}/{df['date'].nunique()}")
print(f"  Dias com pullback:     {len(daily_pullback_count)}/{df['date'].nunique()}")
print(f"  Dias com signal bar:   {len(daily_signal_count)}/{df['date'].nunique()}")

# Média por dia
if daily_signal_count:
    avg_signals = sum(daily_signal_count.values()) / len(daily_signal_count)
    print(f"  Média signals/dia (dias ativos): {avg_signals:.1f}")

# ================================================================
# DIAGNÓSTICO SM7 — Onde os sinais morrem?
# ================================================================

print("\n" + "="*60)
print("DIAGNÓSTICO SM7 — PIPELINE DE SINAIS")
print("="*60)

sm7_stats = {
    'total_bars': 0,
    'horario_valido': 0,
    'nao_lateral': 0,
    'regime_ativo': 0,
    'ignition_bar': 0,
    'vetos_passaram': 0,
}

for day, day_df in df.groupby('date'):
    if len(day_df) < 10:
        continue
    
    bars_buffer = []
    bars_one_side = 0
    last_side = 0
    consecutive_trend = 0
    
    for idx, row in day_df.iterrows():
        sm7_stats['total_bars'] += 1
        
        bar_time = row.get('time', None)
        if bar_time is not None:
            if isinstance(bar_time, str):
                h, m = int(bar_time.split(':')[0]), int(bar_time.split(':')[1])
            else:
                h, m = bar_time.hour, bar_time.minute
        else:
            h, m = 10, 0
        
        if h < 9 or (h == 9 and m < 5) or h >= 15:
            continue
        sm7_stats['horario_valido'] += 1
        
        bars_buffer.append(row)
        
        ema20 = row['ema20']
        close = row['close']
        high = row['high']
        low = row['low']
        open_ = row['open']
        atr = row['atr14'] if row['atr14'] > 0 else 100
        
        if len(bars_buffer) < 5:
            continue
        
        # Lateral check: cruzamentos da EMA20 nas últimas 10 barras
        if len(bars_buffer) >= 10:
            crosses = 0
            for i in range(1, 10):
                b1 = bars_buffer[-(i+1)]
                b2 = bars_buffer[-i]
                if (b1['close'] > b1['ema20'] and b2['close'] < b2['ema20']) or \
                   (b1['close'] < b1['ema20'] and b2['close'] > b2['ema20']):
                    crosses += 1
            if crosses >= 4:
                continue
        sm7_stats['nao_lateral'] += 1
        
        # Regime: barras de um lado da EMA20
        current_side = 1 if close > ema20 else -1
        if current_side == last_side:
            bars_one_side += 1
        else:
            bars_one_side = 1
            last_side = current_side
        
        # Consecutive trend bars
        range_size = high - low
        if range_size > 0:
            body_ratio = abs(close - open_) / range_size
            if body_ratio >= 0.50:
                bar_dir = 1 if close > open_ else -1
                if bar_dir == last_side:
                    consecutive_trend += 1
                else:
                    consecutive_trend = 0
            # doji não reseta
        
        # Regime check (trend_forte): bars_one_side >= N AND consecutive >= M
        # Testar com valores RELAXADOS
        if bars_one_side < 5:  # Muito relaxado
            continue
        if consecutive_trend < 2:  # Muito relaxado
            continue
        
        sm7_stats['regime_ativo'] += 1
        
        # Barra de ignição: corpo >= 0.55 (relaxado) + direção correta
        direction = last_side
        if range_size <= 0:
            continue
        
        body_ratio = abs(close - open_) / range_size
        is_bullish = close > open_
        
        if direction == 1 and not is_bullish:
            continue
        if direction == -1 and is_bullish:
            continue
        
        if body_ratio < 0.55:  # Relaxado de 0.70
            continue
        
        # Pavio contra
        if direction == 1:
            tail_contra = min(open_, close) - low
        else:
            tail_contra = high - max(open_, close)
        
        if range_size > 0 and tail_contra / range_size > 0.25:  # Relaxado de 0.15
            continue
        
        sm7_stats['ignition_bar'] += 1
        
        # Veto rubber band (relaxado)
        distance_ema20 = abs(close - ema20)
        if distance_ema20 > 3.0 * atr:  # Relaxado de 2.0
            continue
        
        sm7_stats['vetos_passaram'] += 1

print(f"\nPipeline SM7 (diagnóstico com filtros RELAXADOS):")
print(f"  Total barras:          {sm7_stats['total_bars']}")
print(f"  Horário válido:        {sm7_stats['horario_valido']} ({sm7_stats['horario_valido']/max(1,sm7_stats['total_bars'])*100:.1f}%)")
print(f"  Não lateral:           {sm7_stats['nao_lateral']} ({sm7_stats['nao_lateral']/max(1,sm7_stats['horario_valido'])*100:.1f}%)")
print(f"  Regime ativo:          {sm7_stats['regime_ativo']} ({sm7_stats['regime_ativo']/max(1,sm7_stats['nao_lateral'])*100:.1f}%)")
print(f"  Ignition bar:          {sm7_stats['ignition_bar']} ({sm7_stats['ignition_bar']/max(1,sm7_stats['regime_ativo'])*100:.1f}%)")
print(f"  Vetos passaram:        {sm7_stats['vetos_passaram']} ({sm7_stats['vetos_passaram']/max(1,sm7_stats['ignition_bar'])*100:.1f}%)")

# Projeção
total_dias = df['date'].nunique()
print(f"\n  Projeção SM7 (filtros relaxados): {sm7_stats['vetos_passaram']} sinais em {total_dias} dias = {sm7_stats['vetos_passaram']/total_dias:.1f} sinais/dia")
print(f"  Se 50% viram trades: ~{sm7_stats['vetos_passaram']*0.5:.0f} trades em 6 meses")
