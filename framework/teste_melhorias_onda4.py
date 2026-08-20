"""
Teste de Melhorias — Onda 4 (SM10 WIN e SM11 WIN)
Testa filtro de horário, trailing progressivo e targets alternativos.
"""
import sys
import json
import time
from multiprocessing import Pool, cpu_count

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from engines.backtest_runner import BacktestRunner

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'


def run_scenario(args):
    """Roda um cenário de melhoria."""
    strategy_class, config, parquet_path, asset_enum, scenario_name = args
    
    try:
        instance = strategy_class(config)
        
        runner = BacktestRunner({
            'parquet_path': parquet_path,
            'asset': asset_enum,
            'strategies': [instance],
        })
        
        result = runner.run()
        
        return {
            'scenario': scenario_name,
            'trades': result.get('total_trades', 0),
            'pf': result.get('profit_factor', 0),
            'wr': result.get('win_rate', 0),
            'equity': result.get('equity_final', 0),
            'max_dd': result.get('max_drawdown', 0),
        }
    except Exception as e:
        return {
            'scenario': scenario_name,
            'error': str(e),
            'trades': 0,
            'pf': 0,
        }


def test_sm10_improvements():
    """Testa melhorias na SM10 WIN."""
    from strategies.sm10_mtr import SM10Base
    
    print(f"\n{'='*60}")
    print(f"  MELHORIAS SM10 WIN")
    print(f"{'='*60}")
    
    # Parâmetros base (melhor da calibração)
    base_params = {
        'min_regime_confidence': 0.3,
        'climax_atr_mult': 2.0,
        'max_bars_after_exhaustion': 20,
        'test_proximity_atr': 1.5,
        'stop_atr_mult': 1.0,
        'target_rr': 2.0,
        'trail_trigger_mult': 1.0,
        'min_trend_bars': 15,
        'wedge_lookback': 30,
        'require_wedge_or_climax': False,
        'tl_break_margin_atr': 0.1,
        'max_bars_for_test': 20,
        'test_must_hold': True,
        'signal_min_body_pct': 0.33,
        'signal_min_range_atr': 0.3,
        'use_measured_move': True,
        'expiracao_barras': 2,
    }
    
    base_config = {
        'id': 'SM10_WIN_TEST',
        'asset': Asset.WIN,
        'description': 'SM10 WIN Melhoria',
        'params': base_params.copy(),
        'max_daily_trades': 2,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }
    
    scenarios = []
    
    # 1. Baseline
    scenarios.append((SM10Base, base_config.copy(), PARQUET_WIN, Asset.WIN, 'Baseline'))
    
    # 2. Filtro Horário 9:30-16:30
    cfg = json.loads(json.dumps(base_config, default=str))
    cfg['asset'] = Asset.WIN
    p = base_params.copy()
    p['time_start'] = '09:30'
    p['time_end'] = '16:30'
    cfg['params'] = p
    scenarios.append((SM10Base, cfg, PARQUET_WIN, Asset.WIN, 'Hora 9h30-16h30'))
    
    # 3. Filtro Horário Manhã
    cfg2 = json.loads(json.dumps(base_config, default=str))
    cfg2['asset'] = Asset.WIN
    p2 = base_params.copy()
    p2['time_start'] = '09:15'
    p2['time_end'] = '12:00'
    cfg2['params'] = p2
    scenarios.append((SM10Base, cfg2, PARQUET_WIN, Asset.WIN, 'Só Manhã'))
    
    # 4. Filtro Horário Tarde
    cfg3 = json.loads(json.dumps(base_config, default=str))
    cfg3['asset'] = Asset.WIN
    p3 = base_params.copy()
    p3['time_start'] = '14:00'
    p3['time_end'] = '16:30'
    cfg3['params'] = p3
    scenarios.append((SM10Base, cfg3, PARQUET_WIN, Asset.WIN, 'Só Tarde'))
    
    # 5. Target 1.5:1
    cfg4 = json.loads(json.dumps(base_config, default=str))
    cfg4['asset'] = Asset.WIN
    p4 = base_params.copy()
    p4['target_rr'] = 1.5
    cfg4['params'] = p4
    scenarios.append((SM10Base, cfg4, PARQUET_WIN, Asset.WIN, 'Target 1.5:1'))
    
    # 6. Target 2.5:1
    cfg5 = json.loads(json.dumps(base_config, default=str))
    cfg5['asset'] = Asset.WIN
    p5 = base_params.copy()
    p5['target_rr'] = 2.5
    cfg5['params'] = p5
    scenarios.append((SM10Base, cfg5, PARQUET_WIN, Asset.WIN, 'Target 2.5:1'))
    
    # 7. Target 3.0:1
    cfg6 = json.loads(json.dumps(base_config, default=str))
    cfg6['asset'] = Asset.WIN
    p6 = base_params.copy()
    p6['target_rr'] = 3.0
    cfg6['params'] = p6
    scenarios.append((SM10Base, cfg6, PARQUET_WIN, Asset.WIN, 'Target 3.0:1'))
    
    # 8. Trail 1.5
    cfg7 = json.loads(json.dumps(base_config, default=str))
    cfg7['asset'] = Asset.WIN
    p7 = base_params.copy()
    p7['trail_trigger_mult'] = 1.5
    cfg7['params'] = p7
    scenarios.append((SM10Base, cfg7, PARQUET_WIN, Asset.WIN, 'Trail 1.5'))
    
    # 9. Stop 1.5 ATR
    cfg8 = json.loads(json.dumps(base_config, default=str))
    cfg8['asset'] = Asset.WIN
    p8 = base_params.copy()
    p8['stop_atr_mult'] = 1.5
    cfg8['params'] = p8
    scenarios.append((SM10Base, cfg8, PARQUET_WIN, Asset.WIN, 'Stop 1.5 ATR'))
    
    # Rodar
    with Pool(processes=min(4, cpu_count())) as pool:
        results = pool.map(run_scenario, scenarios)
    
    return results


