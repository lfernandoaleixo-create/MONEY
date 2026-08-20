"""
Diagnóstico Detalhado — SM1.1: Por que 86% dos trades batem stop?
=================================================================
Hipótese principal: A ordem LIMIT é preenchida e o stop é atingido NA MESMA BARRA.

O fluxo no execution_engine é:
1. Passo 2: Tenta preencher ordens → se bar.low <= order.price (compra), preenche
2. Passo 3: Verifica stop/alvo → se bar.low <= pos.stop_loss (long), STOP

PROBLEMA: Se a barra que preenche a ordem LIMIT TAMBÉM tem low <= stop_loss,
o trade é preenchido E stopado na MESMA barra. Resultado: trade de 1 barra, loss.

Este script vai:
1. Rodar a SM1.1 com instrumentação para capturar cada trade
2. Para cada trade stopado, verificar se fill e stop foram na mesma barra
3. Calcular a distância entry→stop vs range da barra de fill
"""

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import pandas as pd
import numpy as np
from datetime import datetime, time
from collections import Counter

from core.models import Asset, ExitReason, OrderType
from strategies.sm1_a_classica import SM1Base
from engines.backtest_runner import BacktestRunner


def main():
    print("=" * 70)
    print("  DIAGNÓSTICO: Fill + Stop na mesma barra?")
    print("=" * 70)
    
    # Concatenar IS
    df_2023 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet')
    df_2024 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet')
    df_is = pd.concat([df_2023, df_2024], ignore_index=True)
    df_is = df_is.sort_values(['date', 'time_start']).reset_index(drop=True)
    df_is.to_parquet('/tmp/IS_WIN_diag2.parquet')
    
    config = {
        'id': 'SM1_1_CLASSICA_TREND_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM1.1',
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
        'parquet_path': '/tmp/IS_WIN_diag2.parquet',
        'asset': Asset.WIN,
        'strategies': [strategy],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    results = runner.run()
    
    trades = results['trades']
    stop_trades = [t for t in trades if t.exit_reason == ExitReason.STOP]
    
    print(f"\nTotal trades: {len(trades)}")
    print(f"Trades stopados: {len(stop_trades)} ({len(stop_trades)/len(trades)*100:.0f}%)")
    
    # Analisar trades de 1 barra
    one_bar_stops = [t for t in stop_trades if t.bars_held == 1]
    print(f"Stops de 1 barra: {len(one_bar_stops)} ({len(one_bar_stops)/len(stop_trades)*100:.0f}% dos stops)")
    
    # Analisar distância entry→exit para trades stopados
    print(f"\n{'='*70}")
    print("  DISTÂNCIA ENTRY → EXIT (em pontos) — TRADES STOPADOS")
    print(f"{'='*70}")
    
    distances = []
    for t in stop_trades:
        dist = abs(t.entry_price - t.exit_price)
        distances.append(dist)
    
    print(f"  Média: {np.mean(distances):.1f} pts")
    print(f"  Mediana: {np.median(distances):.1f} pts")
    print(f"  Mínimo: {min(distances):.1f} pts")
    print(f"  Máximo: {max(distances):.1f} pts")
    print(f"  Percentil 25: {np.percentile(distances, 25):.1f} pts")
    print(f"  Percentil 75: {np.percentile(distances, 75):.1f} pts")
    
    # Quantos têm distância < 50 pts (muito apertado para WIN)?
    tight_stops = [d for d in distances if d < 50]
    print(f"\n  Stops com < 50 pts: {len(tight_stops)} ({len(tight_stops)/len(distances)*100:.0f}%)")
    tight_stops_100 = [d for d in distances if d < 100]
    print(f"  Stops com < 100 pts: {len(tight_stops_100)} ({len(tight_stops_100)/len(distances)*100:.0f}%)")
    tight_stops_150 = [d for d in distances if d < 150]
    print(f"  Stops com < 150 pts: {len(tight_stops_150)} ({len(tight_stops_150)/len(distances)*100:.0f}%)")
    
    # Analisar preço de entrada vs exit
    print(f"\n{'='*70}")
    print("  PREÇO DE ENTRADA vs EXIT — Exemplos")
    print(f"{'='*70}")
    
    # Para trades LONG stopados
    long_stops = [t for t in stop_trades if t.direction == 1]
    short_stops = [t for t in stop_trades if t.direction == -1]
    
    print(f"\n  LONG stopados: {len(long_stops)}")
    if long_stops:
        for t in long_stops[:10]:
            loss = t.entry_price - t.exit_price  # positivo = perdeu
            print(f"    Entry={t.entry_price:.0f} Exit={t.exit_price:.0f} "
                  f"Loss={loss:.0f}pts | bars_held={t.bars_held} | PnL=R${t.net_pnl:.2f}")
    
    print(f"\n  SHORT stopados: {len(short_stops)}")
    if short_stops:
        for t in short_stops[:10]:
            loss = t.exit_price - t.entry_price  # positivo = perdeu
            print(f"    Entry={t.entry_price:.0f} Exit={t.exit_price:.0f} "
                  f"Loss={loss:.0f}pts | bars_held={t.bars_held} | PnL=R${t.net_pnl:.2f}")
    
    # Distribuição de bars_held para trades stopados
    print(f"\n{'='*70}")
    print("  DISTRIBUIÇÃO DE DURAÇÃO (bars_held) — TRADES STOPADOS")
    print(f"{'='*70}")
    
    durations = Counter([t.bars_held for t in stop_trades])
    for bars, count in sorted(durations.items())[:15]:
        pct = count / len(stop_trades) * 100
        bar_str = "█" * int(pct)
        print(f"  {bars:2d} barras: {count:3d} ({pct:4.1f}%) {bar_str}")


if __name__ == "__main__":
    main()
