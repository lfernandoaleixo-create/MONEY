"""
SIMULAÇÃO DEFINITIVA SM5 — 10 MINI CONTRATOS
=============================================
Capital por estratégia: R$20.000,00
Contratos: 10 MINI CONTRATOS por operação
- WIN: 10 minis × R$0,20/ponto = R$2,00 por ponto
- WDO: 10 minis × R$10,00/ponto = R$100,00 por ponto

Período: 6 Meses Representativos (IS)
Parâmetros: Melhores da calibração SM5 v1
"""
import sys
sys.stdout.reconfigure(line_buffering=True)
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import json
from engines.backtest_runner import BacktestRunner
from strategies.sm5_segunda_barra import SM5Base
from core.models import Asset

# ============================================================
# CONFIGURAÇÃO: 10 MINIS
# ============================================================
LOTES = 10
CAPITAL = 20000

# Valor por ponto
WIN_PTS_VALUE = 2.00   # 10 × R$0.20
WDO_PTS_VALUE = 100.00  # 10 × R$10.00

# Parâmetros aprovados da calibração
PARAMS_WIN = {
    'tamanho_min_mult': 0.8,
    'body_ratio_min': 0.40,
    'stop_meia_barra_pct': 0.40,
    'min_payoff_ratio': 1.2,
    'max_amplitude_megabarra': 1000,
    'min_amplitude_absoluta': 100,
}

PARAMS_WDO = {
    'tamanho_min_mult': 1.0,
    'body_ratio_min': 0.50,
    'stop_meia_barra_pct': 0.60,
    'min_payoff_ratio': 1.5,
    'max_amplitude_megabarra': 50,
    'min_amplitude_absoluta': 4,
}

# Parquets
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


