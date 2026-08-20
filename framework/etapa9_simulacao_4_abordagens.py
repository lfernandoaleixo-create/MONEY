"""
Etapa 9 — Simulação de 4 Abordagens de Classificação de Regime
================================================================
IMPORTANTE: Este script NÃO altera nenhum código existente.
Ele roda o backtest base (sem gate de regime) e aplica filtros VIRTUAIS
pós-hoc para simular o que cada abordagem faria.

Abordagens testadas:
1. AMPLITUDE FIXA (pontos absolutos) — thresholds fixos em pts
2. AMPLITUDE RELATIVA (ATR) — thresholds em múltiplos do ATR diário
3. AMPLITUDE ACUMULADA (tempo real) — range acumulado até a barra do trade
4. AMPLITUDE + HORA — combina range acumulado com hora do dia

Métricas coletadas: PnL, PF, DD Max, Meses Positivos, Trades
"""

import sys
import json
import numpy as np
import pandas as pd
from datetime import date, datetime, time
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

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)

# Classificação das instâncias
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


def get_instance_group(instance_id):
    if instance_id in TREND_INSTANCES:
        return 'trend'
    elif instance_id in CONSOLIDATION_INSTANCES:
        return 'consolidation'
    elif instance_id in BOTH_INSTANCES:
        return 'both'
    return 'unknown'


def calculate_metrics(trades_pnl_list):
    """Calcula métricas de um conjunto de trades (lista de PnL)."""
    if not trades_pnl_list:
        return {'pnl': 0, 'trades': 0, 'pf': 0, 'wr': 0, 'max_dd': 0}
    
    total_pnl = sum(trades_pnl_list)
    n_trades = len(trades_pnl_list)
    winners = [p for p in trades_pnl_list if p > 0]
    losers = [p for p in trades_pnl_list if p <= 0]
    
    gross_profit = sum(winners) if winners else 0
    gross_loss = abs(sum(losers)) if losers else 0.01
    pf = gross_profit / gross_loss if gross_loss > 0 else 99.0
    wr = len(winners) / n_trades * 100 if n_trades > 0 else 0
    
    # Max drawdown
    equity = 0
    peak = 0
    max_dd = 0
    for pnl in trades_pnl_list:
        equity += pnl
        if equity > peak:
            peak = equity
        dd = peak - equity
        if dd > max_dd:
            max_dd = dd
    
    return {
        'pnl': total_pnl,
        'trades': n_trades,
        'pf': pf,
        'wr': wr,
        'max_dd': max_dd,
    }


def count_positive_months(trades_with_dates):
    """Conta meses positivos."""
    monthly = defaultdict(float)
    for t_date, pnl in trades_with_dates:
        key = (t_date.year, t_date.month)
        monthly[key] += pnl
    
    positive = sum(1 for v in monthly.values() if v > 0)
    total = len(monthly)
    return positive, total


def run_baseline_backtest():
    """Roda o backtest de 18 meses SEM gate de regime (baseline)."""
    print("[BASELINE] Rodando backtest 18 meses sem gate de regime...")
    
    # Concatenar parquets
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    # Filtrar período IS
    if 'date' in df_win.columns:
        df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
        df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    
    tmp_win = '/tmp/win_18m_sim.parquet'
    tmp_wdo = '/tmp/wdo_18m_sim.parquet'
    df_win.to_parquet(tmp_win)
    df_wdo.to_parquet(tmp_wdo)
    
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
    print(f"   Trades obtidos: {len(trades)}")
    return trades, df_win, df_wdo


