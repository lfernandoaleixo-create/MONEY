"""
Diagnóstico SM2 — Testar is_bandeira diretamente com dados reais.
Encontrar candles de força e verificar por que a bandeira não se forma.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.models import Asset, Bar, Indicators
from engines.data_engine import DataEngine
from helpers.pattern_detection import is_bandeira

# Carregar dados
de = DataEngine('/tmp/IS_WIN_concat.parquet', Asset.WIN)
de.load()

# Coletar todas as barras e indicadores
all_bars = []
for bar, indicators, is_new_day, is_day_end in de.iterate_bars():
    all_bars.append(bar)

print(f"Total barras: {len(all_bars)}")

# Encontrar candles de força (range >= 150, body >= 70%)
force_indices = []
for i, bar in enumerate(all_bars):
    if bar.range_size >= 150 and abs(bar.close - bar.open) / bar.range_size >= 0.70:
        direction = 1 if bar.close > bar.open else -1
        force_indices.append((i, bar, direction))

print(f"Candles de força: {len(force_indices)}")

# Para cada candle de força, testar is_bandeira com 2, 3, 4 barras seguintes
bandeira_valid_count = 0
fail_reasons = {
    'too_few_recuo': 0,      # Menos de 2 barras de recuo (rompeu cedo)
    'depth_violation': 0,     # Profundidade > 50%
    'ordering_fail': 0,       # Não forma trendline
    'valid': 0,
}

for idx, (i, force_bar, direction) in enumerate(force_indices[:200]):  # Primeiros 200
    # Testar com 2, 3, 4 barras
    found_valid = False
    for n_bars in [2, 3, 4]:
        next_bars = all_bars[i+1:i+1+n_bars]
        if len(next_bars) < 2:
            continue
        
        result = is_bandeira(
            bars_after_force=next_bars,
            force_bar=force_bar,
            force_direction=direction,
            max_candles=6,
            max_depth_pct=0.60,
        )
        
        if result.is_valid:
            found_valid = True
            break
    
    if found_valid:
        fail_reasons['valid'] += 1
    else:
        # Diagnosticar por que falha com 4 barras
        next_bars = all_bars[i+1:i+5]
        if len(next_bars) < 2:
            fail_reasons['too_few_recuo'] += 1
            continue
        
        # Contar barras de recuo (que não rompem)
        recuo_bars = []
        for b in next_bars:
            if direction == 1:
                if b.high <= force_bar.high:
                    recuo_bars.append(b)
                else:
                    break
            else:
                if b.low >= force_bar.low:
                    recuo_bars.append(b)
                else:
                    break
        
        if len(recuo_bars) < 2:
            fail_reasons['too_few_recuo'] += 1
        else:
            # Verificar profundidade
            if direction == 1:
                depth_limit = force_bar.low + (force_bar.range_size * 0.40)  # 60% depth
                base = min(b.low for b in recuo_bars)
                if base < depth_limit:
                    fail_reasons['depth_violation'] += 1
                else:
                    fail_reasons['ordering_fail'] += 1
            else:
                depth_limit = force_bar.high - (force_bar.range_size * 0.40)
                base = max(b.high for b in recuo_bars)
                if base > depth_limit:
                    fail_reasons['depth_violation'] += 1
                else:
                    fail_reasons['ordering_fail'] += 1

print("\n" + "=" * 60)
print("  DIAGNÓSTICO is_bandeira() — Primeiros 200 candles de força")
print("=" * 60)
total = sum(fail_reasons.values())
for reason, count in fail_reasons.items():
    pct = count / total * 100 if total > 0 else 0
    print(f"  {reason:<20}: {count:>5} ({pct:>5.1f}%)")
print(f"\n  Taxa de formação de bandeira: {fail_reasons['valid']}/{total} = {fail_reasons['valid']/total*100:.1f}%")
