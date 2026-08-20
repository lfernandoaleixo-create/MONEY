"""
ETAPA 9 — EXPANSÃO IN-SAMPLE (IS COMPLETO 18 MESES)
====================================================
Período: Jul/2023 a Dez/2024 (18 meses, ~375 dias úteis)
Configuração: PM + Gate de Regime, 21 instâncias, 10 minis fixo, 2x2

Critérios de Aceite:
- PF Global >= 1.30
- Drawdown Max <= 15% do lucro acumulado
- Consistência mensal (maioria dos meses positivos)

Autores: Manos e Fernando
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


def run_period(parquet_win, parquet_wdo, label):
    """Roda o Cérebro num período específico e retorna resultado completo."""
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

    print(f"\n  Rodando {label}...")
    start = time.time()
    runner = DualAssetRunner(config)
    result = runner.run()
    elapsed = time.time() - start
    print(f"  Concluído em {elapsed:.1f}s | Trades: {len(result['trades'])}")

    return result


def analyze_result(result, label):
    """Analisa um resultado de backtest e retorna métricas completas."""
    trades = result['trades']
    if not trades:
        print(f"  ALERTA: {label} retornou 0 trades!")
        return None

    # Métricas globais
    total_trades = len(trades)
    wins = [t for t in trades if t.net_pnl > 0]
    losses = [t for t in trades if t.net_pnl <= 0]
    total_wins = len(wins)
    total_losses = len(losses)
    win_rate = total_wins / total_trades * 100

    gross_profit = sum(t.net_pnl for t in wins) if wins else 0
    gross_loss = abs(sum(t.net_pnl for t in losses)) if losses else 1
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
    total_pnl = sum(t.net_pnl for t in trades)

    # Drawdown
    equity_curve = []
    running_equity = 0
    for t in sorted(trades, key=lambda x: x.exit_time):
        running_equity += t.net_pnl
        equity_curve.append(running_equity)

    peak = 0
    max_dd = 0
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        dd = peak - eq
        if dd > max_dd:
            max_dd = dd

    # Análise mensal
    monthly_pnl = defaultdict(float)
    for t in trades:
        month_key = t.exit_time.strftime('%Y-%m')
        monthly_pnl[month_key] += t.net_pnl

    months_positive = sum(1 for v in monthly_pnl.values() if v > 0)
    months_negative = sum(1 for v in monthly_pnl.values() if v <= 0)
    total_months = len(monthly_pnl)

    # Análise por instância
    instance_pnl = defaultdict(lambda: {'pnl': 0, 'trades': 0, 'wins': 0})
    for t in trades:
        inst_id = t.instance_id
        instance_pnl[inst_id]['pnl'] += t.net_pnl
        instance_pnl[inst_id]['trades'] += 1
        if t.net_pnl > 0:
            instance_pnl[inst_id]['wins'] += 1

    # Pior dia
    daily_pnl = defaultdict(float)
    for t in trades:
        day_key = t.exit_time.strftime('%Y-%m-%d')
        daily_pnl[day_key] += t.net_pnl
    worst_day = min(daily_pnl.values()) if daily_pnl else 0
    best_day = max(daily_pnl.values()) if daily_pnl else 0

    metrics = {
        'label': label,
        'total_trades': total_trades,
        'total_wins': total_wins,
        'total_losses': total_losses,
        'win_rate': win_rate,
        'gross_profit': gross_profit,
        'gross_loss': gross_loss,
        'profit_factor': profit_factor,
        'total_pnl': total_pnl,
        'max_drawdown': max_dd,
        'dd_pct_of_profit': (max_dd / total_pnl * 100) if total_pnl > 0 else float('inf'),
        'months_positive': months_positive,
        'months_negative': months_negative,
        'total_months': total_months,
        'monthly_pnl': dict(monthly_pnl),
        'worst_day': worst_day,
        'best_day': best_day,
        'instance_pnl': {k: dict(v) for k, v in instance_pnl.items()},
        'equity_curve': equity_curve,
        'daily_pnl': dict(daily_pnl),
        'return_risk_ratio': total_pnl / max_dd if max_dd > 0 else float('inf'),
    }

    return metrics


def print_metrics(metrics):
    """Imprime métricas de forma profissional."""
    print(f"\n{'='*70}")
    print(f"  RESULTADO: {metrics['label']}")
    print(f"{'='*70}")
    print(f"  Trades: {metrics['total_trades']} (W: {metrics['total_wins']} | L: {metrics['total_losses']})")
    print(f"  Win Rate: {metrics['win_rate']:.1f}%")
    print(f"  Profit Factor: {metrics['profit_factor']:.2f}")
    print(f"  PnL Total: R$ {metrics['total_pnl']:,.2f}")
    print(f"  Gross Profit: R$ {metrics['gross_profit']:,.2f}")
    print(f"  Gross Loss: R$ {metrics['gross_loss']:,.2f}")
    print(f"  Max Drawdown: R$ {metrics['max_drawdown']:,.2f} ({metrics['dd_pct_of_profit']:.1f}% do lucro)")
    print(f"  Retorno/Risco: {metrics['return_risk_ratio']:.1f}x")
    print(f"  Meses: {metrics['months_positive']}/{metrics['total_months']} positivos")
    print(f"  Melhor Dia: R$ {metrics['best_day']:,.2f}")
    print(f"  Pior Dia: R$ {metrics['worst_day']:,.2f}")

    # Mensal
    print(f"\n  --- PnL Mensal ---")
    for month in sorted(metrics['monthly_pnl'].keys()):
        pnl = metrics['monthly_pnl'][month]
        status = "+" if pnl > 0 else "-"
        print(f"    {month}: R$ {pnl:>10,.2f} [{status}]")

    # Top 5 e Bottom 5 instâncias
    sorted_instances = sorted(metrics['instance_pnl'].items(), key=lambda x: x[1]['pnl'], reverse=True)
    print(f"\n  --- Top 5 Instâncias ---")
    for inst_id, data in sorted_instances[:5]:
        wr = data['wins'] / data['trades'] * 100 if data['trades'] > 0 else 0
        print(f"    {inst_id}: R$ {data['pnl']:>10,.2f} ({data['trades']} trades, WR {wr:.0f}%)")

    print(f"\n  --- Bottom 5 Instâncias ---")
    for inst_id, data in sorted_instances[-5:]:
        wr = data['wins'] / data['trades'] * 100 if data['trades'] > 0 else 0
        print(f"    {inst_id}: R$ {data['pnl']:>10,.2f} ({data['trades']} trades, WR {wr:.0f}%)")


def validate_criteria(metrics):
    """Valida os critérios de aceite da Etapa 9."""
    print(f"\n{'='*70}")
    print(f"  VALIDAÇÃO DOS CRITÉRIOS DE ACEITE")
    print(f"{'='*70}")

    # Critério 1: PF >= 1.30
    pf_ok = metrics['profit_factor'] >= 1.30
    print(f"  [{'PASS' if pf_ok else 'FAIL'}] PF Global >= 1.30: {metrics['profit_factor']:.2f}")

    # Critério 2: DD Max <= 15% do lucro
    dd_ok = metrics['dd_pct_of_profit'] <= 15
    print(f"  [{'PASS' if dd_ok else 'FAIL'}] DD Max <= 15% do lucro: {metrics['dd_pct_of_profit']:.1f}%")

    # Critério 3: Maioria dos meses positivos (>= 60%)
    months_pct = metrics['months_positive'] / metrics['total_months'] * 100 if metrics['total_months'] > 0 else 0
    months_ok = months_pct >= 60
    print(f"  [{'PASS' if months_ok else 'FAIL'}] Meses positivos >= 60%: {metrics['months_positive']}/{metrics['total_months']} ({months_pct:.0f}%)")

    # Critério extra: Retorno/Risco >= 5x
    rr_ok = metrics['return_risk_ratio'] >= 5
    print(f"  [{'PASS' if rr_ok else 'INFO'}] Retorno/Risco >= 5x: {metrics['return_risk_ratio']:.1f}x")

    all_pass = pf_ok and dd_ok and months_ok
    print(f"\n  {'>>> ETAPA 9 APROVADA <<<' if all_pass else '>>> ETAPA 9 REPROVADA <<<'}")

    return all_pass


def main():
    print("=" * 70)
    print("  ETAPA 9 — EXPANSÃO IN-SAMPLE (IS COMPLETO 18 MESES)")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"  Período: Jul/2023 a Dez/2024")
    print(f"  Configuração: PM + Gate de Regime, 21 instâncias, 10 minis, 2x2")
    print("=" * 70)

    # --- Rodar 2023 (Jul-Dez) ---
    result_2023 = run_period(
        '../dados/m5/WIN_2023_M5.parquet',
        '../dados/m5/WDO_2023_M5.parquet',
        '2023 (Jul-Dez)'
    )

    # --- Rodar 2024 (Jan-Dez) ---
    result_2024 = run_period(
        '../dados/m5/WIN_2024_M5.parquet',
        '../dados/m5/WDO_2024_M5.parquet',
        '2024 (Jan-Dez)'
    )

    # --- Consolidar trades dos dois períodos ---
    all_trades = result_2023['trades'] + result_2024['trades']
    # Ordenar por exit_time
    all_trades.sort(key=lambda t: t.exit_time)

    # Criar resultado consolidado
    consolidated = {'trades': all_trades}

    # --- Analisar cada período separadamente ---
    print("\n\n" + "=" * 70)
    print("  ANÁLISE POR PERÍODO")
    print("=" * 70)

    metrics_2023 = analyze_result(result_2023, "2023 (Jul-Dez) — 6 meses")
    if metrics_2023:
        print_metrics(metrics_2023)

    metrics_2024 = analyze_result(result_2024, "2024 (Jan-Dez) — 12 meses")
    if metrics_2024:
        print_metrics(metrics_2024)

    # --- Analisar consolidado (IS 18 meses) ---
    metrics_is = analyze_result(consolidated, "IS COMPLETO (Jul/2023 a Dez/2024) — 18 meses")
    if metrics_is:
        print_metrics(metrics_is)

        # --- Validar critérios ---
        approved = validate_criteria(metrics_is)

        # --- Salvar resultado em JSON ---
        output = {
            'etapa': 9,
            'periodo': 'Jul/2023 a Dez/2024',
            'meses': 18,
            'configuracao': '2x2, Gate de Regime, 21 instâncias, 10 minis',
            'aprovado': approved,
            'metricas_globais': {
                'total_trades': metrics_is['total_trades'],
                'win_rate': round(metrics_is['win_rate'], 2),
                'profit_factor': round(metrics_is['profit_factor'], 2),
                'total_pnl': round(metrics_is['total_pnl'], 2),
                'max_drawdown': round(metrics_is['max_drawdown'], 2),
                'dd_pct_of_profit': round(metrics_is['dd_pct_of_profit'], 2),
                'return_risk_ratio': round(metrics_is['return_risk_ratio'], 2),
                'months_positive': metrics_is['months_positive'],
                'total_months': metrics_is['total_months'],
                'worst_day': round(metrics_is['worst_day'], 2),
                'best_day': round(metrics_is['best_day'], 2),
            },
            'pnl_mensal': {k: round(v, 2) for k, v in metrics_is['monthly_pnl'].items()},
            'por_instancia': {k: {'pnl': round(v['pnl'], 2), 'trades': v['trades'], 'wins': v['wins']}
                             for k, v in metrics_is['instance_pnl'].items()},
            'metricas_2023': {
                'total_trades': metrics_2023['total_trades'] if metrics_2023 else 0,
                'profit_factor': round(metrics_2023['profit_factor'], 2) if metrics_2023 else 0,
                'total_pnl': round(metrics_2023['total_pnl'], 2) if metrics_2023 else 0,
            },
            'metricas_2024': {
                'total_trades': metrics_2024['total_trades'] if metrics_2024 else 0,
                'profit_factor': round(metrics_2024['profit_factor'], 2) if metrics_2024 else 0,
                'total_pnl': round(metrics_2024['total_pnl'], 2) if metrics_2024 else 0,
            },
        }

        with open('/home/ubuntu/projeto_trading/etapa9_resultado_is_18meses.json', 'w') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        print(f"\n  Resultado salvo em etapa9_resultado_is_18meses.json")


if __name__ == '__main__':
    main()
