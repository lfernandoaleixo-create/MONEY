"""
Etapa 9 — Análise Profunda: WIN vs WDO — Dinâmicas Distintas
==============================================================
OBJETIVO: Entender como WIN e WDO se comportam de forma DIFERENTE
para calibrar thresholds separados e criar um classificador realista.

ABORDAGEM:
1. Para cada DIA, classificar o "tipo de dia" usando métricas do dia inteiro
2. Analisar como os estados se distribuem INTRADAY (por hora)
3. Comparar WIN vs WDO em cada dimensão
4. Usar janelas de 5, 10 e 20 barras para ver como o estado MUDA ao longo do dia

INSIGHT CHAVE: O mercado NÃO fica em um único estado o dia inteiro.
Ele pode começar em SPIKE (abertura forte), passar para SMALL_PULLBACK,
depois entrar em TIGHT_TR no meio do dia, e fechar em BROAD_TR.
O classificador precisa capturar essas TRANSIÇÕES.
"""

import sys
import numpy as np
import pandas as pd
from collections import defaultdict
from datetime import date

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)


def compute_window_metrics(bars, atr):
    """Calcula métricas para uma janela de barras."""
    n = len(bars)
    if n < 3 or atr <= 0:
        return None
    
    # Amplitude
    max_high = bars['high'].max()
    min_low = bars['low'].min()
    amplitude_atr = (max_high - min_low) / atr
    
    # Overlap (% de pares com overlap >= 50%)
    overlap_count = 0
    highs = bars['high'].values
    lows = bars['low'].values
    for i in range(1, n):
        ov_high = min(highs[i-1], highs[i])
        ov_low = max(lows[i-1], lows[i])
        overlap = max(0, ov_high - ov_low)
        r1 = highs[i-1] - lows[i-1]
        r2 = highs[i] - lows[i]
        min_r = min(r1, r2)
        if min_r > 0 and overlap / min_r >= 0.50:
            overlap_count += 1
    overlap_pct = overlap_count / (n - 1)
    
    # Slope (diferença entre média das últimas N/3 barras vs primeiras N/3)
    third = max(2, n // 3)
    closes = bars['close'].values
    avg_start = np.mean(closes[:third])
    avg_end = np.mean(closes[-third:])
    slope_atr = (avg_end - avg_start) / atr
    abs_slope = abs(slope_atr)
    
    # Direção do slope
    slope_direction = 1 if slope_atr > 0 else -1
    
    # Barras de tendência (corpo >= 55% do range)
    bodies = abs(bars['close'].values - bars['open'].values)
    ranges = bars['high'].values - bars['low'].values
    trend_bar_mask = np.where(ranges > 0, bodies / ranges >= 0.55, False)
    trend_bar_pct = trend_bar_mask.sum() / n
    
    # Barras de tendência na direção dominante
    bull_bars = ((bars['close'] > bars['open']) & (bodies / np.maximum(ranges, 0.01) >= 0.55)).sum()
    bear_bars = ((bars['close'] < bars['open']) & (bodies / np.maximum(ranges, 0.01) >= 0.55)).sum()
    directional_strength = abs(bull_bars - bear_bars) / max(1, bull_bars + bear_bars)
    
    # Consecutividade (barras consecutivas na mesma direção no final)
    consecutive = 0
    last_dir = 0
    for i in range(n-1, -1, -1):
        if ranges[i] > 0 and bodies[i] / ranges[i] >= 0.55:
            d = 1 if closes[i] > bars['open'].values[i] else -1
            if last_dir == 0:
                last_dir = d
                consecutive = 1
            elif d == last_dir:
                consecutive += 1
            else:
                break
        else:
            break
    
    # Distância do último close à média da janela (em ATRs)
    mean_price = np.mean(closes)
    distance_mean_atr = abs(closes[-1] - mean_price) / atr
    
    # Range médio das barras vs ATR
    avg_bar_range = np.mean(ranges) / atr
    
    # Variância dos closes (normalizada pelo ATR)
    close_volatility = np.std(closes) / atr
    
    # Higher highs / Lower lows (tendência estrutural)
    hh_count = sum(1 for i in range(1, n) if highs[i] > highs[i-1])
    ll_count = sum(1 for i in range(1, n) if lows[i] < lows[i-1])
    hh_pct = hh_count / (n - 1)
    ll_pct = ll_count / (n - 1)
    
    # Estrutura de tendência: HH+HL (alta) ou LH+LL (baixa)
    hl_count = sum(1 for i in range(1, n) if lows[i] > lows[i-1])
    lh_count = sum(1 for i in range(1, n) if highs[i] < highs[i-1])
    
    trend_structure = max(
        (hh_count + hl_count) / (2 * (n-1)),  # Tendência de alta
        (ll_count + lh_count) / (2 * (n-1))   # Tendência de baixa
    )
    
    return {
        'amplitude_atr': amplitude_atr,
        'overlap_pct': overlap_pct,
        'abs_slope': abs_slope,
        'slope_direction': slope_direction,
        'trend_bar_pct': trend_bar_pct,
        'directional_strength': directional_strength,
        'consecutive': consecutive,
        'distance_mean_atr': distance_mean_atr,
        'avg_bar_range': avg_bar_range,
        'close_volatility': close_volatility,
        'hh_pct': hh_pct,
        'll_pct': ll_pct,
        'trend_structure': trend_structure,
    }


def analyze_intraday_states(df, asset_name):
    """
    Analisa como as métricas mudam ao longo do dia para cada ativo.
    Usa janela de 10 barras (50 min) que é mais sensível a mudanças.
    """
    print(f"\n{'='*60}")
    print(f"  ANÁLISE INTRADAY: {asset_name}")
    print(f"{'='*60}")
    
    df = df.copy().sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    # ATR14
    df['prev_close'] = df['close'].shift(1)
    df['tr'] = df.apply(lambda r: max(
        r['high'] - r['low'],
        abs(r['high'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low'],
        abs(r['low'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low']
    ), axis=1)
    df['atr_14'] = df['tr'].ewm(span=14, adjust=False).mean()
    
    # Extrair hora
    df['hour'] = df['time_start'].apply(lambda x: int(str(x).split(':')[0]) if ':' in str(x) else 9)
    
    # Agrupar por dia
    if hasattr(df['date'].iloc[0], 'strftime'):
        df['date_str'] = df['date'].apply(lambda x: x.strftime('%Y-%m-%d') if hasattr(x, 'strftime') else str(x)[:10])
    else:
        df['date_str'] = df['date'].astype(str).str[:10]
    
    days = df.groupby('date_str')
    
    # Para cada dia, calcular métricas com janela de 10 barras a cada barra
    all_metrics_by_hour = defaultdict(list)
    all_metrics_flat = []
    
    day_count = 0
    for day_str, day_df in days:
        day_df = day_df.sort_values('bar_number').reset_index(drop=True)
        if len(day_df) < 15:
            continue
        day_count += 1
        
        for i in range(10, len(day_df)):
            window = day_df.iloc[i-10:i]
            atr = day_df.iloc[i]['atr_14']
            hour = day_df.iloc[i]['hour']
            
            metrics = compute_window_metrics(window, atr)
            if metrics:
                metrics['hour'] = hour
                metrics['day'] = day_str
                metrics['bar_idx'] = i
                all_metrics_by_hour[hour].append(metrics)
                all_metrics_flat.append(metrics)
    
    print(f"  Dias analisados: {day_count}")
    print(f"  Janelas calculadas: {len(all_metrics_flat)}")
    
    # === ESTATÍSTICAS POR HORA ===
    print(f"\n  --- Métricas por Hora (Janela 10 barras) ---")
    print(f"  {'Hora':<6} {'Ampl_ATR':>9} {'Overlap%':>9} {'|Slope|':>9} {'TrendBar%':>10} {'DirStr':>8} {'Consec':>7} {'TrendStruct':>12}")
    print(f"  {'-'*6} {'-'*9} {'-'*9} {'-'*9} {'-'*10} {'-'*8} {'-'*7} {'-'*12}")
    
    for hour in sorted(all_metrics_by_hour.keys()):
        metrics_list = all_metrics_by_hour[hour]
        if not metrics_list:
            continue
        
        avg_amp = np.mean([m['amplitude_atr'] for m in metrics_list])
        avg_ov = np.mean([m['overlap_pct'] for m in metrics_list])
        avg_slope = np.mean([m['abs_slope'] for m in metrics_list])
        avg_tb = np.mean([m['trend_bar_pct'] for m in metrics_list])
        avg_ds = np.mean([m['directional_strength'] for m in metrics_list])
        avg_cons = np.mean([m['consecutive'] for m in metrics_list])
        avg_ts = np.mean([m['trend_structure'] for m in metrics_list])
        
        print(f"  {hour:>4}h  {avg_amp:>9.3f} {avg_ov:>9.3f} {avg_slope:>9.3f} {avg_tb:>10.3f} {avg_ds:>8.3f} {avg_cons:>7.2f} {avg_ts:>12.3f}")
    
    # === DISTRIBUIÇÃO GLOBAL ===
    df_m = pd.DataFrame(all_metrics_flat)
    
    print(f"\n  --- Percentis Globais ({asset_name}) ---")
    for col in ['amplitude_atr', 'overlap_pct', 'abs_slope', 'trend_bar_pct', 
                'directional_strength', 'consecutive', 'distance_mean_atr', 'trend_structure']:
        vals = df_m[col]
        p20 = np.percentile(vals, 20)
        p40 = np.percentile(vals, 40)
        p60 = np.percentile(vals, 60)
        p80 = np.percentile(vals, 80)
        print(f"    {col:<22}: P20={p20:.3f} | P40={p40:.3f} | P60={p60:.3f} | P80={p80:.3f}")
    
    return df_m


def compare_assets(df_win_metrics, df_wdo_metrics):
    """Compara as distribuições entre WIN e WDO."""
    print(f"\n{'='*60}")
    print(f"  COMPARAÇÃO WIN vs WDO")
    print(f"{'='*60}")
    
    print(f"\n  {'Métrica':<22} {'WIN (Média)':>12} {'WDO (Média)':>12} {'Diferença%':>12}")
    print(f"  {'-'*22} {'-'*12} {'-'*12} {'-'*12}")
    
    for col in ['amplitude_atr', 'overlap_pct', 'abs_slope', 'trend_bar_pct',
                'directional_strength', 'consecutive', 'distance_mean_atr', 'trend_structure']:
        win_mean = df_win_metrics[col].mean()
        wdo_mean = df_wdo_metrics[col].mean()
        diff_pct = ((wdo_mean - win_mean) / win_mean * 100) if win_mean != 0 else 0
        print(f"  {col:<22} {win_mean:>12.4f} {wdo_mean:>12.4f} {diff_pct:>+11.1f}%")
    
    # Análise de "tipos de dia" — classificar cada dia inteiro
    print(f"\n  --- Tipos de Dia (usando métricas do dia inteiro) ---")
    
    for asset_name, df_m in [('WIN', df_win_metrics), ('WDO', df_wdo_metrics)]:
        # Agrupar por dia e calcular médias
        day_metrics = df_m.groupby('day').agg({
            'amplitude_atr': 'mean',
            'overlap_pct': 'mean',
            'abs_slope': 'mean',
            'trend_bar_pct': 'mean',
            'directional_strength': 'mean',
            'consecutive': 'mean',
            'trend_structure': 'mean',
        })
        
        # Classificar dias usando K-means simples (3 clusters)
        # Cluster 1: Dias de tendência (slope alto, overlap baixo, trend_structure alto)
        # Cluster 2: Dias laterais (slope baixo, overlap alto, trend_structure baixo)
        # Cluster 3: Dias mistos
        
        trend_score = (day_metrics['abs_slope'] / day_metrics['abs_slope'].max() * 0.4 +
                      day_metrics['trend_structure'] / day_metrics['trend_structure'].max() * 0.3 +
                      day_metrics['directional_strength'] / day_metrics['directional_strength'].max() * 0.3)
        
        lateral_score = (day_metrics['overlap_pct'] / day_metrics['overlap_pct'].max() * 0.4 +
                        (1 - day_metrics['abs_slope'] / day_metrics['abs_slope'].max()) * 0.3 +
                        (1 - day_metrics['trend_structure'] / day_metrics['trend_structure'].max()) * 0.3)
        
        # Classificar
        day_types = []
        for i in range(len(day_metrics)):
            ts = trend_score.iloc[i]
            ls = lateral_score.iloc[i]
            if ts > 0.60:
                day_types.append('TENDENCIA')
            elif ls > 0.60:
                day_types.append('LATERAL')
            else:
                day_types.append('MISTO')
        
        day_metrics['day_type'] = day_types
        
        type_counts = day_metrics['day_type'].value_counts()
        total_days = len(day_metrics)
        
        print(f"\n    {asset_name}:")
        for dt, count in type_counts.items():
            print(f"      {dt:<12}: {count:>4} dias ({count/total_days*100:.1f}%)")


def analyze_state_transitions(df, asset_name):
    """
    Analisa como o estado MUDA ao longo do dia.
    Usa janela curta (5 barras = 25 min) para capturar transições rápidas.
    """
    print(f"\n{'='*60}")
    print(f"  TRANSIÇÕES INTRADAY: {asset_name} (Janela 5 barras)")
    print(f"{'='*60}")
    
    df = df.copy().sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    # ATR14
    df['prev_close'] = df['close'].shift(1)
    df['tr'] = df.apply(lambda r: max(
        r['high'] - r['low'],
        abs(r['high'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low'],
        abs(r['low'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low']
    ), axis=1)
    df['atr_14'] = df['tr'].ewm(span=14, adjust=False).mean()
    
    if hasattr(df['date'].iloc[0], 'strftime'):
        df['date_str'] = df['date'].apply(lambda x: x.strftime('%Y-%m-%d') if hasattr(x, 'strftime') else str(x)[:10])
    else:
        df['date_str'] = df['date'].astype(str).str[:10]
    
    days = df.groupby('date_str')
    
    # Contar transições entre estados
    transitions = defaultdict(int)
    state_durations = defaultdict(list)
    
    day_count = 0
    for day_str, day_df in days:
        day_df = day_df.sort_values('bar_number').reset_index(drop=True)
        if len(day_df) < 10:
            continue
        day_count += 1
        
        prev_state = None
        state_start = 0
        
        for i in range(5, len(day_df)):
            window = day_df.iloc[i-5:i]
            atr = day_df.iloc[i]['atr_14']
            
            metrics = compute_window_metrics(window, atr)
            if not metrics:
                continue
            
            # Classificação simples baseada em métricas brutas
            # (sem scoring — apenas para entender as transições)
            state = classify_simple(metrics)
            
            if prev_state is not None and state != prev_state:
                transitions[(prev_state, state)] += 1
                state_durations[prev_state].append(i - state_start)
                state_start = i
            elif prev_state is None:
                state_start = i
            
            prev_state = state
    
    # Imprimir transições mais comuns
    sorted_trans = sorted(transitions.items(), key=lambda x: -x[1])
    print(f"\n  Top 15 Transições mais comuns ({day_count} dias):")
    print(f"  {'De':<18} → {'Para':<18} {'Freq':>6}")
    print(f"  {'-'*18}   {'-'*18} {'-'*6}")
    for (from_s, to_s), count in sorted_trans[:15]:
        print(f"  {from_s:<18} → {to_s:<18} {count:>6}")
    
    # Duração média em cada estado (em barras de 5 min)
    print(f"\n  Duração média em cada estado (barras de 5min):")
    for state in sorted(state_durations.keys()):
        durations = state_durations[state]
        if durations:
            avg_dur = np.mean(durations)
            med_dur = np.median(durations)
            print(f"    {state:<18}: Média={avg_dur:.1f} barras ({avg_dur*5:.0f} min) | Mediana={med_dur:.0f} barras")


def classify_simple(metrics):
    """
    Classificação simples para análise de transições.
    Usa cortes claros baseados nas métricas.
    """
    amp = metrics['amplitude_atr']
    ov = metrics['overlap_pct']
    slope = metrics['abs_slope']
    tb_pct = metrics['trend_bar_pct']
    dir_str = metrics['directional_strength']
    cons = metrics['consecutive']
    ts = metrics['trend_structure']
    
    # SPIKE: Slope muito forte + barras de tendência + consecutividade
    if slope >= 2.0 and cons >= 2 and dir_str >= 0.6:
        return 'SPIKE'
    
    # TENDENCIA_FORTE: Slope forte + estrutura de tendência + pouco overlap
    if slope >= 1.5 and ts >= 0.55 and ov < 0.80:
        return 'TENDENCIA_FORTE'
    
    # TENDENCIA_MODERADA: Slope moderado + alguma estrutura
    if slope >= 0.8 and ts >= 0.45 and dir_str >= 0.3:
        return 'TENDENCIA_MODERADA'
    
    # TIGHT_TR: Amplitude muito baixa + overlap alto + slope flat
    if amp < 2.0 and ov >= 0.85 and slope < 0.5:
        return 'TIGHT_TR'
    
    # CONSOLIDACAO: Overlap alto + slope baixo
    if ov >= 0.75 and slope < 0.8 and ts < 0.45:
        return 'CONSOLIDACAO'
    
    # BROAD_TR: Amplitude grande + sem direção clara
    if amp >= 3.5 and slope < 1.0 and dir_str < 0.3:
        return 'BROAD_TR'
    
    # PULLBACK: Slope moderado mas preço voltando (distance_mean baixa)
    if slope >= 0.8 and metrics['distance_mean_atr'] < 0.5 and ts >= 0.40:
        return 'PULLBACK'
    
    # TRANSICAO: Nada se encaixa claramente
    return 'TRANSICAO'


def main():
    print("=" * 70)
    print("ANÁLISE PROFUNDA: WIN vs WDO — DINÂMICAS DISTINTAS")
    print("=" * 70)
    
    # Carregar dados
    print("\n  Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    
    print(f"  WIN: {len(df_win)} barras")
    print(f"  WDO: {len(df_wdo)} barras")
    
    # Análise intraday por ativo
    df_win_metrics = analyze_intraday_states(df_win, 'WIN')
    df_wdo_metrics = analyze_intraday_states(df_wdo, 'WDO')
    
    # Comparação
    compare_assets(df_win_metrics, df_wdo_metrics)
    
    # Transições
    analyze_state_transitions(df_win, 'WIN')
    analyze_state_transitions(df_wdo, 'WDO')
    
    # === CONCLUSÃO ===
    print(f"\n{'='*70}")
    print("CONCLUSÕES PARA O CLASSIFICADOR V3")
    print(f"{'='*70}")
    print("""
  1. WIN e WDO têm dinâmicas DIFERENTES — thresholds devem ser separados
  2. O mercado TRANSICIONA entre estados ao longo do dia — janela curta é essencial
  3. A primeira hora tem comportamento diferente (mais spikes/tendência)
  4. O meio do dia tende a consolidar (mais TTR/Consolidação)
  5. O final do dia pode ter movimentos de fechamento (tendência ou reversão)
  
  PRÓXIMO PASSO: Construir classificador V3 com:
  - Janela primária de 5 barras (25 min) para capturar estado atual
  - Janela secundária de 15 barras (75 min) para contexto
  - Thresholds separados por ativo
  - Eliminação do "default bucket" — usar TRANSIÇÃO como estado legítimo
  - 7 estados em vez de 6: SPIKE, TENDENCIA_FORTE, PULLBACK, TIGHT_TR, 
    CONSOLIDACAO, BROAD_TR, TRANSICAO
""")
    
    print("=" * 70)
    print("ANÁLISE CONCLUÍDA")
    print("=" * 70)


if __name__ == '__main__':
    main()
