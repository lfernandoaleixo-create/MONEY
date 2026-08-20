"""
Calibração SM5 — Segunda Barra
================================
Grid de parâmetros de ENTRADA para encontrar a combinação que maximiza
trades mantendo qualidade (PF >= 1.30, WR >= 30%, Trades >= 15).

Parâmetros calibráveis:
- tamanho_min_mult: Multiplicador da média de aberturas (1.0 a 2.0)
- body_ratio_min: Corpo mínimo da Barra 1 (0.30 a 0.60)
- stop_meia_barra_pct: Fração da Barra 1 como stop (0.30 a 0.60)
- min_payoff_ratio: Payoff mínimo exigido (0.8 a 2.0)
- max_amplitude_megabarra: Teto de amplitude (WIN: 600-1200, WDO: 30-60)
- min_amplitude_absoluta: Piso de amplitude (WIN: 100-300, WDO: 4-12)

Usa os 6 meses representativos (IS) para calibração.
"""
import sys
import json
import time as time_module
import itertools
from multiprocessing import Pool, cpu_count
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from engines.backtest_runner import BacktestRunner
from strategies.sm5_segunda_barra import SM5Base

# ================================================================
# CONFIGURAÇÃO
# ================================================================

# Usar os 6 meses representativos (mesmo IS das outras calibrações)
PARQUETS = {
    'WIN': '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
    'WDO': '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet',
}

# Grid de parâmetros — focado em relaxar filtros para gerar mais trades
GRID_WIN = {
    'tamanho_min_mult': [0.8, 1.0, 1.2, 1.5],
    'body_ratio_min': [0.30, 0.40, 0.50],
    'stop_meia_barra_pct': [0.40, 0.50, 0.60],
    'min_payoff_ratio': [0.8, 1.0, 1.2, 1.5],
    'max_amplitude_megabarra': [800, 1000, 1500],
    'min_amplitude_absoluta': [100, 150, 200],
}

GRID_WDO = {
    'tamanho_min_mult': [0.8, 1.0, 1.2, 1.5],
    'body_ratio_min': [0.30, 0.40, 0.50],
    'stop_meia_barra_pct': [0.40, 0.50, 0.60],
    'min_payoff_ratio': [0.8, 1.0, 1.2, 1.5],
    'max_amplitude_megabarra': [40, 50, 60],
    'min_amplitude_absoluta': [4, 6, 8],
}

# Gate de qualidade (Documento Métrica Master v2.0)
GATE_PF = 1.30
GATE_WR = 30.0  # %
GATE_TRADES = 15


# ================================================================
# WORKER
# ================================================================

def run_single_combo(args):
    """Worker: roda 1 combinação de parâmetros."""
    combo, asset_name, parquet_path = args
    
    asset = Asset.WIN if asset_name == 'WIN' else Asset.WDO
    
    config_strat = {
        'id': f'SM5_CAL_{asset_name}',
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 1,
        'time_stop_bars': 12,
        'allowed_directions': [1, -1],
        'description': f'SM5 Calibração {asset_name}',
        'params': {
            'macro_gate_enabled': False,
            'tamanho_min_mult': combo['tamanho_min_mult'],
            'body_ratio_min': combo['body_ratio_min'],
            'stop_meia_barra_pct': combo['stop_meia_barra_pct'],
            'min_payoff_ratio': combo['min_payoff_ratio'],
            'max_amplitude_megabarra': combo['max_amplitude_megabarra'],
            'min_amplitude_absoluta': combo['min_amplitude_absoluta'],
        },
    }
    
    try:
        instance = SM5Base(config_strat)
        runner_config = {
            'parquet_path': parquet_path,
            'asset': asset,
            'strategies': [instance],
            'verbose': False,
        }
        runner = BacktestRunner(runner_config)
        result = runner.run()
        
        trades = result.get('total_trades', 0)
        pf = result.get('profit_factor', 0)
        wr = result.get('win_rate', 0) * 100  # Converter para %
        pnl = result.get('equity_final', 0)
        max_dd = result.get('max_drawdown', 0)
        
        return {
            'params': combo,
            'trades': trades,
            'profit_factor': round(pf, 3),
            'win_rate': round(wr, 1),
            'net_pnl': round(pnl, 2),
            'max_drawdown': round(max_dd, 2),
        }
    except Exception as e:
        return {
            'params': combo,
            'error': str(e),
            'trades': 0,
            'profit_factor': 0,
            'win_rate': 0,
            'net_pnl': 0,
        }


