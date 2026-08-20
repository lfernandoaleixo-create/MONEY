"""
Diagnóstico Profundo — SM1.1 Clássica Trend WIN
================================================
Extrai os 147 trades e analisa:
1. Distribuição de PnL (vencedores vs perdedores)
2. Duração média dos trades (barras)
3. Motivo de saída (stop, alvo, time_stop, end_of_day)
4. MFE/MAE (quanto o trade andou a favor/contra antes de fechar)
5. Direção (long vs short)
6. Horário de entrada
7. Regime no momento da entrada
"""

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import pandas as pd
import numpy as np
from collections import Counter
from datetime import date, time

from core.models import Asset, State, ExitReason, Trade
from strategies.sm1_a_classica import SM1Base
from engines.backtest_runner import BacktestRunner


def main():
    print("=" * 70)
    print("  DIAGNÓSTICO PROFUNDO — SM1.1 Clássica Trend WIN")
    print("=" * 70)
    
    # Concatenar IS
    df_2023 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet')
    df_2024 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet')
    df_is = pd.concat([df_2023, df_2024], ignore_index=True)
    df_is = df_is.sort_values(['date', 'time_start']).reset_index(drop=True)
    df_is.to_parquet('/tmp/IS_WIN_diag.parquet')
    
    # Criar instância com params default
    config = {
        'id': 'SM1_1_CLASSICA_TREND_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM1.1 — Clássica de Tendência (WIN)',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': False,
            'body_ratio_min': 0.70,
            'range_multiplier': 1.50,
            'min_range_forca': 150,
            'zona_tolerancia': 25,
        },
    }
    
    strategy = SM1Base(config)
    
    runner_config = {
        'parquet_path': '/tmp/IS_WIN_diag.parquet',
        'asset': Asset.WIN,
        'strategies': [strategy],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    results = runner.run()
    
    trades = results['trades']
    print(f"\nTotal de trades: {len(trades)}")
    print(f"PnL total: R$ {results['equity_final']:.2f}")
    print(f"Profit Factor: {results['profit_factor']:.2f}")
    print(f"Win Rate: {results['win_rate']*100:.1f}%")
    
    # ================================================================
    # 1. DISTRIBUIÇÃO DE PnL
    # ================================================================
    print(f"\n{'='*70}")
    print("  1. DISTRIBUIÇÃO DE PnL")
    print(f"{'='*70}")
    
    pnls = [t.net_pnl for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]
    
    print(f"  Vencedores: {len(wins)} ({len(wins)/len(trades)*100:.1f}%)")
    print(f"  Perdedores: {len(losses)} ({len(losses)/len(trades)*100:.1f}%)")
    print(f"  Média vencedor: R$ {np.mean(wins):.2f}" if wins else "  Sem vencedores")
    print(f"  Média perdedor: R$ {np.mean(losses):.2f}" if losses else "  Sem perdedores")
    print(f"  Maior vencedor: R$ {max(wins):.2f}" if wins else "")
    print(f"  Maior perdedor: R$ {min(losses):.2f}" if losses else "")
    print(f"  Mediana: R$ {np.median(pnls):.2f}")
    
    # Payoff ratio
    if wins and losses:
        avg_win = np.mean(wins)
        avg_loss = abs(np.mean(losses))
        print(f"  Payoff (avg_win/avg_loss): {avg_win/avg_loss:.2f}")
    
    # ================================================================
    # 2. MOTIVO DE SAÍDA
    # ================================================================
    print(f"\n{'='*70}")
    print("  2. MOTIVO DE SAÍDA")
    print(f"{'='*70}")
    
    exit_reasons = Counter()
    for t in trades:
        exit_reasons[t.exit_reason.value if hasattr(t.exit_reason, 'value') else str(t.exit_reason)] += 1
    
    for reason, count in exit_reasons.most_common():
        pnl_for_reason = [t.net_pnl for t in trades 
                         if (t.exit_reason.value if hasattr(t.exit_reason, 'value') else str(t.exit_reason)) == reason]
        avg_pnl = np.mean(pnl_for_reason)
        wr = sum(1 for p in pnl_for_reason if p > 0) / len(pnl_for_reason) * 100
        print(f"  {reason}: {count} trades ({count/len(trades)*100:.1f}%) | "
              f"PnL médio: R$ {avg_pnl:.2f} | WR: {wr:.0f}%")
    
    # ================================================================
    # 3. DURAÇÃO DOS TRADES
    # ================================================================
    print(f"\n{'='*70}")
    print("  3. DURAÇÃO DOS TRADES (barras)")
    print(f"{'='*70}")
    
    durations = [t.bars_held for t in trades if hasattr(t, 'bars_held')]
    if durations:
        print(f"  Média: {np.mean(durations):.1f} barras")
        print(f"  Mediana: {np.median(durations):.0f} barras")
        print(f"  Mínimo: {min(durations)} barras")
        print(f"  Máximo: {max(durations)} barras")
        
        # Duração por resultado
        win_durations = [t.bars_held for t in trades if t.net_pnl > 0 and hasattr(t, 'bars_held')]
        loss_durations = [t.bars_held for t in trades if t.net_pnl <= 0 and hasattr(t, 'bars_held')]
        if win_durations:
            print(f"  Duração média vencedores: {np.mean(win_durations):.1f} barras")
        if loss_durations:
            print(f"  Duração média perdedores: {np.mean(loss_durations):.1f} barras")
    else:
        print("  (bars_held não disponível nos trades)")
    
    # ================================================================
    # 4. DIREÇÃO (LONG vs SHORT)
    # ================================================================
    print(f"\n{'='*70}")
    print("  4. DIREÇÃO")
    print(f"{'='*70}")
    
    longs = [t for t in trades if t.direction == 1]
    shorts = [t for t in trades if t.direction == -1]
    
    if longs:
        long_pnl = sum(t.net_pnl for t in longs)
        long_wr = sum(1 for t in longs if t.net_pnl > 0) / len(longs) * 100
        print(f"  LONG: {len(longs)} trades | PnL: R$ {long_pnl:.2f} | WR: {long_wr:.0f}%")
    
    if shorts:
        short_pnl = sum(t.net_pnl for t in shorts)
        short_wr = sum(1 for t in shorts if t.net_pnl > 0) / len(shorts) * 100
        print(f"  SHORT: {len(shorts)} trades | PnL: R$ {short_pnl:.2f} | WR: {short_wr:.0f}%")
    
    # ================================================================
    # 5. MFE / MAE
    # ================================================================
    print(f"\n{'='*70}")
    print("  5. MFE / MAE (Excursão Máxima)")
    print(f"{'='*70}")
    
    mfes = [t.mfe for t in trades if hasattr(t, 'mfe') and t.mfe is not None]
    maes = [t.mae for t in trades if hasattr(t, 'mae') and t.mae is not None]
    
    if mfes:
        print(f"  MFE médio (máx a favor): R$ {np.mean(mfes):.2f}")
        print(f"  MFE mediano: R$ {np.median(mfes):.2f}")
        print(f"  MFE máximo: R$ {max(mfes):.2f}")
    else:
        print("  (MFE não disponível)")
    
    if maes:
        print(f"  MAE médio (máx contra): R$ {np.mean(maes):.2f}")
        print(f"  MAE mediano: R$ {np.median(maes):.2f}")
        print(f"  MAE máximo: R$ {min(maes):.2f}")
    else:
        print("  (MAE não disponível)")
    
    # ================================================================
    # 6. HORÁRIO DE ENTRADA
    # ================================================================
    print(f"\n{'='*70}")
    print("  6. HORÁRIO DE ENTRADA")
    print(f"{'='*70}")
    
    entry_hours = Counter()
    for t in trades:
        if hasattr(t, 'entry_time') and t.entry_time:
            h = t.entry_time.hour if hasattr(t.entry_time, 'hour') else 0
            entry_hours[h] += 1
    
    if entry_hours:
        for hour in sorted(entry_hours.keys()):
            trades_at_hour = [t for t in trades 
                            if hasattr(t, 'entry_time') and t.entry_time 
                            and t.entry_time.hour == hour]
            pnl_at_hour = sum(t.net_pnl for t in trades_at_hour)
            print(f"  {hour:02d}h: {entry_hours[hour]} trades | PnL: R$ {pnl_at_hour:.2f}")
    else:
        print("  (entry_time não disponível)")
    
    # ================================================================
    # 7. ANÁLISE TEMPORAL (por mês)
    # ================================================================
    print(f"\n{'='*70}")
    print("  7. ANÁLISE TEMPORAL (por mês)")
    print(f"{'='*70}")
    
    monthly = {}
    for t in trades:
        if hasattr(t, 'entry_date') and t.entry_date:
            key = f"{t.entry_date.year}-{t.entry_date.month:02d}"
            if key not in monthly:
                monthly[key] = {'trades': 0, 'pnl': 0.0, 'wins': 0}
            monthly[key]['trades'] += 1
            monthly[key]['pnl'] += t.net_pnl
            if t.net_pnl > 0:
                monthly[key]['wins'] += 1
    
    if monthly:
        for month in sorted(monthly.keys()):
            data = monthly[month]
            wr = data['wins'] / data['trades'] * 100 if data['trades'] > 0 else 0
            print(f"  {month}: {data['trades']} trades | PnL: R$ {data['pnl']:.2f} | WR: {wr:.0f}%")
    else:
        print("  (entry_date não disponível)")
    
    # ================================================================
    # 8. ANÁLISE DE TRADES PERDEDORES
    # ================================================================
    print(f"\n{'='*70}")
    print("  8. TRADES PERDEDORES — DETALHAMENTO")
    print(f"{'='*70}")
    
    # Quantos perdedores foram por stop vs time_stop vs end_of_day?
    loss_trades = [t for t in trades if t.net_pnl <= 0]
    loss_by_reason = Counter()
    for t in loss_trades:
        reason = t.exit_reason.value if hasattr(t.exit_reason, 'value') else str(t.exit_reason)
        loss_by_reason[reason] += 1
    
    print(f"  Total perdedores: {len(loss_trades)}")
    for reason, count in loss_by_reason.most_common():
        avg_loss = np.mean([t.net_pnl for t in loss_trades 
                          if (t.exit_reason.value if hasattr(t.exit_reason, 'value') else str(t.exit_reason)) == reason])
        print(f"    {reason}: {count} ({count/len(loss_trades)*100:.0f}%) | Perda média: R$ {avg_loss:.2f}")


if __name__ == "__main__":
    main()
