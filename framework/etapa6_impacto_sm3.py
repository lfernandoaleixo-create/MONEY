"""
ETAPA 6 — Quantificação do Impacto da SM3 WDO no Portfólio
============================================================
Compara o portfólio COM SM3 (21 instâncias) vs SEM SM3 (20 instâncias).
Também testa cenários hipotéticos: e se SM3 WIN tivesse sido aprovada?
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.cerebro_factory import create_cerebro_instances
from strategies.sm3_momentum import SM3Base
from engines.dual_asset_runner import DualAssetRunner
from core.models import Asset


def run_portfolio(instances_win, instances_wdo, label):
    """Roda o portfólio com um conjunto específico de instâncias."""
    runner_config = {
        'parquet_win': '/home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet',
        'parquet_wdo': '/home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet',
        'strategies_win': instances_win,
        'strategies_wdo': instances_wdo,
        'portfolio_config': {
            'max_positions_win': 1,
            'max_positions_wdo': 1,
            'max_total_positions': 2,
            'enable_correlation_reduction': True,
            'correlation_reduction_factor': 0.5,
            'enable_precedence_rules': True,
        },
        'verbose': False,
        'log_decisions': False,
    }
    runner = DualAssetRunner(runner_config)
    results = runner.run()
    
    print(f"\n  [{label}]")
    print(f"  Trades: {results.get('total_trades', 0)}")
    print(f"  PnL: R$ {results.get('equity_final', 0):,.2f}")
    print(f"  Win Rate: {results.get('win_rate', 0)*100:.1f}%")
    print(f"  Profit Factor: {results.get('profit_factor', 0):.2f}")
    print(f"  Max Drawdown: R$ {results.get('max_drawdown', 0):,.2f}")
    
    return results


def main():
    print("=" * 70)
    print("ETAPA 6 — IMPACTO DA SM3 NO PORTFÓLIO")
    print("=" * 70)
    
    # Cenário 1: Portfólio completo (21 instâncias — inclui SM3 WDO)
    print("\n--- CENÁRIO 1: PORTFÓLIO COMPLETO (21 instâncias, COM SM3 WDO) ---")
    all_instances = create_cerebro_instances()
    win_all = [i for i in all_instances if i.asset == Asset.WIN]
    wdo_all = [i for i in all_instances if i.asset == Asset.WDO]
    r1 = run_portfolio(win_all, wdo_all, "COM SM3 WDO")
    
    # Cenário 2: Sem SM3 WDO (20 instâncias)
    print("\n--- CENÁRIO 2: SEM SM3 WDO (20 instâncias) ---")
    win_no_sm3 = [i for i in all_instances if i.asset == Asset.WIN]
    wdo_no_sm3 = [i for i in all_instances if i.asset == Asset.WDO and 'SM3' not in i.instance_id]
    r2 = run_portfolio(win_no_sm3, wdo_no_sm3, "SEM SM3 WDO")
    
    # Cenário 3: COM SM3 WDO + SM3 WIN hipotética (Voltadinha WIN com melhores params)
    print("\n--- CENÁRIO 3: COM SM3 WDO + SM3 WIN HIPOTÉTICA (22 instâncias) ---")
    sm3_win_hipotetica = SM3Base({
        'id': 'SM3_1_MOMENTUM_VOLTADINHA_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'description': 'SM3.1 — Voltadinha (WIN) [HIPOTÉTICA]',
        'params': {
            'entry_type': 'voltadinha',
            'limiar_assimetria': 3.5,
            'max_voltadinha_pct': 0.25,
            'stop_financeiro': 200,
            'lotes_clonados': False,
            'mult_atr': 1.5,
            'mult_range': 0.3,
            'trailing_trigger_r': 1.0,
        },
    })
    win_with_sm3 = win_all + [sm3_win_hipotetica]
    r3 = run_portfolio(win_with_sm3, wdo_all, "COM SM3 WDO + SM3 WIN hipotética")
    
    # === COMPARAÇÃO ===
    print("\n\n" + "=" * 70)
    print("COMPARAÇÃO FINAL")
    print("=" * 70)
    
    pnl_1 = r1.get('equity_final', 0)
    pnl_2 = r2.get('equity_final', 0)
    pnl_3 = r3.get('equity_final', 0)
    
    print(f"\n{'Cenário':<50} {'Trades':>7} {'PnL (R$)':>12} {'ΔPnL':>10}")
    print(f"{'-'*50} {'-'*7} {'-'*12} {'-'*10}")
    print(f"{'COM SM3 WDO (21 inst.)':<50} {r1.get('total_trades',0):>7} {pnl_1:>12,.2f} {'baseline':>10}")
    print(f"{'SEM SM3 WDO (20 inst.)':<50} {r2.get('total_trades',0):>7} {pnl_2:>12,.2f} {pnl_2-pnl_1:>+10,.2f}")
    print(f"{'COM SM3 WDO + SM3 WIN hip. (22 inst.)':<50} {r3.get('total_trades',0):>7} {pnl_3:>12,.2f} {pnl_3-pnl_1:>+10,.2f}")
    
    # Contribuição isolada da SM3 WDO
    contrib_sm3 = pnl_1 - pnl_2
    print(f"\n📊 Contribuição líquida da SM3 WDO ao portfólio: R$ {contrib_sm3:+,.2f}")
    print(f"   (Diferença entre ter e não ter a SM3 no portfólio integrado)")
    
    # Salvar resultados
    output = {
        'cenario_1_com_sm3': {
            'instancias': 21,
            'trades': r1.get('total_trades', 0),
            'pnl': pnl_1,
            'win_rate': r1.get('win_rate', 0),
            'profit_factor': r1.get('profit_factor', 0),
            'max_drawdown': r1.get('max_drawdown', 0),
        },
        'cenario_2_sem_sm3': {
            'instancias': 20,
            'trades': r2.get('total_trades', 0),
            'pnl': pnl_2,
            'win_rate': r2.get('win_rate', 0),
            'profit_factor': r2.get('profit_factor', 0),
            'max_drawdown': r2.get('max_drawdown', 0),
        },
        'cenario_3_com_sm3_win_hip': {
            'instancias': 22,
            'trades': r3.get('total_trades', 0),
            'pnl': pnl_3,
            'win_rate': r3.get('win_rate', 0),
            'profit_factor': r3.get('profit_factor', 0),
            'max_drawdown': r3.get('max_drawdown', 0),
        },
        'contribuicao_sm3_wdo': contrib_sm3,
        'contribuicao_sm3_win_hip': pnl_3 - pnl_1,
    }
    
    with open('/home/ubuntu/projeto_trading/etapa6_impacto_sm3.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\n✅ Resultados salvos em: /home/ubuntu/projeto_trading/etapa6_impacto_sm3.json")


if __name__ == '__main__':
    main()
