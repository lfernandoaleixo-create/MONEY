"""
Etapa 9 — Validação Visual do Classificador V4
================================================
Seleciona dias específicos e mostra a classificação barra a barra
para que possamos confirmar visualmente se o classificador está correto.

Dias selecionados:
1. Um dia de TENDÊNCIA FORTE no WIN (muitas barras de um lado da EMA20)
2. Um dia LATERAL no WIN (muitas reversões, arame farpado)
3. Um dia de SPIKE + CANAL no WIN
4. Um dia normal no WDO para comparar

Vamos identificar esses dias automaticamente pelos dados.
"""

import sys
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict, Counter

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

# Importar a função de classificação do V4
from etapa9_brooks_v4_fiel import classify_brooks_v4, compute_ema

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)


def prepare_data(asset='WIN'):
    if asset == 'WIN':
        df = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    else:
        df = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df['_date'] = pd.to_datetime(df['date']).dt.date
    df = df[(df['_date'] >= START_DATE) & (df['_date'] <= END_DATE)].drop(columns=['_date'])
    df = df.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    closes = df['close'].values
    highs = df['high'].values
    lows = df['low'].values
    opens = df['open'].values
    
    # EMA20
    ema20 = compute_ema(closes, 20)
    
    # ATR14
    prev_close = np.roll(closes, 1); prev_close[0] = closes[0]
    tr = np.maximum(highs - lows, np.maximum(np.abs(highs - prev_close), np.abs(lows - prev_close)))
    atr14 = np.zeros(len(tr))
    atr14[0] = tr[0]
    k_atr = 2.0 / 15
    for i in range(1, len(tr)):
        atr14[i] = tr[i] * k_atr + atr14[i-1] * (1 - k_atr)
    
    df['ema20'] = ema20
    df['atr14'] = atr14
    
    return df, highs, lows, opens, closes, ema20, atr14


def classify_day(df, highs, lows, opens, closes, ema20, atr14, target_date, asset):
    """Classifica todas as barras de um dia específico."""
    date_mask = pd.to_datetime(df['date']).dt.date == target_date
    day_indices = df[date_mask].index.tolist()
    
    if not day_indices:
        return None
    
    results = []
    for idx in day_indices:
        state = classify_brooks_v4(highs, lows, opens, closes, ema20, atr14, idx, asset)
        results.append({
            'bar_number': df.iloc[idx]['bar_number'] if 'bar_number' in df.columns else idx - day_indices[0] + 1,
            'time': str(df.iloc[idx]['time_start']) if 'time_start' in df.columns else '',
            'open': opens[idx],
            'high': highs[idx],
            'low': lows[idx],
            'close': closes[idx],
            'ema20': ema20[idx],
            'atr14': atr14[idx],
            'state': state,
            'body_pct': abs(closes[idx] - opens[idx]) / max(0.01, highs[idx] - lows[idx]) * 100,
            'above_ema': 'ACIMA' if closes[idx] > ema20[idx] else 'ABAIXO',
        })
    
    return results


def find_characteristic_days(df, highs, lows, opens, closes, ema20, atr14, asset):
    """Encontra dias com características específicas para validação."""
    
    dates = pd.to_datetime(df['date']).dt.date
    unique_dates = sorted(dates.unique())
    
    day_profiles = []
    
    for d in unique_dates:
        day_mask = dates == d
        day_idx = df[day_mask].index.tolist()
        
        if len(day_idx) < 20:
            continue
        
        # Classificar todas as barras do dia
        states = []
        for idx in day_idx:
            s = classify_brooks_v4(highs, lows, opens, closes, ema20, atr14, idx, asset)
            states.append(s)
        
        state_counts = Counter(states)
        total = len(states)
        
        # Range do dia
        day_range = highs[day_idx].max() - lows[day_idx].min()
        avg_atr = atr14[day_idx].mean()
        
        # Perfil do dia
        day_profiles.append({
            'date': d,
            'total_bars': total,
            'day_range_atr': day_range / avg_atr if avg_atr > 0 else 0,
            'pct_spike': state_counts.get('SPIKE', 0) / total,
            'pct_tight': state_counts.get('TIGHT_CHANNEL', 0) / total,
            'pct_pullback': state_counts.get('PULLBACK', 0) / total,
            'pct_broad_ch': state_counts.get('BROAD_CHANNEL', 0) / total,
            'pct_ttr': state_counts.get('TTR', 0) / total,
            'pct_broad_tr': state_counts.get('BROAD_TR', 0) / total,
            'pct_transicao': state_counts.get('TRANSICAO', 0) / total,
            'dominant_state': state_counts.most_common(1)[0][0],
            'state_counts': dict(state_counts),
        })
    
    return day_profiles