def test_sm11_improvements():
    """Testa melhorias na SM11 WIN."""
    from strategies.sm11_wedge import SM11Base
    
    print(f"\n{'='*60}")
    print(f"  MELHORIAS SM11 WIN")
    print(f"{'='*60}")
    
    # Parâmetros base (melhor da calibração)
    base_params = {
        'wedge_lookback': 20,
        'min_wedge_bars': 6,
        'min_push_size_atr': 0.5,
        'signal_min_body_pct': 0.25,
        'stop_atr_mult': 0.8,
        'target_rr': 2.5,
        'trail_trigger_mult': 1.0,
        'require_diminishing': True,
        'signal_min_range_atr': 0.3,
        'signal_close_beyond_mid': True,
        'stop_beyond_extreme': True,
        'use_measured_move': True,
        'expiracao_barras': 2,
    }
    
    base_config = {
        'id': 'SM11_WIN_TEST',
        'asset': Asset.WIN,
        'description': 'SM11 WIN Melhoria',
        'params': base_params.copy(),
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }
    
    scenarios = []
    
    # 1. Baseline
    scenarios.append((SM11Base, base_config.copy(), PARQUET_WIN, Asset.WIN, 'Baseline'))
    
    # 2. Filtro Horário 9:30-16:30
    cfg = json.loads(json.dumps(base_config, default=str))
    cfg['asset'] = Asset.WIN
    p = base_params.copy()
    p['time_start'] = '09:30'
    p['time_end'] = '16:30'
    cfg['params'] = p
    scenarios.append((SM11Base, cfg, PARQUET_WIN, Asset.WIN, 'Hora 9h30-16h30'))
    
    # 3. Filtro Horário Manhã
    cfg2 = json.loads(json.dumps(base_config, default=str))
    cfg2['asset'] = Asset.WIN
    p2 = base_params.copy()
    p2['time_start'] = '09:15'
    p2['time_end'] = '12:00'
    cfg2['params'] = p2
    scenarios.append((SM11Base, cfg2, PARQUET_WIN, Asset.WIN, 'Só Manhã'))
    
    # 4. Filtro Horário Tarde
    cfg3 = json.loads(json.dumps(base_config, default=str))
    cfg3['asset'] = Asset.WIN
    p3 = base_params.copy()
    p3['time_start'] = '14:00'
    p3['time_end'] = '16:30'
    cfg3['params'] = p3
    scenarios.append((SM11Base, cfg3, PARQUET_WIN, Asset.WIN, 'Só Tarde'))
    
    # 5. Target 2.0:1
    cfg4 = json.loads(json.dumps(base_config, default=str))
    cfg4['asset'] = Asset.WIN
    p4 = base_params.copy()
    p4['target_rr'] = 2.0
    cfg4['params'] = p4
    scenarios.append((SM11Base, cfg4, PARQUET_WIN, Asset.WIN, 'Target 2.0:1'))
    
    # 6. Target 3.0:1
    cfg5 = json.loads(json.dumps(base_config, default=str))
    cfg5['asset'] = Asset.WIN
    p5 = base_params.copy()
    p5['target_rr'] = 3.0
    cfg5['params'] = p5
    scenarios.append((SM11Base, cfg5, PARQUET_WIN, Asset.WIN, 'Target 3.0:1'))
    
    # 7. Trail 1.5
    cfg6 = json.loads(json.dumps(base_config, default=str))
    cfg6['asset'] = Asset.WIN
    p6 = base_params.copy()
    p6['trail_trigger_mult'] = 1.5
    cfg6['params'] = p6
    scenarios.append((SM11Base, cfg6, PARQUET_WIN, Asset.WIN, 'Trail 1.5'))
    
    # 8. Stop 1.0 ATR
    cfg7 = json.loads(json.dumps(base_config, default=str))
    cfg7['asset'] = Asset.WIN
    p7 = base_params.copy()
    p7['stop_atr_mult'] = 1.0
    cfg7['params'] = p7
    scenarios.append((SM11Base, cfg7, PARQUET_WIN, Asset.WIN, 'Stop 1.0 ATR'))
    
    # 9. Stop 1.2 ATR
    cfg8 = json.loads(json.dumps(base_config, default=str))
    cfg8['asset'] = Asset.WIN
    p8 = base_params.copy()
    p8['stop_atr_mult'] = 1.2
    cfg8['params'] = p8
    scenarios.append((SM11Base, cfg8, PARQUET_WIN, Asset.WIN, 'Stop 1.2 ATR'))
    
    # Rodar
    with Pool(processes=min(4, cpu_count())) as pool:
        results = pool.map(run_scenario, scenarios)
    
    return results


