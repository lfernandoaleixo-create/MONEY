"""
Etapa 9 — Análise Profunda: Instâncias Frágeis vs Robustas
============================================================
Objetivo: Entender POR QUE 5 instâncias funcionam nos 6 meses do Lab
mas falham nos outros 12 meses.

Hipóteses a testar:
1. Os parâmetros (stop/alvo) são muito apertados para mercado volátil?
2. O filtro de entrada é pouco seletivo (entra em tudo)?
3. O setup simplesmente não funciona fora de condições específicas?
4. Há um problema de FREQUÊNCIA (muitos trades = mais exposição ao ruído)?

Vamos comparar:
- ROBUSTAS: SM12_6_RO, SM5_1, SM12_2_MC, SM5_2, SM12_3_SC
- FRÁGEIS: SM12_4_DL, SM3_2, SM6_1, SM2_2, SM2_1
"""

import sys
import json
import pandas as pd
import numpy as np
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances


def run_backtest_18m():
    """Roda backtest 18 meses e retorna trades."""
    win_23 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet')
    win_24 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet')
    win_all = pd.concat([win_23, win_24], ignore_index=True)
    win_path = '/tmp/WIN_18MESES_M5.parquet'
    win_all.to_parquet(win_path)
    
    wdo_23 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet')
    wdo_24 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet')
    wdo_all = pd.concat([wdo_23, wdo_24], ignore_index=True)
    wdo_path = '/tmp/WDO_18MESES_M5.parquet'
    wdo_all.to_parquet(wdo_path)
    
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if 'WIN' in s.instance_id]
    strategies_wdo = [s for s in instances if 'WDO' in s.instance_id]
    
    config = {
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'parquet_win': win_path,
        'parquet_wdo': wdo_path,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_regime_gate': True,
            'regime_gate_min_confidence': 0.3,
        },
    }
    
    runner = DualAssetRunner(config)
    result = runner.run()
    return result


def analyze_instance(trades, instance_id, lab_months):
    """Analisa uma instância em profundidade."""
    inst_trades = [t for t in trades if t.instance_id == instance_id]
    
    if not inst_trades:
        return None
    
    # Separar trades do Lab vs Fora do Lab
    lab_trades = [t for t in inst_trades if t.entry_time.strftime('%Y-%m') in lab_months]
    fora_trades = [t for t in inst_trades if t.entry_time.strftime('%Y-%m') not in lab_months]
    
    def calc_metrics(trade_list):
        if not trade_list:
            return {'trades': 0, 'pnl': 0, 'wr': 0, 'avg_win': 0, 'avg_loss': 0, 'pf': 0, 'avg_bars': 0}
        
        pnl = sum(t.net_pnl for t in trade_list)
        wins = [t for t in trade_list if t.net_pnl > 0]
        losses = [t for t in trade_list if t.net_pnl <= 0]
        wr = len(wins) / len(trade_list) * 100 if trade_list else 0
        avg_win = np.mean([t.net_pnl for t in wins]) if wins else 0
        avg_loss = np.mean([abs(t.net_pnl) for t in losses]) if losses else 0
        gross_profit = sum(t.net_pnl for t in wins)
        gross_loss = abs(sum(t.net_pnl for t in losses))
        pf = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Duração média em barras (proxy: minutos entre entry e exit / 5)
        durations = []
        for t in trade_list:
            if hasattr(t, 'exit_time') and t.exit_time and t.entry_time:
                dur = (t.exit_time - t.entry_time).total_seconds() / 300  # barras de 5min
                durations.append(dur)
        avg_bars = np.mean(durations) if durations else 0
        
        return {
            'trades': len(trade_list),
            'pnl': round(pnl, 2),
            'wr': round(wr, 1),
            'avg_win': round(avg_win, 2),
            'avg_loss': round(avg_loss, 2),
            'pf': round(pf, 2),
            'avg_bars': round(avg_bars, 1),
        }
    
    # Métricas por mês
    monthly = defaultdict(list)
    for t in inst_trades:
        monthly[t.entry_time.strftime('%Y-%m')].append(t)
    
    monthly_pnl = {}
    for month, month_trades in sorted(monthly.items()):
        monthly_pnl[month] = {
            'pnl': round(sum(t.net_pnl for t in month_trades), 2),
            'trades': len(month_trades),
            'wr': round(sum(1 for t in month_trades if t.net_pnl > 0) / len(month_trades) * 100, 1),
        }
    
    # Análise de streaks de loss
    results_seq = [1 if t.net_pnl > 0 else 0 for t in inst_trades]
    max_loss_streak = 0
    current_streak = 0
    for r in results_seq:
        if r == 0:
            current_streak += 1
            max_loss_streak = max(max_loss_streak, current_streak)
        else:
            current_streak = 0
    
    return {
        'instance_id': instance_id,
        'total': calc_metrics(inst_trades),
        'lab': calc_metrics(lab_trades),
        'fora': calc_metrics(fora_trades),
        'monthly_pnl': monthly_pnl,
        'max_loss_streak': max_loss_streak,
    }


