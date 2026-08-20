"""
Etapa 9 — Contexto Macro 30 Dias (Rolling)
=============================================
O mercado é uma história contínua. Cada dia é a continuação dos anteriores.

Este módulo:
1. Para cada dia dos 18 meses, olha os 30 dias anteriores
2. Identifica a ESTRUTURA:
   - Suportes: mínimas que foram testadas 2+ vezes (preço parou ali)
   - Resistências: máximas que foram testadas 2+ vezes
   - Canal: linha de tendência superior e inferior
   - Direção predominante: alta, baixa ou lateral
3. Posiciona a ABERTURA de hoje dentro dessa estrutura:
   - Abriu perto de suporte? Resistência? Meio do canal?
   - Abriu acima da máxima dos 30 dias? (breakout)
   - Abriu abaixo da mínima dos 30 dias? (breakdown)
4. Define o CONTEXTO para o Cérebro decidir quais instâncias operar

WIN e WDO são tratados de forma 100% INDEPENDENTE.
"""

import sys
import numpy as np
import pandas as pd
from datetime import date, timedelta
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)
LOOKBACK_DAYS = 30


def find_support_resistance(daily_data, tolerance_pct=0.003):
    """
    Encontra suportes e resistências nos últimos 30 dias.
    Um nível é S/R se o preço tocou ali 2+ vezes (dentro da tolerância).
    
    Usa: máximas e mínimas diárias como candidatos.
    """
    highs = daily_data['day_high'].values
    lows = daily_data['day_low'].values
    closes = daily_data['day_close'].values
    
    # Todos os níveis candidatos (máximas e mínimas de cada dia)
    levels = list(highs) + list(lows)
    
    # Amplitude total para calcular tolerância
    total_range = max(highs) - min(lows)
    tolerance = total_range * tolerance_pct
    
    # Agrupar níveis próximos
    sr_levels = []
    used = set()
    
    for i, level in enumerate(sorted(levels)):
        if i in used:
            continue
        
        # Contar quantas vezes o preço tocou esse nível (dentro da tolerância)
        touches = 0
        cluster = [level]
        
        for j, other_level in enumerate(sorted(levels)):
            if abs(other_level - level) <= tolerance:
                touches += 1
                cluster.append(other_level)
                used.add(j)
        
        if touches >= 2:
            avg_level = np.mean(cluster)
            sr_levels.append({
                'price': avg_level,
                'touches': touches,
                'type': 'support' if avg_level < np.mean(closes) else 'resistance'
            })
    
    return sr_levels


def calculate_trend_channel(daily_data):
    """
    Calcula o canal de tendência dos últimos 30 dias.
    Usa regressão linear nos closes para a linha central,
    e as máximas/mínimas para as bordas do canal.
    """
    closes = daily_data['day_close'].values
    highs = daily_data['day_high'].values
    lows = daily_data['day_low'].values
    n = len(closes)
    
    if n < 5:
        return None
    
    # Regressão linear nos closes
    x = np.arange(n)
    slope, intercept = np.polyfit(x, closes, 1)
    
    # Linha de tendência
    trend_line = slope * x + intercept
    
    # Distância das máximas e mínimas à linha de tendência
    upper_dist = np.max(highs - trend_line)
    lower_dist = np.max(trend_line - lows)
    
    # Canal
    channel_upper = trend_line[-1] + upper_dist
    channel_lower = trend_line[-1] - lower_dist
    channel_mid = trend_line[-1]
    
    # Direção
    total_move = closes[-1] - closes[0]
    amplitude_30d = max(highs) - min(lows)
    
    # Classificar direção
    if abs(total_move) > amplitude_30d * 0.30:
        direction = 'ALTA' if total_move > 0 else 'BAIXA'
    else:
        direction = 'LATERAL'
    
    # Força da tendência (R² da regressão)
    ss_res = np.sum((closes - trend_line) ** 2)
    ss_tot = np.sum((closes - np.mean(closes)) ** 2)
    r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
    
    return {
        'slope': slope,
        'slope_per_day': slope,  # Pontos por dia
        'channel_upper': channel_upper,
        'channel_lower': channel_lower,
        'channel_mid': channel_mid,
        'channel_width': channel_upper - channel_lower,
        'direction': direction,
        'r_squared': r_squared,
        'amplitude_30d': amplitude_30d,
        'high_30d': max(highs),
        'low_30d': min(lows),
        'last_close': closes[-1],
    }


