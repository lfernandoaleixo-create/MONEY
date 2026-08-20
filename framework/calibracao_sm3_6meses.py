"""
Calibração SM3 — Momentum — Dataset de 6 Meses Representativos (OTIMIZADO)
============================================================================
Conforme Documento de Métrica Master v2.0.
OTIMIZAÇÃO: DataFrame precarregado no worker via initializer.
"""
import sys
import os
import json
import time as time_module
import pandas as pd
from itertools import product
from multiprocessing import Pool
from pathlib import Path
from collections import Counter

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from strategies.sm3_momentum import SM3Base
from engines.backtest_runner import BacktestRunner

# ================================================================
# CONFIGURAÇÃO DO GRID
# ================================================================

GRID_ENTRADA_VOLTADINHA_WIN = {
    'limiar_assimetria': [1.5, 1.8, 2.0, 2.5, 3.0],
    'stop_financeiro': [80, 120, 150, 200, 250],
    'max_voltadinha_pct': [0.15, 0.25, 0.30, 0.45],
}

GRID_ENTRADA_VOLTADINHA_WDO = {
    'limiar_assimetria': [1.5, 1.8, 2.0, 2.5, 3.0],
    'stop_financeiro': [3.0, 5.0, 7.0, 10.0, 15.0],
    'max_voltadinha_pct': [0.15, 0.25, 0.30, 0.45],
}

GRID_ENTRADA_SUSTO_WIN = {
    'limiar_assimetria': [1.5, 1.8, 2.0, 2.5, 3.0],
    'stop_financeiro': [80, 120, 150, 200, 250],
}

GRID_ENTRADA_SUSTO_WDO = {
    'limiar_assimetria': [1.5, 1.8, 2.0, 2.5, 3.0],
    'stop_financeiro': [3.0, 5.0, 7.0, 10.0, 15.0],
}

GRID_SAIDA = {
    'trailing_trigger_r': [0, 1.0, 1.5, 2.0],
    'time_stop_bars': [6, 8, 10, 15],
}

SM3_INSTANCES = [
    {'id': 'SM3_1_MOMENTUM_VOLTADINHA_WIN', 'name': 'Voltadinha_WIN', 'asset': Asset.WIN, 'entry_type': 'voltadinha', 'lotes_clonados': False, 'grid_key': 'voltadinha_win'},
    {'id': 'SM3_2_MOMENTUM_VOLTADINHA_WDO', 'name': 'Voltadinha_WDO', 'asset': Asset.WDO, 'entry_type': 'voltadinha', 'lotes_clonados': False, 'grid_key': 'voltadinha_wdo'},
    {'id': 'SM3_3_MOMENTUM_SUSTO_WIN', 'name': 'Susto_WIN', 'asset': Asset.WIN, 'entry_type': 'susto', 'lotes_clonados': False, 'grid_key': 'susto_win'},
    {'id': 'SM3_4_MOMENTUM_SUSTO_WDO', 'name': 'Susto_WDO', 'asset': Asset.WDO, 'entry_type': 'susto', 'lotes_clonados': False, 'grid_key': 'susto_wdo'},
    {'id': 'SM3_5_MOMENTUM_CLONADOS_WIN', 'name': 'Clonados_WIN', 'asset': Asset.WIN, 'entry_type': 'susto', 'lotes_clonados': True, 'grid_key': 'susto_win'},
]

GRID_MAP = {
    'voltadinha_win': GRID_ENTRADA_VOLTADINHA_WIN,
    'voltadinha_wdo': GRID_ENTRADA_VOLTADINHA_WDO,
    'susto_win': GRID_ENTRADA_SUSTO_WIN,
    'susto_wdo': GRID_ENTRADA_SUSTO_WDO,
}

DATA_PATHS = {
    Asset.WIN: '/home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet',
    Asset.WDO: '/home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet',
}

OUTPUT_DIR = Path('/home/ubuntu/projeto_trading/framework/calibracao_resultados_6meses')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ================================================================
# WORKER
# ================================================================

_worker_df = None

def _worker_init(parquet_path):
    global _worker_df
    _worker_df = pd.read_parquet(parquet_path)
    _worker_df = _worker_df.sort_values(['date', 'time_start']).reset_index(drop=True)