def build_daily_data(df_win, df_wdo):
    """Constrói dados diários (amplitude, ATR) e dados por barra (amplitude acumulada)."""
    
    # --- Amplitude diária ---
    if 'date' in df_win.columns:
        df_win = df_win.copy()
        df_wdo = df_wdo.copy()
        df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
        df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    
    daily_win = df_win.groupby('_date').agg(
        day_high=('high', 'max'),
        day_low=('low', 'min'),
    ).reset_index()
    daily_win['amplitude'] = daily_win['day_high'] - daily_win['day_low']
    
    daily_wdo = df_wdo.groupby('_date').agg(
        day_high=('high', 'max'),
        day_low=('low', 'min'),
    ).reset_index()
    daily_wdo['amplitude'] = daily_wdo['day_high'] - daily_wdo['day_low']
    
    # --- ATR diário (média de amplitude dos últimos 14 dias) ---
    daily_win['atr_14d'] = daily_win['amplitude'].rolling(14, min_periods=1).mean()
    daily_wdo['atr_14d'] = daily_wdo['amplitude'].rolling(14, min_periods=1).mean()
    
    amp_win = dict(zip(daily_win['_date'], daily_win['amplitude']))
    amp_wdo = dict(zip(daily_wdo['_date'], daily_wdo['amplitude']))
    atr_win = dict(zip(daily_win['_date'], daily_win['atr_14d']))
    atr_wdo = dict(zip(daily_wdo['_date'], daily_wdo['atr_14d']))
    
    # --- Amplitude acumulada por barra (high acumulado - low acumulado até aquela hora) ---
    # Para cada dia, calcular o range acumulado até cada barra de 5 min
    accumulated_win = {}  # {(date, time): amplitude_acumulada}
    accumulated_wdo = {}
    
    for d, group in df_win.groupby('_date'):
        running_high = -999999
        running_low = 999999
        for _, row in group.iterrows():
            running_high = max(running_high, row['high'])
            running_low = min(running_low, row['low'])
            t = row.get('time_start', row.get('time', None))
            if t is not None:
                if hasattr(t, 'time'):
                    t = t.time()
                elif isinstance(t, str):
                    t = datetime.strptime(t, '%H:%M:%S').time() if ':' in t else t
                accumulated_win[(d, t)] = running_high - running_low
    
    for d, group in df_wdo.groupby('_date'):
        running_high = -999999
        running_low = 999999
        for _, row in group.iterrows():
            running_high = max(running_high, row['high'])
            running_low = min(running_low, row['low'])
            t = row.get('time_start', row.get('time', None))
            if t is not None:
                if hasattr(t, 'time'):
                    t = t.time()
                elif isinstance(t, str):
                    t = datetime.strptime(t, '%H:%M:%S').time() if ':' in t else t
                accumulated_wdo[(d, t)] = running_high - running_low
    
    return {
        'amp_win': amp_win, 'amp_wdo': amp_wdo,
        'atr_win': atr_win, 'atr_wdo': atr_wdo,
        'accumulated_win': accumulated_win, 'accumulated_wdo': accumulated_wdo,
    }


def simulate_approach_1(trades, daily_data):
    """
    ABORDAGEM 1: Amplitude Fixa (pontos absolutos)
    WIN: < 1250 = consolidação, > 2500 = tendência forte
    WDO: < 50 = consolidação (tendência desligada)
    """
    THRESHOLDS = {
        'WIN': {'consol_below': 1250, 'trend_above': 2500},
        'WDO': {'consol_below': 50, 'trend_above': 9999},  # SM8 nunca vetada no WDO
    }
    
    filtered = []
    for t in trades:
        t_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        instance_id = t.instance_id
        group = get_instance_group(instance_id)
        asset = 'WIN' if 'WIN' in instance_id else 'WDO'
        
        amp = daily_data['amp_win'].get(t_date, 9999) if asset == 'WIN' else daily_data['amp_wdo'].get(t_date, 9999)
        th = THRESHOLDS[asset]
        
        # Regra: instâncias de TREND vetadas se amplitude < consol_below
        if group == 'trend' and amp < th['consol_below']:
            continue  # VETADO
        
        # Regra: instâncias de CONSOLIDATION vetadas se amplitude > trend_above
        if group == 'consolidation' and amp > th['trend_above']:
            continue  # VETADO
        
        filtered.append((t_date, t.net_pnl))
    
    return filtered


