"""
Etapa 9 — Calibração dos 6 Estados do Brooks: WIN e WDO INDEPENDENTES
=======================================================================
Os 6 estados do Al Brooks:
1. SPIKE — Rompimento forte (barras de tendência consecutivas, corpo > 70%)
2. TIGHT CHANNEL — Tendência forte e ordenada (preço de um lado da EMA20)
3. BROAD CHANNEL — Tendência fraca (cruza EMA20, pullbacks profundos)
4. TIGHT TR — Arame farpado (barras pequenas, overlap quase total)
5. BROAD TR — Lateralização ampla (swings claros, sem direção)
6. PULLBACK — Retração dentro de tendência

Abordagem: Analisar os dados DIÁRIOS (não barra a barra) para classificar
cada DIA em um dos 6 estados. O Cérebro decide NO INÍCIO DO DIA se vai
operar ou não, baseado no comportamento do dia anterior e da abertura.
"""

import sys
import numpy as np
import pandas as pd
from datetime import date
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


def classify_day_brooks(day_bars, asset):
    """
    Classifica um dia inteiro em um dos 6 estados do Brooks.
    Usa as barras M5 do dia para calcular métricas agregadas.
    
    Critérios baseados nos CIs e no material do Brooks:
    - SPIKE: Amplitude > P80 + maioria das barras são de tendência (corpo > 60%)
    - TIGHT_CHANNEL: Preço predominantemente de um lado da EMA20 + pullbacks rasos
    - BROAD_CHANNEL: Cruza EMA20 múltiplas vezes + amplitude moderada
    - TIGHT_TR: Amplitude < P20 + overlap alto + barras pequenas
    - BROAD_TR: Amplitude entre P30-P70 + muitas reversões + sem direção clara
    - PULLBACK: Dia de retração após dia forte (usa contexto do dia anterior)
    """
    if len(day_bars) < 10:
        return 'INDEFINIDO'
    
    # Métricas do dia
    opens = day_bars['open'].values
    highs = day_bars['high'].values
    lows = day_bars['low'].values
    closes = day_bars['close'].values
    
    day_high = highs.max()
    day_low = lows.min()
    amplitude = day_high - day_low
    
    # EMA20 proxy (média móvel dos closes)
    if len(closes) >= 20:
        ema20 = pd.Series(closes).ewm(span=20).mean().values
    else:
        ema20 = pd.Series(closes).ewm(span=len(closes)).mean().values
    
    # Barras de tendência (corpo > 60% do range)
    ranges = highs - lows
    bodies = np.abs(closes - opens)
    body_ratios = np.where(ranges > 0, bodies / ranges, 0)
    pct_trend_bars = np.mean(body_ratios > 0.60)
    
    # Direção predominante
    bullish_bars = np.sum(closes > opens)
    bearish_bars = np.sum(closes < opens)
    direction_bias = abs(bullish_bars - bearish_bars) / len(closes)
    
    # Cruzamentos da EMA20
    above_ema = closes > ema20
    crossings = np.sum(np.diff(above_ema.astype(int)) != 0)
    
    # Overlap entre barras consecutivas
    overlaps = []
    for i in range(1, len(highs)):
        overlap_high = min(highs[i], highs[i-1])
        overlap_low = max(lows[i], lows[i-1])
        total_range = max(highs[i], highs[i-1]) - min(lows[i], lows[i-1])
        if total_range > 0:
            overlaps.append(max(0, overlap_high - overlap_low) / total_range)
    avg_overlap = np.mean(overlaps) if overlaps else 0
    
    # Pullbacks (reversões locais)
    reversals = 0
    for i in range(2, len(closes)):
        if (closes[i-1] > closes[i-2] and closes[i] < closes[i-1]) or \
           (closes[i-1] < closes[i-2] and closes[i] > closes[i-1]):
            reversals += 1
    reversal_rate = reversals / len(closes) if len(closes) > 0 else 0
    
    # Slope geral (close final vs close inicial)
    net_move = abs(closes[-1] - opens[0])
    net_move_pct = net_move / amplitude if amplitude > 0 else 0
    
    # Lado da EMA predominante
    pct_above_ema = np.mean(closes > ema20)
    ema_side_dominance = max(pct_above_ema, 1 - pct_above_ema)
    
    # Profundidade dos pullbacks (máximo retrace contra a direção principal)
    if closes[-1] > opens[0]:  # Dia de alta
        max_retrace = (day_high - day_low) - (closes[-1] - opens[0])
    else:  # Dia de baixa
        max_retrace = (day_high - day_low) - (opens[0] - closes[-1])
    retrace_pct = max_retrace / amplitude if amplitude > 0 else 0
    
    return {
        'amplitude': amplitude,
        'pct_trend_bars': pct_trend_bars,
        'direction_bias': direction_bias,
        'crossings': crossings,
        'avg_overlap': avg_overlap,
        'reversal_rate': reversal_rate,
        'net_move_pct': net_move_pct,
        'ema_side_dominance': ema_side_dominance,
        'retrace_pct': retrace_pct,
    }


