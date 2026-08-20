"""
Etapa 9 — Calibração Empírica do Classificador de Regime por Amplitude Diária
===============================================================================
Objetivo: Descobrir os thresholds CORRETOS de amplitude diária (em pontos)
para classificar o regime de mercado de WIN e WDO.

Método:
1. Calcular amplitude diária (high_do_dia - low_do_dia) para cada dia nos 18 meses
2. Classificar as instâncias em grupos: TENDÊNCIA, CONSOLIDAÇÃO, AMBOS
3. Cruzar PnL de cada grupo com a amplitude do dia
4. Encontrar os pontos de corte onde cada grupo lucra/perde

Resultado esperado: Thresholds empíricos para WIN e WDO que maximizam
a performance do Cérebro.
"""

import sys
import json
import numpy as np
import pandas as pd
from datetime import date, datetime
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from strategies.cerebro_factory import create_cerebro_instances
from engines.dual_asset_runner import DualAssetRunner

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

# Instâncias classificadas por tipo de regime
TREND_INSTANCES = [
    'SM1_1_CLASSICA_WIN', 'SM1_2_CLASSICA_WDO',
    'SM2_1_TDB_TREND_WIN', 'SM2_2_TDB_TREND_WDO',
    'SM3_2_MOMENTUM_VOLTADINHA_WDO',
    'SM5_1_SEGUNDA_BARRA_WIN', 'SM5_2_SEGUNDA_BARRA_WDO',
    'SM6_1_PULLBACK_TREND_WIN',
    'SM10_1_MTR_WIN', 'SM10_2_MTR_WDO',
    'SM11_1_WEDGE_WIN',
    'SM12_3_SC_WIN', 'SM12_4_DL_WDO', 'SM12_6_RO_WIN',
]

CONSOLIDATION_INSTANCES = [
    'SM8_1_RANGE_FADER_WDO',
]

BOTH_INSTANCES = [
    'SM7_1_MOMENTUM_BREAKOUT_WIN',
    'SM9_1_BREAKOUT_WIN', 'SM9_2_BREAKOUT_WDO',
    'SM12_1_TFO_WIN', 'SM12_2_MC_WIN', 'SM12_5_MC_WDO',
]


def run_backtest_and_collect_trades(parquet_win, parquet_wdo):
    """Roda o backtest e retorna lista de trades com data e instance_id."""
    instances = create_cerebro_instances()
    
    strategies_win = [s for s in instances if 'WIN' in s.instance_id]
    strategies_wdo = [s for s in instances if 'WDO' in s.instance_id]
    
    runner_config = {
        'parquet_win': parquet_win,
        'parquet_wdo': parquet_wdo,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_precedence_rules': True,
            'enable_correlation_reduction': True,
            'regime_gate_min_confidence': 0.3,
        },
    }
    
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    return result.get('trades', [])


def calculate_daily_amplitude(parquet_path, asset_name):
    """Calcula a amplitude diária (high - low do dia) para cada dia no parquet."""
    df = pd.read_parquet(parquet_path)
    
    # Garantir que temos coluna date
    if 'date' in df.columns:
        df['trade_date'] = pd.to_datetime(df['date']).dt.date
    elif 'bar_date' in df.columns:
        df['trade_date'] = pd.to_datetime(df['bar_date']).dt.date
    else:
        # Tentar extrair de datetime
        for col in ['datetime', 'timestamp', 'time']:
            if col in df.columns:
                df['trade_date'] = pd.to_datetime(df[col]).dt.date
                break
    
    # Calcular high e low do dia
    daily = df.groupby('trade_date').agg(
        day_high=('high', 'max'),
        day_low=('low', 'min'),
        day_open=('open', 'first'),
        day_close=('close', 'last'),
        n_bars=('high', 'count'),
    ).reset_index()
    
    daily['amplitude_pts'] = daily['day_high'] - daily['day_low']
    daily['asset'] = asset_name
    
    return daily