def simulate_approach_2(trades, daily_data):
    """
    ABORDAGEM 2: Amplitude Relativa (múltiplos do ATR de 14 dias)
    Instâncias de TREND: vetadas se amplitude_dia < 0.7 * ATR_14d
    Instâncias de CONSOLIDATION: vetadas se amplitude_dia > 1.5 * ATR_14d
    """
    filtered = []
    for t in trades:
        t_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        instance_id = t.instance_id
        group = get_instance_group(instance_id)
        asset = 'WIN' if 'WIN' in instance_id else 'WDO'
        
        amp = daily_data['amp_win'].get(t_date, 9999) if asset == 'WIN' else daily_data['amp_wdo'].get(t_date, 9999)
        atr = daily_data['atr_win'].get(t_date, 9999) if asset == 'WIN' else daily_data['atr_wdo'].get(t_date, 9999)
        
        if atr <= 0:
            filtered.append((t_date, t.net_pnl))
            continue
        
        ratio = amp / atr
        
        # Instâncias de TREND: vetadas se dia é muito abaixo da média (< 0.7x ATR)
        if group == 'trend' and ratio < 0.7:
            continue
        
        # Instâncias de CONSOLIDATION: vetadas se dia é muito acima da média (> 1.5x ATR)
        if group == 'consolidation' and ratio > 1.5:
            continue
        
        filtered.append((t_date, t.net_pnl))
    
    return filtered


def simulate_approach_3(trades, daily_data):
    """
    ABORDAGEM 3: Amplitude Acumulada em Tempo Real
    Usa o range que JÁ aconteceu até a barra do trade (não o range final do dia).
    WIN: trend vetada se acumulado < 800 pts até aquele momento
    WDO: trend vetada se acumulado < 30 pts até aquele momento
    """
    THRESHOLDS = {
        'WIN': {'min_for_trend': 800},
        'WDO': {'min_for_trend': 30},
    }
    
    filtered = []
    for t in trades:
        t_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        t_time = t.entry_time.time() if hasattr(t.entry_time, 'time') else None
        instance_id = t.instance_id
        group = get_instance_group(instance_id)
        asset = 'WIN' if 'WIN' in instance_id else 'WDO'
        
        if t_time is None:
            filtered.append((t_date, t.net_pnl))
            continue
        
        # Buscar amplitude acumulada até aquele momento
        if asset == 'WIN':
            acc = daily_data['accumulated_win'].get((t_date, t_time), None)
            th = THRESHOLDS['WIN']['min_for_trend']
        else:
            acc = daily_data['accumulated_wdo'].get((t_date, t_time), None)
            th = THRESHOLDS['WDO']['min_for_trend']
        
        if acc is None:
            # Se não temos dado acumulado, buscar o mais próximo
            filtered.append((t_date, t.net_pnl))
            continue
        
        # Instâncias de TREND: vetadas se amplitude acumulada ainda é baixa
        if group == 'trend' and acc < th:
            continue
        
        filtered.append((t_date, t.net_pnl))
    
    return filtered


