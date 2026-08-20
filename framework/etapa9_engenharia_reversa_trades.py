"""
Etapa 9 — Engenharia Reversa dos Trades
=========================================
Objetivo: Separar vencedores de perdedores e identificar ESTATISTICAMENTE
o que os diferencia. Sem chutes — apenas dados.

Métricas analisadas para cada trade:
1. Tamanho da barra de sinal (range em pontos e vs ATR)
2. Corpo da barra de sinal (body ratio = corpo/range)
3. Pavio contra (% do range que é pavio na direção oposta ao trade)
4. Posição relativa à EMA20 (acima/abaixo, distância)
5. Hora do dia
6. Amplitude acumulada do dia até o momento da entrada
7. Overlap das últimas 5 barras (consolidação local)
8. Slope da EMA20 (tendência local)
9. Número de barras desde o último swing (momentum)
10. Instância (para ver se o problema é concentrado)
"""

import sys
import numpy as np
import pandas as pd
from datetime import date, time
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset, Bar, State

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)


def main():
    print("=" * 80)
    print("ENGENHARIA REVERSA DOS TRADES — O QUE DIFERENCIA VENCEDORES DE PERDEDORES")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/5] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    df_win = df_win.sort_values(['date', 'bar_number']).reset_index(drop=True)
    df_wdo = df_wdo.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    tmp_win = '/tmp/win_eng_rev.parquet'
    tmp_wdo = '/tmp/wdo_eng_rev.parquet'
    df_win.to_parquet(tmp_win)
    df_wdo.to_parquet(tmp_wdo)
    print(f"  WIN: {len(df_win)} barras | WDO: {len(df_wdo)} barras")
    
    # Rodar backtest
    print("\n[2/5] Rodando backtest para capturar trades...")
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    config = {
        'parquet_win': tmp_win,
        'parquet_wdo': tmp_wdo,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_precedence_rules': True,
            'enable_correlation_reduction': True,
            'enable_regime_gate': False,
        },
    }
    
    runner = DualAssetRunner(config)
    result = runner.run()
    trades = result.get('trades', [])
    print(f"  Total trades: {len(trades)}")
    
    # Construir lookup de barras por (date, bar_number) para cada ativo
    print("\n[3/5] Construindo contexto de mercado para cada trade...")
    
    # Indexar barras
    win_bars = {}
    for _, row in df_win.iterrows():
        d = row['date'] if isinstance(row['date'], date) else pd.Timestamp(row['date']).date()
        bn = row['bar_number']
        win_bars[(d, bn)] = row
    
    wdo_bars = {}
    for _, row in df_wdo.iterrows():
        d = row['date'] if isinstance(row['date'], date) else pd.Timestamp(row['date']).date()
        bn = row['bar_number']
        wdo_bars[(d, bn)] = row
    
    # Para cada trade, capturar métricas da barra de entrada e contexto
    print("\n[4/5] Extraindo métricas de cada trade...")
    
    trade_data = []
    for t in trades:
        # Determinar ativo
        is_win = 'WIN' in t.instance_id
        bars_lookup = win_bars if is_win else wdo_bars
        
        # Encontrar a barra de entrada
        entry_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        entry_bar_num = None
        entry_bar = None
        
        # Buscar a barra mais próxima do entry_time
        for bn in range(1, 100):
            key = (entry_date, bn)
            if key in bars_lookup:
                bar_row = bars_lookup[key]
                # Verificar se o preço de entrada está dentro do range desta barra
                if bar_row['low'] <= t.entry_price <= bar_row['high']:
                    entry_bar = bar_row
                    entry_bar_num = bn
                    break
                # Ou se é a barra mais próxima em tempo
                if entry_bar is None:
                    entry_bar = bar_row
                    entry_bar_num = bn
        
        if entry_bar is None:
            continue
        
        # === MÉTRICAS DA BARRA DE SINAL ===
        bar_range = entry_bar['high'] - entry_bar['low']
        bar_body = abs(entry_bar['close'] - entry_bar['open'])
        body_ratio = bar_body / bar_range if bar_range > 0 else 0
        
        # Pavio contra (depende da direção)
        direction = t.direction if hasattr(t, 'direction') else (1 if t.net_pnl > 0 else -1)
        if direction == 1:  # Long
            pavio_contra = entry_bar['open'] - entry_bar['low'] if entry_bar['close'] > entry_bar['open'] else entry_bar['close'] - entry_bar['low']
        else:  # Short
            pavio_contra = entry_bar['high'] - entry_bar['open'] if entry_bar['close'] < entry_bar['open'] else entry_bar['high'] - entry_bar['close']
        pavio_contra_pct = pavio_contra / bar_range if bar_range > 0 else 0
        
        # Tamanho relativo ao ATR (usando as últimas 14 barras)
        atr_bars = []
        for bn_prev in range(max(1, entry_bar_num - 14), entry_bar_num):
            key_prev = (entry_date, bn_prev)
            if key_prev in bars_lookup:
                prev = bars_lookup[key_prev]
                atr_bars.append(prev['high'] - prev['low'])
        atr_local = np.mean(atr_bars) if atr_bars else bar_range
        range_vs_atr = bar_range / atr_local if atr_local > 0 else 1.0
        
        # === CONTEXTO (últimas 5 barras antes da entrada) ===
        context_bars = []
        for bn_prev in range(max(1, entry_bar_num - 5), entry_bar_num):
            key_prev = (entry_date, bn_prev)
            if key_prev in bars_lookup:
                context_bars.append(bars_lookup[key_prev])
        
        # Overlap das últimas 5 barras
        if len(context_bars) >= 2:
            overlaps = []
            for i in range(1, len(context_bars)):
                prev_bar = context_bars[i-1]
                curr_bar = context_bars[i]
                overlap_high = min(prev_bar['high'], curr_bar['high'])
                overlap_low = max(prev_bar['low'], curr_bar['low'])
                total_range = max(prev_bar['high'], curr_bar['high']) - min(prev_bar['low'], curr_bar['low'])
                if total_range > 0:
                    overlaps.append(max(0, overlap_high - overlap_low) / total_range)
            overlap_5 = np.mean(overlaps) if overlaps else 0
        else:
            overlap_5 = 0
        
        # EMA20 proxy (média dos closes das últimas 20 barras)
        ema_bars = []
        for bn_prev in range(max(1, entry_bar_num - 20), entry_bar_num):
            key_prev = (entry_date, bn_prev)
            if key_prev in bars_lookup:
                ema_bars.append(bars_lookup[key_prev]['close'])
        ema20_proxy = np.mean(ema_bars) if ema_bars else entry_bar['close']
        
        # Distância à EMA20 (em % do ATR)
        dist_ema = abs(t.entry_price - ema20_proxy) / atr_local if atr_local > 0 else 0
        
        # Slope da EMA (diferença entre EMA atual e EMA de 5 barras atrás)
        ema_5_ago_bars = []
        for bn_prev in range(max(1, entry_bar_num - 25), max(1, entry_bar_num - 5)):
            key_prev = (entry_date, bn_prev)
            if key_prev in bars_lookup:
                ema_5_ago_bars.append(bars_lookup[key_prev]['close'])
        ema_5_ago = np.mean(ema_5_ago_bars) if ema_5_ago_bars else ema20_proxy
        slope_ema = (ema20_proxy - ema_5_ago) / atr_local if atr_local > 0 else 0
        
        # Amplitude acumulada do dia até o momento
        day_high = entry_bar['high']
        day_low = entry_bar['low']
        for bn_prev in range(1, entry_bar_num):
            key_prev = (entry_date, bn_prev)
            if key_prev in bars_lookup:
                prev = bars_lookup[key_prev]
                day_high = max(day_high, prev['high'])
                day_low = min(day_low, prev['low'])
        amplitude_dia = day_high - day_low
        
        # Hora do dia
        hora_entrada = entry_bar_num  # Proxy: bar_number (1=09:00, 2=09:05, etc.)
        
        # === RESULTADO ===
        is_winner = t.net_pnl > 0
        
        trade_data.append({
            'instance_id': t.instance_id,
            'asset': 'WIN' if is_win else 'WDO',
            'net_pnl': t.net_pnl,
            'is_winner': is_winner,
            'bar_range': bar_range,
            'body_ratio': body_ratio,
            'pavio_contra_pct': pavio_contra_pct,
            'range_vs_atr': range_vs_atr,
            'overlap_5': overlap_5,
            'dist_ema': dist_ema,
            'slope_ema': slope_ema,
            'amplitude_dia': amplitude_dia,
            'hora_entrada': hora_entrada,
            'entry_bar_num': entry_bar_num,
        })
    
    df_trades = pd.DataFrame(trade_data)
    print(f"  Trades com métricas: {len(df_trades)}")
    
    # === ANÁLISE ESTATÍSTICA ===
    print("\n[5/5] ANÁLISE ESTATÍSTICA — VENCEDORES vs PERDEDORES")
    print("=" * 80)
    
    winners = df_trades[df_trades['is_winner'] == True]
    losers = df_trades[df_trades['is_winner'] == False]
    
    print(f"\n  Total: {len(df_trades)} trades | Vencedores: {len(winners)} ({len(winners)/len(df_trades)*100:.1f}%) | Perdedores: {len(losers)} ({len(losers)/len(df_trades)*100:.1f}%)")
    
    # Comparar métricas
    metrics = ['body_ratio', 'pavio_contra_pct', 'range_vs_atr', 'overlap_5', 
               'dist_ema', 'slope_ema', 'amplitude_dia', 'hora_entrada']
    
    print(f"\n  {'MÉTRICA':<25} {'VENCEDORES':>12} {'PERDEDORES':>12} {'DELTA':>10} {'SIGNIFICÂNCIA':<15}")
    print(f"  {'-'*25} {'-'*12} {'-'*12} {'-'*10} {'-'*15}")
    
    significant_metrics = []
    
    for metric in metrics:
        w_mean = winners[metric].mean()
        l_mean = losers[metric].mean()
        w_std = winners[metric].std()
        l_std = losers[metric].std()
        
        # Cohen's d (effect size)
        pooled_std = np.sqrt((w_std**2 + l_std**2) / 2)
        cohens_d = (w_mean - l_mean) / pooled_std if pooled_std > 0 else 0
        
        # Significância
        if abs(cohens_d) > 0.5:
            sig = "*** FORTE"
            significant_metrics.append((metric, cohens_d, w_mean, l_mean))
        elif abs(cohens_d) > 0.3:
            sig = "** MODERADO"
            significant_metrics.append((metric, cohens_d, w_mean, l_mean))
        elif abs(cohens_d) > 0.2:
            sig = "* FRACO"
        else:
            sig = "- NULO"
        
        delta = w_mean - l_mean
        print(f"  {metric:<25} {w_mean:>12.4f} {l_mean:>12.4f} {delta:>+10.4f} {sig}")
    
    # Análise por ativo
    print(f"\n\n  ANÁLISE POR ATIVO:")
    print(f"  {'-'*60}")
    for asset in ['WIN', 'WDO']:
        subset = df_trades[df_trades['asset'] == asset]
        w = subset[subset['is_winner'] == True]
        l = subset[subset['is_winner'] == False]
        print(f"\n  {asset}: {len(subset)} trades | WR: {len(w)/len(subset)*100:.1f}%")
        for metric in ['body_ratio', 'pavio_contra_pct', 'range_vs_atr', 'overlap_5']:
            w_m = w[metric].mean()
            l_m = l[metric].mean()
            print(f"    {metric:<22} Venc: {w_m:.4f} | Perd: {l_m:.4f} | Δ: {w_m-l_m:+.4f}")
    
    # Análise por hora do dia
    print(f"\n\n  ANÁLISE POR HORA DO DIA:")
    print(f"  {'-'*60}")
    print(f"  {'Período':<20} {'Trades':>8} {'WR':>8} {'PnL Médio':>12}")
    
    # Agrupar por faixas horárias
    df_trades['hora_faixa'] = pd.cut(df_trades['hora_entrada'], 
                                      bins=[0, 3, 6, 12, 24, 50, 100],
                                      labels=['09:00-09:15', '09:15-09:30', '09:30-10:00', 
                                              '10:00-11:00', '11:00-13:00', '13:00+'])
    
    for faixa in df_trades['hora_faixa'].cat.categories:
        subset = df_trades[df_trades['hora_faixa'] == faixa]
        if len(subset) == 0:
            continue
        wr = subset['is_winner'].mean() * 100
        pnl_med = subset['net_pnl'].mean()
        print(f"  {faixa:<20} {len(subset):>8} {wr:>7.1f}% {pnl_med:>12,.0f}")
    
    # Análise por faixas de body_ratio
    print(f"\n\n  ANÁLISE POR BODY RATIO (Qualidade da Barra de Sinal):")
    print(f"  {'-'*60}")
    print(f"  {'Body Ratio':<20} {'Trades':>8} {'WR':>8} {'PnL Médio':>12} {'PnL Total':>12}")
    
    df_trades['body_faixa'] = pd.cut(df_trades['body_ratio'], 
                                      bins=[0, 0.30, 0.50, 0.70, 1.0],
                                      labels=['0-30%', '30-50%', '50-70%', '70-100%'])
    
    for faixa in df_trades['body_faixa'].cat.categories:
        subset = df_trades[df_trades['body_faixa'] == faixa]
        if len(subset) == 0:
            continue
        wr = subset['is_winner'].mean() * 100
        pnl_med = subset['net_pnl'].mean()
        pnl_tot = subset['net_pnl'].sum()
        print(f"  {faixa:<20} {len(subset):>8} {wr:>7.1f}% {pnl_med:>12,.0f} {pnl_tot:>12,.0f}")
    
    # Análise por faixas de overlap
    print(f"\n\n  ANÁLISE POR OVERLAP (Consolidação Local):")
    print(f"  {'-'*60}")
    print(f"  {'Overlap':<20} {'Trades':>8} {'WR':>8} {'PnL Médio':>12} {'PnL Total':>12}")
    
    df_trades['overlap_faixa'] = pd.cut(df_trades['overlap_5'], 
                                         bins=[0, 0.50, 0.70, 0.85, 1.0],
                                         labels=['0-50%', '50-70%', '70-85%', '85-100%'])
    
    for faixa in df_trades['overlap_faixa'].cat.categories:
        subset = df_trades[df_trades['overlap_faixa'] == faixa]
        if len(subset) == 0:
            continue
        wr = subset['is_winner'].mean() * 100
        pnl_med = subset['net_pnl'].mean()
        pnl_tot = subset['net_pnl'].sum()
        print(f"  {faixa:<20} {len(subset):>8} {wr:>7.1f}% {pnl_med:>12,.0f} {pnl_tot:>12,.0f}")
    
    # Análise por pavio contra
    print(f"\n\n  ANÁLISE POR PAVIO CONTRA (Hesitação na Entrada):")
    print(f"  {'-'*60}")
    print(f"  {'Pavio Contra':<20} {'Trades':>8} {'WR':>8} {'PnL Médio':>12} {'PnL Total':>12}")
    
    df_trades['pavio_faixa'] = pd.cut(df_trades['pavio_contra_pct'], 
                                       bins=[-0.01, 0.10, 0.20, 0.35, 1.0],
                                       labels=['0-10%', '10-20%', '20-35%', '35%+'])
    
    for faixa in df_trades['pavio_faixa'].cat.categories:
        subset = df_trades[df_trades['pavio_faixa'] == faixa]
        if len(subset) == 0:
            continue
        wr = subset['is_winner'].mean() * 100
        pnl_med = subset['net_pnl'].mean()
        pnl_tot = subset['net_pnl'].sum()
        print(f"  {faixa:<20} {len(subset):>8} {wr:>7.1f}% {pnl_med:>12,.0f} {pnl_tot:>12,.0f}")
    
    # Análise por amplitude do dia
    print(f"\n\n  ANÁLISE POR AMPLITUDE DO DIA (Regime Diário):")
    print(f"  {'-'*60}")
    
    # Separar WIN e WDO
    for asset in ['WIN', 'WDO']:
        subset_asset = df_trades[df_trades['asset'] == asset]
        if asset == 'WIN':
            bins = [0, 800, 1250, 2000, 3000, 10000]
            labels = ['<800pts', '800-1250', '1250-2000', '2000-3000', '>3000pts']
        else:
            bins = [0, 30, 50, 80, 120, 500]
            labels = ['<30pts', '30-50', '50-80', '80-120', '>120pts']
        
        subset_asset = subset_asset.copy()
        subset_asset['amp_faixa'] = pd.cut(subset_asset['amplitude_dia'], bins=bins, labels=labels)
        
        print(f"\n  {asset}:")
        print(f"  {'Amplitude':<15} {'Trades':>8} {'WR':>8} {'PnL Médio':>12} {'PnL Total':>12}")
        for faixa in labels:
            s = subset_asset[subset_asset['amp_faixa'] == faixa]
            if len(s) == 0:
                continue
            wr = s['is_winner'].mean() * 100
            pnl_med = s['net_pnl'].mean()
            pnl_tot = s['net_pnl'].sum()
            print(f"  {faixa:<15} {len(s):>8} {wr:>7.1f}% {pnl_med:>12,.0f} {pnl_tot:>12,.0f}")
    
    # Salvar DataFrame para análise posterior
    df_trades.to_csv('/home/ubuntu/projeto_trading/etapa9_trades_com_metricas.csv', index=False)
    print(f"\n  Dados salvos em: etapa9_trades_com_metricas.csv")
    
    # === CONCLUSÃO ===
    print("\n\n" + "=" * 80)
    print("FATORES DISCRIMINANTES ENCONTRADOS (ordenados por impacto):")
    print("=" * 80)
    
    if significant_metrics:
        significant_metrics.sort(key=lambda x: abs(x[1]), reverse=True)
        for metric, d, w_m, l_m in significant_metrics:
            direction = "VENCEDORES TÊM MAIS" if d > 0 else "VENCEDORES TÊM MENOS"
            print(f"\n  {metric}: Cohen's d = {d:.3f} ({direction})")
            print(f"    Vencedores: {w_m:.4f} | Perdedores: {l_m:.4f}")
    else:
        print("\n  NENHUM fator com significância forte encontrado.")
        print("  Isso sugere que o problema não é de qualidade de sinal individual,")
        print("  mas de CONTEXTO DE MERCADO (quando operar, não como operar).")
    
    print("\n" + "=" * 80)
    print("ANÁLISE CONCLUÍDA")
    print("=" * 80)


if __name__ == '__main__':
    main()