def classify_opening_context(today_open, structure):
    """
    Classifica onde o mercado abriu hoje em relação à estrutura dos 30 dias.
    
    Retorna o contexto que o Cérebro vai usar para decidir.
    """
    if structure is None:
        return 'INDEFINIDO'
    
    channel = structure['channel']
    sr_levels = structure['sr_levels']
    
    # Posição relativa ao canal
    if channel['channel_width'] > 0:
        position_in_channel = (today_open - channel['channel_lower']) / channel['channel_width']
    else:
        position_in_channel = 0.5
    
    # Breakout/Breakdown
    if today_open > channel['high_30d']:
        return 'BREAKOUT_ALTA'
    elif today_open < channel['low_30d']:
        return 'BREAKOUT_BAIXA'
    
    # Perto de resistência (terço superior do canal)
    if position_in_channel > 0.75:
        if channel['direction'] == 'ALTA':
            return 'CONTINUACAO_ALTA'  # Tendência de alta, abre no topo = continuação
        elif channel['direction'] == 'BAIXA':
            return 'CORRECAO_BAIXA'  # Tendência de baixa, abre no topo = correção (vai voltar)
        else:
            return 'RESISTENCIA_LATERAL'  # Lateral, abre no topo = vai voltar
    
    # Perto de suporte (terço inferior do canal)
    elif position_in_channel < 0.25:
        if channel['direction'] == 'BAIXA':
            return 'CONTINUACAO_BAIXA'  # Tendência de baixa, abre no fundo = continuação
        elif channel['direction'] == 'ALTA':
            return 'CORRECAO_ALTA'  # Tendência de alta, abre no fundo = correção (vai voltar a subir)
        else:
            return 'SUPORTE_LATERAL'  # Lateral, abre no fundo = vai voltar
    
    # Meio do canal
    else:
        if channel['direction'] == 'ALTA':
            return 'MEIO_TENDENCIA_ALTA'
        elif channel['direction'] == 'BAIXA':
            return 'MEIO_TENDENCIA_BAIXA'
        else:
            return 'MEIO_LATERAL'


