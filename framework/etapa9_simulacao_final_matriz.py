"""
Etapa 9 — Simulação Final: Matriz de Permissão Brooks V4 Integrada no Cérebro
===============================================================================
Roda o backtest completo com a Matriz de Permissão funcionando em tempo real
dentro do Portfolio Manager.

Este é o teste DEFINITIVO: o PM agora classifica o estado Brooks a cada barra
e veta instâncias que não têm permissão para operar naquele estado.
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


def run_final_simulation():
    """Roda a simulação final com a Matriz de Permissão Brooks V4."""
    print("=" * 80)
    print("SIMULAÇÃO FINAL — MATRIZ DE PERMISSÃO BROOKS V4 NO CÉREBRO")
    print("=" * 80)
    print()
    
    # --- Carregar dados ---
    print("[1/4] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    df_win = df_win.sort_values(['date', 'bar_number']).reset_index(drop=True)
    df_wdo = df_wdo.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    tmp_win = '/tmp/win_final.parquet'
    tmp_wdo = '/tmp/wdo_final.parquet'
    df_win.to_parquet(tmp_win)
    df_wdo.to_parquet(tmp_wdo)
    
    print(f"  WIN: {len(df_win)} barras")
    print(f"  WDO: {len(df_wdo)} barras")
    
    # --- Rodar backtest COM Matriz ---
    print("\n[2/4] Rodando backtest COM Matriz de Permissão Brooks V4...")
    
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
            'enable_regime_gate': True,  # ATIVA a Matriz Brooks
            'regime_gate_min_confidence': 0.01,  # Confiança mínima baixa (a Matriz decide)
        },
    }
    
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    trades_com_matriz = result.get('trades', [])
    
    # Pegar contagem de vetos do PM
    pm = runner.portfolio_manager
    total_vetos = pm._regime_gate_rejections
    
    print(f"  Trades executados: {len(trades_com_matriz)}")
    print(f"  Ordens vetadas pela Matriz: {total_vetos}")
    
    # --- Rodar backtest SEM Matriz (baseline) ---
    print("\n[3/4] Rodando backtest SEM Matriz (baseline)...")
    
    instances2 = create_cerebro_instances()
    strategies_win2 = [s for s in instances2 if 'WIN' in s.instance_id]
    strategies_wdo2 = [s for s in instances2 if 'WDO' in s.instance_id]
    
    runner_config_baseline = {
        'parquet_win': tmp_win,
        'parquet_wdo': tmp_wdo,
        'strategies_win': strategies_win2,
        'strategies_wdo': strategies_wdo2,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_precedence_rules': True,
            'enable_correlation_reduction': True,
            'enable_regime_gate': False,  # DESATIVA a Matriz
            'regime_gate_min_confidence': 0.99,
        },
    }
    
    runner2 = DualAssetRunner(runner_config_baseline)
    result2 = runner2.run()
    trades_baseline = result2.get('trades', [])
    
    print(f"  Trades executados (baseline): {len(trades_baseline)}")
    
    # --- Análise Comparativa ---
    print("\n\n[4/4] ANÁLISE COMPARATIVA")
    print("=" * 80)
    
    # Métricas Baseline
    pnl_baseline = sum(t.net_pnl for t in trades_baseline)
    winners_bl = [t for t in trades_baseline if t.net_pnl > 0]
    losers_bl = [t for t in trades_baseline if t.net_pnl <= 0]
    wr_bl = len(winners_bl) / len(trades_baseline) if trades_baseline else 0
    gross_wins_bl = sum(t.net_pnl for t in winners_bl)
    gross_losses_bl = abs(sum(t.net_pnl for t in losers_bl))
    pf_bl = gross_wins_bl / gross_losses_bl if gross_losses_bl > 0 else 99
    
    # Métricas Com Matriz
    pnl_matriz = sum(t.net_pnl for t in trades_com_matriz)
    winners_mt = [t for t in trades_com_matriz if t.net_pnl > 0]
    losers_mt = [t for t in trades_com_matriz if t.net_pnl <= 0]
    wr_mt = len(winners_mt) / len(trades_com_matriz) if trades_com_matriz else 0
    gross_wins_mt = sum(t.net_pnl for t in winners_mt)
    gross_losses_mt = abs(sum(t.net_pnl for t in losers_mt))
    pf_mt = gross_wins_mt / gross_losses_mt if gross_losses_mt > 0 else 99
    
    print(f"\n{'Métrica':<25} {'BASELINE':>15} {'COM MATRIZ':>15} {'Δ':>12}")
    print(f"{'-'*25} {'-'*15} {'-'*15} {'-'*12}")
    print(f"{'Trades':<25} {len(trades_baseline):>15} {len(trades_com_matriz):>15} {len(trades_com_matriz)-len(trades_baseline):>12}")
    print(f"{'PnL Total (R$)':<25} {pnl_baseline:>15,.2f} {pnl_matriz:>15,.2f} {pnl_matriz-pnl_baseline:>12,.2f}")
    print(f"{'Profit Factor':<25} {pf_bl:>15.3f} {pf_mt:>15.3f} {pf_mt-pf_bl:>12.3f}")
    print(f"{'Win Rate':<25} {wr_bl*100:>14.1f}% {wr_mt*100:>14.1f}% {(wr_mt-wr_bl)*100:>11.1f}%")
    print(f"{'Ordens Vetadas':<25} {'0':>15} {total_vetos:>15}")
    
    # --- PnL Mensal Comparativo ---
    print("\n\n" + "=" * 80)
    print("PnL MENSAL COMPARATIVO")
    print("=" * 80)
    
    monthly_bl = defaultdict(float)
    monthly_mt = defaultdict(float)
    monthly_trades_bl = defaultdict(int)
    monthly_trades_mt = defaultdict(int)
    
    for t in trades_baseline:
        key = t.entry_time.strftime('%Y-%m') if hasattr(t.entry_time, 'strftime') else str(t.entry_time)[:7]
        monthly_bl[key] += t.net_pnl
        monthly_trades_bl[key] += 1
    
    for t in trades_com_matriz:
        key = t.entry_time.strftime('%Y-%m') if hasattr(t.entry_time, 'strftime') else str(t.entry_time)[:7]
        monthly_mt[key] += t.net_pnl
        monthly_trades_mt[key] += 1
    
    all_months = sorted(set(list(monthly_bl.keys()) + list(monthly_mt.keys())))
    
    print(f"\n  {'Mês':<10} {'Trades BL':>9} {'PnL BL (R$)':>12} {'Trades MT':>9} {'PnL MT (R$)':>12} {'Δ PnL':>10}")
    print(f"  {'-'*10} {'-'*9} {'-'*12} {'-'*9} {'-'*12} {'-'*10}")
    
    meses_pos_bl = 0
    meses_pos_mt = 0
    
    for month in all_months:
        pnl_b = monthly_bl.get(month, 0)
        pnl_m = monthly_mt.get(month, 0)
        tr_b = monthly_trades_bl.get(month, 0)
        tr_m = monthly_trades_mt.get(month, 0)
        delta = pnl_m - pnl_b
        if pnl_b > 0: meses_pos_bl += 1
        if pnl_m > 0: meses_pos_mt += 1
        ind = '✅' if delta > 0 else ('⚠️' if delta == 0 else '❌')
        print(f"  {month:<10} {tr_b:>9} {pnl_b:>12,.2f} {tr_m:>9} {pnl_m:>12,.2f} {delta:>10,.2f} {ind}")
    
    print(f"\n  Meses positivos: Baseline {meses_pos_bl}/{len(all_months)} | Matriz {meses_pos_mt}/{len(all_months)}")
    
    # --- Por Instância ---
    print("\n\n" + "=" * 80)
    print("PnL POR INSTÂNCIA (COM MATRIZ)")
    print("=" * 80)
    
    by_inst = defaultdict(list)
    for t in trades_com_matriz:
        by_inst[t.instance_id].append(t)
    
    for inst_id in sorted(by_inst.keys()):
        trades_i = by_inst[inst_id]
        n = len(trades_i)
        pnl_i = sum(t.net_pnl for t in trades_i)
        w = [t for t in trades_i if t.net_pnl > 0]
        wr_i = len(w) / n if n > 0 else 0
        ind = '🟢' if pnl_i > 1000 else ('🟡' if pnl_i > -1000 else '🔴')
        print(f"  {ind} {inst_id:<35} Trades: {n:>4} | PnL: R$ {pnl_i:>10,.2f} | WR: {wr_i*100:>5.1f}%")
    
    # --- Salvar resultados ---
    output = {
        'baseline': {
            'trades': len(trades_baseline),
            'pnl': pnl_baseline,
            'pf': pf_bl,
            'wr': wr_bl,
            'meses_positivos': meses_pos_bl,
        },
        'com_matriz': {
            'trades': len(trades_com_matriz),
            'pnl': pnl_matriz,
            'pf': pf_mt,
            'wr': wr_mt,
            'meses_positivos': meses_pos_mt,
            'ordens_vetadas': total_vetos,
        },
        'melhoria': {
            'pnl_delta': pnl_matriz - pnl_baseline,
            'pf_delta': pf_mt - pf_bl,
            'wr_delta': wr_mt - wr_bl,
        },
        'monthly_baseline': dict(monthly_bl),
        'monthly_matriz': dict(monthly_mt),
    }
    
    with open('/home/ubuntu/projeto_trading/etapa9_resultado_final_matriz_brooks.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\n\nResultados salvos em: etapa9_resultado_final_matriz_brooks.json")
    print("\n" + "=" * 80)
    print("SIMULAÇÃO FINAL CONCLUÍDA")
    print("=" * 80)


if __name__ == '__main__':
    run_final_simulation()
