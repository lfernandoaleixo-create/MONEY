"""
Diagnóstico Barra a Barra — SM8 e SM9
=======================================
Identifica onde os sinais estão sendo bloqueados.
"""

import sys
import pandas as pd
from datetime import time as dtime
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset, Bar, Indicators, State
from engines.data_engine import DataEngine
from strategies.sm8_range_fader import SM8Base
from strategies.sm9_breakout_mode import SM9Base
from helpers.regime_classifier import classify_regime, MarketRegime


def diagnose_sm8():
    """Diagnóstico SM8: onde os sinais estão sendo bloqueados?"""
    print("=" * 60)
    print("DIAGNÓSTICO SM8 — RANGE FADER")
    print("=" * 60)
    
    # Carregar dados
    de = DataEngine('/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet', Asset.WIN)
    de.load()
    
    # Contadores
    total_bars = 0
    in_tr_count = 0
    breakout_up_count = 0
    breakout_down_count = 0
    body_filter_count = 0
    location_filter_count = 0
    time_filter_count = 0
    regime_invalid_count = 0
    atr_zero_count = 0
    range_invalid_count = 0
    
    bars_buffer = []
    
    for bar, indicators, is_day_start, is_day_end in de.iterate_bars():
        total_bars += 1
        bars_buffer.append(bar)
        if len(bars_buffer) > 30:
            bars_buffer.pop(0)
        
        if total_bars < 20:
            continue
        
        # Verificar se estamos em TR
        if indicators.is_trading_range:
            in_tr_count += 1
            
            # Verificar range válido
            if indicators.range_high <= 0 or indicators.range_low <= 0 or indicators.range_high <= indicators.range_low:
                range_invalid_count += 1
                continue
            
            # Verificar ATR
            atr = indicators.atr_14
            if atr <= 0:
                atr_zero_count += 1
                continue
            
            # Verificar horário
            t = bar.time_start
            if t < dtime(9, 15) or t > dtime(17, 0) or (dtime(12, 0) <= t <= dtime(13, 0)) or t >= dtime(17, 15):
                time_filter_count += 1
                continue
            
            # Verificar breakout para CIMA
            if bar.close > indicators.range_high:
                displacement = bar.close - indicators.range_high
                if displacement >= 0.3 * atr:
                    # Body ratio
                    if bar.range_size > 0 and bar.body_size / bar.range_size >= 0.50:
                        # Localização
                        if bar.close >= indicators.terco_superior:
                            breakout_up_count += 1
                        else:
                            location_filter_count += 1
                    else:
                        body_filter_count += 1
            
            # Verificar breakout para BAIXO
            if bar.close < indicators.range_low:
                displacement = indicators.range_low - bar.close
                if displacement >= 0.3 * atr:
                    if bar.range_size > 0 and bar.body_size / bar.range_size >= 0.50:
                        if bar.close <= indicators.terco_inferior:
                            breakout_down_count += 1
                        else:
                            location_filter_count += 1
                    else:
                        body_filter_count += 1
    
    print(f"\nTotal barras: {total_bars}")
    print(f"Barras em TR: {in_tr_count} ({100*in_tr_count/total_bars:.1f}%)")
    print(f"Range inválido: {range_invalid_count}")
    print(f"ATR zero: {atr_zero_count}")
    print(f"Filtro horário: {time_filter_count}")
    print(f"Breakouts para CIMA (passaram todos filtros): {breakout_up_count}")
    print(f"Breakouts para BAIXO (passaram todos filtros): {breakout_down_count}")
    print(f"Total breakouts válidos: {breakout_up_count + breakout_down_count}")
    print(f"Bloqueados por body ratio: {body_filter_count}")
    print(f"Bloqueados por localização: {location_filter_count}")
    
    # Diagnóstico adicional: o que é is_trading_range?
    print(f"\n--- Análise do is_trading_range ---")
    print(f"Se is_trading_range=True em {in_tr_count} barras ({100*in_tr_count/total_bars:.1f}%), ")
    print(f"mas breakouts válidos = {breakout_up_count + breakout_down_count},")
    print(f"o problema pode ser:")
    if in_tr_count == 0:
        print("  → is_trading_range NUNCA é True! O Data Engine não está classificando TR.")
    elif breakout_up_count + breakout_down_count == 0:
        print("  → Nenhuma barra fecha ALÉM do range_high/range_low.")
        print("    Isso é impossível se o range é definido corretamente.")
        print("    POSSÍVEL BUG: range_high/low estão sendo atualizados INCLUINDO a barra atual.")


