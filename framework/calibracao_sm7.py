"""
Calibração SM7 — Momentum Breakout (Grid Search)
=================================================
Fase 1: Parâmetros de entrada (breakout_score, bars_one_side, body_ratio, regime)
Fase 2: Parâmetros de saída (stop_mode, target_rr, trail_mode, trail_trigger)

Gate de Qualidade (IMUTÁVEL):
- PF >= 1.30
- WR >= 30%
- Trades >= 15
- MaxDD <= 30%
"""

import sys
import json
import itertools
import time as time_module
from datetime import datetime
from multiprocessing import Pool, cpu_count
from collections import Counter

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset

# ================================================================
# CONFIGURAÇÃO
# ================================================================

PARQUET_WIN = 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = 'calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

GATE_PF = 1.30
GATE_WR = 0.30
GATE_TRADES = 15
GATE_MAXDD_PCT = 0.30
CAPITAL_BASE = 140000.0

LOG_FILE = '/home/ubuntu/projeto_trading/framework/calibracao_sm7_log.txt'
RESULTS_FILE = '/home/ubuntu/projeto_trading/framework/calibracao_sm7_resultados.json'

# ================================================================
# GRID DE PARÂMETROS
# ================================================================

# Fase 1: Parâmetros de entrada
GRID_ENTRADA = {
    'min_breakout_score': [3, 4, 5, 6],
    'min_bars_one_side': [5, 8, 10, 15],
    'min_consecutive_trend': [2, 3, 4],
    'min_body_ratio': [0.55, 0.65, 0.70, 0.75],
    'regime_target': ['trend_forte', 'range_breakout'],
}

# Fase 2: Parâmetros de saída
GRID_SAIDA = {
    'entry_mode': ['market', 'stop'],
    'stop_mode': ['padrao', 'estrutural', 'half_bar'],
    'target_rr': [1.5, 2.0, 2.5, 3.0],
    'trail_mode': ['bar_by_bar', 'structural', 'progressive'],
    'trail_trigger_mult': [1.0, 1.5, 2.0],
}


# ================================================================
# FUNÇÕES
# ================================================================