def run_sm5(asset, parquet, params, label):
    """Rodar SM5 e retornar métricas."""
    config = {
        'id': f'SM5_{asset.name}',
        'asset': asset,
        'lot_size': LOTES,
        'max_daily_trades': 1,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': f'SM5 Segunda Barra {asset.name}',
        'params': params,
    }
    strategy = SM5Base(config)
    runner_config = {
        'parquet_path': parquet,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    result = runner.run()
    return result


def main():
    print("=" * 70)
    print("  SIMULAÇÃO DEFINITIVA SM5 — SEGUNDA BARRA — 10 MINI CONTRATOS")
    print("=" * 70)
    print(f"  Capital: R${CAPITAL:,.2f} por estratégia")
    print(f"  Contratos: {LOTES} minis")
    print(f"  WIN: R${WIN_PTS_VALUE:.2f}/ponto | WDO: R${WDO_PTS_VALUE:.2f}/ponto")
    print()

    results = {}

    # === WIN ===
    print("─" * 70)
    print("  SM5 — Segunda Barra WIN")
    print("─" * 70)
    r_win = run_sm5(Asset.WIN, PARQUET_WIN, PARAMS_WIN, "WIN")
    
    pnl_pts_win = r_win.get('equity_final', 0)
    pnl_rs_win = pnl_pts_win * WIN_PTS_VALUE
    trades_win = r_win.get('total_trades', 0)
    pf_win = r_win.get('profit_factor', 0)
    wr_win = r_win.get('win_rate', 0) * 100
    max_dd_pts_win = r_win.get('max_drawdown', 0)
    max_dd_rs_win = abs(max_dd_pts_win) * WIN_PTS_VALUE
    ret_pct_win = (pnl_rs_win / CAPITAL) * 100

    print(f"  Trades: {trades_win}")
    print(f"  Win Rate: {wr_win:.1f}%")
    print(f"  Profit Factor: {pf_win:.2f}")
    print(f"  PnL (pontos): {pnl_pts_win:.2f}")
    print(f"  PnL (R$): R${pnl_rs_win:,.2f}")
    print(f"  Retorno: {ret_pct_win:.1f}%")
    print(f"  MaxDD (pontos): {abs(max_dd_pts_win):.2f}")
    print(f"  MaxDD (R$): R${max_dd_rs_win:,.2f}")
    print(f"  MaxDD%: {(max_dd_rs_win/CAPITAL)*100:.1f}%")
    
    results['WIN'] = {
        'trades': trades_win,
        'win_rate': wr_win,
        'profit_factor': pf_win,
        'pnl_pontos': pnl_pts_win,
        'pnl_reais': pnl_rs_win,
        'retorno_pct': ret_pct_win,
        'max_dd_pontos': abs(max_dd_pts_win),
        'max_dd_reais': max_dd_rs_win,
        'max_dd_pct': (max_dd_rs_win/CAPITAL)*100,
        'params': PARAMS_WIN,
    }

    # === WDO ===
    print()
    print("─" * 70)
    print("  SM5 — Segunda Barra WDO")
    print("─" * 70)
    r_wdo = run_sm5(Asset.WDO, PARQUET_WDO, PARAMS_WDO, "WDO")
    
    pnl_pts_wdo = r_wdo.get('equity_final', 0)
    pnl_rs_wdo = pnl_pts_wdo * WDO_PTS_VALUE
    trades_wdo = r_wdo.get('total_trades', 0)
    pf_wdo = r_wdo.get('profit_factor', 0)
    wr_wdo = r_wdo.get('win_rate', 0) * 100
    max_dd_pts_wdo = r_wdo.get('max_drawdown', 0)
    max_dd_rs_wdo = abs(max_dd_pts_wdo) * WDO_PTS_VALUE
    ret_pct_wdo = (pnl_rs_wdo / CAPITAL) * 100

    print(f"  Trades: {trades_wdo}")
    print(f"  Win Rate: {wr_wdo:.1f}%")
    print(f"  Profit Factor: {pf_wdo:.2f}")
    print(f"  PnL (pontos): {pnl_pts_wdo:.2f}")
    print(f"  PnL (R$): R${pnl_rs_wdo:,.2f}")
    print(f"  Retorno: {ret_pct_wdo:.1f}%")
    print(f"  MaxDD (pontos): {abs(max_dd_pts_wdo):.2f}")
    print(f"  MaxDD (R$): R${max_dd_rs_wdo:,.2f}")
    print(f"  MaxDD%: {(max_dd_rs_wdo/CAPITAL)*100:.1f}%")
    
    results['WDO'] = {
        'trades': trades_wdo,
        'win_rate': wr_wdo,
        'profit_factor': pf_wdo,
        'pnl_pontos': pnl_pts_wdo,
        'pnl_reais': pnl_rs_wdo,
        'retorno_pct': ret_pct_wdo,
        'max_dd_pontos': abs(max_dd_pts_wdo),
        'max_dd_reais': max_dd_rs_wdo,
        'max_dd_pct': (max_dd_rs_wdo/CAPITAL)*100,
        'params': PARAMS_WDO,
    }

    # === CONSOLIDADO ===
    print()
    print("═" * 70)
    print("  CONSOLIDADO SM5 — 10 MINIS")
    print("═" * 70)
    total_pnl = pnl_rs_win + pnl_rs_wdo
    total_trades = trades_win + trades_wdo
    print(f"  Total Trades: {total_trades}")
    print(f"  PnL Total: R${total_pnl:,.2f}")
    print(f"  Retorno Total (sobre R$40k): {(total_pnl/40000)*100:.1f}%")
    print()

    # Gate check
    print("  GATE DE QUALIDADE:")
    for ativo, r in results.items():
        pf_ok = r['profit_factor'] >= 1.30
        wr_ok = r['win_rate'] >= 30
        t_ok = r['trades'] >= 15
        all_ok = pf_ok and wr_ok and t_ok
        print(f"    {ativo}: PF={r['profit_factor']:.2f} {'✅' if pf_ok else '❌'} | "
              f"WR={r['win_rate']:.1f}% {'✅' if wr_ok else '❌'} | "
              f"T={r['trades']} {'✅' if t_ok else '❌'} | "
              f"{'APROVADA' if all_ok else 'REPROVADA'}")

    # Salvar JSON
    output = '/home/ubuntu/projeto_trading/framework/simulacao_definitiva_sm5_10minis_resultados.json'
    with open(output, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\n  Resultados salvos: {output}")
    print("=" * 70)


if __name__ == '__main__':
    main()