def print_day_detail(results, target_date, asset, description):
    """Imprime o detalhe barra a barra de um dia."""
    print(f"\n{'='*80}")
    print(f"DIA: {target_date} ({asset}) — {description}")
    print(f"{'='*80}")
    
    # Resumo
    states = [r['state'] for r in results]
    state_counts = Counter(states)
    total = len(states)
    print(f"  Total de barras: {total}")
    print(f"  Distribuição:")
    for s, c in state_counts.most_common():
        print(f"    {s:<16}: {c:>3} ({c/total*100:.0f}%)")
    
    # Detalhe barra a barra
    print(f"\n  {'Barra':<6} {'Hora':<10} {'Open':>8} {'High':>8} {'Low':>8} {'Close':>8} {'EMA20':>8} {'Corpo%':>6} {'vs EMA':<7} {'ESTADO':<16}")
    print(f"  {'-'*6} {'-'*10} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*6} {'-'*7} {'-'*16}")
    
    for r in results:
        time_str = str(r['time'])[-8:] if r['time'] else ''
        print(f"  {r['bar_number']:<6} {time_str:<10} {r['open']:>8.0f} {r['high']:>8.0f} {r['low']:>8.0f} {r['close']:>8.0f} {r['ema20']:>8.0f} {r['body_pct']:>5.0f}% {r['above_ema']:<7} {r['state']:<16}")
    
    # Narrativa
    print(f"\n  NARRATIVA DO DIA:")
    # Dividir em blocos de estados consecutivos
    blocks = []
    current_state = results[0]['state']
    current_start = 0
    for i in range(1, len(results)):
        if results[i]['state'] != current_state:
            blocks.append((current_start, i-1, current_state))
            current_state = results[i]['state']
            current_start = i
    blocks.append((current_start, len(results)-1, current_state))
    
    for start, end, state in blocks:
        duration = end - start + 1
        time_start = str(results[start]['time'])[-8:] if results[start]['time'] else ''
        time_end = str(results[end]['time'])[-8:] if results[end]['time'] else ''
        print(f"    {time_start}-{time_end}: {state} ({duration} barras)")