if __name__ == '__main__':
    print("="*60)
    print("  TESTE DE MELHORIAS — ONDA 4")
    print("="*60)
    
    start = time.time()
    
    sm10_results = test_sm10_improvements()
    sm11_results = test_sm11_improvements()
    
    elapsed = time.time() - start
    
    # Imprimir resultados
    print(f"\n{'='*60}")
    print(f"  RESULTADOS SM10 WIN")
    print(f"{'='*60}")
    print(f"  {'Cenário':<20} {'PF':>6} {'Trades':>7} {'WR':>6} {'Equity':>10} {'MaxDD':>8}")
    print(f"  {'-'*57}")
    for r in sm10_results:
        if 'error' in r:
            print(f"  {r['scenario']:<20} ERRO: {r['error'][:40]}")
        else:
            print(f"  {r['scenario']:<20} {r['pf']:>6.2f} {r['trades']:>7} {r['wr']:>5.1f}% {r['equity']:>9.1f} {r['max_dd']:>8.1f}")
    
    print(f"\n{'='*60}")
    print(f"  RESULTADOS SM11 WIN")
    print(f"{'='*60}")
    print(f"  {'Cenário':<20} {'PF':>6} {'Trades':>7} {'WR':>6} {'Equity':>10} {'MaxDD':>8}")
    print(f"  {'-'*57}")
    for r in sm11_results:
        if 'error' in r:
            print(f"  {r['scenario']:<20} ERRO: {r['error'][:40]}")
        else:
            print(f"  {r['scenario']:<20} {r['pf']:>6.2f} {r['trades']:>7} {r['wr']:>5.1f}% {r['equity']:>9.1f} {r['max_dd']:>8.1f}")
    
    print(f"\n  Tempo total: {elapsed:.1f}s")
    
    # Salvar
    all_results = {
        'SM10_WIN': sm10_results,
        'SM11_WIN': sm11_results,
    }
    
    with open('/home/ubuntu/projeto_trading/framework/resultado_melhorias_onda4.json', 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print(f"  Salvo em resultado_melhorias_onda4.json")
