"""
Debug SM8 — O TR é detectado (37.8% das barras), mas ZERO breakouts.
Hipótese: a barra atual está INCLUÍDA no cálculo do range, então nunca pode fechar ALÉM dele.
Solução: calcular range com window[:-1] (excluindo a barra atual).
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset, Bar, Indicators
from engines.data_engine import DataEngine
from datetime import time as dtime

de = DataEngine('/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet', Asset.WIN)
de.load()

total_bars = 0
tr_count = 0
breakout_up = 0
breakout_down = 0

bars_buffer = []
TR_MIN_BARS = 8
TR_MAX_AMP_ATR = 2.5
MIN_BREAKOUT_PCT = 0.15  # Relaxado para diagnóstico
MIN_BODY_PCT = 0.35  # Relaxado para diagnóstico

for bar, indicators, is_day_start, is_day_end in de.iterate_bars():
    total_bars += 1
    
    if is_day_start:
        bars_buffer = []
    
    bars_buffer.append(bar)
    if len(bars_buffer) > 30:
        bars_buffer.pop(0)
    
    # Precisamos de TR_MIN_BARS + 1 (as N barras anteriores + a barra atual)
    if len(bars_buffer) < TR_MIN_BARS + 1:
        continue
    
    atr = indicators.atr_14
    if atr <= 0:
        continue
    
    # CORREÇÃO: usar as barras ANTERIORES (excluindo a barra atual) para definir o range
    window = bars_buffer[-(TR_MIN_BARS + 1):-1]  # Últimas N barras ANTES da atual
    
    # 1. EMA flat
    ema_slope = abs(window[-1].close - window[0].close) / TR_MIN_BARS
    is_flat = ema_slope < 0.3 * atr
    
    # 2. Overlap
    overlap_count = 0
    for i in range(1, len(window)):
        prev = window[i-1]
        curr = window[i]
        overlap_high = min(prev.high, curr.high)
        overlap_low = max(prev.low, curr.low)
        overlap = max(0, overlap_high - overlap_low)
        min_range = min(prev.range_size, curr.range_size)
        if min_range > 0 and overlap / min_range >= 0.50:
            overlap_count += 1
    total_pairs = len(window) - 1
    has_overlap = total_pairs > 0 and overlap_count / total_pairs >= 0.60
    
    # 3. Reversals
    reversals = 0
    for i in range(1, len(window)):
        if (window[i].is_bullish and window[i-1].is_bearish) or \
           (window[i].is_bearish and window[i-1].is_bullish):
            reversals += 1
    has_reversals = reversals >= len(window) * 0.3
    
    # 4. Amplitude (do range ANTERIOR, sem a barra atual)
    range_high = max(b.high for b in window)
    range_low = min(b.low for b in window)
    amplitude = range_high - range_low
    amplitude_ok = amplitude <= TR_MAX_AMP_ATR * atr and amplitude > 0
    
    # Classificar
    is_in_tr = is_flat and has_overlap and has_reversals and amplitude_ok
    
    if is_in_tr:
        tr_count += 1
        
        # Agora a barra ATUAL pode romper o range definido pelas barras anteriores
        if bar.close > range_high:
            displacement = bar.close - range_high
            if displacement >= MIN_BREAKOUT_PCT * atr:
                if bar.range_size > 0 and bar.body_size / bar.range_size >= MIN_BODY_PCT:
                    breakout_up += 1
        
        if bar.close < range_low:
            displacement = range_low - bar.close
            if displacement >= MIN_BREAKOUT_PCT * atr:
                if bar.range_size > 0 and bar.body_size / bar.range_size >= MIN_BODY_PCT:
                    breakout_down += 1

print(f"Total barras: {total_bars}")
print(f"Em TR (range calculado SEM barra atual): {tr_count} ({100*tr_count/total_bars:.1f}%)")
print(f"Breakout UP: {breakout_up}")
print(f"Breakout DOWN: {breakout_down}")
print(f"TOTAL SINAIS: {breakout_up + breakout_down}")
print(f"\nProjeção: ~{(breakout_up + breakout_down) * 0.5:.0f} trades (50% descredenciam)")