def simulate_approach_4(trades, daily_data):
    """
    ABORDAGEM 4: Amplitude + Hora do Dia
    Combina range acumulado com expectativa para a hora.
    Lógica: se às 10h já andou X pts, projeta que o dia será de tendência.
    Se às 12h ainda não andou Y pts, projeta consolidação.
    
    WIN: 
    - Antes das 10:30: trend vetada se acumulado < 600 pts
    - 10:30-12:00: trend vetada se acumulado < 1000 pts
    - Após 12:00: trend vetada se acumulado < 1200 pts
    
    WDO:
    - Antes das 10:30: trend vetada se acumulado < 25 pts
    - 10:30-12:00: trend vetada se acumulado < 40 pts
    - Após 12:00: trend vetada se acumulado < 50 pts
    """
    
    filtered = []
    for t in trades:
        t_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        t_time = t.entry_time.time() if hasattr(t.entry_time, 'time') else None
        instance_id = t.instance_id
        group = get_instance_group(instance_id)
        asset = 'WIN' if 'WIN' in instance_id else 'WDO'
        
        if t_time is None:
            filtered.append((t_date, t.net_pnl))
            continue
        
        # Buscar amplitude acumulada
        if asset == 'WIN':
            acc = daily_data['accumulated_win'].get((t_date, t_time), None)
        else:
            acc = daily_data['accumulated_wdo'].get((t_date, t_time), None)
        
        if acc is None:
            filtered.append((t_date, t.net_pnl))
            continue
        
        # Definir threshold baseado na hora
        if asset == 'WIN':
            if t_time < time(10, 30):
                th = 600
            elif t_time < time(12, 0):
                th = 1000
            else:
                th = 1200
        else:  # WDO
            if t_time < time(10, 30):
                th = 25
            elif t_time < time(12, 0):
                th = 40
            else:
                th = 50
        
        # Instâncias de TREND: vetadas se amplitude acumulada está abaixo do esperado
        if group == 'trend' and acc < th:
            continue
        
        filtered.append((t_date, t.net_pnl))
    
    return filtered


