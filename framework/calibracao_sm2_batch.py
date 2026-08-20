"""
Calibração Batch — SM2 Trade da Bunda (4 instâncias ativas)
Período IS: Jul/2023 a Dez/2024

SM2.5 e SM2.6 (gate_macro=True) são SKIPPED pois dependem de dados macro (EWZ/DXY).
"""
import sys
import os
import json
import time
from itertools import product
from multiprocessing import Pool, cpu_count
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
from core.models import Asset
from strategies.sm2_trade_da_bunda import SM2Base
from engines.backtest_runner import BacktestRunner

# ================================================================
# CONFIGURAÇÃO
# ================================================================
RESULTS_DIR = os.path.join(os.path.dirname(__file__), 'calibracao_resultados')
os.makedirs(RESULTS_DIR, exist_ok=True)
LOG_FILE = os.path.join(RESULTS_DIR, 'sm2_batch_log.txt')

# Parâmetros calibráveis SM2 (conforme DESIGN_CALIBRACAO_PASSO9.md)
PARAM_GRID = {
    'min_payoff': [0.8, 1.0, 1.2, 1.5],           # 4 steps
    'max_candles_bandeira': [3, 4, 5, 6],           # 4 steps
    'max_depth_pct': [0.40, 0.45, 0.50, 0.55, 0.60],  # 5 steps
}

# Parâmetro adicional por ativo: min_range_forca
PARAM_GRID_WIN = {
    'min_range_forca': [100, 130, 150, 180, 200],   # 5 steps
}
PARAM_GRID_WDO = {
    'min_range_forca': [5.0, 6.0, 7.0, 8.0, 10.0], # 5 steps
}

# Total: 4 × 4 × 5 × 5 = 400 combinações por instância

# Instâncias a calibrar (SM2.5 e SM2.6 skipped por gate_macro)
INSTANCES_CONFIG = [
    {
        'id': 'SM2_1_TDB_TREND_WIN',
        'asset': Asset.WIN,
        'regime_type': 'trend',
        'description': 'SM2.1 — Trade da Bunda Tendência (WIN)',
    },
    {
        'id': 'SM2_2_TDB_TREND_WDO',
        'asset': Asset.WDO,
        'regime_type': 'trend',
        'description': 'SM2.2 — Trade da Bunda Tendência (WDO)',
    },
    {
        'id': 'SM2_3_TDB_CONSOL_WIN',
        'asset': Asset.WIN,
        'regime_type': 'consolidation',
        'description': 'SM2.3 — Trade da Bunda Consolidação (WIN)',
    },
    {
        'id': 'SM2_4_TDB_CONSOL_WDO',
        'asset': Asset.WDO,
        'regime_type': 'consolidation',
        'description': 'SM2.4 — Trade da Bunda Consolidação (WDO)',
    },
]

# Gates de qualidade
GATE_PF_MIN = 1.30
GATE_TRADES_MIN = 30
GATE_WR_MIN = 0.25

# ================================================================
# HELPERS
# ================================================================
def log(msg):
    with open(LOG_FILE, 'a') as f:
        f.write(msg + '\n')
    print(msg)


def load_is_data():
    """Carrega e concatena dados IS (Jul/2023 a Dez/2024) para WIN e WDO."""
    dados_dir = os.path.join(os.path.dirname(__file__), '..', 'dados', 'm5')
    
    # WIN
    win_2023 = pd.read_parquet(os.path.join(dados_dir, 'WIN_2023_M5.parquet'))
    win_2024 = pd.read_parquet(os.path.join(dados_dir, 'WIN_2024_M5.parquet'))
    win_is = pd.concat([win_2023, win_2024], ignore_index=True)
    win_is.to_parquet('/tmp/IS_WIN_concat.parquet')
    log(f"  Preparando IS WIN...")
    log(f"    → {len(win_is)} barras salvas em /tmp/IS_WIN_concat.parquet")
    
    # WDO
    wdo_2023 = pd.read_parquet(os.path.join(dados_dir, 'WDO_2023_M5.parquet'))
    wdo_2024 = pd.read_parquet(os.path.join(dados_dir, 'WDO_2024_M5.parquet'))
    wdo_is = pd.concat([wdo_2023, wdo_2024], ignore_index=True)
    wdo_is.to_parquet('/tmp/IS_WDO_concat.parquet')
    log(f"  Preparando IS WDO...")
    log(f"    → {len(wdo_is)} barras salvas em /tmp/IS_WDO_concat.parquet")
    
    return {Asset.WIN: '/tmp/IS_WIN_concat.parquet', Asset.WDO: '/tmp/IS_WDO_concat.parquet'}


