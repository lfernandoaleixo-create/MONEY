"""
Calibração SM1 — Dataset de 6 Meses Representativos (OTIMIZADO)
================================================================
Conforme Documento de Métrica Master v2.0:
- Dataset: 6 meses representativos (14k barras)
- Grid: Entrada (body_ratio, range_mult, min_range, zona_tol) + Saída (trailing, time_stop)
- Gate: PF >= 1.30, WR >= 30%, Trades >= 15
- Prioridade Alta: PF >= 1.40
- Método: 2 etapas — primeiro acha melhor entrada, depois calibra saída

OTIMIZAÇÃO: DataFrame precarregado no worker via initializer (evita read_parquet por backtest)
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
from strategies.sm1_a_classica import SM1Base
from engines.backtest_runner import BacktestRunner

# ================================================================
# CONFIGURAÇÃO DO GRID
# ================================================================

GRID_ENTRADA_WIN = {
    'body_ratio_min': [0.60, 0.70, 0.75, 0.80, 0.85],
    'range_multiplier': [1.00, 1.20, 1.30, 1.50],
    'min_range_forca': [100, 150, 180, 200],
    'zona_tolerancia': [10, 15, 20, 30],
}

GRID_ENTRADA_WDO = {
    'body_ratio_min': [0.60, 0.70, 0.75, 0.80, 0.85],
    'range_multiplier': [1.00, 1.20, 1.30, 1.50],
    'min_range_forca': [5.0, 7.0, 8.0, 10.0],
    'zona_tolerancia': [1.0, 1.5, 2.0, 3.0],
}

GRID_SAIDA = {
    'trailing_trigger_r': [0, 1.0, 1.5, 2.0],
    'time_stop_bars': [10, 15, 20, 30],
}

SM1_INSTANCES = [
    {'id': 'SM1_1_CLASSICA_TREND_WIN', 'name': 'Classica_Trend_WIN', 'asset': Asset.WIN, 'regime_type': 'trend', 'emendada': False},
    {'id': 'SM1_2_CLASSICA_TREND_WDO', 'name': 'Classica_Trend_WDO', 'asset': Asset.WDO, 'regime_type': 'trend', 'emendada': False},
    {'id': 'SM1_3_CLASSICA_CONSOL_WIN', 'name': 'Classica_Range_WIN', 'asset': Asset.WIN, 'regime_type': 'consolidation', 'emendada': False},
    {'id': 'SM1_4_CLASSICA_CONSOL_WDO', 'name': 'Classica_Range_WDO', 'asset': Asset.WDO, 'regime_type': 'consolidation', 'emendada': False},
    {'id': 'SM1_9_CLASSICA_EMENDADA_WIN', 'name': 'Classica_Emendada_WIN', 'asset': Asset.WIN, 'regime_type': 'trend', 'emendada': True},
    {'id': 'SM1_10_CLASSICA_EMENDADA_WDO', 'name': 'Classica_Emendada_WDO', 'asset': Asset.WDO, 'regime_type': 'trend', 'emendada': True},
]

DATA_PATHS = {
    Asset.WIN: '/home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet',
    Asset.WDO: '/home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet',
}

OUTPUT_DIR = Path('/home/ubuntu/projeto_trading/framework/calibracao_resultados_6meses')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ================================================================
# WORKER COM DATAFRAME PRECARREGADO
# ================================================================

_worker_df = None  # Global no worker

def _worker_init(parquet_path):
    """Initializer do Pool: carrega o DataFrame uma vez por worker."""
    global _worker_df
    _worker_df = pd.read_parquet(parquet_path)
    _worker_df = _worker_df.sort_values(['date', 'time_start']).reset_index(drop=True)


def _run_single(args):
    """Roda um backtest individual usando o DataFrame precarregado."""
    global _worker_df
    asset_str, instance_cfg, param_overrides = args
    
    try:
        asset = Asset.WIN if asset_str == 'WIN' else Asset.WDO
        
        config = {
            'id': instance_cfg['id'],
            'asset': asset,
            'lot_size': 1,
            'max_daily_trades': 3 if instance_cfg['emendada'] else 2,
            'time_stop_bars': param_overrides.get('time_stop_bars', 20),
            'allowed_directions': [1, -1],
            'description': f"Calibração {instance_cfg['id']}",
            'params': {
                'regime_type': instance_cfg['regime_type'],
                'gate_macro': False,
                'gate_fluxo': False,
                'emendada': instance_cfg['emendada'],
                'body_ratio_min': param_overrides.get('body_ratio_min'),
                'range_multiplier': param_overrides.get('range_multiplier'),
                'min_range_forca': param_overrides.get('min_range_forca'),
                'zona_tolerancia': param_overrides.get('zona_tolerancia'),
                'trailing_trigger_r': param_overrides.get('trailing_trigger_r', 0),
            },
        }
        
        config['params'] = {k: v for k, v in config['params'].items() if v is not None}
        
        strategy = SM1Base(config)
        
        # Usar um parquet_path dummy — vamos monkey-patch o df
        runner_config = {
            'parquet_path': '/dev/null',
            'asset': asset,
            'strategies': [strategy],
            'verbose': False,
        }
        runner = BacktestRunner(runner_config)
        
        # Monkey-patch: usar o DataFrame precarregado (sem copy — DataEngine só itera)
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


# ================================================================
# FUNÇÕES AUXILIARES
# ================================================================

def generate_grid(grid_dict):
    keys = list(grid_dict.keys())
    values = [grid_dict[k] for k in keys]
    return [dict(zip(keys, combo)) for combo in product(*values)]


def apply_gate(result):
    if result is None or 'error' in result:
        return 'ERROR'
    pf, wr, trades = result['pf'], result['wr'], result['trades']
    if trades < 15:
        return 'REPROVADA_POUCOS_TRADES'
    if wr < 0.30:
        return 'REPROVADA_WR'
    if pf >= 1.40:
        return 'PRIORIDADE_ALTA'
    if pf >= 1.30:
        return 'PRIORIDADE_NORMAL'
    return 'REPROVADA_PF'


def find_plateau(results_sorted, param_name):
    top10 = [r for r in results_sorted[:10] if r is not None and 'error' not in r]
    if not top10:
        return None, 0
    values = [r['params'].get(param_name) for r in top10 if param_name in r['params']]
    if not values:
        return None, 0
    counter = Counter(values)
    most_common_val, most_common_count = counter.most_common(1)[0]
    return most_common_val, most_common_count / len(values)


# ================================================================
# CALIBRAÇÃO EM 2 ETAPAS
# ================================================================

def calibrate_instance(instance_cfg):
    asset = instance_cfg['asset']
    data_path = DATA_PATHS[asset]
    instance_id = instance_cfg['id']
    instance_name = instance_cfg['name']
    asset_str = asset.value
    
    print(f"\n{'='*70}")
    print(f"CALIBRANDO: {instance_id} — {instance_name}")
    print(f"{'='*70}", flush=True)
    
    grid_entrada = GRID_ENTRADA_WIN if asset == Asset.WIN else GRID_ENTRADA_WDO
    
    # ETAPA 1: ENTRADA
    entry_combos = generate_grid(grid_entrada)
    print(f"\n[ETAPA 1] Calibrando ENTRADA ({len(entry_combos)} combinações)...", flush=True)
    
    args_list = [(asset_str, instance_cfg, {**ep, 'trailing_trigger_r': 0, 'time_stop_bars': 20}) 
                 for ep in entry_combos]
    
    t0 = time_module.time()
    with Pool(processes=2, initializer=_worker_init, initargs=(data_path,)) as pool:
        entry_results = pool.map(_run_single, args_list)
    t1 = time_module.time()
    
    valid_entry = [r for r in entry_results if r and 'error' not in r and r['trades'] > 0]
    valid_entry.sort(key=lambda x: x['pf'], reverse=True)
    
    print(f"  Tempo: {t1-t0:.0f}s | Válidos: {len(valid_entry)}/{len(entry_combos)}", flush=True)
    
    if not valid_entry:
        print(f"  ERRO: Nenhum resultado válido!")
        return {'instance_id': instance_id, 'instance_name': instance_name, 
                'gate_status': 'ERROR', 'error': 'Nenhum resultado válido'}
    
    best_entry = valid_entry[0]
    best_entry_params = {k: best_entry['params'][k] for k in grid_entrada.keys()}
    
    print(f"  Melhor entrada: PF={best_entry['pf']:.2f}, Trades={best_entry['trades']}, WR={best_entry['wr']:.1%}")
    print(f"  Params: {best_entry_params}", flush=True)
    
    plateaus_entry = {}
    for pn in grid_entrada.keys():
        val, conc = find_plateau(valid_entry, pn)
        plateaus_entry[pn] = {'value': val, 'concentration': float(conc)}
        if conc >= 0.6:
            print(f"  PLATÔ: {pn} = {val} (concentração {conc:.0%})")
    
    # ETAPA 2: SAÍDA
    exit_combos = generate_grid(GRID_SAIDA)
    print(f"\n[ETAPA 2] Calibrando SAÍDA ({len(exit_combos)} combinações)...", flush=True)
    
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
        best_exit_params = {'trailing_trigger_r': 0, 'time_stop_bars': 20}
    else:
        best_final = valid_exit[0]
        best_exit_params = {k: best_final['params'][k] for k in GRID_SAIDA.keys()}
    
    print(f"  Melhor saída: PF={best_final['pf']:.2f}, Trades={best_final['trades']}, WR={best_final['wr']:.1%}")
    print(f"  Params: {best_exit_params}", flush=True)
    
    plateaus_exit = {}
    for pn in GRID_SAIDA.keys():
        val, conc = find_plateau(valid_exit if valid_exit else [best_entry], pn)
        plateaus_exit[pn] = {'value': val, 'concentration': float(conc)}
        if conc >= 0.6:
            print(f"  PLATÔ: {pn} = {val} (concentração {conc:.0%})")
    
    # RESULTADO FINAL
    final_params = {**best_entry_params, **best_exit_params}
    gate_status = apply_gate(best_final)
    
    print(f"\n  === RESULTADO FINAL ===")
    print(f"  Status: {gate_status}")
    print(f"  PF={best_final['pf']:.2f} | Trades={best_final['trades']} | WR={best_final['wr']:.1%} | PnL={best_final['pnl']:.0f}")
    print(f"  Params finais: {final_params}", flush=True)
    
    output = {
        'instance_id': instance_id,
        'instance_name': instance_name,
        'asset': asset_str,
        'regime': instance_cfg['regime_type'],
        'gate_status': gate_status,
        'final_params': final_params,
        'final_metrics': {
            'pf': best_final['pf'],
            'trades': best_final['trades'],
            'wr': best_final['wr'],
            'pnl': best_final['pnl'],
            'avg_win': best_final['avg_win'],
            'avg_loss': best_final['avg_loss'],
            'max_dd': best_final['max_dd'],
        },
        'plateaus_entry': plateaus_entry,
        'plateaus_exit': plateaus_exit,
        'entry_top5': [{'params': r['params'], 'pf': r['pf'], 'trades': r['trades'], 'wr': r['wr']} 
                       for r in valid_entry[:5]],
        'exit_top5': [{'params': r['params'], 'pf': r['pf'], 'trades': r['trades'], 'wr': r['wr']} 
                      for r in (valid_exit[:5] if valid_exit else [best_entry])],
        'grid_stats': {
            'entry_combos_total': len(entry_combos),
            'entry_combos_valid': len(valid_entry),
            'entry_pf_above_130': len([r for r in valid_entry if r['pf'] >= 1.30]),
            'entry_pf_above_140': len([r for r in valid_entry if r['pf'] >= 1.40]),
            'exit_combos_total': len(exit_combos),
            'exit_combos_valid': len(valid_exit),
            'exit_pf_above_130': len([r for r in valid_exit if r['pf'] >= 1.30]),
            'exit_pf_above_140': len([r for r in valid_exit if r['pf'] >= 1.40]),
        },
    }
    
    output_file = OUTPUT_DIR / f"CALIBRACAO_{instance_id}.json"
    with open(output_file, 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"  Salvo em: {output_file}", flush=True)
    return output


# ================================================================
# MAIN
# ================================================================

if __name__ == '__main__':
    print("=" * 70)
    print("CALIBRAÇÃO SM1 — DATASET 6 MESES REPRESENTATIVOS")
    print("Conforme Documento de Métrica Master v2.0")
    print("=" * 70)
    
    print(f"Grid de entrada WIN: {len(generate_grid(GRID_ENTRADA_WIN))} combinações")
    print(f"Grid de entrada WDO: {len(generate_grid(GRID_ENTRADA_WDO))} combinações")
    print(f"Grid de saída: {len(generate_grid(GRID_SAIDA))} combinações")
    print(f"Instâncias: {len(SM1_INSTANCES)}")
    print(f"Workers: 2")
    print(flush=True)
    
    all_results = []
    total_start = time_module.time()
    
    for instance in SM1_INSTANCES:
        result = calibrate_instance(instance)
        all_results.append(result)
    
    total_elapsed = time_module.time() - total_start
    
    print("\n" + "=" * 70)
    print("RESUMO FINAL — SM1 CALIBRAÇÃO COMPLETA (6 MESES)")
    print("=" * 70)
    print(f"Tempo total: {total_elapsed/60:.1f} min")
    print()
    print(f"{'Instância':<35} {'Status':<22} {'PF':>6} {'Trades':>7} {'WR':>6} {'PnL':>8}")
    print("-" * 90)
    
    for r in all_results:
        if r is None or 'error' in r:
            print(f"{'???':<35} {'ERRO':<22}")
            continue
        m = r['final_metrics']
        print(f"{r['instance_id']:<35} {r['gate_status']:<22} "
              f"{m['pf']:>6.2f} "
              f"{m['trades']:>7} "
              f"{m['wr']:>5.1%} "
              f"{m['pnl']:>8.0f}")
    
    summary_file = OUTPUT_DIR / "RESUMO_SM1_CALIBRACAO_6MESES.json"
    with open(summary_file, 'w') as f:
        json.dump(all_results, f, indent=2, default=str)
    
    print(f"\nResumo salvo em: {summary_file}")
    print("CALIBRAÇÃO SM1 CONCLUÍDA!", flush=True)
