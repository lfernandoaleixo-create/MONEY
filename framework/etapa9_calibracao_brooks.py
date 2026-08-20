"""
Etapa 9 — Calibração Estatística do Classificador de 6 Estados do Brooks
==========================================================================
OBJETIVO: Analisar a distribuição REAL das métricas de contexto nos 18 meses
de dados para definir thresholds precisos baseados em dados, não em suposições.

METODOLOGIA:
1. Para CADA barra dos 18 meses, calcular todas as métricas de contexto
2. Analisar percentis e distribuição de cada métrica
3. Cruzar métricas com o que o Al Brooks descreve para cada estado
4. Definir thresholds baseados nos quartis reais dos dados

MÉTRICAS CALCULADAS (para cada barra, usando janela de 20 barras):
- amplitude_atr: Amplitude total da janela / ATR14
- overlap_pct: % de pares de barras com overlap >= 50%
- distance_ema_atr: Distância do close à EMA20 / ATR14
- abs_slope: |Slope| da EMA20 (em ATRs)
- dominance: % de barras do lado dominante da EMA20
- avg_bar_range_atr: Range médio das barras / ATR14
- trend_bars_consecutive: Barras de tendência consecutivas no final
- pullback_depth: Profundidade do pullback (0=no extremo, 1=reverteu tudo)
"""

import sys
import numpy as np
import pandas as pd
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

from datetime import date
START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)

WINDOW_SIZE = 20  # Barras para classificar contexto


def compute_context_metrics(bars_window, atr, ema20):
    """
    Calcula TODAS as métricas de contexto para uma janela de barras.
    Retorna um dict com cada métrica.
    """
    n = len(bars_window)
    if n < 10 or atr <= 0 or ema20 <= 0:
        return None
    
    # 1. Amplitude total (em ATRs)
    max_high = max(b['high'] for b in bars_window)
    min_low = min(b['low'] for b in bars_window)
    amplitude = max_high - min_low
    amplitude_atr = amplitude / atr
    
    # 2. Overlap entre barras consecutivas
    overlap_count = 0
    total_pairs = n - 1
    for i in range(1, n):
        prev = bars_window[i-1]
        curr = bars_window[i]
        overlap_high = min(prev['high'], curr['high'])
        overlap_low = max(prev['low'], curr['low'])
        overlap = max(0, overlap_high - overlap_low)
        prev_range = prev['high'] - prev['low']
        curr_range = curr['high'] - curr['low']
        min_range = min(prev_range, curr_range)
        if min_range > 0 and overlap / min_range >= 0.50:
            overlap_count += 1
    overlap_pct = overlap_count / total_pairs if total_pairs > 0 else 0
    
    # 3. Distância do último close à EMA20 (em ATRs)
    last_close = bars_window[-1]['close']
    distance_ema_atr = abs(last_close - ema20) / atr
    
    # 4. Slope da EMA20 (em ATRs por 10 barras)
    closes = [b['close'] for b in bars_window]
    if n >= 10:
        avg_recent = np.mean(closes[-5:])
        avg_old = np.mean(closes[:5])
        slope = (avg_recent - avg_old) / atr
    else:
        slope = 0
    abs_slope = abs(slope)
    
    # 5. Dominância direcional (% barras do lado dominante da EMA20)
    bars_above = sum(1 for b in bars_window if b['close'] > ema20)
    bars_below = n - bars_above
    dominance = max(bars_above, bars_below) / n
    
    # 6. Range médio das barras (em ATRs)
    bar_ranges = [b['high'] - b['low'] for b in bars_window]
    avg_bar_range_atr = np.mean(bar_ranges) / atr
    
    # 7. Barras de tendência consecutivas no final
    trend_bars = 0
    last_dir = 0
    for b in reversed(bars_window):
        body = abs(b['close'] - b['open'])
        bar_range = b['high'] - b['low']
        if bar_range > 0 and body / bar_range >= 0.55:
            direction = 1 if b['close'] > b['open'] else -1
            if last_dir == 0:
                last_dir = direction
                trend_bars = 1
            elif direction == last_dir:
                trend_bars += 1
            else:
                break
        else:
            break
    
    # 8. Pullback depth
    if amplitude > 0:
        if bars_above >= bars_below:
            pullback_depth = (max_high - last_close) / amplitude
        else:
            pullback_depth = (last_close - min_low) / amplitude
    else:
        pullback_depth = 0.5
    
    # 9. Barras com corpo > 60% do range (barras de tendência vs doji)
    trend_bar_pct = sum(1 for b in bars_window 
                        if (b['high'] - b['low']) > 0 and 
                        abs(b['close'] - b['open']) / (b['high'] - b['low']) >= 0.60) / n
    
    # 10. Maior barra da janela (em ATRs) e se é a última
    max_bar_range = max(bar_ranges)
    max_bar_atr = max_bar_range / atr
    last_bar_range = bars_window[-1]['high'] - bars_window[-1]['low']
    is_last_bar_largest = (last_bar_range >= max_bar_range * 0.90)
    
    # 11. Contagem de barras que cruzam a EMA20 (indicador de lateralização)
    ema_crosses = 0
    for i in range(1, n):
        prev_side = 1 if bars_window[i-1]['close'] > ema20 else -1
        curr_side = 1 if bars_window[i]['close'] > ema20 else -1
        if prev_side != curr_side:
            ema_crosses += 1
    ema_cross_rate = ema_crosses / (n - 1) if n > 1 else 0
    
    return {
        'amplitude_atr': amplitude_atr,
        'overlap_pct': overlap_pct,
        'distance_ema_atr': distance_ema_atr,
        'abs_slope': abs_slope,
        'dominance': dominance,
        'avg_bar_range_atr': avg_bar_range_atr,
        'trend_bars_consecutive': trend_bars,
        'pullback_depth': pullback_depth,
        'trend_bar_pct': trend_bar_pct,
        'max_bar_atr': max_bar_atr,
        'is_last_bar_largest': is_last_bar_largest,
        'ema_cross_rate': ema_cross_rate,
    }


