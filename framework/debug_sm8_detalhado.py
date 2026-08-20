"""
Debug SM8 — Verificar detecção de TR e breakout passo a passo
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset, Bar, Indicators
from engines.data_engine import DataEngine
from datetime import time as dtime

# Carregar dados
de = DataEngine('/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet', Asset.WIN)
de.load()

# Simular a detecção de TR manualmente
total_bars = 0
tr_count = 0
breakout_up = 0
breakout_down = 0
flat_count = 0
overlap_count_total = 0
reversal_count_total = 0
amplitude_count = 0

bars_buffer = []
TR_MIN_BARS = 8
TR_MAX_AMP_ATR = 2.5
MIN_BREAKOUT_PCT = 0.2
MIN_BODY_PCT = 0.40

for bar, indicators, is_day_start, is_day_end in de.iterate_bars():
    total_bars += 1
    
    if is_day_start:
        bars_buffer = []
    
    bars_buffer.append(bar)
    if len(bars_buffer) > 30:
        bars_buffer.pop(0)
    
    if len(bars_buffer) < TR_MIN_BARS:
        continue
    
    atr = indicators.atr_14
    if atr <= 0:
        continue
    
    window = bars_buffer[-TR_MIN_BARS:]
    
    # 1. EMA flat
    ema_slope = abs(window[-1].close - window[0].close) / TR_MIN_BARS
    is_flat = ema_slope < 0.3 * atr
    if is_flat:
        flat_count += 1
    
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
    if has_overlap:
        overlap_count_total += 1
    
    # 3. Reversals
    reversals = 0
    for i in range(1, len(window)):
        if (window[i].is_bullish and window[i-1].is_bearish) or \
           (window[i].is_bearish and window[i-1].is_bullish):
            reversals += 1
    has_reversals = reversals >= len(window) * 0.3
    if has_reversals:
        reversal_count_total += 1
    
    # 4. Amplitude
    range_high = max(b.high for b in window)
    range_low = min(b.low for b in window)
    amplitude = range_high - range_low
    amplitude_ok = amplitude <= TR_MAX_AMP_ATR * atr and amplitude > 0
    if amplitude_ok:
        amplitude_count += 1
    
    # ALL conditions
    is_in_tr = is_flat and has_overlap and has_reversals and amplitude_ok
    
    if is_in_tr:
        tr_count += 1
        
        # Verificar breakout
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
print(f"\n--- Filtros individuais (quantas barras passam cada um) ---")
print(f"  EMA flat: {flat_count} ({100*flat_count/total_bars:.1f}%)")
print(f"  Overlap OK: {overlap_count_total} ({100*overlap_count_total/total_bars:.1f}%)")
print(f"  Reversals OK: {reversal_count_total} ({100*reversal_count_total/total_bars:.1f}%)")
print(f"  Amplitude OK: {amplitude_count} ({100*amplitude_count/total_bars:.1f}%)")
print(f"\n--- Resultado combinado ---")
print(f"  Em TR (todos 4): {tr_count} ({100*tr_count/total_bars:.1f}%)")
print(f"  Breakout UP: {breakout_up}")
print(f"  Breakout DOWN: {breakout_down}")
print(f"  TOTAL SINAIS: {breakout_up + breakout_down}")

# Se TR é muito baixo, testar com critérios relaxados
if tr_count < 100:
    print(f"\n--- Teste com critérios relaxados ---")
    # Sem reversal
    tr_no_rev = 0
    for bar2, indicators2, _, _ in de.iterate_bars():
        pass  # Já iteramos, vamos usar os contadores
    
    # Flat + Overlap + Amplitude (sem reversal)
    print(f"  Flat + Overlap + Amplitude (sem reversal): seria ~{min(flat_count, overlap_count_total, amplitude_count)} barras")
    
    # Apenas Flat + Amplitude
    print(f"  Flat + Amplitude (sem overlap/reversal): seria ~{min(flat_count, amplitude_count)} barras")