def main():
    print("=" * 80)
    print("CALIBRAÇÃO EMPÍRICA — AMPLITUDE DIÁRIA vs PERFORMANCE")
    print("=" * 80)
    
    # --- PASSO 1: Calcular amplitude diária para WIN e WDO ---
    print("\n[1] Calculando amplitude diária de cada dia...")
    
    win_2023 = calculate_daily_amplitude(PARQUET_WIN_2023, 'WIN')
    win_2024 = calculate_daily_amplitude(PARQUET_WIN_2024, 'WIN')
    wdo_2023 = calculate_daily_amplitude(PARQUET_WDO_2023, 'WDO')
    wdo_2024 = calculate_daily_amplitude(PARQUET_WDO_2024, 'WDO')
    
    daily_win = pd.concat([win_2023, win_2024], ignore_index=True)
    daily_wdo = pd.concat([wdo_2023, wdo_2024], ignore_index=True)
    
    # Filtrar Jul/2023 a Dez/2024 (IS de 18 meses)
    start_date = date(2023, 7, 1)
    end_date = date(2024, 12, 31)
    daily_win = daily_win[(daily_win['trade_date'] >= start_date) & (daily_win['trade_date'] <= end_date)]
    daily_wdo = daily_wdo[(daily_wdo['trade_date'] >= start_date) & (daily_wdo['trade_date'] <= end_date)]
    
    print(f"   WIN: {len(daily_win)} dias, amplitude média = {daily_win['amplitude_pts'].mean():.0f} pts")
    print(f"   WDO: {len(daily_wdo)} dias, amplitude média = {daily_wdo['amplitude_pts'].mean():.0f} pts")
    
    # --- PASSO 2: Distribuição de amplitude ---
    print("\n[2] DISTRIBUIÇÃO DE AMPLITUDE DIÁRIA:")
    
    print("\n   === WIN (Índice) ===")
    percentiles_win = daily_win['amplitude_pts'].describe(percentiles=[.10, .25, .33, .50, .67, .75, .90])
    print(f"   Mínimo:     {daily_win['amplitude_pts'].min():.0f} pts")
    print(f"   P10:        {daily_win['amplitude_pts'].quantile(0.10):.0f} pts")
    print(f"   P25:        {daily_win['amplitude_pts'].quantile(0.25):.0f} pts")
    print(f"   P33 (1/3):  {daily_win['amplitude_pts'].quantile(0.33):.0f} pts")
    print(f"   Mediana:    {daily_win['amplitude_pts'].quantile(0.50):.0f} pts")
    print(f"   P67 (2/3):  {daily_win['amplitude_pts'].quantile(0.67):.0f} pts")
    print(f"   P75:        {daily_win['amplitude_pts'].quantile(0.75):.0f} pts")
    print(f"   P90:        {daily_win['amplitude_pts'].quantile(0.90):.0f} pts")
    print(f"   Máximo:     {daily_win['amplitude_pts'].max():.0f} pts")
    
    print("\n   === WDO (Dólar) ===")
    print(f"   Mínimo:     {daily_wdo['amplitude_pts'].min():.1f} pts")
    print(f"   P10:        {daily_wdo['amplitude_pts'].quantile(0.10):.1f} pts")
    print(f"   P25:        {daily_wdo['amplitude_pts'].quantile(0.25):.1f} pts")
    print(f"   P33 (1/3):  {daily_wdo['amplitude_pts'].quantile(0.33):.1f} pts")
    print(f"   Mediana:    {daily_wdo['amplitude_pts'].quantile(0.50):.1f} pts")
    print(f"   P67 (2/3):  {daily_wdo['amplitude_pts'].quantile(0.67):.1f} pts")
    print(f"   P75:        {daily_wdo['amplitude_pts'].quantile(0.75):.1f} pts")
    print(f"   P90:        {daily_wdo['amplitude_pts'].quantile(0.90):.1f} pts")
    print(f"   Máximo:     {daily_wdo['amplitude_pts'].max():.1f} pts")
    
    # --- PASSO 3: Rodar backtest e coletar trades por dia ---
    print("\n[3] Rodando backtest 18 meses SEM Gate de Regime (para ver performance pura)...")
    
    # Concatenar parquets para rodar 18 meses de uma vez
    import tempfile, os
    
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    # Filtrar para IS (Jul/2023 a Dez/2024)
    if 'date' in df_win.columns:
        df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
        df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= start_date) & (df_win['_date'] <= end_date)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= start_date) & (df_wdo['_date'] <= end_date)].drop(columns=['_date'])
    
    tmp_win = '/tmp/win_18m.parquet'
    tmp_wdo = '/tmp/wdo_18m.parquet'
    df_win.to_parquet(tmp_win)
    df_wdo.to_parquet(tmp_wdo)
    
    # Rodar SEM gate de regime (confidence muito alta = nunca veta)
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if 'WIN' in s.instance_id]
    strategies_wdo = [s for s in instances if 'WDO' in s.instance_id]
    
    runner_config = {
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
            'regime_gate_min_confidence': 0.99,  # Desabilita gate
        },
    }
    
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    trades = result.get('trades', [])
    
    print(f"   Total de trades: {len(trades)}")
    
    # --- PASSO 4: Cruzar trades com amplitude diária ---
    print("\n[4] Cruzando performance por faixa de amplitude...")
    
    # Criar lookup de amplitude por data
    amp_win_lookup = dict(zip(daily_win['trade_date'], daily_win['amplitude_pts']))
    amp_wdo_lookup = dict(zip(daily_wdo['trade_date'], daily_wdo['amplitude_pts']))
    
    # Classificar cada trade
    results_by_amplitude = []
    for t in trades:
        trade_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        instance_id = t.instance_id
        pnl = t.net_pnl
        
        # Determinar ativo
        if 'WIN' in instance_id:
            asset = 'WIN'
            amplitude = amp_win_lookup.get(trade_date, None)
        else:
            asset = 'WDO'
            amplitude = amp_wdo_lookup.get(trade_date, None)
        
        if amplitude is None:
            continue
        
        # Classificar instância
        if instance_id in TREND_INSTANCES:
            group = 'TREND'
        elif instance_id in CONSOLIDATION_INSTANCES:
            group = 'CONSOLIDATION'
        elif instance_id in BOTH_INSTANCES:
            group = 'BOTH'
        else:
            group = 'UNKNOWN'
        
        results_by_amplitude.append({
            'date': trade_date,
            'instance_id': instance_id,
            'asset': asset,
            'amplitude': amplitude,
            'group': group,
            'pnl': pnl,
        })
    
    df_results = pd.DataFrame(results_by_amplitude)
    print(f"   Trades classificados: {len(df_results)}")
    
    # --- PASSO 5: Análise por faixas de amplitude ---
    print("\n[5] PERFORMANCE POR FAIXA DE AMPLITUDE:")
    
    # WIN
    print("\n" + "=" * 60)
    print("   === WIN (Índice) — Performance por Faixa ===")
    print("=" * 60)
    
    df_win_trades = df_results[df_results['asset'] == 'WIN']
    
    # Criar faixas de 250 em 250 pontos para WIN
    win_bins = list(range(0, 5001, 250))
    win_labels = [f"{win_bins[i]}-{win_bins[i+1]}" for i in range(len(win_bins)-1)]
    df_win_trades = df_win_trades.copy()
    df_win_trades['faixa'] = pd.cut(df_win_trades['amplitude'], bins=win_bins, labels=win_labels, include_lowest=True)
    
    for group in ['TREND', 'CONSOLIDATION', 'BOTH']:
        subset = df_win_trades[df_win_trades['group'] == group]
        if len(subset) == 0:
            continue
        print(f"\n   Grupo: {group} ({len(subset)} trades)")
        print(f"   {'Faixa (pts)':<15} {'Trades':<8} {'WR':<8} {'PnL':<12} {'PnL/Trade':<10}")
        print(f"   {'-'*55}")
        
        for faixa in win_labels:
            f_data = subset[subset['faixa'] == faixa]
            if len(f_data) == 0:
                continue
            n = len(f_data)
            wr = (f_data['pnl'] > 0).mean() * 100
            total_pnl = f_data['pnl'].sum()
            avg_pnl = f_data['pnl'].mean()
            print(f"   {faixa:<15} {n:<8} {wr:<8.1f} R${total_pnl:<10,.0f} R${avg_pnl:<8,.0f}")
    
    # WDO
    print("\n" + "=" * 60)
    print("   === WDO (Dólar) — Performance por Faixa ===")
    print("=" * 60)
    
    df_wdo_trades = df_results[df_results['asset'] == 'WDO']
    
    # Criar faixas de 10 em 10 pontos para WDO
    wdo_bins = list(range(0, 201, 10))
    wdo_labels = [f"{wdo_bins[i]}-{wdo_bins[i+1]}" for i in range(len(wdo_bins)-1)]
    df_wdo_trades = df_wdo_trades.copy()
    df_wdo_trades['faixa'] = pd.cut(df_wdo_trades['amplitude'], bins=wdo_bins, labels=wdo_labels, include_lowest=True)
    
    for group in ['TREND', 'CONSOLIDATION', 'BOTH']:
        subset = df_wdo_trades[df_wdo_trades['group'] == group]
        if len(subset) == 0:
            continue
        print(f"\n   Grupo: {group} ({len(subset)} trades)")
        print(f"   {'Faixa (pts)':<15} {'Trades':<8} {'WR':<8} {'PnL':<12} {'PnL/Trade':<10}")
        print(f"   {'-'*55}")
        
        for faixa in wdo_labels:
            f_data = subset[subset['faixa'] == faixa]
            if len(f_data) == 0:
                continue
            n = len(f_data)
            wr = (f_data['pnl'] > 0).mean() * 100
            total_pnl = f_data['pnl'].sum()
            avg_pnl = f_data['pnl'].mean()
            print(f"   {faixa:<15} {n:<8} {wr:<8.1f} R${total_pnl:<10,.0f} R${avg_pnl:<8,.0f}")
    
    # --- PASSO 6: Encontrar thresholds ótimos ---
    print("\n" + "=" * 60)
    print("[6] BUSCA DE THRESHOLDS ÓTIMOS")
    print("=" * 60)
    
    # Para WIN: testar diferentes pontos de corte
    print("\n   === WIN: Testando pontos de corte ===")
    print(f"   {'Corte Baixo':<12} {'Corte Alto':<12} {'PnL TREND':<12} {'PnL CONSOL':<12} {'PnL Total':<12}")
    print(f"   {'-'*60}")
    
    for low_cut in range(500, 2001, 250):
        for high_cut in range(low_cut + 500, 4001, 250):
            # Simular: TREND só opera se amplitude > low_cut
            # CONSOLIDATION só opera se amplitude < high_cut
            trend_ok = df_win_trades[(df_win_trades['group'] == 'TREND') & (df_win_trades['amplitude'] >= low_cut)]
            consol_ok = df_win_trades[(df_win_trades['group'] == 'CONSOLIDATION') & (df_win_trades['amplitude'] < high_cut)]
            both_ok = df_win_trades[df_win_trades['group'] == 'BOTH']
            
            total_pnl = trend_ok['pnl'].sum() + consol_ok['pnl'].sum() + both_ok['pnl'].sum()
            
            if low_cut in [750, 1000, 1250, 1500, 1750] and high_cut in [1500, 2000, 2500, 3000]:
                print(f"   {low_cut:<12} {high_cut:<12} R${trend_ok['pnl'].sum():<10,.0f} R${consol_ok['pnl'].sum():<10,.0f} R${total_pnl:<10,.0f}")
    
    # Para WDO: testar diferentes pontos de corte
    print("\n   === WDO: Testando pontos de corte ===")
    print(f"   {'Corte Baixo':<12} {'Corte Alto':<12} {'PnL TREND':<12} {'PnL CONSOL':<12} {'PnL Total':<12}")
    print(f"   {'-'*60}")
    
    for low_cut in range(20, 81, 10):
        for high_cut in range(low_cut + 20, 151, 10):
            trend_ok = df_wdo_trades[(df_wdo_trades['group'] == 'TREND') & (df_wdo_trades['amplitude'] >= low_cut)]
            consol_ok = df_wdo_trades[(df_wdo_trades['group'] == 'CONSOLIDATION') & (df_wdo_trades['amplitude'] < high_cut)]
            both_ok = df_wdo_trades[df_wdo_trades['group'] == 'BOTH']
            
            total_pnl = trend_ok['pnl'].sum() + consol_ok['pnl'].sum() + both_ok['pnl'].sum()
            
            if low_cut in [30, 40, 50, 60, 70] and high_cut in [60, 70, 80, 90, 100]:
                print(f"   {low_cut:<12} {high_cut:<12} R${trend_ok['pnl'].sum():<10,.0f} R${consol_ok['pnl'].sum():<10,.0f} R${total_pnl:<10,.0f}")
    
    # --- PASSO 7: Resumo final ---
    print("\n" + "=" * 80)
    print("[7] RESUMO — DADOS PARA DECISÃO")
    print("=" * 80)
    
    # Melhor combinação WIN
    best_win_pnl = -999999
    best_win_cuts = (0, 0)
    for low_cut in range(500, 2501, 125):
        for high_cut in range(low_cut + 250, 4001, 125):
            trend_ok = df_win_trades[(df_win_trades['group'] == 'TREND') & (df_win_trades['amplitude'] >= low_cut)]
            consol_ok = df_win_trades[(df_win_trades['group'] == 'CONSOLIDATION') & (df_win_trades['amplitude'] < high_cut)]
            both_ok = df_win_trades[df_win_trades['group'] == 'BOTH']
            total = trend_ok['pnl'].sum() + consol_ok['pnl'].sum() + both_ok['pnl'].sum()
            if total > best_win_pnl:
                best_win_pnl = total
                best_win_cuts = (low_cut, high_cut)
    
    print(f"\n   MELHOR COMBINAÇÃO WIN:")
    print(f"   - Corte baixo (consolidação < X): {best_win_cuts[0]} pts")
    print(f"   - Corte alto (tendência > X): {best_win_cuts[1]} pts")
    print(f"   - PnL resultante: R$ {best_win_pnl:,.0f}")
    
    # Melhor combinação WDO
    best_wdo_pnl = -999999
    best_wdo_cuts = (0, 0)
    for low_cut in range(10, 101, 5):
        for high_cut in range(low_cut + 10, 201, 5):
            trend_ok = df_wdo_trades[(df_wdo_trades['group'] == 'TREND') & (df_wdo_trades['amplitude'] >= low_cut)]
            consol_ok = df_wdo_trades[(df_wdo_trades['group'] == 'CONSOLIDATION') & (df_wdo_trades['amplitude'] < high_cut)]
            both_ok = df_wdo_trades[df_wdo_trades['group'] == 'BOTH']
            total = trend_ok['pnl'].sum() + consol_ok['pnl'].sum() + both_ok['pnl'].sum()
            if total > best_wdo_pnl:
                best_wdo_pnl = total
                best_wdo_cuts = (low_cut, high_cut)
    
    print(f"\n   MELHOR COMBINAÇÃO WDO:")
    print(f"   - Corte baixo (consolidação < X): {best_wdo_cuts[0]} pts")
    print(f"   - Corte alto (tendência > X): {best_wdo_cuts[1]} pts")
    print(f"   - PnL resultante: R$ {best_wdo_pnl:,.0f}")
    
    # Salvar resultados
    output = {
        'win_distribution': {
            'mean': float(daily_win['amplitude_pts'].mean()),
            'median': float(daily_win['amplitude_pts'].median()),
            'p25': float(daily_win['amplitude_pts'].quantile(0.25)),
            'p75': float(daily_win['amplitude_pts'].quantile(0.75)),
            'p10': float(daily_win['amplitude_pts'].quantile(0.10)),
            'p90': float(daily_win['amplitude_pts'].quantile(0.90)),
        },
        'wdo_distribution': {
            'mean': float(daily_wdo['amplitude_pts'].mean()),
            'median': float(daily_wdo['amplitude_pts'].median()),
            'p25': float(daily_wdo['amplitude_pts'].quantile(0.25)),
            'p75': float(daily_wdo['amplitude_pts'].quantile(0.75)),
            'p10': float(daily_wdo['amplitude_pts'].quantile(0.10)),
            'p90': float(daily_wdo['amplitude_pts'].quantile(0.90)),
        },
        'best_thresholds': {
            'win_consolidation_below': best_win_cuts[0],
            'win_trend_above': best_win_cuts[1],
            'wdo_consolidation_below': best_wdo_cuts[0],
            'wdo_trend_above': best_wdo_cuts[1],
        },
        'best_pnl': {
            'win': best_win_pnl,
            'wdo': best_wdo_pnl,
        }
    }
    
    with open('/home/ubuntu/projeto_trading/etapa9_calibracao_amplitude_resultado.json', 'w') as f:
        json.dump(output, f, indent=2)
    
    print(f"\n   Resultados salvos em etapa9_calibracao_amplitude_resultado.json")
    print("\n" + "=" * 80)
    print("CALIBRAÇÃO COMPLETA")
    print("=" * 80)


if __name__ == '__main__':
    main()
