"""
Calibração SM1.1 — Grid Search COMPLETO (400 combinações)
==========================================================
Roda a SM1.1 Clássica Trend WIN com o grid completo.
"""

import sys
import json
import time as time_module
from pathlib import Path

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import pandas as pd
from core.models import Asset
from engines.grid_search_engine import GridSearchEngine

def main():
    print("=" * 70)
    print("  CALIBRAÇÃO SM1.1 — GRID COMPLETO (400 combinações)")
    print("  Período IS: Jul/2023 a Dez/2024 (40.500 barras)")
    print("=" * 70)
    
    start = time_module.time()
    
    # Concatenar IS
    df_2023 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet')
    df_2024 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet')
    df_is = pd.concat([df_2023, df_2024], ignore_index=True)
    df_is = df_is.sort_values(['date', 'time_start']).reset_index(drop=True)
    df_is.to_parquet('/tmp/IS_WIN_SM1_1_FULL.parquet')
    print(f"IS dataset: {len(df_is)} barras, {df_is['date'].nunique()} dias\n")
    
    # Grid COMPLETO (4×5×4×5 = 400 combinações)
    full_grid = {
        'body_ratio_min': [0.55, 0.65, 0.70, 0.80],
        'range_multiplier': [1.2, 1.35, 1.5, 1.65, 1.8],
        'min_range_forca': [100, 130, 150, 180],
        'zona_tolerancia': [15, 20, 25, 30, 40],
    }
    
    base_config = {
        'id': 'SM1_1_CLASSICA_TREND_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM1.1 — Clássica de Tendência (WIN)',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': False,
            'body_ratio_min': 0.70,
            'range_multiplier': 1.50,
            'min_range_forca': 150,
            'zona_tolerancia': 25,
        },
    }
    
    # Rodar com 2 workers (sandbox tem 2 cores)
    engine = GridSearchEngine(max_workers=2)
    engine.IS_END_DATE = None  # Parquet já é IS puro
    
    result = engine.calibrate_instance(
        instance_id='SM1_1_CLASSICA_TREND_WIN',
        strategy_module='sm1_a_classica',
        strategy_class='SM1Base',
        base_config=base_config,
        param_grid=full_grid,
        parquet_path='/tmp/IS_WIN_SM1_1_FULL.parquet',
        asset=Asset.WIN,
    )
    
    elapsed = time_module.time() - start
    print(f"\nTempo total: {elapsed/60:.1f} minutos")
    
    # Salvar relatório
    output_dir = Path("/home/ubuntu/projeto_trading/framework/calibracao_resultados")
    output_dir.mkdir(exist_ok=True)
    
    report = engine.generate_report(result)
    report_path = output_dir / "CALIBRACAO_SM1_1_CLASSICA_TREND_WIN.md"
    report_path.write_text(report)
    print(f"Relatório salvo: {report_path}")
    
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
        'calibrated_params': {k: (float(v) if isinstance(v, (int, float)) else v) 
                              for k, v in result.calibrated_params.items()},
        'grid_density_pct': result.grid_density_pct,
        'total_combinations': result.total_combinations,
        'elapsed_minutes': elapsed / 60,
        # Top 10 melhores combinações
        'top10': sorted(
            [{'params': gp.params, 'pf': gp.profit_factor, 'trades': gp.total_trades, 
              'wr': gp.win_rate, 'pnl': gp.net_pnl}
             for gp in result.grid_results],
            key=lambda x: x['pf'], reverse=True
        )[:10],
    }
    
    json_path = output_dir / "SM1_1_calibracao_detalhado.json"
    json_path.write_text(json.dumps(json_data, indent=2, ensure_ascii=False))
    print(f"JSON salvo: {json_path}")


if __name__ == "__main__":
    main()