def diagnose_sm9():
    """Diagnóstico SM9: onde os sinais estão sendo bloqueados?"""
    print("\n" + "=" * 60)
    print("DIAGNÓSTICO SM9 — BREAKOUT MODE")
    print("=" * 60)
    
    # Carregar dados
    de = DataEngine('/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet', Asset.WIN)
    de.load()
    
    # Contadores
    total_bars = 0
    compression_found = 0
    compression_too_small = 0
    compression_too_wide = 0
    overlap_fail = 0
    time_filter = 0
    middle_tr_veto = 0
    
    bars_buffer = []
    
    for bar, indicators, is_day_start, is_day_end in de.iterate_bars():
        total_bars += 1
        bars_buffer.append(bar)
        if len(bars_buffer) > 30:
            bars_buffer.pop(0)
        
        if total_bars < 20:
            continue
        
        atr = indicators.atr_14
        if atr <= 0:
            continue
        
        # Verificar horário
        t = bar.time_start
        if t < dtime(9, 15) or t > dtime(17, 0) or (dtime(12, 0) <= t <= dtime(13, 0)) or t >= dtime(17, 15):
            time_filter += 1
            continue
        
        # Tentar detectar compressão com diferentes janelas
        found_any = False
        for window_size in range(5, min(21, len(bars_buffer) + 1)):
            window = bars_buffer[-window_size:]
            
            # Amplitude
            window_high = max(b.high for b in window)
            window_low = min(b.low for b in window)
            amplitude = window_high - window_low
            
            # Critério 1: Amplitude apertada
            if amplitude >= 1.0 * atr:
                compression_too_wide += 1
                continue
            
            # Critério 2: Amplitude mínima
            if amplitude < 300:  # WIN_MIN_COMPRESSION_PTS
                compression_too_small += 1
                continue
            
            # Critério 3: Overlap
            overlap_count = 0
            for i in range(1, len(window)):
                prev = window[i-1]
                curr = window[i]
                overlap_high = min(prev.high, curr.high)
                overlap_low = max(prev.low, curr.low)
                overlap = max(0, overlap_high - overlap_low)
                min_range = min(prev.range_size, curr.range_size)
                if min_range > 0 and overlap / min_range >= 0.60:
                    overlap_count += 1
            
            total_pairs = len(window) - 1
            if total_pairs > 0 and overlap_count / total_pairs >= 0.70:
                found_any = True
                break
            else:
                overlap_fail += 1
        
        if found_any:
            compression_found += 1
    
    print(f"\nTotal barras: {total_bars}")
    print(f"Filtro horário: {time_filter}")
    print(f"Compressões encontradas: {compression_found}")
    print(f"Rejeitadas por amplitude > 1.0 ATR: {compression_too_wide}")
    print(f"Rejeitadas por amplitude < 300 pts: {compression_too_small}")
    print(f"Rejeitadas por overlap insuficiente: {overlap_fail}")
    
    if compression_found == 0:
        print("\n  → NENHUMA compressão encontrada!")
        print("    Possíveis causas:")
        print("    1. compression_max_range_atr=1.0 é muito restritivo")
        print("    2. WIN_MIN_COMPRESSION_PTS=300 é muito alto")
        print("    3. compression_min_overlap=0.60 + 70% threshold é muito exigente")
    else:
        print(f"\n  → {compression_found} compressões ({compression_found/(total_bars-20)*100:.2f}% das barras)")
        print(f"    Se cada compressão gera 1 OCO com ~50% fill rate → ~{compression_found//2} trades esperados")


if __name__ == '__main__':
    diagnose_sm8()
    diagnose_sm9()