def run_bt(params_tuple):
    """Roda um backtest individual."""
    params, asset_str, instance_id = params_tuple
    try:
        asset = Asset.WIN if asset_str == 'WIN' else Asset.WDO
        parquet_path = PARQUET_WIN if asset == Asset.WIN else PARQUET_WDO
        
        config = {
            'id': instance_id,
            'asset': asset,
            'description': f'Cal {instance_id}',
            'params': params,
            'max_daily_trades': 3,
            'time_stop_bars': params.get('time_stop_bars', 15),
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        
        strategy = SM7Base(config)
        runner = BacktestRunner({
            'parquet_path': parquet_path,
            'asset': asset,
            'strategies': [strategy],
        })
        r = runner.run()
        
        return {
            'params': params,
            'asset': asset_str,
            'pf': r['profit_factor'],
            'wr': r['win_rate'],
            'trades': r['total_trades'],
            'eq': r['equity_final'],
            'dd': r['max_drawdown'],
        }
    except Exception as e:
        return {
            'params': params,
            'asset': asset_str,
            'pf': 0, 'wr': 0, 'trades': 0, 'eq': 0, 'dd': 0,
            'error': str(e),
        }


def passes_gate(r):
    return (
        r['pf'] >= GATE_PF and
        r['wr'] >= GATE_WR and
        r['trades'] >= GATE_TRADES and
        abs(r['dd']) / CAPITAL_BASE <= GATE_MAXDD_PCT
    )


def log(msg):
    timestamp = datetime.now().strftime('%H:%M:%S')
    line = f"[{timestamp}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, 'a') as f:
        f.write(line + '\n')


# ================================================================
# CALIBRAÇÃO POR ATIVO
# ================================================================

def calibrar_ativo(asset_str: str) -> dict:
    """Calibra SM7 para um ativo (WIN ou WDO)."""
    
    log(f"\n{'='*60}")
    log(f"SM7 CALIBRAÇÃO — {asset_str}")
    log(f"{'='*60}")
    
    # === FASE 1: Entrada ===
    keys = list(GRID_ENTRADA.keys())
    combos = list(itertools.product(*GRID_ENTRADA.values()))
    log(f"Fase 1: {len(combos)} combinações")
    
    tasks = []
    for i, c in enumerate(combos):
        params = dict(zip(keys, c))
        # Fixar saída conservadora
        params.update({
            'entry_mode': 'market',
            'stop_mode': 'estrutural',
            'target_rr': 2.0,
            'trail_mode': 'bar_by_bar',
            'trail_trigger_mult': 1.0,
            'min_range_bars': 20,
            'time_stop_bars': 15,
        })
        tasks.append((params, asset_str, f'SM7_{asset_str}_F1_{i:04d}'))
    
    n_workers = max(1, cpu_count() - 1)
    t0 = time_module.time()
    
    with Pool(n_workers) as pool:
        results_f1 = pool.map(run_bt, tasks)
    
    elapsed = time_module.time() - t0
    log(f"Fase 1 concluída em {elapsed:.0f}s")
    
    valid = [r for r in results_f1 if r['trades'] > 0 and 'error' not in r]
    passed = sorted([r for r in valid if passes_gate(r)], key=lambda x: x['pf'], reverse=True)
    
    log(f"Válidos: {len(valid)}/{len(results_f1)}, Gate: {len(passed)}")
    
    # Top 5
    for i, r in enumerate(passed[:5]):
        log(f"  #{i+1} PF={r['pf']:.2f} WR={r['wr']*100:.1f}% T={r['trades']} Eq=R${r['eq']:.0f} regime={r['params']['regime_target']}")
    
    # Determinar melhor entrada
    if passed:
        top5 = [r['params'] for r in passed[:5]]
        best_entrada = {}
        for k in GRID_ENTRADA.keys():
            vals = [p[k] for p in top5]
            best_entrada[k] = Counter(vals).most_common(1)[0][0]
        log(f"Platô entrada: {best_entrada}")
    else:
        # Sem Gate, pegar melhor
        valid_sorted = sorted([r for r in valid if r['trades'] >= 5], key=lambda x: x['pf'], reverse=True)
        if valid_sorted:
            best_entrada = {k: valid_sorted[0]['params'][k] for k in GRID_ENTRADA.keys()}
            log(f"Sem Gate, melhor: PF={valid_sorted[0]['pf']:.2f} T={valid_sorted[0]['trades']}")
        else:
            log(f"NENHUM resultado válido para {asset_str}!")
            return {'status': 'REPROVADO', 'note': 'Nenhum resultado válido'}
    
    # === FASE 2: Saída ===
    keys2 = list(GRID_SAIDA.keys())
    combos2 = list(itertools.product(*GRID_SAIDA.values()))
    log(f"\nFase 2: {len(combos2)} combinações")
    
    tasks2 = []
    for i, c in enumerate(combos2):
        params = best_entrada.copy()
        params.update(dict(zip(keys2, c)))
        params['min_range_bars'] = 20
        params['time_stop_bars'] = 15
        tasks2.append((params, asset_str, f'SM7_{asset_str}_F2_{i:04d}'))
    
    t0 = time_module.time()
    with Pool(n_workers) as pool:
        results_f2 = pool.map(run_bt, tasks2)
    
    elapsed = time_module.time() - t0
    log(f"Fase 2 concluída em {elapsed:.0f}s")
    
    valid2 = [r for r in results_f2 if r['trades'] > 0 and 'error' not in r]
    passed2 = sorted([r for r in valid2 if passes_gate(r)], key=lambda x: x['pf'], reverse=True)
    
    log(f"Válidos: {len(valid2)}/{len(results_f2)}, Gate: {len(passed2)}")
    
    for i, r in enumerate(passed2[:5]):
        log(f"  #{i+1} PF={r['pf']:.2f} WR={r['wr']*100:.1f}% T={r['trades']} Eq=R${r['eq']:.0f} "
            f"entry={r['params']['entry_mode']} stop={r['params']['stop_mode']} "
            f"rr={r['params']['target_rr']} trail={r['params']['trail_mode']}")
    
    # Resultado final
    if passed2:
        top5_s = [r['params'] for r in passed2[:5]]
        saida_plato = {}
        for k in GRID_SAIDA.keys():
            vals = [p[k] for p in top5_s]
            saida_plato[k] = Counter(vals).most_common(1)[0][0]
        
        final_params = best_entrada.copy()
        final_params.update(saida_plato)
        final_params['min_range_bars'] = 20
        final_params['time_stop_bars'] = 15
        
        log(f"\n*** RESULTADO FINAL {asset_str} ***")
        log(f"Params: {final_params}")
        log(f"Best: PF={passed2[0]['pf']:.2f} WR={passed2[0]['wr']*100:.1f}% T={passed2[0]['trades']} Eq=R${passed2[0]['eq']:.0f}")
        
        return {
            'status': 'APROVADO',
            'gate_passed': True,
            'final_params': final_params,
            'best_result': passed2[0],
            'top5_results': passed2[:5],
            'total_tested': len(results_f1) + len(results_f2),
        }
    else:
        valid2_sorted = sorted([r for r in valid2 if r['trades'] >= 5], key=lambda x: x['pf'], reverse=True)
        if valid2_sorted:
            log(f"Sem Gate F2: PF={valid2_sorted[0]['pf']:.2f}")
            return {
                'status': 'REPROVADO',
                'gate_passed': False,
                'best_result': valid2_sorted[0],
                'final_params': valid2_sorted[0]['params'],
                'total_tested': len(results_f1) + len(results_f2),
            }
        else:
            return {'status': 'REPROVADO', 'note': 'Nenhum resultado válido na Fase 2'}


# ================================================================
# MAIN
# ================================================================

def main():
    log(f"\n{'#'*60}")
    log(f"# CALIBRAÇÃO SM7 — MOMENTUM BREAKOUT")
    log(f"# Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"{'#'*60}")
    
    all_results = {}
    
    for asset_str in ['WIN', 'WDO']:
        result = calibrar_ativo(asset_str)
        all_results[asset_str] = result
    
    # Salvar
    with open(RESULTS_FILE, 'w') as f:
        json.dump(all_results, f, indent=2, default=str)
    
    log(f"\nResultados salvos em: {RESULTS_FILE}")
    log(f"Calibração SM7 finalizada: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    return all_results


if __name__ == '__main__':
    main()
