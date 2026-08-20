"""
Calibração Batch — SM1 (instâncias 1.2 a 1.6)
===============================================
Roda o grid search completo para cada instância SM1 restante.
SM1.1 já foi calibrada separadamente.

Instâncias SM1:
- SM1.1: Clássica Trend WIN ✅ (já calibrada)
- SM1.2: Clássica Trend WDO
- SM1.3: Clássica Range WIN
- SM1.4: Clássica Range WDO
- SM1.5: Clássica Emendada WIN
- SM1.6: Clássica Emendada WDO
"""

import sys
import os
import json
import time as time_module
import pandas as pd

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from engines.grid_search_engine import GridSearchEngine


# ================================================================
# CONFIGURAÇÃO DAS INSTÂNCIAS
# ================================================================

# Parquet paths (IS = 2023 + 2024 concatenados)
IS_WIN_PATH = '/tmp/IS_WIN_concat.parquet'
IS_WDO_PATH = '/tmp/IS_WDO_concat.parquet'

# Preparar Parquets IS concatenados
def prepare_is_data():
    """Concatena 2023+2024 para cada ativo."""
    for asset, path in [('WIN', IS_WIN_PATH), ('WDO', IS_WDO_PATH)]:
        if not os.path.exists(path):
            print(f"  Preparando IS {asset}...")
            df_2023 = pd.read_parquet(f'/home/ubuntu/projeto_trading/dados/m5/{asset}_2023_M5.parquet')
            df_2024 = pd.read_parquet(f'/home/ubuntu/projeto_trading/dados/m5/{asset}_2024_M5.parquet')
            df = pd.concat([df_2023, df_2024], ignore_index=True)
            df = df.sort_values(['date', 'time_start']).reset_index(drop=True)
            df.to_parquet(path)
            print(f"    → {len(df)} barras salvas em {path}")


# Grid de parâmetros (mesmo para todas as instâncias SM1)
PARAM_GRID_SM1 = {
    'body_ratio_min': [0.60, 0.70, 0.80, 0.90],
    'range_multiplier': [1.0, 1.2, 1.5, 1.8, 2.0],
    'min_range_forca': [100, 130, 150, 180],
    'zona_tolerancia': [10, 15, 20, 25, 40],
}

# Instâncias a calibrar
INSTANCES = [
    {
        'id': 'SM1_2_CLASSICA_TREND_WDO',
        'asset': Asset.WDO,
        'parquet': IS_WDO_PATH,
        'config': {
            'id': 'SM1_2_CLASSICA_TREND_WDO',
            'asset': Asset.WDO,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'description': 'SM1.2 Clássica Trend WDO',
            'params': {
                'regime_type': 'trend',
                'gate_macro': False,
                'gate_fluxo': False,
                'emendada': False,
                'body_ratio_min': 0.70,
                'range_multiplier': 1.50,
                'min_range_forca': 2.0,  # WDO usa pontos menores
                'zona_tolerancia': 0.5,
            },
        },
        'param_grid': {
            'body_ratio_min': [0.60, 0.70, 0.80, 0.90],
            'range_multiplier': [1.0, 1.2, 1.5, 1.8, 2.0],
            'min_range_forca': [1.5, 2.0, 3.0, 4.0],
            'zona_tolerancia': [0.3, 0.5, 1.0, 1.5, 2.0],
        },
    },
    {
        'id': 'SM1_3_CLASSICA_RANGE_WIN',
        'asset': Asset.WIN,
        'parquet': IS_WIN_PATH,
        'config': {
            'id': 'SM1_3_CLASSICA_RANGE_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'description': 'SM1.3 Clássica Range WIN',
            'params': {
                'regime_type': 'range',
                'gate_macro': False,
                'gate_fluxo': False,
                'emendada': False,
                'body_ratio_min': 0.70,
                'range_multiplier': 1.50,
                'min_range_forca': 150,
                'zona_tolerancia': 25,
            },
        },
        'param_grid': PARAM_GRID_SM1,
    },
    {
        'id': 'SM1_4_CLASSICA_RANGE_WDO',
        'asset': Asset.WDO,
        'parquet': IS_WDO_PATH,
        'config': {
            'id': 'SM1_4_CLASSICA_RANGE_WDO',
            'asset': Asset.WDO,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'description': 'SM1.4 Clássica Range WDO',
            'params': {
                'regime_type': 'range',
                'gate_macro': False,
                'gate_fluxo': False,
                'emendada': False,
                'body_ratio_min': 0.70,
                'range_multiplier': 1.50,
                'min_range_forca': 2.0,
                'zona_tolerancia': 0.5,
            },
        },
        'param_grid': {
            'body_ratio_min': [0.60, 0.70, 0.80, 0.90],
            'range_multiplier': [1.0, 1.2, 1.5, 1.8, 2.0],
            'min_range_forca': [1.5, 2.0, 3.0, 4.0],
            'zona_tolerancia': [0.3, 0.5, 1.0, 1.5, 2.0],
        },
    },
    {
        'id': 'SM1_5_CLASSICA_EMENDADA_WIN',
        'asset': Asset.WIN,
        'parquet': IS_WIN_PATH,
        'config': {
            'id': 'SM1_5_CLASSICA_EMENDADA_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'description': 'SM1.5 Clássica Emendada WIN',
            'params': {
                'regime_type': 'trend',
                'gate_macro': False,
                'gate_fluxo': False,
                'emendada': True,
                'body_ratio_min': 0.70,
                'range_multiplier': 1.50,
                'min_range_forca': 150,
                'zona_tolerancia': 25,
            },
        },
        'param_grid': PARAM_GRID_SM1,
    },
    {
        'id': 'SM1_6_CLASSICA_EMENDADA_WDO',
        'asset': Asset.WDO,
        'parquet': IS_WDO_PATH,
        'config': {
            'id': 'SM1_6_CLASSICA_EMENDADA_WDO',
            'asset': Asset.WDO,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'description': 'SM1.6 Clássica Emendada WDO',
            'params': {
                'regime_type': 'trend',
                'gate_macro': False,
                'gate_fluxo': False,
                'emendada': True,
                'body_ratio_min': 0.70,
                'range_multiplier': 1.50,
                'min_range_forca': 2.0,
                'zona_tolerancia': 0.5,
            },
        },
        'param_grid': {
            'body_ratio_min': [0.60, 0.70, 0.80, 0.90],
            'range_multiplier': [1.0, 1.2, 1.5, 1.8, 2.0],
            'min_range_forca': [1.5, 2.0, 3.0, 4.0],
            'zona_tolerancia': [0.3, 0.5, 1.0, 1.5, 2.0],
        },
    },
]