def _run_single(args):
    global _worker_df
    asset_str, instance_cfg, param_overrides = args
    
    try:
        asset = Asset.WIN if asset_str == 'WIN' else Asset.WDO
        
        config = {
            'id': instance_cfg['id'],
            'asset': asset,
            'lot_size': 1,
            'max_daily_trades': 3 if not instance_cfg['lotes_clonados'] else 2,
            'time_stop_bars': param_overrides.get('time_stop_bars', 10),
            'allowed_directions': [1, -1],
            'description': f"Calibração {instance_cfg['id']}",
            'params': {
                'entry_type': instance_cfg['entry_type'],
                'lotes_clonados': instance_cfg['lotes_clonados'],
                'limiar_assimetria': param_overrides.get('limiar_assimetria'),
                'stop_financeiro': param_overrides.get('stop_financeiro'),
                'trailing_trigger_r': param_overrides.get('trailing_trigger_r', 0),
            },
        }
        if 'max_voltadinha_pct' in param_overrides:
            config['params']['max_voltadinha_pct'] = param_overrides['max_voltadinha_pct']
        
        config['params'] = {k: v for k, v in config['params'].items() if v is not None}
        
        strategy = SM3Base(config)
        runner_config = {
            'parquet_path': '/dev/null',
            'asset': asset,
            'strategies': [strategy],
            'verbose': False,
        }
        runner = BacktestRunner(runner_config)
        runner.data_engine.df = _worker_df
        
        results = runner.run()
        return {
            'params': param_overrides,
            'pf': results.get('profit_factor', 0),
            'trades': results.get('total_trades', 0),
            'wr': results.get('win_rate', 0),
            'pnl': results.get('equity_final', 0),
            'avg_win': results.get('avg_win', 0),
            'avg_loss': results.get('avg_loss', 0),
            'max_dd': results.get('max_drawdown', 0),
        }
    except Exception as e:
        return {'params': param_overrides, 'error': str(e)}


def generate_grid(grid_dict):
    keys = list(grid_dict.keys())
    values = [grid_dict[k] for k in keys]
    return [dict(zip(keys, combo)) for combo in product(*values)]

def apply_gate(result):
    if result is None or 'error' in result: return 'ERROR'
    pf, wr, trades = result['pf'], result['wr'], result['trades']
    if trades < 15: return 'REPROVADA_POUCOS_TRADES'
    if wr < 0.30: return 'REPROVADA_WR'
    if pf >= 1.40: return 'PRIORIDADE_ALTA'
    if pf >= 1.30: return 'PRIORIDADE_NORMAL'
    return 'REPROVADA_PF'

def find_plateau(results_sorted, param_name):
    top10 = [r for r in results_sorted[:10] if r and 'error' not in r]
    if not top10: return None, 0
    values = [r['params'].get(param_name) for r in top10 if param_name in r['params']]
    if not values: return None, 0
    counter = Counter(values)
    val, cnt = counter.most_common(1)[0]
    return val, cnt / len(values)