def main():
    print("=" * 80)
    print("SIMULAÇÃO — 4 ABORDAGENS DE CLASSIFICAÇÃO DE REGIME")
    print("(Sem alterar código existente — filtros virtuais pós-hoc)")
    print("=" * 80)
    
    # --- Rodar baseline ---
    trades, df_win, df_wdo = run_baseline_backtest()
    
    if not trades:
        print("ERRO: 0 trades no baseline!")
        return
    
    # --- Construir dados diários ---
    print("\n[DADOS] Construindo dados diários e acumulados...")
    daily_data = build_daily_data(df_win, df_wdo)
    print(f"   Dias WIN: {len(daily_data['amp_win'])}")
    print(f"   Dias WDO: {len(daily_data['amp_wdo'])}")
    print(f"   Barras acumuladas WIN: {len(daily_data['accumulated_win'])}")
    print(f"   Barras acumuladas WDO: {len(daily_data['accumulated_wdo'])}")
    
    # --- Baseline (sem filtro) ---
    baseline_trades = [(t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time, t.net_pnl) for t in trades]
    baseline_metrics = calculate_metrics([pnl for _, pnl in baseline_trades])
    baseline_months = count_positive_months(baseline_trades)
    
    print(f"\n{'='*80}")
    print(f"BASELINE (sem filtro de regime):")
    print(f"   Trades: {baseline_metrics['trades']} | PnL: R$ {baseline_metrics['pnl']:,.0f} | PF: {baseline_metrics['pf']:.2f}")
    print(f"   WR: {baseline_metrics['wr']:.1f}% | Max DD: R$ {baseline_metrics['max_dd']:,.0f}")
    print(f"   Meses positivos: {baseline_months[0]}/{baseline_months[1]}")
    
    # --- Abordagem 1: Amplitude Fixa ---
    print(f"\n{'='*80}")
    print("ABORDAGEM 1: AMPLITUDE FIXA (pontos absolutos)")
    print("   WIN: trend vetada se amplitude_dia < 1250 pts")
    print("   WDO: trend vetada se amplitude_dia < 50 pts")
    
    a1_trades = simulate_approach_1(trades, daily_data)
    a1_metrics = calculate_metrics([pnl for _, pnl in a1_trades])
    a1_months = count_positive_months(a1_trades)
    a1_vetados = baseline_metrics['trades'] - a1_metrics['trades']
    
    print(f"   Trades: {a1_metrics['trades']} (vetados: {a1_vetados}) | PnL: R$ {a1_metrics['pnl']:,.0f} | PF: {a1_metrics['pf']:.2f}")
    print(f"   WR: {a1_metrics['wr']:.1f}% | Max DD: R$ {a1_metrics['max_dd']:,.0f}")
    print(f"   Meses positivos: {a1_months[0]}/{a1_months[1]}")
    print(f"   Delta PnL vs Baseline: R$ {a1_metrics['pnl'] - baseline_metrics['pnl']:+,.0f}")
    
    # --- Abordagem 2: Amplitude Relativa (ATR) ---
    print(f"\n{'='*80}")
    print("ABORDAGEM 2: AMPLITUDE RELATIVA (múltiplos do ATR 14d)")
    print("   Trend vetada se amplitude_dia < 0.7 * ATR_14d")
    print("   Consolidation vetada se amplitude_dia > 1.5 * ATR_14d")
    
    a2_trades = simulate_approach_2(trades, daily_data)
    a2_metrics = calculate_metrics([pnl for _, pnl in a2_trades])
    a2_months = count_positive_months(a2_trades)
    a2_vetados = baseline_metrics['trades'] - a2_metrics['trades']
    
    print(f"   Trades: {a2_metrics['trades']} (vetados: {a2_vetados}) | PnL: R$ {a2_metrics['pnl']:,.0f} | PF: {a2_metrics['pf']:.2f}")
    print(f"   WR: {a2_metrics['wr']:.1f}% | Max DD: R$ {a2_metrics['max_dd']:,.0f}")
    print(f"   Meses positivos: {a2_months[0]}/{a2_months[1]}")
    print(f"   Delta PnL vs Baseline: R$ {a2_metrics['pnl'] - baseline_metrics['pnl']:+,.0f}")
    
    # --- Abordagem 3: Amplitude Acumulada ---
    print(f"\n{'='*80}")
    print("ABORDAGEM 3: AMPLITUDE ACUMULADA (tempo real)")
    print("   WIN: trend vetada se acumulado até a barra < 800 pts")
    print("   WDO: trend vetada se acumulado até a barra < 30 pts")
    
    a3_trades = simulate_approach_3(trades, daily_data)
    a3_metrics = calculate_metrics([pnl for _, pnl in a3_trades])
    a3_months = count_positive_months(a3_trades)
    a3_vetados = baseline_metrics['trades'] - a3_metrics['trades']
    
    print(f"   Trades: {a3_metrics['trades']} (vetados: {a3_vetados}) | PnL: R$ {a3_metrics['pnl']:,.0f} | PF: {a3_metrics['pf']:.2f}")
    print(f"   WR: {a3_metrics['wr']:.1f}% | Max DD: R$ {a3_metrics['max_dd']:,.0f}")
    print(f"   Meses positivos: {a3_months[0]}/{a3_months[1]}")
    print(f"   Delta PnL vs Baseline: R$ {a3_metrics['pnl'] - baseline_metrics['pnl']:+,.0f}")
    
    # --- Abordagem 4: Amplitude + Hora ---
    print(f"\n{'='*80}")
    print("ABORDAGEM 4: AMPLITUDE + HORA DO DIA")
    print("   Threshold progressivo: mais exigente conforme o dia avança")
    print("   WIN: 600pts (<10:30), 1000pts (10:30-12:00), 1200pts (>12:00)")
    print("   WDO: 25pts (<10:30), 40pts (10:30-12:00), 50pts (>12:00)")
    
    a4_trades = simulate_approach_4(trades, daily_data)
    a4_metrics = calculate_metrics([pnl for _, pnl in a4_trades])
    a4_months = count_positive_months(a4_trades)
    a4_vetados = baseline_metrics['trades'] - a4_metrics['trades']
    
    print(f"   Trades: {a4_metrics['trades']} (vetados: {a4_vetados}) | PnL: R$ {a4_metrics['pnl']:,.0f} | PF: {a4_metrics['pf']:.2f}")
    print(f"   WR: {a4_metrics['wr']:.1f}% | Max DD: R$ {a4_metrics['max_dd']:,.0f}")
    print(f"   Meses positivos: {a4_months[0]}/{a4_months[1]}")
    print(f"   Delta PnL vs Baseline: R$ {a4_metrics['pnl'] - baseline_metrics['pnl']:+,.0f}")
    
    # --- RESUMO COMPARATIVO ---
    print(f"\n{'='*80}")
    print("RESUMO COMPARATIVO — TODAS AS ABORDAGENS")
    print(f"{'='*80}")
    print(f"\n{'Abordagem':<35} {'Trades':<8} {'PnL':<14} {'PF':<6} {'DD Max':<12} {'Meses+':<8} {'Delta':<12}")
    print(f"{'-'*95}")
    print(f"{'0. BASELINE (sem filtro)':<35} {baseline_metrics['trades']:<8} R${baseline_metrics['pnl']:<12,.0f} {baseline_metrics['pf']:<6.2f} R${baseline_metrics['max_dd']:<10,.0f} {baseline_months[0]}/{baseline_months[1]:<5} {'---':<12}")
    print(f"{'1. Amplitude Fixa (pts)':<35} {a1_metrics['trades']:<8} R${a1_metrics['pnl']:<12,.0f} {a1_metrics['pf']:<6.2f} R${a1_metrics['max_dd']:<10,.0f} {a1_months[0]}/{a1_months[1]:<5} R${a1_metrics['pnl']-baseline_metrics['pnl']:<+10,.0f}")
    print(f"{'2. Amplitude Relativa (ATR)':<35} {a2_metrics['trades']:<8} R${a2_metrics['pnl']:<12,.0f} {a2_metrics['pf']:<6.2f} R${a2_metrics['max_dd']:<10,.0f} {a2_months[0]}/{a2_months[1]:<5} R${a2_metrics['pnl']-baseline_metrics['pnl']:<+10,.0f}")
    print(f"{'3. Amplitude Acumulada (real-time)':<35} {a3_metrics['trades']:<8} R${a3_metrics['pnl']:<12,.0f} {a3_metrics['pf']:<6.2f} R${a3_metrics['max_dd']:<10,.0f} {a3_months[0]}/{a3_months[1]:<5} R${a3_metrics['pnl']-baseline_metrics['pnl']:<+10,.0f}")
    print(f"{'4. Amplitude + Hora':<35} {a4_metrics['trades']:<8} R${a4_metrics['pnl']:<12,.0f} {a4_metrics['pf']:<6.2f} R${a4_metrics['max_dd']:<10,.0f} {a4_months[0]}/{a4_months[1]:<5} R${a4_metrics['pnl']-baseline_metrics['pnl']:<+10,.0f}")
    
    # Salvar resultados
    output = {
        'baseline': {**baseline_metrics, 'months_positive': baseline_months[0], 'months_total': baseline_months[1]},
        'approach_1_fixed': {**a1_metrics, 'months_positive': a1_months[0], 'months_total': a1_months[1], 'vetados': a1_vetados},
        'approach_2_atr': {**a2_metrics, 'months_positive': a2_months[0], 'months_total': a2_months[1], 'vetados': a2_vetados},
        'approach_3_accumulated': {**a3_metrics, 'months_positive': a3_months[0], 'months_total': a3_months[1], 'vetados': a3_vetados},
        'approach_4_hour': {**a4_metrics, 'months_positive': a4_months[0], 'months_total': a4_months[1], 'vetados': a4_vetados},
    }
    
    with open('/home/ubuntu/projeto_trading/etapa9_simulacao_4_abordagens_resultado.json', 'w') as f:
        json.dump(output, f, indent=2)
    
    print(f"\n   Resultados salvos em etapa9_simulacao_4_abordagens_resultado.json")
    print(f"\n{'='*80}")
    print("SIMULAÇÃO COMPLETA")
    print(f"{'='*80}")


if __name__ == '__main__':
    main()