def main():
    print("=" * 80)
    print("CONTEXTO MACRO 30 DIAS — WIN E WDO INDEPENDENTES")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/4] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    
    # Incluir dados desde Jun/2023 para ter 30 dias de lookback para Jul/2023
    df_win_full = df_win[df_win['_date'] <= END_DATE]
    df_wdo_full = df_wdo[df_wdo['_date'] <= END_DATE]
    
    # Processar cada ativo
    for asset_name, df_asset in [('WIN', df_win_full), ('WDO', df_wdo_full)]:
        print(f"\n\n{'='*80}")
        print(f"  ATIVO: {asset_name}")
        print(f"{'='*80}")
        
        # Calcular dados diários (OHLC por dia)
        daily = df_asset.groupby('_date').agg(
            day_open=('open', 'first'),
            day_high=('high', 'max'),
            day_low=('low', 'min'),
            day_close=('close', 'last'),
        ).reset_index().sort_values('_date').reset_index(drop=True)
        
        daily.rename(columns={'_date': 'date'}, inplace=True)
        
        # Filtrar apenas o período de análise
        analysis_days = daily[daily['date'] >= START_DATE].copy()
        all_days = daily.copy()
        
        print(f"  Dias no período de análise: {len(analysis_days)}")
        print(f"  Dias totais disponíveis (com lookback): {len(all_days)}")
        
        # Para cada dia do período, calcular o contexto macro
        print(f"\n  Calculando contexto macro para cada dia...")
        
        contexts = []
        for idx, row in analysis_days.iterrows():
            today = row['date']
            today_open = row['day_open']
            
            # Pegar os 30 dias anteriores
            prev_days = all_days[(all_days['date'] < today)].tail(LOOKBACK_DAYS)
            
            if len(prev_days) < 10:
                contexts.append({
                    'date': today,
                    'context': 'INDEFINIDO',
                    'direction': 'INDEFINIDO',
                    'position_in_channel': 0.5,
                    'amplitude_30d': 0,
                    'r_squared': 0,
                    'n_supports': 0,
                    'n_resistances': 0,
                    'dist_to_nearest_sr': 0,
                })
                continue
            
            # Calcular estrutura
            channel = calculate_trend_channel(prev_days)
            sr_levels = find_support_resistance(prev_days)
            
            structure = {
                'channel': channel,
                'sr_levels': sr_levels,
            }
            
            # Classificar abertura
            context = classify_opening_context(today_open, structure)
            
            # Posição no canal
            if channel and channel['channel_width'] > 0:
                pos = (today_open - channel['channel_lower']) / channel['channel_width']
            else:
                pos = 0.5
            
            # Distância ao S/R mais próximo
            if sr_levels:
                distances = [abs(today_open - sr['price']) for sr in sr_levels]
                nearest_sr_dist = min(distances)
                # Normalizar pela amplitude
                if channel:
                    nearest_sr_dist_norm = nearest_sr_dist / channel['amplitude_30d'] if channel['amplitude_30d'] > 0 else 0
                else:
                    nearest_sr_dist_norm = 0
            else:
                nearest_sr_dist_norm = 1.0
            
            supports = [sr for sr in sr_levels if sr['type'] == 'support']
            resistances = [sr for sr in sr_levels if sr['type'] == 'resistance']
            
            contexts.append({
                'date': today,
                'context': context,
                'direction': channel['direction'] if channel else 'INDEFINIDO',
                'position_in_channel': pos,
                'amplitude_30d': channel['amplitude_30d'] if channel else 0,
                'r_squared': channel['r_squared'] if channel else 0,
                'slope_per_day': channel['slope_per_day'] if channel else 0,
                'channel_width': channel['channel_width'] if channel else 0,
                'n_supports': len(supports),
                'n_resistances': len(resistances),
                'dist_to_nearest_sr': nearest_sr_dist_norm,
                'day_amplitude': row['day_high'] - row['day_low'],
                'day_pnl_direction': 1 if row['day_close'] > row['day_open'] else -1,
            })
        
        df_ctx = pd.DataFrame(contexts)
        
        # Distribuição de contextos
        print(f"\n  DISTRIBUIÇÃO DE CONTEXTOS ({asset_name}):")
        print(f"  {'Contexto':<25} {'Dias':>5} {'%':>7}")
        print(f"  {'-'*25} {'-'*5} {'-'*7}")
        
        ctx_counts = df_ctx['context'].value_counts()
        for ctx, count in ctx_counts.items():
            pct = count / len(df_ctx) * 100
            print(f"  {ctx:<25} {count:>5} {pct:>6.1f}%")
        
        # Distribuição de direção macro
        print(f"\n  DIREÇÃO MACRO DOS 30 DIAS ({asset_name}):")
        dir_counts = df_ctx['direction'].value_counts()
        for d, count in dir_counts.items():
            pct = count / len(df_ctx) * 100
            print(f"  {d:<15} {count:>5} dias ({pct:.1f}%)")
        
        # Métricas por contexto
        print(f"\n  AMPLITUDE MÉDIA DO DIA POR CONTEXTO ({asset_name}):")
        print(f"  {'Contexto':<25} {'Amp Média':>10} {'Dias':>5}")
        print(f"  {'-'*25} {'-'*10} {'-'*5}")
        
        for ctx in ctx_counts.index:
            subset = df_ctx[df_ctx['context'] == ctx]
            amp_med = subset['day_amplitude'].mean()
            print(f"  {ctx:<25} {amp_med:>10.1f} {len(subset):>5}")
        
        # Salvar
        df_ctx.to_csv(f'/home/ubuntu/projeto_trading/etapa9_{asset_name.lower()}_contexto_macro.csv', index=False)
        print(f"\n  Salvo: etapa9_{asset_name.lower()}_contexto_macro.csv")
    
    print("\n\n" + "=" * 80)
    print("CONTEXTO MACRO CALCULADO COM SUCESSO")
    print("=" * 80)


if __name__ == '__main__':
    main()
