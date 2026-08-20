"""
Calibração SM6 v3 — Sequencial com Log Detalhado
==================================================
O multiprocessing estava causando problemas de I/O.
Vamos rodar sequencial mas com grid menor e mais inteligente.

RESULTADO DO TESTE UNITÁRIO:
- Parâmetros default: 188 trades, PF=0.86, WR=28%
- Problema: muitos trades mas PF < 1 (perde dinheiro)
- Precisamos: ajustar target_rr e filtros para melhorar PF mantendo volume

Estratégia de calibração:
1. Primeiro: encontrar parâmetros que dão PF > 1.3
2. O volume de 188 trades mostra que a lógica FUNCIONA
3. O problema é que o target/stop não está calibrado
"""

import sys
import json
import itertools
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base
from core.models import Asset

# Grid FOCADO nos parâmetros que mais afetam PF
GRID = {
    'min_trend_bars': [3, 5, 8],
    'ema20_proximity_atr': [0.6, 1.0, 1.5],
    'pullback_legs_target': [1, 2],
    'min_pullback_bars': [2, 3],
    'profundidade_max_pct': [0.60, 0.80],
    'target_rr': [1.5, 2.0, 3.0],
    'stop_mode': ['pa', 'estrutural'],
    'trail_trigger_mult': [0.8, 1.2],
}

# Total: 3*3*2*2*2*3*2*2 = 864 combinações

GATE_PF = 1.30
GATE_TRADES_MIN = 30

def run_backtest(params, asset_name):
    """Roda um backtest com os parâmetros dados."""
    asset = Asset.WIN if asset_name == 'WIN' else Asset.WDO
    
    config = {
        'id': f'SM6_CAL_{asset_name}',
        'asset': asset,
        'description': f'SM6 Cal',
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
    
    runner_config = {
        'parquet_path': f'calibracao_dados/{asset_name}_6MESES_REPRESENTATIVOS.parquet',
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    
    runner = BacktestRunner(runner_config)
    result = runner.run()
    
    return result

if __name__ == '__main__':
    start = datetime.now()
    
    for asset_name in ['WIN', 'WDO']:
        print(f"\n{'='*60}")
        print(f"CALIBRANDO SM6 v3 — {asset_name}")
        print(f"{'='*60}")
        
        keys = list(GRID.keys())
        values = [GRID[k] for k in keys]
        total = 1
        for v in values:
            total *= len(v)
        print(f"Total combinações: {total}")
        
        results = []
        
        for i, combo in enumerate(itertools.product(*values)):
            params = dict(zip(keys, combo))
            
            try:
                result = run_backtest(params, asset_name)
                trades = result.get('total_trades', 0)
                pf = result.get('profit_factor', 0)
                wr = result.get('win_rate', 0)
                net = result.get('equity_final', 0)
                dd = result.get('max_drawdown', 0)
                
                if trades > 0:
                    results.append({
                        'params': params,
                        'asset': asset_name,
                        'pf': pf,
                        'trades': trades,
                        'win_rate': wr,
                        'net_profit': net,
                        'max_dd': dd,
                    })
            except Exception as e:
                if i < 3:
                    print(f"  ERRO combo {i}: {e}")
            
            if (i + 1) % 100 == 0:
                valid = len(results)
                approved = sum(1 for r in results if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES_MIN)
                print(f"  [{i+1}/{total}] {valid} válidos, {approved} aprovados")
        
        # Resultados
        approved = [r for r in results if r['pf'] >= GATE_PF and r['trades'] >= GATE_TRADES_MIN]
        approved.sort(key=lambda x: x['pf'] * (x['trades'] ** 0.5), reverse=True)
        
        print(f"\n  Total válidos: {len(results)}")
        print(f"  Aprovados (PF>={GATE_PF}, trades>={GATE_TRADES_MIN}): {len(approved)}")
        
        if approved:
            print(f"\n  TOP 10 {asset_name}:")
            print(f"  {'PF':>6} {'WR%':>5} {'Trades':>6} {'NetP':>10} {'MaxDD':>8}")
            for r in approved[:10]:
                p = r['params']
                print(f"  {r['pf']:6.2f} {r['win_rate']*100:5.1f} {r['trades']:6d} {r['net_profit']:10.0f} {r['max_dd']:8.0f} | "
                      f"t={p['min_trend_bars']} px={p['ema20_proximity_atr']} lg={p['pullback_legs_target']} "
                      f"pb={p['min_pullback_bars']} d={p['profundidade_max_pct']} rr={p['target_rr']} "
                      f"st={p['stop_mode']} tr={p['trail_trigger_mult']}")
        elif results:
            results.sort(key=lambda x: x['pf'], reverse=True)
            print(f"\n  TOP 10 {asset_name} (abaixo do gate):")
            for r in results[:10]:
                p = r['params']
                print(f"  PF={r['pf']:.2f} WR={r['win_rate']*100:.1f}% T={r['trades']} Net={r['net_profit']:.0f} | "
                      f"t={p['min_trend_bars']} px={p['ema20_proximity_atr']} lg={p['pullback_legs_target']} "
                      f"rr={p['target_rr']} st={p['stop_mode']}")
        
        # Salvar resultados parciais
        output = {
            'asset': asset_name,
            'total_combos': total,
            'valid_results': len(results),
            'approved_count': len(approved),
            'top_10': approved[:10] if approved else results[:10],
            'top_50': approved[:50] if approved else results[:50],
        }
        
        with open(f'calibracao_sm6_v3_{asset_name}.json', 'w') as f:
            json.dump(output, f, indent=2, default=str)
        
        print(f"  Salvo: calibracao_sm6_v3_{asset_name}.json")
    
    elapsed = (datetime.now() - start).total_seconds()
    print(f"\n{'='*60}")
    print(f"CALIBRAÇÃO SM6 v3 CONCLUÍDA em {elapsed:.0f}s ({elapsed/60:.1f}min)")
    print(f"{'='*60}")
