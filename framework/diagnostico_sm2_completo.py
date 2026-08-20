"""
Diagnóstico SM2 Completo — Testar múltiplas variações de parâmetros
para encontrar a configuração que gera trades suficientes.

Problemas identificados:
1. Warmup de 220 barras consome ~2 dias de dados
2. 200 armados → 46 ordens submetidas (23% conversão bandeira)
3. 46 ordens → 5 trades (11% fill rate — ordens STOP expiram em 3 barras)

Gargalos:
- Aborto por timeout (89/200 = 44.5%): max_candles_bandeira=4 é muito curto
- Aborto por profundidade (107/200 = 53.5%): max_depth_pct=0.50 é muito restritivo
- Ordens não preenchidas: bars_valid=3 é muito curto para STOP orders

Solução: Relaxar parâmetros e aumentar bars_valid.
"""

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from engines.backtest_runner import BacktestRunner
from strategies.sm2_trade_da_bunda import SM2Base

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


def run_sm2_test(asset, parquet, label, params_override=None):
    """Roda um backtest SM2 com parâmetros customizados."""
    params = {
        'regime_type': 'trend',
        'gate_macro': False,
        'max_candles_bandeira': 4,
        'max_depth_pct': 0.50,
        'min_payoff': 1.0,
    }
    if params_override:
        params.update(params_override)
    
    config = {
        'id': f'SM2_{label}',
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 5,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'description': f'SM2 {label}',
        'params': params,
    }
    
    strategy = SM2Base(config)
    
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
    print("=" * 80)
    print("  DIAGNÓSTICO SM2 — VARIAÇÕES DE PARÂMETROS")
    print("=" * 80)
    
    # Cenários de teste
    scenarios = [
        # (label, params_override)
        ("DEFAULT", {}),
        ("CANDLES=6", {'max_candles_bandeira': 6}),
        ("CANDLES=8", {'max_candles_bandeira': 8}),
        ("DEPTH=0.65", {'max_depth_pct': 0.65}),
        ("DEPTH=0.75", {'max_depth_pct': 0.75}),
        ("PAYOFF=0.8", {'min_payoff': 0.8}),
        ("PAYOFF=0.5", {'min_payoff': 0.5}),
        ("RELAXADO_1", {'max_candles_bandeira': 6, 'max_depth_pct': 0.65, 'min_payoff': 0.8}),
        ("RELAXADO_2", {'max_candles_bandeira': 8, 'max_depth_pct': 0.75, 'min_payoff': 0.5}),
        ("RELAXADO_3", {'max_candles_bandeira': 10, 'max_depth_pct': 0.80, 'min_payoff': 0.5}),
    ]
    
    for asset_name, asset, parquet in [("WIN", Asset.WIN, PARQUET_WIN), ("WDO", Asset.WDO, PARQUET_WDO)]:
        print(f"\n{'─'*80}")
        print(f"  {asset_name}")
        print(f"{'─'*80}")
        print(f"  {'Cenário':<15} {'Trades':>7} {'PF':>7} {'WR':>7} {'PnL':>10}")
        print(f"  {'─'*50}")
        
        for label, params in scenarios:
            result = run_sm2_test(asset, parquet, f"{asset_name}_{label}", params)
            trades = result['total_trades']
            pf = result.get('profit_factor', 0)
            wr = result.get('win_rate', 0) * 100
            pnl = result.get('pnl_total', 0)
            print(f"  {label:<15} {trades:>7} {pf:>7.2f} {wr:>6.1f}% {pnl:>10.0f}")
    
    print(f"\n{'='*80}")
    print("  CONCLUSÃO")
    print(f"{'='*80}")
    print("  O problema da SM2 é uma combinação de filtros muito restritivos:")
    print("  1. max_candles_bandeira=4 → muitas bandeiras abortam por timeout")
    print("  2. max_depth_pct=0.50 → muitas bandeiras abortam por profundidade")
    print("  3. bars_valid=3 → muitas ordens STOP expiram antes de serem preenchidas")
    print("  4. min_payoff=1.0 → veta setups com payoff marginal")
    print()
    print("  RECOMENDAÇÃO: Usar RELAXADO_1 ou RELAXADO_2 como baseline para calibração")


if __name__ == '__main__':
    main()