def main():
    print("=" * 80)
    print("VALIDAÇÃO VISUAL DO CLASSIFICADOR V4 (BROOKS FIEL)")
    print("=" * 80)
    
    # Preparar dados WIN
    print("\n[1/4] Preparando dados WIN...")
    df_win, h_win, l_win, o_win, c_win, ema_win, atr_win = prepare_data('WIN')
    
    # Encontrar dias característicos
    print("\n[2/4] Identificando dias característicos...")
    profiles = find_characteristic_days(df_win, h_win, l_win, o_win, c_win, ema_win, atr_win, 'WIN')
    
    # Selecionar dias
    # 1. Dia mais tendencial (maior % TIGHT_CHANNEL)
    trend_days = sorted(profiles, key=lambda x: x['pct_tight'], reverse=True)
    best_trend_day = trend_days[0]
    
    # 2. Dia mais lateral (maior % TTR + BROAD_TR)
    lateral_days = sorted(profiles, key=lambda x: x['pct_ttr'] + x['pct_broad_tr'], reverse=True)
    best_lateral_day = lateral_days[0]
    
    # 3. Dia com mais SPIKE
    spike_days = sorted(profiles, key=lambda x: x['pct_spike'], reverse=True)
    best_spike_day = spike_days[0]
    
    # 4. Dia com mais BROAD_CHANNEL (tendência fraca)
    broad_ch_days = sorted(profiles, key=lambda x: x['pct_broad_ch'], reverse=True)
    best_broad_day = broad_ch_days[0]
    
    # 5. Dia com mais TRANSIÇÃO (para entender o que está ali)
    trans_days = sorted(profiles, key=lambda x: x['pct_transicao'], reverse=True)
    best_trans_day = trans_days[0]
    
    print(f"\n  Dia mais TENDENCIAL: {best_trend_day['date']} ({best_trend_day['pct_tight']*100:.0f}% Tight Channel)")
    print(f"  Dia mais LATERAL:   {best_lateral_day['date']} ({(best_lateral_day['pct_ttr']+best_lateral_day['pct_broad_tr'])*100:.0f}% TTR+BroadTR)")
    print(f"  Dia mais SPIKE:     {best_spike_day['date']} ({best_spike_day['pct_spike']*100:.0f}% Spike)")
    print(f"  Dia mais BROAD_CH:  {best_broad_day['date']} ({best_broad_day['pct_broad_ch']*100:.0f}% Broad Channel)")
    print(f"  Dia mais TRANSIÇÃO: {best_trans_day['date']} ({best_trans_day['pct_transicao']*100:.0f}% Transição)")
    
    # Detalhar cada dia
    print("\n[3/4] Detalhando dias selecionados...")
    
    # Dia tendencial
    results = classify_day(df_win, h_win, l_win, o_win, c_win, ema_win, atr_win, best_trend_day['date'], 'WIN')
    if results:
        print_day_detail(results, best_trend_day['date'], 'WIN', 'DIA DE TENDÊNCIA FORTE')
    
    # Dia lateral
    results = classify_day(df_win, h_win, l_win, o_win, c_win, ema_win, atr_win, best_lateral_day['date'], 'WIN')
    if results:
        print_day_detail(results, best_lateral_day['date'], 'WIN', 'DIA LATERAL (TTR/BROAD TR)')
    
    # Dia spike
    results = classify_day(df_win, h_win, l_win, o_win, c_win, ema_win, atr_win, best_spike_day['date'], 'WIN')
    if results:
        print_day_detail(results, best_spike_day['date'], 'WIN', 'DIA DE SPIKE')
    
    # Dia broad channel
    results = classify_day(df_win, h_win, l_win, o_win, c_win, ema_win, atr_win, best_broad_day['date'], 'WIN')
    if results:
        print_day_detail(results, best_broad_day['date'], 'WIN', 'DIA DE BROAD CHANNEL (TENDÊNCIA FRACA)')
    
    # Agora WDO para comparar
    print("\n[4/4] Validando WDO...")
    df_wdo, h_wdo, l_wdo, o_wdo, c_wdo, ema_wdo, atr_wdo = prepare_data('WDO')
    
    # Usar o mesmo dia tendencial do WIN para ver como o WDO se comportou
    results_wdo = classify_day(df_wdo, h_wdo, l_wdo, o_wdo, c_wdo, ema_wdo, atr_wdo, best_trend_day['date'], 'WDO')
    if results_wdo:
        print_day_detail(results_wdo, best_trend_day['date'], 'WDO', f'MESMO DIA DO WIN TENDENCIAL — COMO O WDO VIU?')
    
    print("\n" + "=" * 80)
    print("VALIDAÇÃO VISUAL CONCLUÍDA")
    print("=" * 80)


if __name__ == '__main__':
    main()
