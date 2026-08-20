"""
Etapa 9 — Cérebro Rigoroso: Análise de Amplitude do Dia vs Performance
=========================================================================
O Cérebro não filtra a qualidade da entrada — ele filtra o DIA e o MOMENTO.

Este script:
1. Calcula a amplitude FINAL do dia para cada dia dos 18 meses
2. Calcula a amplitude ACUMULADA até o momento de cada trade
3. Cruza com a performance de cada instância
4. Identifica os thresholds ótimos para cada instância
5. Simula o Cérebro rigoroso e mede o impacto
"""

import sys
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset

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
    print("CÉREBRO RIGOROSO — AMPLITUDE DO DIA vs PERFORMANCE POR INSTÂNCIA")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/5] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)]
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)]
    
    # Calcular amplitude FINAL de cada dia
    print("\n[2/5] Calculando amplitude final de cada dia...")
    win_daily = df_win.groupby('_date').agg(
        day_high=('high', 'max'),
        day_low=('low', 'min'),
    ).reset_index()
    win_daily['amplitude_final'] = win_daily['day_high'] - win_daily['day_low']
    win_amp = dict(zip(win_daily['_date'], win_daily['amplitude_final']))
    
    wdo_daily = df_wdo.groupby('_date').agg(
        day_high=('high', 'max'),
        day_low=('low', 'min'),
    ).reset_index()
    wdo_daily['amplitude_final'] = wdo_daily['day_high'] - wdo_daily['day_low']
    wdo_amp = dict(zip(wdo_daily['_date'], wdo_daily['amplitude_final']))
    
    # Também calcular amplitude do DIA ANTERIOR
    win_dates_sorted = sorted(win_amp.keys())
    win_amp_prev = {}
    for i, d in enumerate(win_dates_sorted):
        if i > 0:
            win_amp_prev[d] = win_amp[win_dates_sorted[i-1]]
        else:
            win_amp_prev[d] = win_amp[d]  # Primeiro dia usa ele mesmo
    
    wdo_dates_sorted = sorted(wdo_amp.keys())
    wdo_amp_prev = {}
    for i, d in enumerate(wdo_dates_sorted):
        if i > 0:
            wdo_amp_prev[d] = wdo_amp[wdo_dates_sorted[i-1]]
        else:
            wdo_amp_prev[d] = wdo_amp[d]
    
    print(f"  WIN: {len(win_amp)} dias | Amplitude média: {np.mean(list(win_amp.values())):.0f} pts")
    print(f"  WDO: {len(wdo_amp)} dias | Amplitude média: {np.mean(list(wdo_amp.values())):.1f} pts")
    
    # Rodar backtest
    print("\n[3/5] Rodando backtest...")
    df_win_clean = df_win.drop(columns=['_date']).sort_values(['date', 'bar_number']).reset_index(drop=True)
    df_wdo_clean = df_wdo.drop(columns=['_date']).sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    tmp_win = '/tmp/win_cerebro_rig.parquet'
    tmp_wdo = '/tmp/wdo_cerebro_rig.parquet'
    df_win_clean.to_parquet(tmp_win)
    df_wdo_clean.to_parquet(tmp_wdo)
    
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
    
    # Associar cada trade à amplitude do dia e do dia anterior
    print("\n[4/5] Cruzando trades com amplitude do dia...")
    
    trade_records = []
    for t in trades:
        entry_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        is_win = 'WIN' in t.instance_id
        
        if is_win:
            amp_final = win_amp.get(entry_date, 0)
            amp_prev = win_amp_prev.get(entry_date, 0)
        else:
            amp_final = wdo_amp.get(entry_date, 0)
            amp_prev = wdo_amp_prev.get(entry_date, 0)
        
        trade_records.append({
            'instance_id': t.instance_id,
            'asset': 'WIN' if is_win else 'WDO',
            'date': entry_date,
            'net_pnl': t.net_pnl,
            'is_winner': t.net_pnl > 0,
            'amp_final': amp_final,
            'amp_prev': amp_prev,
        })
    
    df = pd.DataFrame(trade_records)
    
    # === ANÁLISE DETALHADA ===
    print("\n[5/5] ANÁLISE DETALHADA")
    print("=" * 80)
    
    # ---- WIN: Amplitude Final do Dia ----
    print("\n\n  ═══════════════════════════════════════════════════════════")
    print("  WIN — PERFORMANCE POR AMPLITUDE FINAL DO DIA")
    print("  ═══════════════════════════════════════════════════════════")
    
    win_df = df[df['asset'] == 'WIN']
    win_bins = [0, 600, 800, 1000, 1250, 1500, 2000, 2500, 3000, 10000]
    win_labels = ['<600', '600-800', '800-1000', '1000-1250', '1250-1500', '1500-2000', '2000-2500', '2500-3000', '>3000']
    
    win_df = win_df.copy()
    win_df['amp_faixa'] = pd.cut(win_df['amp_final'], bins=win_bins, labels=win_labels)
    
    print(f"\n  {'Amplitude':<12} {'Trades':>7} {'WR':>7} {'PnL/Trade':>10} {'PnL Total':>12} {'Dias':>6}")
    print(f"  {'-'*12} {'-'*7} {'-'*7} {'-'*10} {'-'*12} {'-'*6}")
    
    for faixa in win_labels:
        s = win_df[win_df['amp_faixa'] == faixa]
        if len(s) == 0:
            continue
        wr = s['is_winner'].mean() * 100
        pnl_med = s['net_pnl'].mean()
        pnl_tot = s['net_pnl'].sum()
        dias = s['date'].nunique()
        print(f"  {faixa:<12} {len(s):>7} {wr:>6.1f}% {pnl_med:>10,.0f} {pnl_tot:>12,.0f} {dias:>6}")
    
    # ---- WIN: Amplitude do Dia ANTERIOR ----
    print("\n\n  ═══════════════════════════════════════════════════════════")
    print("  WIN — PERFORMANCE POR AMPLITUDE DO DIA ANTERIOR")
    print("  ═══════════════════════════════════════════════════════════")
    
    win_df['amp_prev_faixa'] = pd.cut(win_df['amp_prev'], bins=win_bins, labels=win_labels)
    
    print(f"\n  {'Amp D-1':<12} {'Trades':>7} {'WR':>7} {'PnL/Trade':>10} {'PnL Total':>12}")
    print(f"  {'-'*12} {'-'*7} {'-'*7} {'-'*10} {'-'*12}")
    
    for faixa in win_labels:
        s = win_df[win_df['amp_prev_faixa'] == faixa]
        if len(s) == 0:
            continue
        wr = s['is_winner'].mean() * 100
        pnl_med = s['net_pnl'].mean()
        pnl_tot = s['net_pnl'].sum()
        print(f"  {faixa:<12} {len(s):>7} {wr:>6.1f}% {pnl_med:>10,.0f} {pnl_tot:>12,.0f}")
    
    # ---- WDO: Amplitude Final do Dia ----
    print("\n\n  ═══════════════════════════════════════════════════════════")
    print("  WDO — PERFORMANCE POR AMPLITUDE FINAL DO DIA")
    print("  ═══════════════════════════════════════════════════════════")
    
    wdo_df = df[df['asset'] == 'WDO']
    wdo_bins = [0, 20, 30, 40, 50, 60, 80, 100, 150, 500]
    wdo_labels = ['<20', '20-30', '30-40', '40-50', '50-60', '60-80', '80-100', '100-150', '>150']
    
    wdo_df = wdo_df.copy()
    wdo_df['amp_faixa'] = pd.cut(wdo_df['amp_final'], bins=wdo_bins, labels=wdo_labels)
    
    print(f"\n  {'Amplitude':<12} {'Trades':>7} {'WR':>7} {'PnL/Trade':>10} {'PnL Total':>12} {'Dias':>6}")
    print(f"  {'-'*12} {'-'*7} {'-'*7} {'-'*10} {'-'*12} {'-'*6}")
    
    for faixa in wdo_labels:
        s = wdo_df[wdo_df['amp_faixa'] == faixa]
        if len(s) == 0:
            continue
        wr = s['is_winner'].mean() * 100
        pnl_med = s['net_pnl'].mean()
        pnl_tot = s['net_pnl'].sum()
        dias = s['date'].nunique()
        print(f"  {faixa:<12} {len(s):>7} {wr:>6.1f}% {pnl_med:>10,.0f} {pnl_tot:>12,.0f} {dias:>6}")
    
    # ---- WDO: Amplitude do Dia ANTERIOR ----
    print("\n\n  ═══════════════════════════════════════════════════════════")
    print("  WDO — PERFORMANCE POR AMPLITUDE DO DIA ANTERIOR")
    print("  ═══════════════════════════════════════════════════════════")
    
    wdo_df['amp_prev_faixa'] = pd.cut(wdo_df['amp_prev'], bins=wdo_bins, labels=wdo_labels)
    
    print(f"\n  {'Amp D-1':<12} {'Trades':>7} {'WR':>7} {'PnL/Trade':>10} {'PnL Total':>12}")
    print(f"  {'-'*12} {'-'*7} {'-'*7} {'-'*10} {'-'*12}")
    
    for faixa in wdo_labels:
        s = wdo_df[wdo_df['amp_prev_faixa'] == faixa]
        if len(s) == 0:
            continue
        wr = s['is_winner'].mean() * 100
        pnl_med = s['net_pnl'].mean()
        pnl_tot = s['net_pnl'].sum()
        print(f"  {faixa:<12} {len(s):>7} {wr:>6.1f}% {pnl_med:>10,.0f} {pnl_tot:>12,.0f}")
    
    # ---- POR INSTÂNCIA: Onde cada uma ganha e perde ----
    print("\n\n  ═══════════════════════════════════════════════════════════")
    print("  PERFORMANCE POR INSTÂNCIA × AMPLITUDE DO DIA")
    print("  ═══════════════════════════════════════════════════════════")
    
    for inst_id in sorted(df['instance_id'].unique()):
        inst_df = df[df['instance_id'] == inst_id]
        is_win = 'WIN' in inst_id
        
        if is_win:
            # Dividir em 3 faixas: consolidado, normal, tendência forte
            inst_df = inst_df.copy()
            inst_df['regime'] = pd.cut(inst_df['amp_final'], 
                                       bins=[0, 1000, 1500, 10000],
                                       labels=['CONSOLIDADO (<1000)', 'NORMAL (1000-1500)', 'TENDÊNCIA (>1500)'])
        else:
            inst_df = inst_df.copy()
            inst_df['regime'] = pd.cut(inst_df['amp_final'],
                                       bins=[0, 35, 55, 500],
                                       labels=['CONSOLIDADO (<35)', 'NORMAL (35-55)', 'TENDÊNCIA (>55)'])
        
        total_pnl = inst_df['net_pnl'].sum()
        total_trades = len(inst_df)
        total_wr = inst_df['is_winner'].mean() * 100
        
        print(f"\n  {inst_id} — Total: {total_trades} trades, PnL: R$ {total_pnl:,.0f}, WR: {total_wr:.1f}%")
        
        for regime in inst_df['regime'].cat.categories:
            s = inst_df[inst_df['regime'] == regime]
            if len(s) == 0:
                continue
            wr = s['is_winner'].mean() * 100
            pnl = s['net_pnl'].sum()
            pnl_med = s['net_pnl'].mean()
            mark = "✅" if pnl > 0 else "❌"
            print(f"    {mark} {regime:<25} Trades: {len(s):>4} | WR: {wr:>5.1f}% | PnL: R$ {pnl:>10,.0f} | Média: R$ {pnl_med:>6,.0f}")
    
    # === SIMULAÇÃO DO CÉREBRO RIGOROSO ===
    print("\n\n  ═══════════════════════════════════════════════════════════")
    print("  SIMULAÇÃO: CÉREBRO RIGOROSO (vetar dias desfavoráveis)")
    print("  ═══════════════════════════════════════════════════════════")
    
    # Regra simples baseada nos dados:
    # WIN: vetar dias com amplitude < 800 pts (consolidação extrema)
    # WDO: vetar dias com amplitude < 30 pts (consolidação extrema)
    # Usar amplitude do DIA ANTERIOR como proxy (disponível na abertura)
    
    thresholds = [
        ('WIN amp_prev >= 800', lambda r: not (r['asset'] == 'WIN' and r['amp_prev'] < 800)),
        ('WIN amp_prev >= 1000', lambda r: not (r['asset'] == 'WIN' and r['amp_prev'] < 1000)),
        ('WIN amp_prev >= 1250', lambda r: not (r['asset'] == 'WIN' and r['amp_prev'] < 1250)),
        ('WDO amp_prev >= 30', lambda r: not (r['asset'] == 'WDO' and r['amp_prev'] < 30)),
        ('WDO amp_prev >= 40', lambda r: not (r['asset'] == 'WDO' and r['amp_prev'] < 40)),
        ('WDO amp_prev >= 50', lambda r: not (r['asset'] == 'WDO' and r['amp_prev'] < 50)),
        ('COMBO: WIN>=1000 + WDO>=35', lambda r: not ((r['asset'] == 'WIN' and r['amp_prev'] < 1000) or (r['asset'] == 'WDO' and r['amp_prev'] < 35))),
        ('COMBO: WIN>=1250 + WDO>=40', lambda r: not ((r['asset'] == 'WIN' and r['amp_prev'] < 1250) or (r['asset'] == 'WDO' and r['amp_prev'] < 40))),
    ]
    
    baseline_pnl = df['net_pnl'].sum()
    baseline_trades = len(df)
    baseline_wr = df['is_winner'].mean() * 100
    
    print(f"\n  BASELINE: {baseline_trades} trades | WR: {baseline_wr:.1f}% | PnL: R$ {baseline_pnl:,.0f}")
    print(f"\n  {'Regra':<35} {'Trades':>7} {'Vetados':>8} {'WR':>7} {'PnL':>12} {'Delta':>10}")
    print(f"  {'-'*35} {'-'*7} {'-'*8} {'-'*7} {'-'*12} {'-'*10}")
    
    for name, rule in thresholds:
        filtered = df[df.apply(rule, axis=1)]
        vetados = len(df) - len(filtered)
        if len(filtered) == 0:
            continue
        wr = filtered['is_winner'].mean() * 100
        pnl = filtered['net_pnl'].sum()
        delta = pnl - baseline_pnl
        print(f"  {name:<35} {len(filtered):>7} {vetados:>8} {wr:>6.1f}% {pnl:>12,.0f} {delta:>+10,.0f}")
    
    print("\n" + "=" * 80)
    print("ANÁLISE CONCLUÍDA")
    print("=" * 80)


if __name__ == '__main__':
    main()