def run_single_backtest(args):
    """Roda um backtest com parâmetros específicos."""
    instance_config, params, data_path = args
    
    config = {
        'id': instance_config['id'],
        'asset': instance_config['asset'],
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': instance_config['description'],
        'params': {
            'regime_type': instance_config['regime_type'],
            'gate_macro': False,
            **params,
        },
    }
    
    strategy = SM2Base(config)
    runner = BacktestRunner({
        'parquet_path': data_path,
        'asset': instance_config['asset'],
        'strategies': [strategy],
    })
    results = runner.run()
    
    if results:
        return {
            'params': params,
            'pf': results.get('profit_factor', 0),
            'trades': results.get('total_trades', 0),
            'wr': results.get('win_rate', 0),
            'net_pnl': results.get('equity_final', 0),
            'max_dd': results.get('max_drawdown', 0),
        }
    return {
        'params': params,
        'pf': 0,
        'trades': 0,
        'wr': 0,
        'net_pnl': 0,
        'max_dd': 0,
    }


def generate_grid(asset):
    """Gera todas as combinações do grid para um ativo."""
    range_grid = PARAM_GRID_WIN if asset == Asset.WIN else PARAM_GRID_WDO
    
    keys = list(PARAM_GRID.keys()) + list(range_grid.keys())
    values = list(PARAM_GRID.values()) + list(range_grid.values())
    
    combinations = []
    for combo in product(*values):
        params = dict(zip(keys, combo))
        combinations.append(params)
    
    return combinations


def analyze_results(results, instance_id):
    """Analisa os resultados do grid search e retorna o diagnóstico."""
    # Filtrar resultados com trades > 0
    valid = [r for r in results if r['trades'] > 0]
    
    if not valid:
        return {
            'status': 'REPROVADA_IS',
            'reason': 'Zero trades em todas as combinações',
            'calibrated_pf': 0,
            'calibrated_trades': 0,
            'calibrated_win_rate': 0,
            'calibrated_net_pnl': 0,
            'calibrated_params': {},
            'grid_density_pct': 0,
            'top10': [],
        }
    
    # Ordenar por PF
    valid.sort(key=lambda x: x['pf'], reverse=True)
    
    # Top 10
    top10 = valid[:10]
    
    # Densidade: % com PF > 1.0
    pf_above_1 = [r for r in valid if r['pf'] > 1.0]
    density = len(pf_above_1) / len(results) if results else 0
    
    # Melhor resultado que passa nos gates
    best = None
    for r in valid:
        if r['pf'] >= GATE_PF_MIN and r['trades'] >= GATE_TRADES_MIN and r['wr'] >= GATE_WR_MIN:
            best = r
            break
    
    if best:
        status = 'APROVADA_IS'
        calibrated = best
    elif top10[0]['pf'] >= GATE_PF_MIN and top10[0]['trades'] < GATE_TRADES_MIN:
        status = 'CONDICIONAL_IS'
        calibrated = top10[0]
    else:
        status = 'REPROVADA_IS'
        calibrated = top10[0]
    
    return {
        'status': status,
        'calibrated_pf': calibrated['pf'],
        'calibrated_trades': calibrated['trades'],
        'calibrated_win_rate': calibrated['wr'],
        'calibrated_net_pnl': calibrated['net_pnl'],
        'calibrated_params': calibrated['params'],
        'grid_density_pct': density,
        'top10': top10,
    }


