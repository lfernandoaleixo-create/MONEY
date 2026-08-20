"""
Etapa 9 — Simulação Comparativa: SM2 e SM3 Antes vs Depois das Correções
==========================================================================
Roda o backtest completo com as correções aplicadas e compara com o baseline.

Correções aplicadas:
1. SM2: PARAM_MIN_PAYOFF elevado de 1.0 para 2.0
2. SM3: Parcial 1:1 real (close_partial) + stop para breakeven
3. SM3: Stop financeiro WDO de 7.0 para 10.0 pontos

IMPORTANTE: Como o SM3 opera com lot_size=1, a parcial não vai executar
(close_partial com qty >= total fecha tudo). Mas o breakeven + stop mais largo
já devem melhorar significativamente.
"""

import sys
import json
import numpy as np
import pandas as pd
from datetime import date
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


def run_backtest():
    """Roda o backtest com as correções aplicadas."""
    print("=" * 80)
    print("SIMULAÇÃO COM CORREÇÕES SM2 + SM3")
    print("=" * 80)
    
    # --- Carregar dados ---
    print("\n[1/3] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    df_win = df_win.sort_values(['date', 'bar_number']).reset_index(drop=True)
    df_wdo = df_wdo.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    tmp_win = '/tmp/win_corr.parquet'
    tmp_wdo = '/tmp/wdo_corr.parquet'
    df_win.to_parquet(tmp_win)
    df_wdo.to_parquet(tmp_wdo)
    
    # --- Rodar backtest ---
    print("[2/3] Rodando backtest com correções...")
    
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
            'regime_gate_min_confidence': 0.99,
        },
    }
    
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    trades = result.get('trades', [])
    
    print(f"  Total de trades: {len(trades)}")
    
    # --- Analisar resultados ---
    print("\n[3/3] Analisando resultados...")
    
    # Agrupar por instância
    by_instance = defaultdict(list)
    for trade in trades:
        by_instance[trade.instance_id].append(trade)
    
    # Métricas por instância
    print("\n" + "=" * 80)
    print("RESULTADOS POR INSTÂNCIA (COM CORREÇÕES)")
    print("=" * 80)
    
    total_pnl = 0
    total_trades = 0
    
    instance_results = {}
    
    for inst_id in sorted(by_instance.keys()):
        inst_trades = by_instance[inst_id]
        n = len(inst_trades)
        pnl = sum(t.net_pnl for t in inst_trades)
        winners = [t for t in inst_trades if t.net_pnl > 0]
        losers = [t for t in inst_trades if t.net_pnl <= 0]
        wr = len(winners) / n if n > 0 else 0
        avg_win = np.mean([t.net_pnl for t in winners]) if winners else 0
        avg_loss = np.mean([t.net_pnl for t in losers]) if losers else 0
        rr = abs(avg_win / avg_loss) if avg_loss != 0 else 99
        gross_wins = sum(t.net_pnl for t in winners)
        gross_losses = abs(sum(t.net_pnl for t in losers))
        pf = gross_wins / gross_losses if gross_losses > 0 else 99
        
        instance_results[inst_id] = {
            'trades': n,
            'pnl': pnl,
            'wr': wr,
            'rr': rr,
            'pf': pf,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
        }
        
        total_pnl += pnl
        total_trades += n
        
        indicator = '🟢' if pnl > 1000 else ('🟡' if pnl > -1000 else '🔴')
        print(f"  {indicator} {inst_id:<30} Trades: {n:>4} | PnL: R$ {pnl:>10,.2f} | WR: {wr*100:>5.1f}% | RR: {rr:>4.2f} | PF: {pf:>5.3f}")
    
    # Totais
    all_winners = [t for t in trades if t.net_pnl > 0]
    all_losers = [t for t in trades if t.net_pnl <= 0]
    total_wr = len(all_winners) / len(trades) if trades else 0
    total_gross_wins = sum(t.net_pnl for t in all_winners)
    total_gross_losses = abs(sum(t.net_pnl for t in all_losers))
    total_pf = total_gross_wins / total_gross_losses if total_gross_losses > 0 else 99
    
    print(f"\n{'─'*80}")
    print(f"  TOTAL PORTFÓLIO")
    print(f"  Trades: {total_trades} | PnL: R$ {total_pnl:,.2f} | WR: {total_wr*100:.1f}% | PF: {total_pf:.3f}")
    print(f"{'─'*80}")
    
    # --- PnL mensal ---
    print("\n\n" + "=" * 80)
    print("PnL MENSAL (COM CORREÇÕES)")
    print("=" * 80)
    
    monthly_pnl = defaultdict(float)
    monthly_trades = defaultdict(int)
    
    for trade in trades:
        if hasattr(trade.entry_time, 'strftime'):
            month_key = trade.entry_time.strftime('%Y-%m')
        else:
            month_key = str(trade.entry_time)[:7]
        monthly_pnl[month_key] += trade.net_pnl
        monthly_trades[month_key] += 1
    
    print(f"\n  {'Mês':<10} {'Trades':>6} {'PnL (R$)':>12} {'Acumulado':>12}")
    print(f"  {'-'*10} {'-'*6} {'-'*12} {'-'*12}")
    
    acumulado = 0
    meses_positivos = 0
    for month in sorted(monthly_pnl.keys()):
        pnl = monthly_pnl[month]
        acumulado += pnl
        if pnl > 0:
            meses_positivos += 1
        indicator = '+' if pnl > 0 else '-'
        print(f"  {month:<10} {monthly_trades[month]:>6} {pnl:>12,.2f} {acumulado:>12,.2f} {indicator}")
    
    total_meses = len(monthly_pnl)
    print(f"\n  Meses positivos: {meses_positivos}/{total_meses} ({meses_positivos/total_meses*100:.0f}%)")
    
    # --- Comparação com baseline (valores do diagnóstico anterior) ---
    print("\n\n" + "=" * 80)
    print("COMPARAÇÃO: ANTES vs DEPOIS DAS CORREÇÕES")
    print("=" * 80)
    
    # Valores do baseline (do diagnóstico anterior)
    baseline_sm2_1 = -6445.00
    baseline_sm2_2 = -8597.27
    baseline_sm3_2 = -12446.00
    baseline_total = 20704.00
    
    sm2_1_new = instance_results.get('SM2_1_TDB_TREND_WIN', {}).get('pnl', 0)
    sm2_2_new = instance_results.get('SM2_2_TDB_TREND_WDO', {}).get('pnl', 0)
    sm3_2_new = instance_results.get('SM3_2_MOMENTUM_VOLTADINHA_WDO', {}).get('pnl', 0)
    
    print(f"\n  {'Instância':<35} {'ANTES (R$)':>12} {'DEPOIS (R$)':>12} {'Δ (R$)':>12}")
    print(f"  {'-'*35} {'-'*12} {'-'*12} {'-'*12}")
    print(f"  {'SM2_1_TDB_TREND_WIN':<35} {baseline_sm2_1:>12,.2f} {sm2_1_new:>12,.2f} {sm2_1_new - baseline_sm2_1:>12,.2f}")
    print(f"  {'SM2_2_TDB_TREND_WDO':<35} {baseline_sm2_2:>12,.2f} {sm2_2_new:>12,.2f} {sm2_2_new - baseline_sm2_2:>12,.2f}")
    print(f"  {'SM3_2_MOMENTUM_VOLTADINHA_WDO':<35} {baseline_sm3_2:>12,.2f} {sm3_2_new:>12,.2f} {sm3_2_new - baseline_sm3_2:>12,.2f}")
    print(f"  {'-'*35} {'-'*12} {'-'*12} {'-'*12}")
    print(f"  {'TOTAL PORTFÓLIO':<35} {baseline_total:>12,.2f} {total_pnl:>12,.2f} {total_pnl - baseline_total:>12,.2f}")
    print(f"  {'PF PORTFÓLIO':<35} {'1.034':>12} {total_pf:>12.3f}")
    
    # Salvar resultados
    output = {
        'total_pnl': total_pnl,
        'total_trades': total_trades,
        'total_wr': total_wr,
        'total_pf': total_pf,
        'meses_positivos': meses_positivos,
        'total_meses': total_meses,
        'monthly_pnl': dict(monthly_pnl),
        'instance_results': instance_results,
        'correcoes_aplicadas': [
            'SM2: PARAM_MIN_PAYOFF 1.0 -> 2.0',
            'SM3: close_partial real no 1:1 (50%)',
            'SM3: WDO_STOP_FINANCEIRO 7.0 -> 10.0',
        ],
    }
    
    with open('/home/ubuntu/projeto_trading/etapa9_resultado_correcoes_sm2_sm3.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\n\nResultados salvos em: /home/ubuntu/projeto_trading/etapa9_resultado_correcoes_sm2_sm3.json")


if __name__ == '__main__':
    run_backtest()
