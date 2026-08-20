"""
INVESTIGAÇÃO FORENSE — Por que o Cérebro falha nos 18 meses?
=============================================================
Hipóteses a testar:
1. Os 6 meses representativos são MUITO diferentes dos outros 12?
2. O Gate de Regime está funcionando nos 18 meses?
3. Quais instâncias funcionam SEMPRE vs quais só funcionam nos 6 meses?
4. O problema é nos parâmetros (overfitting) ou na lógica do Cérebro?
"""

import sys
import json
import time
import pandas as pd
import numpy as np
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset


def run_backtest(parquet_win, parquet_wdo, label):
    """Roda backtest e retorna trades."""
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]

    config = {
        'parquet_win': parquet_win,
        'parquet_wdo': parquet_wdo,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'regime_gate_min_confidence': 0.3,
        },
        'verbose': False,
    }

    print(f"  Rodando {label}...", end=" ")
    start = time.time()
    runner = DualAssetRunner(config)
    result = runner.run()
    elapsed = time.time() - start
    print(f"{elapsed:.1f}s | {len(result['trades'])} trades")

    return result['trades']


def analyze_by_month(trades):
    """Agrupa trades por mês e calcula métricas."""
    monthly = defaultdict(lambda: {'pnl': 0, 'trades': 0, 'wins': 0, 'losses': 0})
    for t in trades:
        key = t.exit_time.strftime('%Y-%m')
        monthly[key]['pnl'] += t.net_pnl
        monthly[key]['trades'] += 1
        if t.net_pnl > 0:
            monthly[key]['wins'] += 1
        else:
            monthly[key]['losses'] += 1
    return dict(monthly)


def analyze_by_instance(trades):
    """Agrupa trades por instância."""
    by_inst = defaultdict(lambda: {'pnl': 0, 'trades': 0, 'wins': 0})
    for t in trades:
        by_inst[t.instance_id]['pnl'] += t.net_pnl
        by_inst[t.instance_id]['trades'] += 1
        if t.net_pnl > 0:
            by_inst[t.instance_id]['wins'] += 1
    return dict(by_inst)


