"""
SM4 Pedala Robinho — Teste Exploratório em M15
================================================
Testa a SM4 com dados M15 e parâmetros relaxados conforme roadmap do dossiê.
Objetivo: verificar se o M15 gera trades suficientes.
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from strategies.sm4_pedala_robinho import SM4Base, RANGE_MULTIPLIER_10Q
from engines.backtest_runner import BacktestRunner


def run_sm4_m15(asset, parquet_path, limiar, max_falha, max_risco, lot_size=1):
    """Roda um backtest SM4 em M15 com parâmetros dados."""
    config = {
        'id': f'SM4_M15_{asset.name}_L{limiar}_F{max_falha}',
        'asset': asset,
        'lot_size': lot_size,
        'max_daily_trades': 2,
        'time_stop_bars': 8,  # 8 barras M15 = 2 horas
        'allowed_directions': [1, -1],
        'description': f'SM4 M15 {asset.name} limiar={limiar} falha={max_falha}',
        'params': {
            'gate_absorcao': False,
            'limiar_assimetria': limiar,
            'max_candles_falha': max_falha,
        },
    }
    strategy = SM4Base(config)
    strategy.max_risco_pts = max_risco  # Override para M15

    runner_config = {
        'parquet_path': parquet_path,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    result = runner.run()
    return result


def main():
    print("=" * 70)
    print("SM4 PEDALA ROBINHO — EXPLORATÓRIO M15")
    print("=" * 70)
    
    # Grid de parâmetros relaxados para M15
    limiares = [1.5, 1.8, 2.0, 2.5]
    max_falhas = [3, 5, 7, 10]
    
    # WIN
    print("\n" + "=" * 50)
    print("WIN — M15")
    print("=" * 50)
    
    best_win = None
    for limiar in limiares:
        for max_falha in max_falhas:
            r = run_sm4_m15(
                Asset.WIN,
                'calibracao_dados/WIN_6MESES_M15.parquet',
                limiar=limiar,
                max_falha=max_falha,
                max_risco=500,
            )
            trades = r.get('total_trades', 0)
            pf = r.get('profit_factor', 0)
            wr = r.get('win_rate', 0) * 100
            pnl = r.get('equity_final', 0)
            
            if trades > 0:
                print(f"  limiar={limiar}, falha={max_falha}: "
                      f"T={trades}, PF={pf:.2f}, WR={wr:.1f}%, PnL={pnl:.0f}")
                if best_win is None or pf > best_win['pf']:
                    best_win = {'limiar': limiar, 'falha': max_falha,
                               'trades': trades, 'pf': pf, 'wr': wr, 'pnl': pnl}
            else:
                print(f"  limiar={limiar}, falha={max_falha}: 0 trades")
    
    if best_win:
        print(f"\n  >>> MELHOR WIN: limiar={best_win['limiar']}, falha={best_win['falha']}")
        print(f"      T={best_win['trades']}, PF={best_win['pf']:.2f}, "
              f"WR={best_win['wr']:.1f}%, PnL={best_win['pnl']:.0f}")
    else:
        print("\n  >>> WIN: NENHUM TRADE GERADO EM NENHUMA COMBINAÇÃO")
    
    # WDO
    print("\n" + "=" * 50)
    print("WDO — M15")
    print("=" * 50)
    
    best_wdo = None
    for limiar in limiares:
        for max_falha in max_falhas:
            r = run_sm4_m15(
                Asset.WDO,
                'calibracao_dados/WDO_6MESES_M15.parquet',
                limiar=limiar,
                max_falha=max_falha,
                max_risco=25.0,
            )
            trades = r.get('total_trades', 0)
            pf = r.get('profit_factor', 0)
            wr = r.get('win_rate', 0) * 100
            pnl = r.get('equity_final', 0)
            
            if trades > 0:
                print(f"  limiar={limiar}, falha={max_falha}: "
                      f"T={trades}, PF={pf:.2f}, WR={wr:.1f}%, PnL={pnl:.0f}")
                if best_wdo is None or pf > best_wdo['pf']:
                    best_wdo = {'limiar': limiar, 'falha': max_falha,
                               'trades': trades, 'pf': pf, 'wr': wr, 'pnl': pnl}
            else:
                print(f"  limiar={limiar}, falha={max_falha}: 0 trades")
    
    if best_wdo:
        print(f"\n  >>> MELHOR WDO: limiar={best_wdo['limiar']}, falha={best_wdo['falha']}")
        print(f"      T={best_wdo['trades']}, PF={best_wdo['pf']:.2f}, "
              f"WR={best_wdo['wr']:.1f}%, PnL={best_wdo['pnl']:.0f}")
    else:
        print("\n  >>> WDO: NENHUM TRADE GERADO EM NENHUMA COMBINAÇÃO")
    
    print("\n" + "=" * 70)
    print("EXPLORATÓRIO CONCLUÍDO")
    print("=" * 70)


if __name__ == '__main__':
    main()
