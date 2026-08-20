"""
Análise de Microestrutura — WIN vs WDO
========================================
Objetivo: Entender empiricamente o comportamento de cada ativo para
fundamentar decisões de stop, alvo e trailing.

Métricas calculadas:
1. Balanço natural (swing intra-barra e inter-barras)
2. Excursão favorável máxima (MFE) após entrada hipotética
3. Excursão adversa máxima (MAE) antes de atingir alvo
4. Velocidade de deslocamento (pontos/barra quando trending)
5. Profundidade de retração (pullback) durante tendências
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

OUTPUT_DIR = Path('/home/ubuntu/projeto_trading/framework/analise_microestrutura_resultados')
OUTPUT_DIR.mkdir(exist_ok=True)

def load_data(asset: str) -> pd.DataFrame:
    path = f'/home/ubuntu/projeto_trading/dados/m5/{asset}_6MESES_REPRESENTATIVOS.parquet'
    df = pd.read_parquet(path)
    df = df.sort_values(['date', 'time_start']).reset_index(drop=True)
    return df

def analise_balanco_natural(df: pd.DataFrame, asset: str) -> dict:
    """
    Balanço natural = quanto o preço se move CONTRA a direção do trade
    antes de continuar. Medido como o pavio contra de cada barra.
    """
    # Pavio superior (contra para quem está vendido)
    df['upper_wick'] = df['high'] - df[['open', 'close']].max(axis=1)
    # Pavio inferior (contra para quem está comprado)
    df['lower_wick'] = df[['open', 'close']].min(axis=1) - df['low']
    # Range da barra
    df['range'] = df['high'] - df['low']
    # Body
    df['body'] = abs(df['close'] - df['open'])
    
    stats = {
        'asset': asset,
        'total_barras': len(df),
        'range_medio': df['range'].mean(),
        'range_mediano': df['range'].median(),
        'range_p75': df['range'].quantile(0.75),
        'range_p90': df['range'].quantile(0.90),
        'range_p95': df['range'].quantile(0.95),
        'pavio_contra_medio': ((df['upper_wick'] + df['lower_wick']) / 2).mean(),
        'pavio_contra_mediano': ((df['upper_wick'] + df['lower_wick']) / 2).median(),
        'lower_wick_medio': df['lower_wick'].mean(),
        'lower_wick_mediano': df['lower_wick'].median(),
        'lower_wick_p75': df['lower_wick'].quantile(0.75),
        'lower_wick_p90': df['lower_wick'].quantile(0.90),
        'upper_wick_medio': df['upper_wick'].mean(),
        'upper_wick_mediano': df['upper_wick'].median(),
        'upper_wick_p75': df['upper_wick'].quantile(0.75),
        'upper_wick_p90': df['upper_wick'].quantile(0.90),
        'body_medio': df['body'].mean(),
        'body_mediano': df['body'].median(),
    }
    return stats

def analise_excursao_pos_entrada(df: pd.DataFrame, asset: str, lookforward: int = 20) -> dict:
    """
    Simula entradas em TODAS as barras de força (corpo > 60% do range, range > média)
    e mede:
    - MFE (Maximum Favorable Excursion): máximo que andou a favor
    - MAE (Maximum Adverse Excursion): máximo que andou contra ANTES do MFE
    - Barras até MFE: quantas barras levou para atingir o máximo
    """
    df['range'] = df['high'] - df['low']
    df['body'] = abs(df['close'] - df['open'])
    df['direction'] = np.where(df['close'] > df['open'], 1, -1)
    
    avg_range = df['range'].rolling(10, min_periods=5).mean()
    
    # Filtrar barras de força (candle gatilho)
    is_forca = (df['body'] > df['range'] * 0.6) & (df['range'] > avg_range)
    
    mfe_list = []
    mae_list = []
    bars_to_mfe_list = []
    retracoes = []  # Quanto retrai antes de continuar
    
    indices = df.index[is_forca].tolist()
    
    for idx in indices:
        if idx + lookforward >= len(df):
            continue
        
        entry_price = df.loc[idx, 'close']
        direction = df.loc[idx, 'direction']
        
        # Olhar as próximas N barras
        future = df.iloc[idx+1:idx+1+lookforward]
        
        if direction == 1:  # Long
            # MFE = máximo high - entry
            mfe = (future['high'] - entry_price).max()
            # MAE = entry - mínimo low
            mae = (entry_price - future['low']).max()
            # Barras até MFE
            mfe_bar = (future['high'] - entry_price).idxmax()
            bars_to_mfe = mfe_bar - idx
            # Retração: mínimo low ANTES do MFE
            before_mfe = df.iloc[idx+1:mfe_bar+1]
            if len(before_mfe) > 0:
                retrace = entry_price - before_mfe['low'].min()
            else:
                retrace = 0
        else:  # Short
            # MFE = entry - mínimo low
            mfe = (entry_price - future['low']).max()
            # MAE = máximo high - entry
            mae = (future['high'] - entry_price).max()
            # Barras até MFE
            mfe_bar = (entry_price - future['low']).idxmax()
            bars_to_mfe = mfe_bar - idx
            # Retração antes do MFE
            before_mfe = df.iloc[idx+1:mfe_bar+1]
            if len(before_mfe) > 0:
                retrace = before_mfe['high'].max() - entry_price
            else:
                retrace = 0
        
        mfe_list.append(mfe)
        mae_list.append(mae)
        bars_to_mfe_list.append(bars_to_mfe)
        retracoes.append(max(retrace, 0))
    
    mfe_arr = np.array(mfe_list)
    mae_arr = np.array(mae_list)
    bars_arr = np.array(bars_to_mfe_list)
    retrace_arr = np.array(retracoes)
    
    stats = {
        'asset': asset,
        'total_entradas_simuladas': len(mfe_list),
        'mfe_medio': mfe_arr.mean(),
        'mfe_mediano': np.median(mfe_arr),
        'mfe_p25': np.percentile(mfe_arr, 25),
        'mfe_p75': np.percentile(mfe_arr, 75),
        'mae_medio': mae_arr.mean(),
        'mae_mediano': np.median(mae_arr),
        'mae_p25': np.percentile(mae_arr, 25),
        'mae_p75': np.percentile(mae_arr, 75),
        'mae_p90': np.percentile(mae_arr, 90),
        'bars_to_mfe_medio': bars_arr.mean(),
        'bars_to_mfe_mediano': np.median(bars_arr),
        'retrace_antes_mfe_medio': retrace_arr.mean(),
        'retrace_antes_mfe_mediano': np.median(retrace_arr),
        'retrace_antes_mfe_p75': np.percentile(retrace_arr, 75),
        'retrace_antes_mfe_p90': np.percentile(retrace_arr, 90),
        # Ratio MFE/MAE (quanto anda a favor vs contra)
        'ratio_mfe_mae': mfe_arr.mean() / mae_arr.mean() if mae_arr.mean() > 0 else 0,
    }
    return stats

def analise_ondas(df: pd.DataFrame, asset: str) -> dict:
    """
    Analisa o padrão de ondas: quanto o preço anda em uma direção
    antes de reverter (swing). Isso mede o "balanço" que o Fernando mencionou.
    """
    # Detectar swings usando ZigZag simplificado
    df['range'] = df['high'] - df['low']
    
    # Swing = sequência de barras na mesma direção
    df['bar_dir'] = np.where(df['close'] > df['open'], 1, 
                             np.where(df['close'] < df['open'], -1, 0))
    
    # Agrupar sequências consecutivas na mesma direção
    swings = []
    current_dir = 0
    current_start = 0
    current_high = 0
    current_low = float('inf')
    
    for i in range(len(df)):
        bar_dir = df.iloc[i]['bar_dir']
        if bar_dir == 0:
            continue
        
        if bar_dir != current_dir:
            if current_dir != 0:
                swing_size = current_high - current_low
                swings.append({
                    'direction': current_dir,
                    'size': swing_size,
                    'bars': i - current_start,
                })
            current_dir = bar_dir
            current_start = i
            current_high = df.iloc[i]['high']
            current_low = df.iloc[i]['low']
        else:
            current_high = max(current_high, df.iloc[i]['high'])
            current_low = min(current_low, df.iloc[i]['low'])
    
    swing_sizes = [s['size'] for s in swings]
    swing_bars = [s['bars'] for s in swings]
    
    # Separar swings a favor (maiores) e contra (menores)
    swing_arr = np.array(swing_sizes)
    bars_arr = np.array(swing_bars)
    
    # Pullbacks = swings menores que a média (contra-tendência)
    avg_swing = swing_arr.mean()
    pullbacks = swing_arr[swing_arr < avg_swing]
    impulsos = swing_arr[swing_arr >= avg_swing]
    
    stats = {
        'asset': asset,
        'total_swings': len(swings),
        'swing_medio': swing_arr.mean(),
        'swing_mediano': np.median(swing_arr),
        'swing_p25': np.percentile(swing_arr, 25),
        'swing_p75': np.percentile(swing_arr, 75),
        'bars_por_swing_medio': bars_arr.mean(),
        'bars_por_swing_mediano': np.median(bars_arr),
        'pullback_medio': pullbacks.mean() if len(pullbacks) > 0 else 0,
        'pullback_mediano': np.median(pullbacks) if len(pullbacks) > 0 else 0,
        'impulso_medio': impulsos.mean() if len(impulsos) > 0 else 0,
        'impulso_mediano': np.median(impulsos) if len(impulsos) > 0 else 0,
        'ratio_impulso_pullback': (impulsos.mean() / pullbacks.mean()) if len(pullbacks) > 0 and pullbacks.mean() > 0 else 0,
    }
    return stats

def analise_stop_ideal(df: pd.DataFrame, asset: str) -> dict:
    """
    Para cada nível de stop testado, calcula:
    - % de trades que seriam stopados (antes de atingir 2:1)
    - % de trades que atingiriam o alvo
    - Expectativa matemática
    """
    df['range'] = df['high'] - df['low']
    df['body'] = abs(df['close'] - df['open'])
    df['direction'] = np.where(df['close'] > df['open'], 1, -1)
    
    avg_range = df['range'].rolling(10, min_periods=5).mean()
    is_forca = (df['body'] > df['range'] * 0.6) & (df['range'] > avg_range)
    
    if asset == 'WIN':
        stops_testar = [50, 80, 100, 120, 150, 180, 200, 250, 300, 400, 500]
    else:
        stops_testar = [2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0, 12.0, 15.0]
    
    resultados = []
    indices = df.index[is_forca].tolist()
    
    for stop in stops_testar:
        alvo = stop * 2  # Payoff 2:1
        wins = 0
        losses = 0
        breakevens = 0
        
        for idx in indices:
            if idx + 20 >= len(df):
                continue
            
            entry = df.loc[idx, 'close']
            direction = df.loc[idx, 'direction']
            
            # Simular barra a barra
            hit_stop = False
            hit_alvo = False
            
            for j in range(idx+1, min(idx+21, len(df))):
                bar = df.iloc[j]
                if direction == 1:
                    if bar['low'] <= entry - stop:
                        hit_stop = True
                        break
                    if bar['high'] >= entry + alvo:
                        hit_alvo = True
                        break
                else:
                    if bar['high'] >= entry + stop:
                        hit_stop = True
                        break
                    if bar['low'] <= entry - alvo:
                        hit_alvo = True
                        break
            
            if hit_alvo:
                wins += 1
            elif hit_stop:
                losses += 1
            else:
                breakevens += 1
        
        total = wins + losses + breakevens
        wr = wins / total if total > 0 else 0
        # Expectativa = WR × Alvo - (1-WR) × Stop (simplificado)
        expectativa = wr * alvo - (1 - wr) * stop if total > 0 else 0
        
        resultados.append({
            'stop': stop,
            'alvo_2_1': alvo,
            'wins': wins,
            'losses': losses,
            'timeout': breakevens,
            'total': total,
            'win_rate': wr,
            'expectativa_pts': expectativa,
        })
    
    return {'asset': asset, 'resultados_por_stop': resultados}


if __name__ == '__main__':
    import json
    
    results = {}
    
    for asset in ['WIN', 'WDO']:
        print(f"\n{'='*60}")
        print(f"  ANÁLISE DE MICROESTRUTURA — {asset}")
        print(f"{'='*60}")
        
        df = load_data(asset)
        print(f"  Barras carregadas: {len(df)}")
        
        # 1. Balanço natural
        print("  [1/4] Analisando balanço natural...")
        balanco = analise_balanco_natural(df, asset)
        
        # 2. Excursões
        print("  [2/4] Analisando excursões (MFE/MAE)...")
        excursao = analise_excursao_pos_entrada(df, asset)
        
        # 3. Ondas
        print("  [3/4] Analisando padrão de ondas...")
        ondas = analise_ondas(df, asset)
        
        # 4. Stop ideal
        print("  [4/4] Testando stops ideais...")
        stop_ideal = analise_stop_ideal(df, asset)
        
        results[asset] = {
            'balanco': balanco,
            'excursao': excursao,
            'ondas': ondas,
            'stop_ideal': stop_ideal,
        }
        
        # Imprimir resumo
        print(f"\n  --- BALANÇO NATURAL ---")
        print(f"  Range médio: {balanco['range_medio']:.1f} pts")
        print(f"  Range mediano: {balanco['range_mediano']:.1f} pts")
        print(f"  Pavio contra médio: {balanco['pavio_contra_medio']:.1f} pts")
        print(f"  Pavio contra P90: {balanco['lower_wick_p90']:.1f} pts (comprado)")
        
        print(f"\n  --- EXCURSÕES PÓS-ENTRADA ---")
        print(f"  MFE médio: {excursao['mfe_medio']:.1f} pts")
        print(f"  MAE médio: {excursao['mae_medio']:.1f} pts")
        print(f"  Retração antes do MFE (P75): {excursao['retrace_antes_mfe_p75']:.1f} pts")
        print(f"  Barras até MFE: {excursao['bars_to_mfe_medio']:.1f}")
        print(f"  Ratio MFE/MAE: {excursao['ratio_mfe_mae']:.2f}")
        
        print(f"\n  --- ONDAS ---")
        print(f"  Swing médio: {ondas['swing_medio']:.1f} pts")
        print(f"  Pullback médio: {ondas['pullback_medio']:.1f} pts")
        print(f"  Impulso médio: {ondas['impulso_medio']:.1f} pts")
        print(f"  Ratio impulso/pullback: {ondas['ratio_impulso_pullback']:.2f}")
        
        print(f"\n  --- STOP IDEAL (Payoff 2:1) ---")
        print(f"  {'Stop':>6} | {'WR':>5} | {'Expect':>8} | {'Wins':>4} | {'Loss':>4} | {'TO':>4}")
        print(f"  {'-'*45}")
        for r in stop_ideal['resultados_por_stop']:
            print(f"  {r['stop']:>6.1f} | {r['win_rate']*100:>4.1f}% | {r['expectativa_pts']:>7.1f} | {r['wins']:>4} | {r['losses']:>4} | {r['timeout']:>4}")
    
    # Salvar resultados
    with open(OUTPUT_DIR / 'microestrutura_completa.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n\nResultados salvos em {OUTPUT_DIR}/microestrutura_completa.json")
