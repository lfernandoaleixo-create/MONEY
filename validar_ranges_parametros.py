"""
Script de validação: Analisa os Parquets reais para verificar se os ranges
de parâmetros definidos no Manual de Implementação fazem sentido.
"""
import pandas as pd
import numpy as np
import os

DATA_DIR = "/home/ubuntu/projeto_trading/dados/m5"

def analyze_parquet(filepath):
    """Analisa um Parquet e retorna estatísticas relevantes."""
    df = pd.read_parquet(filepath)
    
    # Campos básicos
    stats = {}
    stats['file'] = os.path.basename(filepath)
    stats['rows'] = len(df)
    
    # Amplitude da barra (range = high - low)
    df['range'] = df['high'] - df['low']
    stats['range_mean'] = df['range'].mean()
    stats['range_median'] = df['range'].median()
    stats['range_std'] = df['range'].std()
    stats['range_p10'] = df['range'].quantile(0.10)
    stats['range_p90'] = df['range'].quantile(0.90)
    
    # Body size (abs(close - open))
    df['body'] = abs(df['close'] - df['open'])
    stats['body_mean'] = df['body'].mean()
    stats['body_median'] = df['body'].median()
    
    # Body/Range ratio
    df['body_pct'] = df['body'] / df['range'].replace(0, np.nan)
    stats['body_pct_mean'] = df['body_pct'].mean()
    stats['body_pct_median'] = df['body_pct'].median()
    stats['body_pct_p75'] = df['body_pct'].quantile(0.75)
    
    # Volume
    stats['volume_mean'] = df['volume'].mean()
    stats['volume_median'] = df['volume'].median()
    stats['volume_std'] = df['volume'].std()
    
    # ATR proxy (média do range das últimas 14 barras)
    df['atr14'] = df['range'].rolling(14).mean()
    stats['atr14_mean'] = df['atr14'].dropna().mean()
    stats['atr14_median'] = df['atr14'].dropna().median()
    
    # Candle de força: body > 60% do range E range > 1.5x média
    df['is_forca_60'] = (df['body_pct'] > 0.60) & (df['range'] > 1.5 * df['range'].rolling(20).mean())
    stats['pct_candle_forca_60'] = df['is_forca_60'].mean() * 100
    
    df['is_forca_70'] = (df['body_pct'] > 0.70) & (df['range'] > 1.5 * df['range'].rolling(20).mean())
    stats['pct_candle_forca_70'] = df['is_forca_70'].mean() * 100
    
    df['is_forca_80'] = (df['body_pct'] > 0.80) & (df['range'] > 1.5 * df['range'].rolling(20).mean())
    stats['pct_candle_forca_80'] = df['is_forca_80'].mean() * 100
    
    return stats

# Rodar para todos os Parquets
results = []
for f in sorted(os.listdir(DATA_DIR)):
    if f.endswith('.parquet'):
        filepath = os.path.join(DATA_DIR, f)
        print(f"Analisando {f}...")
        stats = analyze_parquet(filepath)
        results.append(stats)

# Separar WIN e WDO
win_results = [r for r in results if 'WIN' in r['file']]
wdo_results = [r for r in results if 'WDO' in r['file']]

print("\n" + "="*80)
print("ESTATÍSTICAS WIN (todos os anos combinados)")
print("="*80)
for key in ['range_mean', 'range_median', 'range_p10', 'range_p90', 'body_mean', 
            'body_pct_mean', 'body_pct_median', 'body_pct_p75', 'atr14_mean', 
            'volume_mean', 'pct_candle_forca_60', 'pct_candle_forca_70', 'pct_candle_forca_80']:
    values = [r[key] for r in win_results]
    print(f"  {key:30s}: {np.mean(values):10.2f} (min={np.min(values):.2f}, max={np.max(values):.2f})")

print("\n" + "="*80)
print("ESTATÍSTICAS WDO (todos os anos combinados)")
print("="*80)
for key in ['range_mean', 'range_median', 'range_p10', 'range_p90', 'body_mean', 
            'body_pct_mean', 'body_pct_median', 'body_pct_p75', 'atr14_mean', 
            'volume_mean', 'pct_candle_forca_60', 'pct_candle_forca_70', 'pct_candle_forca_80']:
    values = [r[key] for r in wdo_results]
    print(f"  {key:30s}: {np.mean(values):10.2f} (min={np.min(values):.2f}, max={np.max(values):.2f})")

