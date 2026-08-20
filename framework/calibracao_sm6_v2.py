"""
Calibração SM6 v2 — Lógica Corrigida
======================================
Grid search para WIN e WDO com a nova implementação.
Usa config correta do BacktestRunner: parquet_path, asset, strategies.
"""

import sys
import json
import itertools
from multiprocessing import Pool, cpu_count
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base
from core.models import Asset

# Grid
GRID = {
    'min_trend_bars': [3, 5, 7],
    'ema20_proximity_atr': [0.8, 1.0, 1.2],
    'pullback_legs_target': [1, 2],
    'min_pullback_bars': [2, 3, 5],
    'profundidade_max_pct': [0.65, 0.80],
    'target_rr': [1.5, 2.0, 2.5],
    'stop_mode': ['pa', 'estrutural'],
    'trail_trigger_mult': [0.8, 1.0],
}

# Gate
GATE_PF = 1.30
GATE_TRADES_MIN = 30

def run_single_backtest(args):
    """Roda um único backtest com parâmetros específicos."""
    params, asset_name = args
    
    try:
        asset = Asset.WIN if asset_name == 'WIN' else Asset.WDO
        
        config = {
            'id': f'SM6_CAL_{asset_name}',
            'asset': asset,
            'description': f'SM6 Calibração {asset_name}',
            'params': {
                'pullback_legs_target': params['pullback_legs_target'],
                'expiracao_barras': 2,
                'profundidade_max_pct': params['profundidade_max_pct'],
                'stop_mode': params['stop_mode'],
                'min_pullback_bars': params['min_pullback_bars'],
                'max_pullback_bars': 25,
                'trail_trigger_mult': params['trail_trigger_mult'],
                'target_rr': params['target_rr'],
                'macro_filter_enabled': True,
                'ema20_proximity_atr': params['ema20_proximity_atr'],
                'min_trend_bars': params['min_trend_bars'],
            },
            'max_daily_trades': 3,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        
        strategy = SM6Base(config)
        
        # Config CORRETA do BacktestRunner
        runner_config = {
            'parquet_path': f'calibracao_dados/{asset_name}_6MESES_REPRESENTATIVOS.parquet',
            'asset': asset,
            'strategies': [strategy],
            'verbose': False,
        }
        
        runner = BacktestRunner(runner_config)
        result = runner.run()
        
        if result and result.get('total_trades', 0) > 0:
            return {
                'params': params,
                'asset': asset_name,
                'pf': result.get('profit_factor', 0),
                'trades': result.get('total_trades', 0),
                'win_rate': result.get('win_rate', 0),
                'net_profit': result.get('equity_final', 0),
                'max_dd': result.get('max_drawdown', 0),
            }
    except Exception as e:
        return {'error': str(e), 'params': params, 'asset': asset_name}
    
    return None

def generate_combinations(asset_name):
    keys = list(GRID.keys())
    values = [GRID[k] for k in keys]
    
    combos = []
    for combo in itertools.product(*values):
        params = dict(zip(keys, combo))
        combos.append((params, asset_name))
    
    return combos

def calibrate_asset(asset_name):
    combos = generate_combinations(asset_name)
    total = len(combos)
    print(f"\n{'='*60}")
    print(f"CALIBRANDO SM6 v2 — {asset_name} ({total} combinações)")
    print(f"{'='*60}")
    
    n_workers = max(1, cpu_count() - 1)
    print(f"Workers: {n_workers}")
    
    results = []
    errors = []
    with Pool(n_workers) as pool:
        for i, result in enumerate(pool.imap_unordered(run_single_backtest, combos)):
            if result is not None:
                if 'error' in result:
                    if len(errors) < 5:
                        errors.append(result)
                else:
                    results.append(result)
            if (i + 1) % 50 == 0:
                print(f"  Progresso: {i+1}/{total} ({len(results)} válidos, {len(errors)} erros)")
    
    print(f"\nTotal resultados válidos: {len(results)}")
    if errors:
        print(f"Primeiros erros: {errors[:3]}")
    
    # Filtrar pelo gate
    approved = [r for r in results if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES_MIN]
    print(f"Aprovados (PF>={GATE_PF}, trades>={GATE_TRADES_MIN}): {len(approved)}")
    
    if approved:
        approved.sort(key=lambda x: x['pf'] * (x['trades'] ** 0.5), reverse=True)
        
        print(f"\nTOP 10 {asset_name}:")
        print(f"{'PF':>6} {'WR%':>5} {'Trades':>6} {'NetP':>10} {'MaxDD':>8} | Params")
        for r in approved[:10]:
            print(f"{r['pf']:6.2f} {r['win_rate']:5.1f} {r['trades']:6d} {r['net_profit']:10.0f} {r['max_dd']:8.0f} | "
                  f"trend={r['params']['min_trend_bars']} prox={r['params']['ema20_proximity_atr']} "
                  f"legs={r['params']['pullback_legs_target']} minpb={r['params']['min_pullback_bars']} "
                  f"depth={r['params']['profundidade_max_pct']} rr={r['params']['target_rr']} "
                  f"stop={r['params']['stop_mode']} trail={r['params']['trail_trigger_mult']}")
    elif results:
        # Mostrar top 10 mesmo sem atingir gate
        results.sort(key=lambda x: x['pf'] * (x['trades'] ** 0.5), reverse=True)
        print(f"\nTOP 10 {asset_name} (abaixo do gate):")
        print(f"{'PF':>6} {'WR%':>5} {'Trades':>6} {'NetP':>10} {'MaxDD':>8}")
        for r in results[:10]:
            print(f"{r['pf']:6.2f} {r['win_rate']:5.1f} {r['trades']:6d} {r['net_profit']:10.0f} {r['max_dd']:8.0f}")
    
    return {
        'asset': asset_name,
        'total_combos': total,
        'valid_results': len(results),
        'approved': len(approved),
        'top_10': approved[:10] if approved else results[:10],
        'all_approved': approved,
        'all_results': sorted(results, key=lambda x: x.get('pf', 0) * (x.get('trades', 0) ** 0.5), reverse=True)[:50],
    }

if __name__ == '__main__':
    start = datetime.now()
    
    # Primeiro testar um único backtest
    print("=== TESTE UNITÁRIO ===")
    test_result = run_single_backtest(({
        'min_trend_bars': 5,
        'ema20_proximity_atr': 1.0,
        'pullback_legs_target': 2,
        'min_pullback_bars': 3,
        'profundidade_max_pct': 0.80,
        'target_rr': 2.0,
        'stop_mode': 'pa',
        'trail_trigger_mult': 1.0,
    }, 'WIN'))
    print(f"Teste unitário: {test_result}")
    
    if test_result and 'error' in test_result:
        print(f"ERRO NO TESTE UNITÁRIO — abortando calibração")
        sys.exit(1)
    
    if test_result is None:
        print("Teste retornou None (0 trades) — verificar se a estratégia gera sinais")
        # Tentar com parâmetros mais relaxados
        test_result2 = run_single_backtest(({
            'min_trend_bars': 3,
            'ema20_proximity_atr': 1.2,
            'pullback_legs_target': 1,
            'min_pullback_bars': 2,
            'profundidade_max_pct': 0.90,
            'target_rr': 1.5,
            'stop_mode': 'pa',
            'trail_trigger_mult': 0.8,
        }, 'WIN'))
        print(f"Teste relaxado: {test_result2}")
        if test_result2 is None:
            print("AINDA 0 trades — problema na integração com o BacktestRunner")
            sys.exit(1)
    
    print("\n=== INICIANDO CALIBRAÇÃO COMPLETA ===")
    
    # WIN
    win_result = calibrate_asset('WIN')
    
    # WDO
    wdo_result = calibrate_asset('WDO')
    
    elapsed = (datetime.now() - start).total_seconds()
    print(f"\n{'='*60}")
    print(f"CALIBRAÇÃO SM6 v2 CONCLUÍDA em {elapsed:.0f}s")
    print(f"{'='*60}")
    print(f"WIN: {win_result['approved']} aprovados de {win_result['valid_results']} válidos")
    print(f"WDO: {wdo_result['approved']} aprovados de {wdo_result['valid_results']} válidos")
    
    # Salvar
    output = {
        'timestamp': datetime.now().isoformat(),
        'gate': {'pf': GATE_PF, 'min_trades': GATE_TRADES_MIN},
        'elapsed_seconds': elapsed,
        'WIN': {
            'approved_count': win_result['approved'],
            'valid_results': win_result['valid_results'],
            'top_10': win_result['top_10'],
        },
        'WDO': {
            'approved_count': wdo_result['approved'],
            'valid_results': wdo_result['valid_results'],
            'top_10': wdo_result['top_10'],
        },
    }
    
    with open('calibracao_sm6_v2_resultado.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\nResultado salvo em calibracao_sm6_v2_resultado.json")