def classify_state(metrics, amp_percentiles):
    """
    Classifica em estado baseado nas métricas calculadas.
    Usa percentis de amplitude específicos do ativo.
    """
    amp = metrics['amplitude']
    p20, p40, p60, p80 = amp_percentiles
    
    # SPIKE: Amplitude muito alta + muitas barras de tendência + net move alto
    if amp > p80 and metrics['pct_trend_bars'] > 0.50 and metrics['net_move_pct'] > 0.50:
        return 'SPIKE'
    
    # TIGHT_CHANNEL: Ema dominance alta + poucos cruzamentos + pullbacks rasos
    if metrics['ema_side_dominance'] > 0.70 and metrics['crossings'] <= 4 and metrics['retrace_pct'] < 0.50:
        return 'TIGHT_CHANNEL'
    
    # TIGHT_TR: Amplitude baixa + overlap alto + barras pequenas
    if amp < p40 and metrics['avg_overlap'] > 0.55 and metrics['pct_trend_bars'] < 0.35:
        return 'TIGHT_TR'
    
    # BROAD_TR: Amplitude média + muitas reversões + sem direção clara
    if metrics['reversal_rate'] > 0.35 and metrics['net_move_pct'] < 0.25 and metrics['direction_bias'] < 0.20:
        return 'BROAD_TR'
    
    # BROAD_CHANNEL: Cruza EMA muitas vezes + amplitude moderada-alta
    if metrics['crossings'] >= 5 and amp > p40:
        return 'BROAD_CHANNEL'
    
    # PULLBACK: Net move baixo + amplitude moderada (dia de retração)
    if metrics['net_move_pct'] < 0.30 and amp > p40 and metrics['retrace_pct'] > 0.60:
        return 'PULLBACK'
    
    # Default: BROAD_CHANNEL (o mais comum)
    return 'BROAD_CHANNEL'