def main():
    print("=" * 70)
    print("  INVESTIGAÇÃO FORENSE — ETAPA 9")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)

    # --- Rodar os 3 períodos ---
    print("\n  [1/3] Rodando backtests...")
    trades_2023 = run_backtest(
        '../dados/m5/WIN_2023_M5.parquet',
        '../dados/m5/WDO_2023_M5.parquet',
        '2023'
    )
    trades_2024 = run_backtest(
        '../dados/m5/WIN_2024_M5.parquet',
        '../dados/m5/WDO_2024_M5.parquet',
        '2024'
    )
    trades_lab = run_backtest(
        'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet',
        '6 Meses Representativos'
    )

    all_trades = trades_2023 + trades_2024

    # --- ANÁLISE 1: Quais são os 6 meses representativos? ---
    print("\n" + "=" * 70)
    print("  ANÁLISE 1: IDENTIFICAR OS 6 MESES REPRESENTATIVOS")
    print("=" * 70)

    lab_months = analyze_by_month(trades_lab)
    print(f"\n  Meses no Laboratório:")
    for m in sorted(lab_months.keys()):
        d = lab_months[m]
        wr = d['wins'] / d['trades'] * 100 if d['trades'] > 0 else 0
        print(f"    {m}: R$ {d['pnl']:>10,.2f} | {d['trades']} trades | WR {wr:.0f}%")

    # --- ANÁLISE 2: Comparar meses representativos vs meses "ruins" ---
    print("\n" + "=" * 70)
    print("  ANÁLISE 2: MESES REPRESENTATIVOS vs MESES FORA DO LABORATÓRIO")
    print("=" * 70)

    all_months = analyze_by_month(all_trades)
    lab_month_keys = set(lab_months.keys())

    print(f"\n  {'Mês':<10} {'PnL (18m)':>12} {'Trades':>8} {'WR':>6} {'No Lab?':>8}")
    print(f"  {'-'*50}")

    total_in_lab = 0
    total_out_lab = 0
    months_in = 0
    months_out = 0

    for m in sorted(all_months.keys()):
        d = all_months[m]
        wr = d['wins'] / d['trades'] * 100 if d['trades'] > 0 else 0
        in_lab = "SIM" if m in lab_month_keys else "---"
        print(f"  {m:<10} R$ {d['pnl']:>10,.2f} {d['trades']:>8} {wr:>5.0f}% {in_lab:>8}")

        if m in lab_month_keys:
            total_in_lab += d['pnl']
            months_in += 1
        else:
            total_out_lab += d['pnl']
            months_out += 1

    print(f"\n  RESUMO:")
    print(f"    Meses NO Laboratório ({months_in}): R$ {total_in_lab:,.2f} (média R$ {total_in_lab/months_in:,.2f}/mês)")
    print(f"    Meses FORA do Lab ({months_out}): R$ {total_out_lab:,.2f} (média R$ {total_out_lab/months_out:,.2f}/mês)")

    # --- ANÁLISE 3: Instâncias — quais funcionam SEMPRE vs só no Lab ---
    print("\n" + "=" * 70)
    print("  ANÁLISE 3: INSTÂNCIAS — PERFORMANCE NO LAB vs FORA DO LAB")
    print("=" * 70)

    # Separar trades dos meses do lab vs fora
    trades_in_lab = [t for t in all_trades if t.exit_time.strftime('%Y-%m') in lab_month_keys]
    trades_out_lab = [t for t in all_trades if t.exit_time.strftime('%Y-%m') not in lab_month_keys]

    inst_in = analyze_by_instance(trades_in_lab)
    inst_out = analyze_by_instance(trades_out_lab)

    print(f"\n  {'Instância':<40} {'PnL Lab':>10} {'PnL Fora':>10} {'Delta':>10} {'Trades Lab':>10} {'Trades Fora':>11}")
    print(f"  {'-'*95}")

    all_instances = set(list(inst_in.keys()) + list(inst_out.keys()))
    instance_comparison = []
    for inst_id in sorted(all_instances):
        pnl_in = inst_in.get(inst_id, {}).get('pnl', 0)
        pnl_out = inst_out.get(inst_id, {}).get('pnl', 0)
        trades_in_count = inst_in.get(inst_id, {}).get('trades', 0)
        trades_out_count = inst_out.get(inst_id, {}).get('trades', 0)
        delta = pnl_out - pnl_in  # negativo = piora fora do lab
        instance_comparison.append({
            'instance_id': inst_id,
            'pnl_in_lab': pnl_in,
            'pnl_out_lab': pnl_out,
            'delta': delta,
            'trades_in': trades_in_count,
            'trades_out': trades_out_count,
        })
        print(f"  {inst_id:<40} {pnl_in:>10,.0f} {pnl_out:>10,.0f} {delta:>10,.0f} {trades_in_count:>10} {trades_out_count:>11}")

    # --- ANÁLISE 4: Classificar instâncias ---
    print("\n" + "=" * 70)
    print("  ANÁLISE 4: CLASSIFICAÇÃO DAS INSTÂNCIAS")
    print("=" * 70)

    robustas = [i for i in instance_comparison if i['pnl_in_lab'] > 0 and i['pnl_out_lab'] > 0]
    frageis = [i for i in instance_comparison if i['pnl_in_lab'] > 0 and i['pnl_out_lab'] <= 0]
    ruins = [i for i in instance_comparison if i['pnl_in_lab'] <= 0]

    print(f"\n  ROBUSTAS (lucram no Lab E fora): {len(robustas)}")
    for i in sorted(robustas, key=lambda x: x['pnl_out_lab'], reverse=True):
        print(f"    {i['instance_id']}: Lab R$ {i['pnl_in_lab']:,.0f} | Fora R$ {i['pnl_out_lab']:,.0f}")

    print(f"\n  FRÁGEIS (lucram no Lab, PERDEM fora): {len(frageis)}")
    for i in sorted(frageis, key=lambda x: x['pnl_out_lab']):
        print(f"    {i['instance_id']}: Lab R$ {i['pnl_in_lab']:,.0f} | Fora R$ {i['pnl_out_lab']:,.0f}")

    print(f"\n  RUINS (perdem até no Lab): {len(ruins)}")
    for i in sorted(ruins, key=lambda x: x['pnl_in_lab']):
        print(f"    {i['instance_id']}: Lab R$ {i['pnl_in_lab']:,.0f} | Fora R$ {i['pnl_out_lab']:,.0f}")

    # --- ANÁLISE 5: Simular portfólio SÓ com instâncias ROBUSTAS ---
    print("\n" + "=" * 70)
    print("  ANÁLISE 5: PORTFÓLIO SÓ COM INSTÂNCIAS ROBUSTAS")
    print("=" * 70)

    robust_ids = set(i['instance_id'] for i in robustas)
    trades_robust_only = [t for t in all_trades if t.instance_id in robust_ids]
    pnl_robust = sum(t.net_pnl for t in trades_robust_only)
    trades_robust_count = len(trades_robust_only)

    print(f"  Instâncias robustas: {len(robust_ids)}")
    print(f"  Trades: {trades_robust_count}")
    print(f"  PnL: R$ {pnl_robust:,.2f}")

    # PF das robustas
    wins_r = sum(t.net_pnl for t in trades_robust_only if t.net_pnl > 0)
    losses_r = abs(sum(t.net_pnl for t in trades_robust_only if t.net_pnl <= 0))
    pf_r = wins_r / losses_r if losses_r > 0 else float('inf')
    print(f"  PF: {pf_r:.2f}")

    # Mensal das robustas
    monthly_robust = defaultdict(float)
    for t in trades_robust_only:
        monthly_robust[t.exit_time.strftime('%Y-%m')] += t.net_pnl
    months_pos_r = sum(1 for v in monthly_robust.values() if v > 0)
    print(f"  Meses positivos: {months_pos_r}/{len(monthly_robust)}")

    # --- ANÁLISE 6: Verificar o Gate de Regime nos 18 meses ---
    print("\n" + "=" * 70)
    print("  ANÁLISE 6: GATE DE REGIME — QUANTOS VETOS NOS 18 MESES?")
    print("=" * 70)

    # Rodar novamente com acesso ao PM para ver vetos
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]

    config = {
        'parquet_win': '../dados/m5/WIN_2024_M5.parquet',
        'parquet_wdo': '../dados/m5/WDO_2024_M5.parquet',
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'regime_gate_min_confidence': 0.3,
        },
        'verbose': False,
    }

    runner = DualAssetRunner(config)
    result = runner.run()

    pm = runner.portfolio_manager
    if hasattr(pm, '_regime_veto_log'):
        vetos = pm._regime_veto_log
        print(f"  Vetos de regime em 2024: {len(vetos)}")
        if vetos:
            # Contar por instância
            veto_by_inst = defaultdict(int)
            for v in vetos:
                veto_by_inst[v.get('instance_id', 'unknown')] += 1
            for inst, count in sorted(veto_by_inst.items(), key=lambda x: -x[1])[:10]:
                print(f"    {inst}: {count} vetos")
    else:
        print(f"  ALERTA: PM não tem _regime_veto_log!")

    # --- Salvar resultado ---
    output = {
        'meses_representativos': sorted(lab_month_keys),
        'pnl_meses_no_lab': round(total_in_lab, 2),
        'pnl_meses_fora_lab': round(total_out_lab, 2),
        'instancias_robustas': [i['instance_id'] for i in robustas],
        'instancias_frageis': [i['instance_id'] for i in frageis],
        'instancias_ruins': [i['instance_id'] for i in ruins],
        'pnl_portfolio_robusto_18m': round(pnl_robust, 2),
        'pf_portfolio_robusto_18m': round(pf_r, 2),
        'comparacao_instancias': instance_comparison,
    }

    with open('/home/ubuntu/projeto_trading/etapa9_investigacao_forense.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False, default=str)

    print(f"\n  Resultado salvo em etapa9_investigacao_forense.json")


if __name__ == '__main__':
    main()
