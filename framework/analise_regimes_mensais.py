"""
Análise de Regimes Mensais — Classificar cada mês dos 36 meses de dados
por tipo de regime (Tendência Forte, Consolidação, Normal/Misto).

Métricas usadas para classificação:
1. ATR médio (volatilidade absoluta)
2. Amplitude mensal (high-low do mês) / ATR médio (tendência vs range)
3. Direção líquida (close_fim - close_inicio) / amplitude (direcionalidade)
4. % de dias com range > 1.5× ATR (dias de tendência)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import numpy as np
from datetime import date

# Carregar todos os Parquets
data_dir = '/home/ubuntu/projeto_trading/dados/m5'

results = []

for asset in ['WIN', 'WDO']:
    frames = []
    for year in [2023, 2024, 2025, 2026]:
        path = f'{data_dir}/{asset}_{year}_M5.parquet'
        if os.path.exists(path):
            df = pd.read_parquet(path)
            frames.append(df)
    
    full_df = pd.concat(frames, ignore_index=True)
    full_df['date'] = pd.to_datetime(full_df['date'])
    full_df['month'] = full_df['date'].dt.to_period('M')
    
    # Calcular métricas diárias primeiro
    daily = full_df.groupby('date').agg(
        day_high=('high', 'max'),
        day_low=('low', 'min'),
        day_open=('open', 'first'),
        day_close=('close', 'last'),
        avg_bar_range=('high', lambda x: (full_df.loc[x.index, 'high'] - full_df.loc[x.index, 'low']).mean()),
        num_bars=('open', 'count'),
    ).reset_index()
    
    daily['day_range'] = daily['day_high'] - daily['day_low']
    daily['day_direction'] = daily['day_close'] - daily['day_open']
    daily['month'] = daily['date'].dt.to_period('M')
    
    # Calcular ATR (média do range diário dos últimos 14 dias, rolling)
    daily['atr_14'] = daily['day_range'].rolling(14).mean()
    
    # Métricas mensais
    for month, group in daily.groupby('month'):
        if len(group) < 10:  # Ignorar meses com poucos dias
            continue
        
        avg_daily_range = group['day_range'].mean()
        avg_atr = group['atr_14'].mean()
        
        # Amplitude do mês
        month_high = group['day_high'].max()
        month_low = group['day_low'].min()
        month_amplitude = month_high - month_low
        
        # Direção líquida
        month_open = group['day_open'].iloc[0]
        month_close = group['day_close'].iloc[-1]
        net_direction = month_close - month_open
        
        # Direcionalidade (0 = range puro, 1 = tendência pura)
        directionality = abs(net_direction) / month_amplitude if month_amplitude > 0 else 0
        
        # % de dias com range > 1.5× ATR médio (dias explosivos)
        if avg_atr > 0:
            explosive_days_pct = (group['day_range'] > 1.5 * avg_atr).mean()
        else:
            explosive_days_pct = 0
        
        # Volatilidade relativa (normalizada pelo preço)
        avg_price = (month_high + month_low) / 2
        vol_relative = avg_daily_range / avg_price * 100  # em %
        
        results.append({
            'asset': asset,
            'month': str(month),
            'days': len(group),
            'avg_daily_range': avg_daily_range,
            'month_amplitude': month_amplitude,
            'net_direction': net_direction,
            'directionality': directionality,
            'explosive_days_pct': explosive_days_pct,
            'vol_relative': vol_relative,
        })

df_results = pd.DataFrame(results)

# Classificar regimes
def classify_month(row):
    """
    Classificação:
    - TENDÊNCIA: direcionalidade > 0.40 E explosive_days > 20%
    - CONSOLIDAÇÃO: direcionalidade < 0.20 E explosive_days < 15%
    - NORMAL: tudo entre os dois
    """
    if row['directionality'] > 0.40 and row['explosive_days_pct'] > 0.15:
        return 'TENDENCIA'
    elif row['directionality'] < 0.20 and row['explosive_days_pct'] < 0.15:
        return 'CONSOLIDACAO'
    else:
        return 'NORMAL'

df_results['regime'] = df_results.apply(classify_month, axis=1)

# Imprimir resultados
print("=" * 100)
print(f"{'ANÁLISE DE REGIMES MENSAIS — WIN e WDO (Jul/2023 a Jul/2026)':^100}")
print("=" * 100)

for asset in ['WIN', 'WDO']:
    print(f"\n{'─' * 100}")
    print(f"  {asset}")
    print(f"{'─' * 100}")
    print(f"  {'Mês':<10} {'Dias':>5} {'Range Médio':>12} {'Amplitude':>10} {'Direção':>10} {'Direcional':>11} {'Explosivos':>11} {'Vol%':>6} {'REGIME':<12}")
    print(f"  {'─'*10} {'─'*5} {'─'*12} {'─'*10} {'─'*10} {'─'*11} {'─'*11} {'─'*6} {'─'*12}")
    
    subset = df_results[df_results['asset'] == asset].sort_values('month')
    for _, row in subset.iterrows():
        dir_arrow = '↑' if row['net_direction'] > 0 else '↓'
        print(f"  {row['month']:<10} {row['days']:>5} {row['avg_daily_range']:>12.0f} {row['month_amplitude']:>10.0f} {dir_arrow}{abs(row['net_direction']):>9.0f} {row['directionality']:>10.2f} {row['explosive_days_pct']:>10.1%} {row['vol_relative']:>6.2f} {row['regime']:<12}")

# Resumo por regime
print(f"\n{'=' * 100}")
print(f"{'RESUMO POR REGIME':^100}")
print(f"{'=' * 100}")
for asset in ['WIN', 'WDO']:
    subset = df_results[df_results['asset'] == asset]
    print(f"\n  {asset}:")
    for regime in ['TENDENCIA', 'CONSOLIDACAO', 'NORMAL']:
        group = subset[subset['regime'] == regime]
        months = ', '.join(group['month'].tolist())
        print(f"    {regime:<13}: {len(group)} meses — {months}")

# Sugestão de 6 meses representativos
print(f"\n{'=' * 100}")
print(f"{'SUGESTÃO DE 6 MESES REPRESENTATIVOS':^100}")
print(f"{'=' * 100}")
print("\n  Critério: 2 meses TENDÊNCIA + 2 meses CONSOLIDAÇÃO + 2 meses NORMAL")
print("  Preferência: meses que existem em AMBOS os ativos (WIN e WDO)")

# Encontrar meses em comum
win_months = df_results[df_results['asset'] == 'WIN'][['month', 'regime']].set_index('month')
wdo_months = df_results[df_results['asset'] == 'WDO'][['month', 'regime']].set_index('month')

# Meses onde ambos concordam no regime
common = win_months.join(wdo_months, lsuffix='_win', rsuffix='_wdo')
common['same_regime'] = common['regime_win'] == common['regime_wdo']
agreed = common[common['same_regime']]

print(f"\n  Meses onde WIN e WDO concordam no regime: {len(agreed)}")
for regime in ['TENDENCIA', 'CONSOLIDACAO', 'NORMAL']:
    group = agreed[agreed['regime_win'] == regime]
    print(f"    {regime}: {list(group.index)}")