def main():
    print("=" * 80)
    print("CALIBRAÇÃO DOS 6 ESTADOS DO BROOKS — WIN E WDO INDEPENDENTES")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/4] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)]
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)]
    
    # Processar cada ativo separadamente
    for asset_name, df_asset in [('WIN', df_win), ('WDO', df_wdo)]:
        print(f"\n\n{'='*80}")
        print(f"  ATIVO: {asset_name}")
        print(f"{'='*80}")
        
        # Agrupar por dia
        days = sorted(df_asset['_date'].unique())
        print(f"  Dias úteis: {len(days)}")
        
        # Calcular métricas de cada dia
        day_metrics = []
        for d in days:
            day_bars = df_asset[df_asset['_date'] == d].sort_values('bar_number')
            metrics = classify_day_brooks(day_bars, asset_name)
            if isinstance(metrics, str):
                continue
            metrics['date'] = d
            day_metrics.append(metrics)
        
        df_days = pd.DataFrame(day_metrics)
        
        # Percentis de amplitude para este ativo
        amp_values = df_days['amplitude'].values
        p20 = np.percentile(amp_values, 20)
        p40 = np.percentile(amp_values, 40)
        p60 = np.percentile(amp_values, 60)
        p80 = np.percentile(amp_values, 80)
        
        print(f"\n  AMPLITUDE DO DIA ({asset_name}):")
        print(f"    P10: {np.percentile(amp_values, 10):.1f}")
        print(f"    P20: {p20:.1f}")
        print(f"    P30: {np.percentile(amp_values, 30):.1f}")
        print(f"    P40: {p40:.1f}")
        print(f"    P50 (mediana): {np.percentile(amp_values, 50):.1f}")
        print(f"    P60: {p60:.1f}")
        print(f"    P70: {np.percentile(amp_values, 70):.1f}")
        print(f"    P80: {p80:.1f}")
        print(f"    P90: {np.percentile(amp_values, 90):.1f}")
        
        # Classificar cada dia
        amp_percentiles = (p20, p40, p60, p80)
        df_days['state'] = df_days.apply(lambda row: classify_state(row, amp_percentiles), axis=1)
        
        # Distribuição de estados
        print(f"\n  DISTRIBUIÇÃO DE ESTADOS ({asset_name}):")
        state_counts = df_days['state'].value_counts()
        for state, count in state_counts.items():
            pct = count / len(df_days) * 100
            print(f"    {state:<20} {count:>4} dias ({pct:>5.1f}%)")
        
        # Métricas médias por estado
        print(f"\n  MÉTRICAS MÉDIAS POR ESTADO ({asset_name}):")
        print(f"  {'Estado':<18} {'Amplitude':>10} {'TrendBars':>10} {'Overlap':>10} {'NetMove':>10} {'Crossings':>10}")
        print(f"  {'-'*18} {'-'*10} {'-'*10} {'-'*10} {'-'*10} {'-'*10}")
        
        for state in ['SPIKE', 'TIGHT_CHANNEL', 'BROAD_CHANNEL', 'PULLBACK', 'BROAD_TR', 'TIGHT_TR']:
            s = df_days[df_days['state'] == state]
            if len(s) == 0:
                continue
            print(f"  {state:<18} {s['amplitude'].mean():>10.1f} {s['pct_trend_bars'].mean():>10.3f} "
                  f"{s['avg_overlap'].mean():>10.3f} {s['net_move_pct'].mean():>10.3f} {s['crossings'].mean():>10.1f}")
        
        # Thresholds calibrados
        print(f"\n  THRESHOLDS CALIBRADOS ({asset_name}):")
        print(f"  ─────────────────────────────────────────────────")
        print(f"  SPIKE:         amplitude > {p80:.0f} + trend_bars > 50% + net_move > 50%")
        print(f"  TIGHT_CHANNEL: ema_side > 70% + crossings <= 4 + retrace < 50%")
        print(f"  TIGHT_TR:      amplitude < {p40:.0f} + overlap > 55% + trend_bars < 35%")
        print(f"  BROAD_TR:      reversals > 35% + net_move < 25% + direction_bias < 20%")
        print(f"  BROAD_CHANNEL: crossings >= 5 + amplitude > {p40:.0f}")
        print(f"  PULLBACK:      net_move < 30% + amplitude > {p40:.0f} + retrace > 60%")
        
        # Salvar classificação
        df_days[['date', 'state', 'amplitude', 'pct_trend_bars', 'avg_overlap', 
                 'net_move_pct', 'crossings', 'ema_side_dominance', 'reversal_rate']].to_csv(
            f'/home/ubuntu/projeto_trading/etapa9_{asset_name.lower()}_estados_diarios.csv', index=False)
    
    print("\n\n" + "=" * 80)
    print("CALIBRAÇÃO CONCLUÍDA — Arquivos salvos:")
    print("  etapa9_win_estados_diarios.csv")
    print("  etapa9_wdo_estados_diarios.csv")
    print("=" * 80)


if __name__ == '__main__':
    main()
