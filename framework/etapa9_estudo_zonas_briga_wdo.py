"""
Etapa 9 — Estudo Profundo: Zonas de Briga no WDO
====================================================
Antes de construir qualquer módulo, precisamos ENTENDER os dados.

Este script:
1. Identifica zonas de S/R nos últimos 20 dias (máximas/mínimas que foram testadas)
2. Para cada vez que o preço CHEGA numa zona, analisa:
   - O que o volume faz (aumenta? diminui?)
   - O que o delta faz (comprador agredindo? vendedor?)
   - O que o cum_delta faz (pressão acumulada)
   - O preço SEGURA (reversão) ou ROMPE (continuação)?
3. Identifica os PADRÕES que diferenciam "vai segurar" de "vai romper"

Tudo baseado em dados reais. Zero suposição.
"""

import sys
import numpy as np
import pandas as pd
from datetime import date, timedelta
from collections import defaultdict

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)
LOOKBACK_DAYS = 20
ZONE_TOLERANCE_PTS = 3.0  # Zona de briga = faixa de 3 pontos (1.5 para cada lado)


def main():
    print("=" * 80)
    print("ESTUDO PROFUNDO: ZONAS DE BRIGA NO WDO")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/5] Carregando dados WDO...")
    df = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    df['_date'] = pd.to_datetime(df['date']).dt.date
    df = df[df['_date'] <= END_DATE].sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    print(f"  Total barras: {len(df)}")
    print(f"  Período: {df['_date'].min()} a {df['_date'].max()}")
    print(f"  Colunas disponíveis: {list(df.columns)}")
    
    # Estatísticas gerais de volume/delta
    print("\n[2/5] Estatísticas gerais de volume e fluxo...")
    analysis_df = df[df['_date'] >= START_DATE]
    
    print(f"\n  VOLUME por barra M5:")
    print(f"    Média:   {analysis_df['volume'].mean():,.0f} contratos")
    print(f"    Mediana: {analysis_df['volume'].median():,.0f}")
    print(f"    P10:     {analysis_df['volume'].quantile(0.10):,.0f}")
    print(f"    P90:     {analysis_df['volume'].quantile(0.90):,.0f}")
    
    print(f"\n  DELTA (agressão compra - venda) por barra:")
    print(f"    Média:   {analysis_df['delta'].mean():,.0f}")
    print(f"    Mediana: {analysis_df['delta'].median():,.0f}")
    print(f"    Desvio:  {analysis_df['delta'].std():,.0f}")
    print(f"    P10:     {analysis_df['delta'].quantile(0.10):,.0f}")
    print(f"    P90:     {analysis_df['delta'].quantile(0.90):,.0f}")
    
    print(f"\n  TRADES_COUNT por barra:")
    print(f"    Média:   {analysis_df['trades_count'].mean():,.0f}")
    print(f"    Mediana: {analysis_df['trades_count'].median():,.0f}")
    
    print(f"\n  MAX_SINGLE_TRADE (institucional):")
    print(f"    Média:   {analysis_df['max_single_trade'].mean():,.0f}")
    print(f"    Mediana: {analysis_df['max_single_trade'].median():,.0f}")
    print(f"    P90:     {analysis_df['max_single_trade'].quantile(0.90):,.0f}")
    print(f"    P99:     {analysis_df['max_single_trade'].quantile(0.99):,.0f}")
    
    # Calcular dados diários
    print("\n[3/5] Calculando zonas de S/R dos últimos 20 dias...")
    daily = df.groupby('_date').agg(
        day_open=('open', 'first'),
        day_high=('high', 'max'),
        day_low=('low', 'min'),
        day_close=('close', 'last'),
        day_volume=('volume', 'sum'),
    ).reset_index().sort_values('_date').reset_index(drop=True)
    daily.rename(columns={'_date': 'date'}, inplace=True)
    
    # Para cada dia do período de análise, encontrar zonas de S/R
    analysis_days = daily[daily['date'] >= START_DATE].reset_index(drop=True)
    all_days = daily.copy()
    
    # Coletar eventos: preço chega numa zona de S/R
    # Evento = {zona, data, barra, volume, delta, resultado (segurou/rompeu)}
    eventos_suporte = []
    eventos_resistencia = []
    
    dias_processados = 0
    
    for _, today_row in analysis_days.iterrows():
        today = today_row['date']
        
        # Pegar os 20 dias anteriores
        prev_days = all_days[(all_days['date'] < today)].tail(LOOKBACK_DAYS)
        if len(prev_days) < 10:
            continue
        
        # Identificar zonas de S/R (máximas e mínimas dos 20 dias)
        highs = prev_days['day_high'].values
        lows = prev_days['day_low'].values
        
        # Suportes: mínimas que foram testadas (preço chegou perto 2+ vezes)
        all_levels = list(highs) + list(lows)
        
        # Agrupar níveis próximos (dentro de ZONE_TOLERANCE_PTS)
        zones = []
        used = [False] * len(all_levels)
        sorted_levels = sorted(enumerate(all_levels), key=lambda x: x[1])
        
        for i, (orig_idx, level) in enumerate(sorted_levels):
            if used[orig_idx]:
                continue
            cluster = [level]
            used[orig_idx] = True
            for j, (orig_idx2, other) in enumerate(sorted_levels[i+1:], i+1):
                if other - level <= ZONE_TOLERANCE_PTS:
                    cluster.append(other)
                    used[orig_idx2] = True
                else:
                    break
            
            if len(cluster) >= 2:  # Testado 2+ vezes
                avg_price = np.mean(cluster)
                median_close = np.median(prev_days['day_close'].values)
                zone_type = 'support' if avg_price < median_close else 'resistance'
                zones.append({
                    'price': avg_price,
                    'touches': len(cluster),
                    'type': zone_type,
                    'strength': len(cluster),  # Mais toques = mais forte
                })
        
        if not zones:
            continue
        
        # Agora, para cada barra do dia de hoje, verificar se o preço CHEGA numa zona
        today_bars = df[df['_date'] == today].sort_values('bar_number')
        
        for _, bar in today_bars.iterrows():
            for zone in zones:
                zone_price = zone['price']
                zone_upper = zone_price + ZONE_TOLERANCE_PTS
                zone_lower = zone_price - ZONE_TOLERANCE_PTS
                
                # Preço tocou a zona?
                if bar['low'] <= zone_upper and bar['high'] >= zone_lower:
                    # Verificar o que aconteceu nas próximas 3 barras
                    next_bars = today_bars[today_bars['bar_number'] > bar['bar_number']].head(3)
                    
                    if len(next_bars) == 0:
                        continue
                    
                    # Resultado: segurou ou rompeu?
                    if zone['type'] == 'support':
                        # Suporte: segurou se preço voltou a subir
                        min_after = next_bars['low'].min()
                        max_after = next_bars['high'].max()
                        segurou = min_after >= zone_lower - 1.0  # Não rompeu mais de 1 pt
                        resultado_pts = max_after - zone_price  # Quanto subiu após tocar
                    else:
                        # Resistência: segurou se preço voltou a cair
                        max_after = next_bars['high'].max()
                        min_after = next_bars['low'].min()
                        segurou = max_after <= zone_upper + 1.0  # Não rompeu mais de 1 pt
                        resultado_pts = zone_price - min_after  # Quanto caiu após tocar
                    
                    evento = {
                        'date': today,
                        'bar_number': bar['bar_number'],
                        'zone_price': zone_price,
                        'zone_type': zone['type'],
                        'zone_strength': zone['strength'],
                        'volume': bar['volume'],
                        'delta': bar['delta'],
                        'cum_delta': bar['cum_delta'],
                        'trades_count': bar['trades_count'],
                        'max_single_trade': bar['max_single_trade'],
                        'bar_range': bar['high'] - bar['low'],
                        'bar_body': abs(bar['close'] - bar['open']),
                        'segurou': segurou,
                        'resultado_pts': resultado_pts,
                    }
                    
                    if zone['type'] == 'support':
                        eventos_suporte.append(evento)
                    else:
                        eventos_resistencia.append(evento)
        
        dias_processados += 1
        if dias_processados % 50 == 0:
            print(f"    Processados {dias_processados} dias...")
    
    print(f"  Total dias processados: {dias_processados}")
    print(f"  Eventos em suporte: {len(eventos_suporte)}")
    print(f"  Eventos em resistência: {len(eventos_resistencia)}")
    
    # === ANÁLISE DOS EVENTOS ===
    print("\n\n[4/5] ANÁLISE: O QUE DIFERENCIA 'SEGUROU' DE 'ROMPEU'")
    print("=" * 80)
    
    for tipo, eventos in [('SUPORTE', eventos_suporte), ('RESISTÊNCIA', eventos_resistencia)]:
        if not eventos:
            continue
        
        df_ev = pd.DataFrame(eventos)
        segurou = df_ev[df_ev['segurou'] == True]
        rompeu = df_ev[df_ev['segurou'] == False]
        
        print(f"\n  ═══ {tipo} ═══")
        print(f"  Total eventos: {len(df_ev)} | Segurou: {len(segurou)} ({len(segurou)/len(df_ev)*100:.1f}%) | Rompeu: {len(rompeu)} ({len(rompeu)/len(df_ev)*100:.1f}%)")
        
        print(f"\n  {'Métrica':<25} {'SEGUROU':>12} {'ROMPEU':>12} {'DELTA':>10}")
        print(f"  {'-'*25} {'-'*12} {'-'*12} {'-'*10}")
        
        metrics = ['volume', 'delta', 'trades_count', 'max_single_trade', 'bar_range', 'bar_body', 'zone_strength']
        
        for metric in metrics:
            s_mean = segurou[metric].mean() if len(segurou) > 0 else 0
            r_mean = rompeu[metric].mean() if len(rompeu) > 0 else 0
            diff = s_mean - r_mean
            print(f"  {metric:<25} {s_mean:>12,.1f} {r_mean:>12,.1f} {diff:>+10,.1f}")
        
        # Análise por faixas de volume
        print(f"\n  TAXA DE 'SEGUROU' POR FAIXA DE VOLUME:")
        vol_median = df_ev['volume'].median()
        for label, subset in [('Volume BAIXO (<mediana)', df_ev[df_ev['volume'] < vol_median]),
                              ('Volume ALTO (>=mediana)', df_ev[df_ev['volume'] >= vol_median])]:
            if len(subset) > 0:
                taxa = subset['segurou'].mean() * 100
                print(f"    {label:<30} {taxa:.1f}% segurou ({len(subset)} eventos)")
        
        # Análise por delta
        print(f"\n  TAXA DE 'SEGUROU' POR DELTA (agressão):")
        if tipo == 'SUPORTE':
            for label, subset in [('Delta NEGATIVO (vendedor agredindo)', df_ev[df_ev['delta'] < 0]),
                                  ('Delta POSITIVO (comprador agredindo)', df_ev[df_ev['delta'] >= 0])]:
                if len(subset) > 0:
                    taxa = subset['segurou'].mean() * 100
                    print(f"    {label:<40} {taxa:.1f}% segurou ({len(subset)} eventos)")
        else:
            for label, subset in [('Delta POSITIVO (comprador agredindo)', df_ev[df_ev['delta'] > 0]),
                                  ('Delta NEGATIVO (vendedor agredindo)', df_ev[df_ev['delta'] <= 0])]:
                if len(subset) > 0:
                    taxa = subset['segurou'].mean() * 100
                    print(f"    {label:<40} {taxa:.1f}% segurou ({len(subset)} eventos)")
        
        # Análise por força da zona
        print(f"\n  TAXA DE 'SEGUROU' POR FORÇA DA ZONA (toques):")
        for strength in sorted(df_ev['zone_strength'].unique()):
            subset = df_ev[df_ev['zone_strength'] == strength]
            if len(subset) >= 10:
                taxa = subset['segurou'].mean() * 100
                print(f"    {strength} toques: {taxa:.1f}% segurou ({len(subset)} eventos)")
    
    # === CONCLUSÃO ===
    print("\n\n[5/5] PADRÕES IDENTIFICADOS")
    print("=" * 80)
    
    # Salvar dados para uso posterior
    if eventos_suporte:
        pd.DataFrame(eventos_suporte).to_csv('/home/ubuntu/projeto_trading/etapa9_eventos_suporte_wdo.csv', index=False)
    if eventos_resistencia:
        pd.DataFrame(eventos_resistencia).to_csv('/home/ubuntu/projeto_trading/etapa9_eventos_resistencia_wdo.csv', index=False)
    
    print("\n  Dados salvos para análise posterior.")
    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
