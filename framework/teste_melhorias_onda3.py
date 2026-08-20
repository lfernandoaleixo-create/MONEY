"""
Teste de Melhorias — Onda 3
=============================
Testar filtro de horário e variações de saída para as instâncias aprovadas:
- SM8 WDO (PF=1.36, 45 trades)
- SM9 WIN (PF=1.64, 39 trades)
- SM9 WDO (PF=1.94, 51 trades)
"""

import sys
import json
from multiprocessing import Pool, cpu_count

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.sm8_range_fader import SM8Base
from strategies.sm9_breakout_mode import SM9Base
from core.models import Asset
from engines.backtest_runner import BacktestRunner
from datetime import time as dtime


def run_backtest(args):
    """Worker para multiprocessing."""
    strategy_class, strategy_id, asset, params, parquet_path = args
    try:
        strategy = strategy_class({
            'id': strategy_id,
            'asset': asset,
            'lot_size': 1,
            'max_daily_trades': 3,
            'time_stop_bars': params.get('time_stop_bars', 8),
            'allowed_directions': [1, -1],
            'description': f'{strategy_id}',
            'params': params,
        })
        runner_config = {
            'parquet_path': parquet_path,
            'asset': asset,
            'strategies': [strategy],
        }
        runner = BacktestRunner(runner_config)
        result = runner.run()
        return {
            'trades': result.get('total_trades', 0),
            'pf': result.get('profit_factor', 0),
            'wr': result.get('win_rate', 0),
            'net': result.get('net_result', 0),
            'max_dd': result.get('max_drawdown', 0),
        }
    except Exception as e:
        return {'trades': 0, 'pf': 0, 'wr': 0, 'net': 0, 'error': str(e)}


# ============================================================
# PARÂMETROS BASE (melhores da calibração)
# ============================================================

SM8_WDO_BASE = {
    'stop_buffer_atr': 0.2, 'target_mode': 'rr', 'max_rr': 3.0,
    'trail_be_trigger': 1.0, 'expiracao_barras': 2, 'gate_absorcao': False,
    'tr_min_bars': 6, 'tr_max_amplitude_atr': 2.5, 'max_bars_to_fail': 2,
    'min_breakout_pct': 0.2, 'min_body_pct': 0.4, 'target_rr': 2.0, 'time_stop_bars': 8,
}

SM9_WIN_BASE = {
    'compression_max_bars': 20, 'entry_mode': 'bilateral_oco',
    'entry_buffer_ticks': 1, 'expiracao_barras': 5, 'stop_buffer_atr': 0.1,
    'target_mode': 'measured_move', 'target_rr': 2.0, 'trail_be_trigger': 1.0,
    'gate_macro': False, 'compression_min_bars': 5, 'compression_max_range_atr': 1.2,
    'compression_min_overlap': 0.6, 'target_mm_mult': 1.0, 'time_stop_bars': 7,
    'stop_mode': 'estrutural',
}

SM9_WDO_BASE = {
    'compression_max_bars': 20, 'entry_mode': 'bilateral_oco',
    'entry_buffer_ticks': 1, 'expiracao_barras': 5, 'stop_buffer_atr': 0.1,
    'target_mode': 'measured_move', 'target_rr': 2.0, 'trail_be_trigger': 1.0,
    'gate_macro': False, 'compression_min_bars': 5, 'compression_max_range_atr': 1.2,
    'compression_min_overlap': 0.4, 'target_mm_mult': 2.0, 'time_stop_bars': 4,
    'stop_mode': 'estrutural',
}

WIN_PATH = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
WDO_PATH = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


# ============================================================
# CENÁRIOS DE MELHORIA
# ============================================================