def calibrate_instance(instance_cfg):
    asset = instance_cfg['asset']
    data_path = DATA_PATHS[asset]
    instance_id = instance_cfg['id']
    asset_str = asset.value
    
    print(f"\n{'='*70}")
    print(f"CALIBRANDO: {instance_id} — {instance_cfg['name']}")
    print(f"{'='*70}", flush=True)
    
    grid_entrada = GRID_MAP[instance_cfg['grid_key']]
    
    entry_combos = generate_grid(grid_entrada)
    print(f"\n[ETAPA 1] ENTRADA ({len(entry_combos)} combinações)...", flush=True)
    
    args_list = [(asset_str, instance_cfg, {**ep, 'trailing_trigger_r': 0, 'time_stop_bars': 10}) 
                 for ep in entry_combos]
    
    t0 = time_module.time()
    with Pool(processes=2, initializer=_worker_init, initargs=(data_path,)) as pool:
        entry_results = pool.map(_run_single, args_list)
    t1 = time_module.time()
    
    valid_entry = [r for r in entry_results if r and 'error' not in r and r['trades'] > 0]
    valid_entry.sort(key=lambda x: x['pf'], reverse=True)
    print(f"  Tempo: {t1-t0:.0f}s | Válidos: {len(valid_entry)}/{len(entry_combos)}", flush=True)
    
    if not valid_entry:
        return {'instance_id': instance_id, 'instance_name': instance_cfg['name'],
                'gate_status': 'ERROR', 'error': 'Nenhum resultado válido'}
    
    best_entry = valid_entry[0]
    best_entry_params = {k: best_entry['params'][k] for k in grid_entrada.keys()}
    print(f"  Melhor: PF={best_entry['pf']:.2f}, Trades={best_entry['trades']}, WR={best_entry['wr']:.1%}", flush=True)
    
    plateaus_entry = {}
    for pn in grid_entrada.keys():
        val, conc = find_plateau(valid_entry, pn)
        plateaus_entry[pn] = {'value': val, 'concentration': float(conc)}
    
    # ETAPA 2
    exit_combos = generate_grid(GRID_SAIDA)
    print(f"\n[ETAPA 2] SAÍDA ({len(exit_combos)} combinações)...", flush=True)
    
    args_list = [(asset_str, instance_cfg, {**best_entry_params, **ep}) for ep in exit_combos]
    
    t0 = time_module.time()
    with Pool(processes=2, initializer=_worker_init, initargs=(data_path,)) as pool:
        exit_results = pool.map(_run_single, args_list)
    t1 = time_module.time()
    
    valid_exit = [r for r in exit_results if r and 'error' not in r and r['trades'] > 0]
    valid_exit.sort(key=lambda x: x['pf'], reverse=True)
    print(f"  Tempo: {t1-t0:.0f}s | Válidos: {len(valid_exit)}/{len(exit_combos)}", flush=True)
    
    if not valid_exit:
        best_final = best_entry
        best_exit_params = {'trailing_trigger_r': 0, 'time_stop_bars': 10}
    else:
        best_final = valid_exit[0]
        best_exit_params = {k: best_final['params'][k] for k in GRID_SAIDA.keys()}
    
    final_params = {**best_entry_params, **best_exit_params}
    gate_status = apply_gate(best_final)
    
    print(f"\n  === RESULTADO: {gate_status} ===")
    print(f"  PF={best_final['pf']:.2f} | Trades={best_final['trades']} | WR={best_final['wr']:.1%}", flush=True)
    
    output = {
        'instance_id': instance_id, 'instance_name': instance_cfg['name'],
        'asset': asset_str, 'entry_type': instance_cfg['entry_type'],
        'lotes_clonados': instance_cfg['lotes_clonados'],
        'gate_status': gate_status, 'final_params': final_params,
        'final_metrics': {'pf': best_final['pf'], 'trades': best_final['trades'],
                          'wr': best_final['wr'], 'pnl': best_final['pnl'],
                          'avg_win': best_final['avg_win'], 'avg_loss': best_final['avg_loss'],
                          'max_dd': best_final['max_dd']},
        'plateaus_entry': plateaus_entry,
        'plateaus_exit': {pn: {'value': find_plateau(valid_exit if valid_exit else [best_entry], pn)[0],
                               'concentration': float(find_plateau(valid_exit if valid_exit else [best_entry], pn)[1])}
                          for pn in GRID_SAIDA.keys()},
        'entry_top5': [{'params': r['params'], 'pf': r['pf'], 'trades': r['trades'], 'wr': r['wr']} for r in valid_entry[:5]],
        'exit_top5': [{'params': r['params'], 'pf': r['pf'], 'trades': r['trades'], 'wr': r['wr']} for r in (valid_exit[:5] if valid_exit else [best_entry])],
        'grid_stats': {
            'entry_combos_total': len(entry_combos), 'entry_combos_valid': len(valid_entry),
            'entry_pf_above_130': len([r for r in valid_entry if r['pf'] >= 1.30]),
            'entry_pf_above_140': len([r for r in valid_entry if r['pf'] >= 1.40]),
            'exit_combos_total': len(exit_combos), 'exit_combos_valid': len(valid_exit),
            'exit_pf_above_130': len([r for r in valid_exit if r['pf'] >= 1.30]),
            'exit_pf_above_140': len([r for r in valid_exit if r['pf'] >= 1.40]),
        },
    }
    
    output_file = OUTPUT_DIR / f"CALIBRACAO_{instance_id}.json"
    with open(output_file, 'w') as f:
        json.dump(output, f, indent=2, default=str)
    print(f"  Salvo: {output_file}", flush=True)
    return output


if __name__ == '__main__':
    print("=" * 70)
    print("CALIBRAÇÃO SM3 — MOMENTUM — 6 MESES REPRESENTATIVOS")
    print("=" * 70, flush=True)
    
    for key, grid in GRID_MAP.items():
        print(f"  Grid {key}: {len(generate_grid(grid))} combinações")
    print(f"  Grid saída: {len(generate_grid(GRID_SAIDA))}")
    print(f"  Instâncias: {len(SM3_INSTANCES)} | Workers: 2\n", flush=True)
    
    all_results = []
    total_start = time_module.time()
    
    for instance in SM3_INSTANCES:
        result = calibrate_instance(instance)
        all_results.append(result)
    
    total_elapsed = time_module.time() - total_start
    
    print(f"\n{'='*70}")
    print(f"RESUMO SM3 — Tempo total: {total_elapsed/60:.1f} min")
    print(f"{'='*70}")
    print(f"{'Instância':<40} {'Status':<22} {'PF':>6} {'Trades':>7} {'WR':>6}")
    print("-" * 85)
    for r in all_results:
        if 'error' in r:
            print(f"{r.get('instance_id','?'):<40} {'ERRO':<22}")
            continue
        m = r['final_metrics']
        print(f"{r['instance_id']:<40} {r['gate_status']:<22} {m['pf']:>6.2f} {m['trades']:>7} {m['wr']:>5.1%}")
    
    with open(OUTPUT_DIR / "RESUMO_SM3_CALIBRACAO_6MESES.json", 'w') as f:
        json.dump(all_results, f, indent=2, default=str)
    print("\nCALIBRAÇÃO SM3 CONCLUÍDA!", flush=True)