def calibrate_instance(instance_config, data_paths):
    """Calibra uma instância completa."""
    asset = instance_config['asset']
    data_path = data_paths[asset]
    instance_id = instance_config['id']
    
    log(f"=" * 70)
    log(f"  CALIBRANDO: {instance_id}")
    log(f"  Asset: {asset.name} | Regime: {instance_config['regime_type']}")
    log(f"=" * 70)
    
    # Baseline
    log(f"  [1/5] Rodando baseline (parâmetros default)...")
    baseline_params = {
        'min_payoff': 1.0,
        'max_candles_bandeira': 4,
        'max_depth_pct': 0.50,
        'min_range_forca': 150 if asset == Asset.WIN else 7.0,
    }
    baseline_result = run_single_backtest((instance_config, baseline_params, data_path))
    log(f"        PF={baseline_result['pf']:.2f} | Trades={baseline_result['trades']} | PnL=R$ {baseline_result['net_pnl']:.2f}")
    
    # Grid Search
    grid = generate_grid(asset)
    log(f"  [2/5] Grid Search: {len(grid)} combinações ({len(PARAM_GRID['min_payoff'])} × {len(PARAM_GRID['max_candles_bandeira'])} × {len(PARAM_GRID['max_depth_pct'])} × 5)")
    
    # Preparar argumentos para pool
    args_list = [(instance_config, params, data_path) for params in grid]
    
    # Rodar em paralelo
    n_workers = min(2, cpu_count())
    with Pool(n_workers) as pool:
        results = pool.map(run_single_backtest, args_list)
    
    # Analisar
    log(f"  [3/5] Analisando resultados...")
    analysis = analyze_results(results, instance_id)
    analysis['baseline_pf'] = baseline_result['pf']
    analysis['baseline_trades'] = baseline_result['trades']
    analysis['instance_id'] = instance_id
    
    # Verificar gates
    log(f"  [4/5] Verificando gates de qualidade...")
    log(f"        ✓ PF: {analysis['calibrated_pf']:.2f} (gate: ≥{GATE_PF_MIN})")
    log(f"        {'✓' if analysis['calibrated_trades'] >= GATE_TRADES_MIN else '✗'} Trades ≥ {GATE_TRADES_MIN}: {analysis['calibrated_trades']}")
    log(f"        {'✓' if analysis['calibrated_win_rate'] >= GATE_WR_MIN else '✗'} WR {'≥' if analysis['calibrated_win_rate'] >= GATE_WR_MIN else '<'} 25%: {analysis['calibrated_win_rate']*100:.1f}%")
    
    # Contar critérios passados
    criteria_passed = sum([
        analysis['calibrated_pf'] >= GATE_PF_MIN,
        analysis['calibrated_trades'] >= GATE_TRADES_MIN,
        analysis['calibrated_win_rate'] >= GATE_WR_MIN,
    ])
    log(f"  → RESULTADO: {analysis['status']} ({criteria_passed}/3 critérios)")
    
    # Salvar JSON detalhado
    json_path = os.path.join(RESULTS_DIR, f"{instance_id}_calibracao_detalhado.json")
    with open(json_path, 'w') as f:
        json.dump(analysis, f, indent=2, default=str)
    log(f"  [5/5] Resultado salvo em: {json_path}")
    
    return analysis


# ================================================================
# MAIN
# ================================================================
if __name__ == '__main__':
    start_time = time.time()
    
    log(f"=" * 70)
    log(f"  CALIBRAÇÃO BATCH — SM2 Trade da Bunda (4 instâncias)")
    log(f"  Período IS: Jul/2023 a Dez/2024")
    log(f"  Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"=" * 70)
    
    # Carregar dados
    data_paths = load_is_data()
    
    # Calibrar cada instância
    all_results = []
    for inst_config in INSTANCES_CONFIG:
        result = calibrate_instance(inst_config, data_paths)
        all_results.append(result)
    
    # Resumo final
    elapsed = (time.time() - start_time) / 60
    log(f"\n{'=' * 70}")
    log(f"  RESUMO FINAL — SM2 Batch")
    log(f"{'=' * 70}")
    log(f"  Tempo total: {elapsed:.1f} minutos")
    log(f"  {'Instância':<35} {'Status':<15} {'PF':>6} {'Trades':>7} {'WR':>6}")
    log(f"  {'-'*35} {'-'*15} {'-'*6} {'-'*7} {'-'*6}")
    for r in all_results:
        log(f"  {r['instance_id']:<35} {r['status']:<15} {r['calibrated_pf']:>6.2f} {r['calibrated_trades']:>7} {r['calibrated_win_rate']*100:>5.1f}%")
    
    log(f"\n  SM2.5 e SM2.6 (gate_macro=True): SKIPPED — dependem de dados macro (EWZ/DXY)")
    log(f"\n  Fim: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