# ================================================================
# CALIBRAÇÃO
# ================================================================

def generate_combos(grid):
    """Gera todas as combinações do grid."""
    keys = list(grid.keys())
    values = list(grid.values())
    combos = []
    for combo_values in itertools.product(*values):
        combo = dict(zip(keys, combo_values))
        combos.append(combo)
    return combos


def calibrate_asset(asset_name, grid, parquet_path):
    """Calibra SM5 para um ativo."""
    print(f"\n{'═'*70}")
    print(f"  CALIBRAÇÃO SM5 — {asset_name}")
    print(f"{'═'*70}")
    
    combos = generate_combos(grid)
    print(f"  Combinações totais: {len(combos)}")
    print(f"  Parquet: {parquet_path}")
    print(f"  Workers: {cpu_count()}")
    sys.stdout.flush()
    
    # Preparar args para pool
    args_list = [(combo, asset_name, parquet_path) for combo in combos]
    
    start = time_module.time()
    
    # Rodar em paralelo
    with Pool(processes=min(cpu_count(), 4)) as pool:
        results = pool.map(run_single_combo, args_list)
    
    elapsed = time_module.time() - start
    print(f"\n  Tempo: {elapsed:.1f}s ({elapsed/60:.1f} min)")
    print(f"  Velocidade: {len(combos)/elapsed:.1f} combos/s")
    sys.stdout.flush()
    
    # Filtrar resultados válidos
    valid = [r for r in results if r.get('trades', 0) > 0 and 'error' not in r]
    
    # Ordenar por PF (decrescente), depois por trades (decrescente)
    valid.sort(key=lambda x: (x['profit_factor'], x['trades']), reverse=True)
    
    # Gate check
    approved = [r for r in valid if 
                r['profit_factor'] >= GATE_PF and 
                r['win_rate'] >= GATE_WR and 
                r['trades'] >= GATE_TRADES]
    
    print(f"\n  Resultados com trades > 0: {len(valid)}")
    print(f"  APROVADAS no Gate: {len(approved)}")
    
    # Top 10
    print(f"\n  TOP 10 (por PF):")
    for i, r in enumerate(valid[:10], 1):
        gate = "✅" if r in approved else "❌"
        print(f"    #{i}: PF={r['profit_factor']:.2f}, Trades={r['trades']}, "
              f"WR={r['win_rate']:.1f}%, PnL=R${r['net_pnl']:.2f} {gate}")
        print(f"         {r['params']}")
    
    # Top 10 por trades (com PF > 1.0)
    profitable = [r for r in valid if r['profit_factor'] > 1.0]
    profitable.sort(key=lambda x: x['trades'], reverse=True)
    print(f"\n  TOP 10 (por TRADES, PF > 1.0):")
    for i, r in enumerate(profitable[:10], 1):
        gate = "✅" if r in approved else "❌"
        print(f"    #{i}: Trades={r['trades']}, PF={r['profit_factor']:.2f}, "
              f"WR={r['win_rate']:.1f}%, PnL=R${r['net_pnl']:.2f} {gate}")
        print(f"         {r['params']}")
    
    sys.stdout.flush()
    
    return {
        'asset': asset_name,
        'total_combos': len(combos),
        'valid_results': len(valid),
        'approved': len(approved),
        'top_10_pf': valid[:10],
        'top_10_trades': profitable[:10],
        'best_approved': approved[0] if approved else None,
        'elapsed_s': round(elapsed, 1),
    }


# ================================================================
# MAIN
# ================================================================

if __name__ == '__main__':
    print("=" * 70)
    print("  CALIBRAÇÃO SM5 — SEGUNDA BARRA")
    print(f"  Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    sys.stdout.flush()
    
    all_results = {}
    
    for asset_name, grid in [('WIN', GRID_WIN), ('WDO', GRID_WDO)]:
        parquet_path = PARQUETS[asset_name]
        import os
        if not os.path.exists(parquet_path):
            print(f"\n  ⚠️  Parquet não encontrado: {parquet_path}")
            continue
        
        result = calibrate_asset(asset_name, grid, parquet_path)
        all_results[asset_name] = result
    
    # Salvar resultados
    output_file = '/home/ubuntu/projeto_trading/framework/calibracao_sm5_resultados.json'
    with open(output_file, 'w') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\n\n{'='*70}")
    print(f"  RESULTADOS SALVOS: {output_file}")
    print(f"  Fim: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}")
    sys.stdout.flush()