# ================================================================
# EXECUÇÃO
# ================================================================

def main():
    print("=" * 70)
    print("  CALIBRAÇÃO BATCH — SM1 (instâncias 1.2 a 1.6)")
    print("  Período IS: Jul/2023 a Dez/2024")
    print("=" * 70)
    
    # Preparar dados
    prepare_is_data()
    
    # Criar engine
    engine = GridSearchEngine(max_workers=2)
    
    # Diretório de resultados
    results_dir = '/home/ubuntu/projeto_trading/framework/calibracao_resultados'
    os.makedirs(results_dir, exist_ok=True)
    
    # Rodar cada instância
    all_results = []
    total_start = time_module.time()
    
    for inst in INSTANCES:
        result = engine.calibrate_instance(
            instance_id=inst['id'],
            strategy_module='sm1_a_classica',
            strategy_class='SM1Base',
            base_config=inst['config'],
            param_grid=inst['param_grid'],
            parquet_path=inst['parquet'],
            asset=inst['asset'],
        )
        all_results.append(result)
        
        # Salvar relatório individual
        report = engine.generate_report(result)
        report_path = os.path.join(results_dir, f'CALIBRACAO_{inst["id"]}.md')
        with open(report_path, 'w') as f:
            f.write(report)
        
        # Salvar JSON detalhado
        json_data = {
            'instance_id': result.instance_id,
            'asset': result.asset,
            'status': result.status,
            'baseline_pf': result.baseline_pf,
            'baseline_trades': result.baseline_trades,
            'calibrated_pf': result.calibrated_pf,
            'calibrated_trades': result.calibrated_trades,
            'calibrated_win_rate': result.calibrated_win_rate,
            'calibrated_max_dd': result.calibrated_max_dd,
            'calibrated_net_pnl': result.calibrated_net_pnl,
            'default_params': result.default_params,
            'calibrated_params': result.calibrated_params,
            'grid_density_pct': result.grid_density_pct,
            'total_combinations': result.total_combinations,
            'top10': [
                {'params': gp.params, 'pf': gp.profit_factor, 
                 'trades': gp.total_trades, 'wr': gp.win_rate, 'pnl': gp.net_pnl}
                for gp in sorted(result.grid_results, 
                                 key=lambda x: x.profit_factor, reverse=True)[:10]
            ],
        }
        json_path = os.path.join(results_dir, f'{inst["id"]}_calibracao_detalhado.json')
        with open(json_path, 'w') as f:
            json.dump(json_data, f, indent=2, default=str)
    
    # Resumo final
    total_elapsed = (time_module.time() - total_start) / 60
    
    print("\n" + "=" * 70)
    print("  RESUMO FINAL — SM1 Batch")
    print("=" * 70)
    print(f"\n  Tempo total: {total_elapsed:.1f} minutos")
    print(f"\n  {'Instância':<35} {'Status':<15} {'PF':>6} {'Trades':>7} {'WR':>6}")
    print(f"  {'-'*35} {'-'*15} {'-'*6} {'-'*7} {'-'*6}")
    for r in all_results:
        print(f"  {r.instance_id:<35} {r.status:<15} {r.calibrated_pf:>6.2f} "
              f"{r.calibrated_trades:>7} {r.calibrated_win_rate*100:>5.1f}%")


if __name__ == "__main__":
    main()