def main():
    print("=" * 70)
    print("  ANÁLISE PROFUNDA: INSTÂNCIAS FRÁGEIS vs ROBUSTAS")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)
    
    # Meses do Laboratório (os 6 representativos)
    lab_months = ['2024-05', '2024-08', '2024-10', '2024-12', '2025-02', '2025-07']
    # Nota: 2025-02 e 2025-07 não estão nos 18 meses (2023-2024), então no IS só temos:
    lab_months_in_is = ['2024-05', '2024-08', '2024-10', '2024-12']
    
    print("\n  Rodando backtest 18 meses...")
    result = run_backtest_18m()
    trades = result.get('trades', [])
    print(f"  Total trades: {len(trades)}")
    
    # Instâncias a analisar
    robustas = ['SM12_6_RO_WIN', 'SM5_1_SEGUNDA_BARRA_WIN', 'SM12_2_MC_WIN', 
                'SM5_2_SEGUNDA_BARRA_WDO', 'SM12_3_SC_WDO']
    frageis = ['SM12_4_DL_WDO', 'SM3_2_MOMENTUM_VOLTADINHA_WDO', 
               'SM6_1_PULLBACK_TREND_WIN', 'SM2_2_TDB_TREND_WDO', 'SM2_1_TDB_TREND_WIN']
    
    print("\n" + "=" * 70)
    print("  INSTÂNCIAS ROBUSTAS (funcionam em qualquer período)")
    print("=" * 70)
    
    for inst_id in robustas:
        analysis = analyze_instance(trades, inst_id, lab_months_in_is)
        if analysis:
            print(f"\n  {'─'*60}")
            print(f"  {inst_id}")
            print(f"  {'─'*60}")
            t = analysis['total']
            l = analysis['lab']
            f = analysis['fora']
            print(f"  TOTAL:     {t['trades']:>4} trades | WR {t['wr']:>5.1f}% | PF {t['pf']:>5.2f} | PnL R$ {t['pnl']:>10,.2f} | AvgWin R$ {t['avg_win']:>8,.2f} | AvgLoss R$ {t['avg_loss']:>8,.2f} | Bars {t['avg_bars']:>4.1f}")
            print(f"  NO LAB:    {l['trades']:>4} trades | WR {l['wr']:>5.1f}% | PF {l['pf']:>5.2f} | PnL R$ {l['pnl']:>10,.2f}")
            print(f"  FORA LAB:  {f['trades']:>4} trades | WR {f['wr']:>5.1f}% | PF {f['pf']:>5.2f} | PnL R$ {f['pnl']:>10,.2f}")
            print(f"  Max Loss Streak: {analysis['max_loss_streak']}")
            print(f"  PnL Mensal:")
            for month, data in analysis['monthly_pnl'].items():
                marker = "LAB" if month in lab_months_in_is else "   "
                signal = "+" if data['pnl'] >= 0 else "-"
                print(f"    {month} [{marker}]: R$ {data['pnl']:>10,.2f} ({data['trades']} trades, WR {data['wr']:.0f}%) [{signal}]")
    
    print("\n" + "=" * 70)
    print("  INSTÂNCIAS FRÁGEIS (só funcionam no Lab)")
    print("=" * 70)
    
    for inst_id in frageis:
        analysis = analyze_instance(trades, inst_id, lab_months_in_is)
        if analysis:
            print(f"\n  {'─'*60}")
            print(f"  {inst_id}")
            print(f"  {'─'*60}")
            t = analysis['total']
            l = analysis['lab']
            f = analysis['fora']
            print(f"  TOTAL:     {t['trades']:>4} trades | WR {t['wr']:>5.1f}% | PF {t['pf']:>5.2f} | PnL R$ {t['pnl']:>10,.2f} | AvgWin R$ {t['avg_win']:>8,.2f} | AvgLoss R$ {t['avg_loss']:>8,.2f} | Bars {t['avg_bars']:>4.1f}")
            print(f"  NO LAB:    {l['trades']:>4} trades | WR {l['wr']:>5.1f}% | PF {l['pf']:>5.2f} | PnL R$ {l['pnl']:>10,.2f}")
            print(f"  FORA LAB:  {f['trades']:>4} trades | WR {f['wr']:>5.1f}% | PF {f['pf']:>5.2f} | PnL R$ {f['pnl']:>10,.2f}")
            print(f"  Max Loss Streak: {analysis['max_loss_streak']}")
            print(f"  PnL Mensal:")
            for month, data in analysis['monthly_pnl'].items():
                marker = "LAB" if month in lab_months_in_is else "   "
                signal = "+" if data['pnl'] >= 0 else "-"
                print(f"    {month} [{marker}]: R$ {data['pnl']:>10,.2f} ({data['trades']} trades, WR {data['wr']:.0f}%) [{signal}]")
    
    # --- COMPARAÇÃO ESTRUTURAL ---
    print("\n" + "=" * 70)
    print("  COMPARAÇÃO ESTRUTURAL: O QUE DIFERENCIA ROBUSTAS DE FRÁGEIS?")
    print("=" * 70)
    
    print(f"\n  {'Instância':<35} {'Trades':<7} {'WR%':<7} {'PF':<6} {'AvgW/AvgL':<12} {'Bars':<6} {'MaxStreak'}")
    print(f"  {'─'*90}")
    
    print("  --- ROBUSTAS ---")
    for inst_id in robustas:
        analysis = analyze_instance(trades, inst_id, lab_months_in_is)
        if analysis:
            t = analysis['total']
            ratio = t['avg_win'] / t['avg_loss'] if t['avg_loss'] > 0 else 0
            print(f"  {inst_id:<35} {t['trades']:<7} {t['wr']:<7.1f} {t['pf']:<6.2f} {ratio:<12.2f} {t['avg_bars']:<6.1f} {analysis['max_loss_streak']}")
    
    print("  --- FRÁGEIS ---")
    for inst_id in frageis:
        analysis = analyze_instance(trades, inst_id, lab_months_in_is)
        if analysis:
            t = analysis['total']
            ratio = t['avg_win'] / t['avg_loss'] if t['avg_loss'] > 0 else 0
            print(f"  {inst_id:<35} {t['trades']:<7} {t['wr']:<7.1f} {t['pf']:<6.2f} {ratio:<12.2f} {t['avg_bars']:<6.1f} {analysis['max_loss_streak']}")
    
    # --- TESTE: E SE REMOVERMOS AS FRÁGEIS? ---
    print("\n" + "=" * 70)
    print("  SIMULAÇÃO: PORTFÓLIO SEM AS 5 INSTÂNCIAS FRÁGEIS")
    print("=" * 70)
    
    trades_sem_frageis = [t for t in trades if t.instance_id not in frageis]
    pnl_sem = sum(t.net_pnl for t in trades_sem_frageis)
    wins_sem = [t for t in trades_sem_frageis if t.net_pnl > 0]
    losses_sem = [t for t in trades_sem_frageis if t.net_pnl <= 0]
    gp = sum(t.net_pnl for t in wins_sem)
    gl = abs(sum(t.net_pnl for t in losses_sem))
    pf_sem = gp / gl if gl > 0 else 0
    wr_sem = len(wins_sem) / len(trades_sem_frageis) * 100 if trades_sem_frageis else 0
    
    # Drawdown
    equity = []
    running = 0
    for t in sorted(trades_sem_frageis, key=lambda x: x.entry_time):
        running += t.net_pnl
        equity.append(running)
    peak = 0
    max_dd = 0
    for e in equity:
        peak = max(peak, e)
        dd = peak - e
        max_dd = max(max_dd, dd)
    
    # Meses positivos
    monthly_pnl = defaultdict(float)
    for t in trades_sem_frageis:
        monthly_pnl[t.entry_time.strftime('%Y-%m')] += t.net_pnl
    meses_pos = sum(1 for v in monthly_pnl.values() if v > 0)
    total_meses = len(monthly_pnl)
    
    print(f"  Trades: {len(trades_sem_frageis)} (de {len(trades)})")
    print(f"  Win Rate: {wr_sem:.1f}%")
    print(f"  Profit Factor: {pf_sem:.2f}")
    print(f"  PnL Total: R$ {pnl_sem:,.2f}")
    print(f"  Max Drawdown: R$ {max_dd:,.2f}")
    print(f"  Meses Positivos: {meses_pos}/{total_meses}")
    print(f"  Retorno/Risco: {pnl_sem/max_dd:.1f}x" if max_dd > 0 else "  Retorno/Risco: inf")
    
    print(f"\n  PnL Mensal (sem frágeis):")
    for month in sorted(monthly_pnl.keys()):
        signal = "[+]" if monthly_pnl[month] >= 0 else "[-]"
        print(f"    {month}: R$ {monthly_pnl[month]:>10,.2f} {signal}")


if __name__ == '__main__':
    main()