def build_scenarios():
    """Gera todos os cenários de teste."""
    scenarios = []
    
    # Para cada instância aprovada, testar:
    instances = [
        ('SM8_WDO', SM8Base, Asset.WDO, SM8_WDO_BASE, WDO_PATH),
        ('SM9_WIN', SM9Base, Asset.WIN, SM9_WIN_BASE, WIN_PATH),
        ('SM9_WDO', SM9Base, Asset.WDO, SM9_WDO_BASE, WDO_PATH),
    ]
    
    for name, cls, asset, base_params, path in instances:
        # 1. BASELINE
        scenarios.append({
            'name': f'{name}_BASELINE',
            'args': (cls, f'{name}_BASE', asset, {**base_params}, path),
        })
        
        # 2. FILTRO HORÁRIO: 9h30-16h30
        p = {**base_params, 'time_start': dtime(9, 30), 'time_end': dtime(16, 30)}
        scenarios.append({
            'name': f'{name}_HORA_0930_1630',
            'args': (cls, f'{name}_H1', asset, p, path),
        })
        
        # 3. FILTRO HORÁRIO: Só manhã (9h15-12h)
        p = {**base_params, 'time_start': dtime(9, 15), 'time_end': dtime(12, 0)}
        scenarios.append({
            'name': f'{name}_HORA_MANHA',
            'args': (cls, f'{name}_H2', asset, p, path),
        })
        
        # 4. FILTRO HORÁRIO: Só tarde (14h-16h30)
        p = {**base_params, 'time_start': dtime(14, 0), 'time_end': dtime(16, 30)}
        scenarios.append({
            'name': f'{name}_HORA_TARDE',
            'args': (cls, f'{name}_H3', asset, p, path),
        })
        
        # 5. TARGET RR 1.5:1 (para SM9 que usa measured_move, testar mm_mult variações)
        if cls == SM9Base:
            for mm in [0.8, 1.5, 2.5]:
                p = {**base_params, 'target_mm_mult': mm}
                scenarios.append({
                    'name': f'{name}_MM_{mm}',
                    'args': (cls, f'{name}_MM{mm}', asset, p, path),
                })
        else:
            # SM8 — testar target_rr variações
            for rr in [1.0, 1.5, 2.5, 3.0]:
                p = {**base_params, 'target_rr': rr}
                scenarios.append({
                    'name': f'{name}_RR_{rr}',
                    'args': (cls, f'{name}_RR{rr}', asset, p, path),
                })
        
        # 6. TIME STOP variações
        for ts in [4, 6, 10, 12]:
            p = {**base_params, 'time_stop_bars': ts}
            scenarios.append({
                'name': f'{name}_TS_{ts}',
                'args': (cls, f'{name}_TS{ts}', asset, p, path),
            })
        
        # 7. TRAIL BE mais agressivo
        for trail in [0.5, 0.8, 1.5]:
            p = {**base_params, 'trail_be_trigger': trail}
            scenarios.append({
                'name': f'{name}_TRAIL_{trail}',
                'args': (cls, f'{name}_TR{trail}', asset, p, path),
            })
    
    return scenarios


if __name__ == '__main__':
    scenarios = build_scenarios()
    print(f"Total cenários: {len(scenarios)}")
    
    # Rodar com multiprocessing
    args_list = [s['args'] for s in scenarios]
    workers = min(cpu_count(), 4)
    
    with Pool(workers) as pool:
        results = pool.map(run_backtest, args_list)
    
    # Consolidar
    output = []
    for i, scenario in enumerate(scenarios):
        r = results[i]
        output.append({
            'cenario': scenario['name'],
            'trades': r.get('trades', 0),
            'pf': r.get('pf', 0),
            'wr': r.get('wr', 0),
            'net': r.get('net', 0),
            'max_dd': r.get('max_dd', 0),
        })
    
    # Imprimir resultados agrupados por instância
    for prefix in ['SM8_WDO', 'SM9_WIN', 'SM9_WDO']:
        print(f"\n{'='*60}")
        print(f"  {prefix}")
        print(f"{'='*60}")
        print(f"{'Cenário':<30} {'Trades':>7} {'PF':>6} {'WR':>6} {'Net':>8}")
        print("-" * 60)
        for item in output:
            if item['cenario'].startswith(prefix):
                print(f"{item['cenario']:<30} {item['trades']:>7} {item['pf']:>6.2f} {item['wr']:>5.1f}% {item['net']:>8.0f}")
    
    # Salvar JSON
    with open('resultado_melhorias_onda3.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\n\nResultados salvos em resultado_melhorias_onda3.json")
