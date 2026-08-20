"""
Relatório Mensal FINAL — Resultados mês a mês de cada estratégia aprovada.
Roda backtest completo nos 6 meses IS e separa trades por mês real de ocorrência.

Meses reais nos Parquets: 2024-05, 2024-08, 2024-10, 2024-12, 2025-02, 2025-07
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import json
from engines.backtest_runner import BacktestRunner
from strategies.sm1_a_classica import SM1Base
from strategies.sm2_trade_da_bunda import SM2Base
from strategies.sm3_momentum import SM3Base
from strategies.sm5_segunda_barra import SM5Base
from core.models import Asset

DATA_DIR = '/home/ubuntu/projeto_trading/framework/calibracao_dados'

# Meses REAIS nos Parquets (confirmados via pandas)
REAL_MONTHS = ['2024-05', '2024-08', '2024-10', '2024-12', '2025-02', '2025-07']
MONTH_LABELS = {
    '2024-05': 'Mês 1 (Mai/2024)',
    '2024-08': 'Mês 2 (Ago/2024)',
    '2024-10': 'Mês 3 (Out/2024)',
    '2024-12': 'Mês 4 (Dez/2024)',
    '2025-02': 'Mês 5 (Fev/2025)',
    '2025-07': 'Mês 6 (Jul/2025)',
}


def run_and_split(strategy_class, strat_config, parquet_path, asset_enum):
    """
    Roda backtest completo e separa trades por mês real.
    Retorna dict com 'monthly' (lista) e 'total' (agregado).
    """
    strategy = strategy_class(strat_config)
    runner_config = {
        'parquet_path': parquet_path,
        'asset': asset_enum,
        'strategies': [strategy],
    }
    runner = BacktestRunner(runner_config)
    results = runner.run()

    # Acessar lista de trades fechados
    trades = runner._all_trades  # Confirmado que existe e tem entry_time, net_pnl

    # Inicializar contadores por mês
    monthly = {m: {'trades': 0, 'pnl': 0.0, 'wins': 0, 'losses': 0} for m in REAL_MONTHS}

    for t in trades:
        # entry_time é datetime (confirmado: 2024-05-07 09:15:00)
        ym = t.entry_time.strftime('%Y-%m')
        if ym in monthly:
            monthly[ym]['trades'] += 1
            monthly[ym]['pnl'] += t.net_pnl
            if t.net_pnl > 0:
                monthly[ym]['wins'] += 1
            else:
                monthly[ym]['losses'] += 1

    # Formatar resultado mensal
    monthly_list = []
    for m in REAL_MONTHS:
        d = monthly[m]
        wr = (d['wins'] / d['trades'] * 100) if d['trades'] > 0 else 0.0
        monthly_list.append({
            'month': MONTH_LABELS[m],
            'trades': d['trades'],
            'pnl': round(d['pnl'], 2),
            'wr': round(wr, 1),
        })

    # Totais (do runner, que já calcula corretamente)
    total_pnl = results.get('equity_final', 0)
    total_trades = results.get('total_trades', 0)
    total_wr = results.get('win_rate', 0)
    if total_wr <= 1:
        total_wr *= 100
    max_dd = abs(results.get('max_drawdown', 0))

    return {
        'monthly': monthly_list,
        'total': {
            'trades': total_trades,
            'pnl': round(total_pnl, 2),
            'wr': round(total_wr, 1),
            'max_dd': round(max_dd, 2),
        }
    }


def main():
    all_results = {}

    # ═══════════════════════════════════════════════════════════════
    # SM1 WIN — A Clássica (10 minis)
    # ═══════════════════════════════════════════════════════════════
    print("SM1 WIN...", flush=True)
    all_results['SM1 WIN (A Clássica)'] = run_and_split(
        SM1Base,
        {
            'id': 'SM1_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {'body_ratio_min': 0.65, 'range_multiplier': 2.0, 'regime_filter': None},
            'stop': {'mult_atr': 0.3, 'mult_range': 0.3},
            'trailing': {'trigger_r': 1.0},
        },
        f'{DATA_DIR}/WIN_6MESES_REPRESENTATIVOS.parquet', Asset.WIN
    )

    # ═══════════════════════════════════════════════════════════════
    # SM1 WDO — A Clássica (10 minis)
    # ═══════════════════════════════════════════════════════════════
    print("SM1 WDO...", flush=True)
    all_results['SM1 WDO (A Clássica)'] = run_and_split(
        SM1Base,
        {
            'id': 'SM1_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {'body_ratio_min': 0.70, 'range_multiplier': 2.0, 'regime_filter': None},
            'stop': {'mult_atr': 0.3, 'mult_range': 0.3},
            'trailing': {'trigger_r': 1.0},
        },
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', Asset.WDO
    )

    # ═══════════════════════════════════════════════════════════════
    # SM2 WIN — Trade da Bunda (10 minis)
    # ═══════════════════════════════════════════════════════════════
    print("SM2 WIN...", flush=True)
    all_results['SM2 WIN (Trade da Bunda)'] = run_and_split(
        SM2Base,
        {
            'id': 'SM2_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {'max_candles_bandeira': 8, 'max_depth_pct': 0.65},
            'stop': {'mult_atr': 1.0, 'mult_range': 0.5},
            'trailing': {'trigger_r': 1.5},
        },
        f'{DATA_DIR}/WIN_6MESES_REPRESENTATIVOS.parquet', Asset.WIN
    )

    # ═══════════════════════════════════════════════════════════════
    # SM2 WDO — Trade da Bunda (10 minis)
    # ═══════════════════════════════════════════════════════════════
    print("SM2 WDO...", flush=True)
    all_results['SM2 WDO (Trade da Bunda)'] = run_and_split(
        SM2Base,
        {
            'id': 'SM2_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {'max_candles_bandeira': 4, 'max_depth_pct': 0.75},
            'stop': {'mult_atr': 0.6, 'mult_range': 0.7},
            'trailing': {'trigger_r': 1.0},
        },
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', Asset.WDO
    )

    # ═══════════════════════════════════════════════════════════════
    # SM3 WDO — Momentum (10 minis)
    # ═══════════════════════════════════════════════════════════════
    print("SM3 WDO...", flush=True)
    all_results['SM3 WDO (Momentum)'] = run_and_split(
        SM3Base,
        {
            'id': 'SM3_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 2, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {'limiar_assimetria': 4.0, 'volatility_pct': 0.40, 'stop_financeiro': 10.0},
        },
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', Asset.WDO
    )

    # ═══════════════════════════════════════════════════════════════
    # SM5 WIN — Segunda Barra (10/20 minis com boost)
    # ═══════════════════════════════════════════════════════════════
    print("SM5 WIN...", flush=True)
    all_results['SM5 WIN (Segunda Barra)'] = run_and_split(
        SM5Base,
        {
            'id': 'SM5_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 12,
            'allowed_directions': [1, -1],
            'params': {
                'tamanho_min_mult': 0.8, 'body_ratio_min': 0.40,
                'stop_meia_barra_pct': 0.40, 'min_payoff_ratio': 1.2,
                'boost_enabled': True, 'boost_lot_size': 20,
                'boost_body_ratio_min': 0.50, 'boost_stop_max_pct': 0.60, 'boost_payoff_min': 1.5,
            },
        },
        f'{DATA_DIR}/WIN_6MESES_REPRESENTATIVOS.parquet', Asset.WIN
    )

    # ═══════════════════════════════════════════════════════════════
    # SM5 WDO — Segunda Barra (8 minis, sem boost)
    # ═══════════════════════════════════════════════════════════════
    print("SM5 WDO...", flush=True)
    all_results['SM5 WDO (Segunda Barra)'] = run_and_split(
        SM5Base,
        {
            'id': 'SM5_WDO', 'asset': Asset.WDO, 'lot_size': 8,
            'max_daily_trades': 3, 'time_stop_bars': 12,
            'allowed_directions': [1, -1],
            'params': {
                'tamanho_min_mult': 0.8, 'body_ratio_min': 0.30,
                'stop_meia_barra_pct': 0.60, 'min_payoff_ratio': 1.5,
                'boost_enabled': False,
            },
        },
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', Asset.WDO
    )

    # Salvar JSON
    output_path = '/home/ubuntu/projeto_trading/framework/relatorio_mensal_FINAL.json'
    with open(output_path, 'w') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    print(f"\nJSON salvo: {output_path}", flush=True)

    # Imprimir resumo formatado
    print("\n" + "=" * 80, flush=True)
    print("  RELATÓRIO MENSAL — RESULTADOS POR ESTRATÉGIA (6 MESES IS, 10 MINIS)", flush=True)
    print("=" * 80, flush=True)

    grand_total_pnl = 0
    grand_total_trades = 0

    for name, data in all_results.items():
        print(f"\n┌{'─'*60}┐", flush=True)
        print(f"│  {name:<58}│", flush=True)
        print(f"├{'─'*60}┤", flush=True)
        for m in data['monthly']:
            pnl_str = f"R$ {m['pnl']:>+10,.2f}"
            wr_str = f"{m['wr']:>5.1f}%" if m['trades'] > 0 else "  N/A"
            print(f"│  {m['month']:<22} {m['trades']:>2} trades  {pnl_str}  WR {wr_str}  │", flush=True)
        t = data['total']
        print(f"├{'─'*60}┤", flush=True)
        print(f"│  TOTAL 6 MESES:  {t['trades']:>3} trades  R$ {t['pnl']:>+10,.2f}  WR {t['wr']:>5.1f}%     │", flush=True)
        print(f"│  PERDA MÁXIMA:   R$ {t['max_dd']:>10,.2f}                           │", flush=True)
        print(f"│  MÉDIA MENSAL:   R$ {t['pnl']/6:>+10,.2f}                           │", flush=True)
        print(f"└{'─'*60}┘", flush=True)
        grand_total_pnl += t['pnl']
        grand_total_trades += t['trades']

    print(f"\n{'═'*80}", flush=True)
    print(f"  PORTFÓLIO TOTAL (TODAS AS ESTRATÉGIAS COMBINADAS)", flush=True)
    print(f"{'═'*80}", flush=True)
    print(f"  Lucro Total (6 meses):     R$ {grand_total_pnl:>+12,.2f}", flush=True)
    print(f"  Trades Totais:             {grand_total_trades}", flush=True)
    print(f"  Média Mensal:              R$ {grand_total_pnl/6:>+12,.2f}", flush=True)
    print(f"  Projeção Anual:            R$ {grand_total_pnl*2:>+12,.2f}", flush=True)
    print(f"{'═'*80}", flush=True)


if __name__ == '__main__':
    main()