def analyze_asset(df, asset_name):
    """Analisa todas as barras de um ativo e retorna métricas."""
    print(f"\n  Processando {asset_name} ({len(df)} barras)...")
    
    df = df.copy().sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    # Calcular ATR14 e EMA20
    df['range'] = df['high'] - df['low']
    df['prev_close'] = df['close'].shift(1)
    df['tr'] = df.apply(lambda r: max(
        r['high'] - r['low'],
        abs(r['high'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low'],
        abs(r['low'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low']
    ), axis=1)
    df['atr_14'] = df['tr'].ewm(span=14, adjust=False).mean()
    df['ema_20'] = df['close'].ewm(span=20, adjust=False).mean()
    
    # Converter para lista de dicts para processamento
    records = df.to_dict('records')
    
    all_metrics = []
    
    # Para cada barra (a partir da 20ª), calcular métricas de contexto
    for i in range(WINDOW_SIZE, len(records)):
        window = records[i - WINDOW_SIZE:i]
        atr = records[i]['atr_14']
        ema20 = records[i]['ema_20']
        
        if atr <= 0 or ema20 <= 0:
            continue
        
        metrics = compute_context_metrics(window, atr, ema20)
        if metrics:
            all_metrics.append(metrics)
    
    print(f"    {len(all_metrics)} janelas analisadas")
    return all_metrics


def main():
    print("=" * 70)
    print("CALIBRAÇÃO ESTATÍSTICA — MÉTRICAS DE CONTEXTO (18 MESES)")
    print("=" * 70)
    
    # Carregar dados
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    
    # Analisar cada ativo
    metrics_win = analyze_asset(df_win, 'WIN')
    metrics_wdo = analyze_asset(df_wdo, 'WDO')
    
    # Combinar
    all_metrics = metrics_win + metrics_wdo
    df_metrics = pd.DataFrame(all_metrics)
    
    print(f"\n  Total de janelas analisadas: {len(df_metrics)}")
    
    # === ANÁLISE ESTATÍSTICA ===
    print("\n" + "=" * 70)
    print("DISTRIBUIÇÃO ESTATÍSTICA DAS MÉTRICAS DE CONTEXTO")
    print("=" * 70)
    
    percentiles = [5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95]
    
    for col in ['amplitude_atr', 'overlap_pct', 'distance_ema_atr', 'abs_slope',
                'dominance', 'avg_bar_range_atr', 'trend_bars_consecutive',
                'pullback_depth', 'trend_bar_pct', 'max_bar_atr', 'ema_cross_rate']:
        print(f"\n--- {col} ---")
        vals = df_metrics[col]
        print(f"  Mean: {vals.mean():.4f}  |  Std: {vals.std():.4f}  |  Min: {vals.min():.4f}  |  Max: {vals.max():.4f}")
        pcts = np.percentile(vals, percentiles)
        pct_str = "  Percentis: " + " | ".join(f"P{p}={v:.3f}" for p, v in zip(percentiles, pcts))
        print(pct_str)
    
    # === PROPOSTA DE THRESHOLDS BASEADOS NOS DADOS ===
    print("\n" + "=" * 70)
    print("PROPOSTA DE THRESHOLDS CALIBRADOS")
    print("=" * 70)
    
    # TIGHT_TR: Overlap alto + amplitude baixa + slope flat + muitos cruzamentos da EMA
    # Hipótese: P75 do overlap + P25 da amplitude + P25 do slope
    p75_overlap = np.percentile(df_metrics['overlap_pct'], 75)
    p25_amplitude = np.percentile(df_metrics['amplitude_atr'], 25)
    p25_slope = np.percentile(df_metrics['abs_slope'], 25)
    p75_ema_cross = np.percentile(df_metrics['ema_cross_rate'], 75)
    
    print(f"\n  TIGHT_TR (Arame Farpado / Consolidação Apertada):")
    print(f"    overlap_pct >= {p75_overlap:.3f} (P75)")
    print(f"    amplitude_atr <= {p25_amplitude:.3f} (P25)")
    print(f"    abs_slope <= {p25_slope:.3f} (P25)")
    print(f"    ema_cross_rate >= {p75_ema_cross:.3f} (P75)")
    
    # SPIKE: Muitas barras de tendência + preço longe da EMA + slope forte
    p90_slope = np.percentile(df_metrics['abs_slope'], 90)
    p90_distance = np.percentile(df_metrics['distance_ema_atr'], 90)
    p90_trend_bars = np.percentile(df_metrics['trend_bars_consecutive'], 90)
    
    print(f"\n  SPIKE (Rompimento Forte):")
    print(f"    abs_slope >= {p90_slope:.3f} (P90)")
    print(f"    distance_ema_atr >= {p90_distance:.3f} (P90)")
    print(f"    trend_bars_consecutive >= {p90_trend_bars:.0f} (P90)")
    
    # SMALL_PULLBACK: Dominância alta + slope forte + preço perto da EMA + pullback raso
    p75_dominance = np.percentile(df_metrics['dominance'], 75)
    p75_slope = np.percentile(df_metrics['abs_slope'], 75)
    p25_distance = np.percentile(df_metrics['distance_ema_atr'], 25)
    p25_pullback = np.percentile(df_metrics['pullback_depth'], 25)
    
    print(f"\n  SMALL_PULLBACK (Tendência Forte com Pullbacks Rasos):")
    print(f"    dominance >= {p75_dominance:.3f} (P75)")
    print(f"    abs_slope >= {p75_slope:.3f} (P75)")
    print(f"    distance_ema_atr <= {p25_distance:.3f} (P25)")
    print(f"    pullback_depth <= {p25_pullback:.3f} (P25)")
    
    # BROAD_TR: Amplitude grande + slope flat + dominância baixa
    p75_amplitude = np.percentile(df_metrics['amplitude_atr'], 75)
    p50_slope = np.percentile(df_metrics['abs_slope'], 50)
    p50_dominance = np.percentile(df_metrics['dominance'], 50)
    
    print(f"\n  BROAD_TR (Lateralização Ampla):")
    print(f"    amplitude_atr >= {p75_amplitude:.3f} (P75)")
    print(f"    abs_slope <= {p50_slope:.3f} (P50)")
    print(f"    dominance <= {p50_dominance:.3f} (P50)")
    
    # CLIMAX: Barra gigante no final + tendência prévia
    p95_max_bar = np.percentile(df_metrics['max_bar_atr'], 95)
    
    print(f"\n  CLIMAX (Exaustão):")
    print(f"    max_bar_atr >= {p95_max_bar:.3f} (P95)")
    print(f"    is_last_bar_largest == True")
    print(f"    trend_bars_consecutive >= 2")
    
    # BROAD_CHANNEL: O que sobra (tendência moderada)
    print(f"\n  BROAD_CHANNEL (Canal Amplo / Default):")
    print(f"    Tudo que não se encaixa nos 5 estados acima")
    
    # === VERIFICAR QUANTAS BARRAS CAIRIAM EM CADA ESTADO COM OS NOVOS THRESHOLDS ===
    print("\n" + "=" * 70)
    print("SIMULAÇÃO DE DISTRIBUIÇÃO COM THRESHOLDS CALIBRADOS")
    print("=" * 70)
    
    state_counts = defaultdict(int)
    
    for _, row in df_metrics.iterrows():
        # CLIMAX
        if (row['max_bar_atr'] >= p95_max_bar and 
            row['is_last_bar_largest'] and 
            row['trend_bars_consecutive'] >= 2):
            state_counts['CLIMAX'] += 1
            continue
        
        # SPIKE
        if (row['abs_slope'] >= p90_slope and 
            row['distance_ema_atr'] >= p90_distance and
            row['trend_bars_consecutive'] >= max(2, p90_trend_bars)):
            state_counts['SPIKE'] += 1
            continue
        
        # TIGHT_TR
        if (row['overlap_pct'] >= p75_overlap and 
            row['amplitude_atr'] <= p25_amplitude and
            row['abs_slope'] <= p25_slope):
            state_counts['TIGHT_TR'] += 1
            continue
        
        # SMALL_PULLBACK
        if (row['dominance'] >= p75_dominance and 
            row['abs_slope'] >= p75_slope and
            row['pullback_depth'] <= p25_pullback):
            state_counts['SMALL_PULLBACK'] += 1
            continue
        
        # BROAD_TR
        if (row['amplitude_atr'] >= p75_amplitude and 
            row['abs_slope'] <= p50_slope and
            row['dominance'] <= p50_dominance):
            state_counts['BROAD_TR'] += 1
            continue
        
        # BROAD_CHANNEL (default)
        state_counts['BROAD_CHANNEL'] += 1
    
    total = sum(state_counts.values())
    print(f"\n  Distribuição esperada com novos thresholds:")
    for state in ['SPIKE', 'SMALL_PULLBACK', 'BROAD_CHANNEL', 'TIGHT_TR', 'BROAD_TR', 'CLIMAX']:
        count = state_counts.get(state, 0)
        pct = count / total * 100 if total > 0 else 0
        print(f"    {state:<18}: {count:>6} barras ({pct:>5.1f}%)")
    
    # === SALVAR THRESHOLDS CALIBRADOS ===
    thresholds = {
        'TIGHT_TR': {
            'overlap_pct_min': round(p75_overlap, 4),
            'amplitude_atr_max': round(p25_amplitude, 4),
            'abs_slope_max': round(p25_slope, 4),
            'ema_cross_rate_min': round(p75_ema_cross, 4),
        },
        'SPIKE': {
            'abs_slope_min': round(p90_slope, 4),
            'distance_ema_atr_min': round(p90_distance, 4),
            'trend_bars_min': int(max(2, p90_trend_bars)),
        },
        'SMALL_PULLBACK': {
            'dominance_min': round(p75_dominance, 4),
            'abs_slope_min': round(p75_slope, 4),
            'pullback_depth_max': round(p25_pullback, 4),
        },
        'BROAD_TR': {
            'amplitude_atr_min': round(p75_amplitude, 4),
            'abs_slope_max': round(p50_slope, 4),
            'dominance_max': round(p50_dominance, 4),
        },
        'CLIMAX': {
            'max_bar_atr_min': round(p95_max_bar, 4),
            'is_last_bar_largest': True,
            'trend_bars_min': 2,
        },
    }
    
    import json
    output_path = '/home/ubuntu/projeto_trading/etapa9_thresholds_calibrados.json'
    with open(output_path, 'w') as f:
        json.dump(thresholds, f, indent=2)
    
    print(f"\n  Thresholds salvos em: {output_path}")
    
    # === ANÁLISE ADICIONAL: Correlação entre métricas ===
    print("\n" + "=" * 70)
    print("CORRELAÇÃO ENTRE MÉTRICAS (Top 10 pares)")
    print("=" * 70)
    
    corr = df_metrics[['amplitude_atr', 'overlap_pct', 'distance_ema_atr', 
                        'abs_slope', 'dominance', 'avg_bar_range_atr',
                        'trend_bars_consecutive', 'pullback_depth', 
                        'trend_bar_pct', 'ema_cross_rate']].corr()
    
    # Extrair pares com maior correlação absoluta
    pairs = []
    cols = corr.columns
    for i in range(len(cols)):
        for j in range(i+1, len(cols)):
            pairs.append((cols[i], cols[j], corr.iloc[i, j]))
    
    pairs.sort(key=lambda x: abs(x[2]), reverse=True)
    print(f"\n  {'Métrica 1':<25} {'Métrica 2':<25} {'Correlação':>12}")
    print(f"  {'-'*25} {'-'*25} {'-'*12}")
    for m1, m2, c in pairs[:10]:
        print(f"  {m1:<25} {m2:<25} {c:>12.4f}")
    
    print("\n" + "=" * 70)
    print("CALIBRAÇÃO CONCLUÍDA")
    print("=" * 70)


if __name__ == '__main__':
    main()