print("\n" + "="*80)
print("VALIDAÇÃO DOS RANGES DO MANUAL")
print("="*80)

# SM1: PARAM_MIN_RANGE_PTS
win_range_mean = np.mean([r['range_mean'] for r in win_results])
wdo_range_mean = np.mean([r['range_mean'] for r in wdo_results])
print(f"\nSM1 PARAM_MIN_RANGE_PTS:")
print(f"  WIN range médio = {win_range_mean:.1f} pts")
print(f"  Manual define: 100-200 pts → {'OK' if 100 < win_range_mean * 1.5 < 300 else 'PROBLEMA'}")
print(f"  WDO range médio = {wdo_range_mean:.2f} pts")
print(f"  Manual define: 5-10 pts → {'OK' if 3 < wdo_range_mean * 1.5 < 15 else 'PROBLEMA'}")

# SM1: PARAM_BODY_PCT
win_body_pct = np.mean([r['body_pct_mean'] for r in win_results])
wdo_body_pct = np.mean([r['body_pct_mean'] for r in wdo_results])
print(f"\nSM1 PARAM_BODY_PCT:")
print(f"  WIN body/range médio = {win_body_pct*100:.1f}%")
print(f"  WDO body/range médio = {wdo_body_pct*100:.1f}%")
print(f"  Manual define: 60-80% → Range cobre a faixa superior (candles de força)")

# Frequência de candle de força com diferentes limiares
win_forca_60 = np.mean([r['pct_candle_forca_60'] for r in win_results])
win_forca_70 = np.mean([r['pct_candle_forca_70'] for r in win_results])
win_forca_80 = np.mean([r['pct_candle_forca_80'] for r in win_results])
wdo_forca_60 = np.mean([r['pct_candle_forca_60'] for r in wdo_results])
wdo_forca_70 = np.mean([r['pct_candle_forca_70'] for r in wdo_results])
wdo_forca_80 = np.mean([r['pct_candle_forca_80'] for r in wdo_results])

print(f"\nFREQUÊNCIA DE CANDLE DE FORÇA (body>X% E range>1.5x média):")
print(f"  WIN: 60%={win_forca_60:.1f}%, 70%={win_forca_70:.1f}%, 80%={win_forca_80:.1f}%")
print(f"  WDO: 60%={wdo_forca_60:.1f}%, 70%={wdo_forca_70:.1f}%, 80%={wdo_forca_80:.1f}%")
print(f"  → Se 80% gera <5% dos sinais, pode ser restritivo demais")
print(f"  → Se 60% gera >20% dos sinais, pode gerar muitos falsos positivos")

# SM7: PARAM_HARD_STOP
print(f"\nSM7 PARAM_HARD_STOP:")
print(f"  WIN ATR14 médio = {np.mean([r['atr14_mean'] for r in win_results]):.1f} pts")
print(f"  Manual define: 200-400 pts → {'OK' if 100 < np.mean([r['atr14_mean'] for r in win_results]) * 2 < 500 else 'PROBLEMA'}")
print(f"  WDO ATR14 médio = {np.mean([r['atr14_mean'] for r in wdo_results]):.2f} pts")
print(f"  Manual define: 10-20 pts → {'OK' if 5 < np.mean([r['atr14_mean'] for r in wdo_results]) * 2 < 25 else 'PROBLEMA'}")

# SM12: PARAM_SPIKE_MIN_SIZE
print(f"\nSM12 PARAM_SPIKE_MIN_SIZE:")
print(f"  WIN range P90 = {np.mean([r['range_p90'] for r in win_results]):.1f} pts")
print(f"  Manual define: 100-300 pts → Spike precisa ser maior que barra normal")
print(f"  WDO range P90 = {np.mean([r['range_p90'] for r in wdo_results]):.2f} pts")
print(f"  Manual define: 5-15 pts → Spike precisa ser maior que barra normal")
