"""
Calibração SM1 — Grid Search IS (Passo 9)
==========================================
Roda a calibração de todas as instâncias operáveis da SM1.

Instâncias operáveis (sem gate pendente):
- SM1.1 — Clássica Trend WIN
- SM1.2 — Clássica Trend WDO
- SM1.3 — Clássica Consol WIN
- SM1.4 — Clássica Consol WDO
- SM1.9 — Clássica Emendada WIN
- SM1.10 — Clássica Emendada WDO

Instâncias com GATE_CEREBRO_PENDENTE (não calibráveis agora):
- SM1.5/1.6 — Macro (precisa de EWZ/DXY)
- SM1.7/1.8 — Absorção (precisa de fluxo)
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from engines.grid_search_engine import GridSearchEngine, CalibrationResult

# ================================================================
# CONFIGURAÇÃO DO GRID POR INSTÂNCIA
# ================================================================

# Parâmetros calibráveis SM1 (conforme Design de Calibração)
SM1_GRID_WIN = {
    'body_ratio_min': [0.55, 0.65, 0.70, 0.80],
    'range_multiplier': [1.2, 1.35, 1.5, 1.65, 1.8],
    'min_range_forca': [100, 130, 150, 180],
    'zona_tolerancia': [15, 20, 25, 30, 40],
}

SM1_GRID_WDO = {
    'body_ratio_min': [0.55, 0.65, 0.70, 0.80],
    'range_multiplier': [1.2, 1.35, 1.5, 1.65, 1.8],
    'min_range_forca': [5.0, 6.0, 7.0, 9.0],
    'zona_tolerancia': [1.0, 1.5, 2.0, 2.5, 3.0],
}

# Configs base para cada instância
INSTANCES = [
    {
        'id': 'SM1_1_CLASSICA_TREND_WIN',
        'asset': Asset.WIN,
        'grid': SM1_GRID_WIN,
        'base_config': {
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
        },
        'parquet': '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet',
        'parquet_2024': '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
    },
    {
        'id': 'SM1_2_CLASSICA_TREND_WDO',
        'asset': Asset.WDO,
        'grid': SM1_GRID_WDO,
        'base_config': {
            'id': 'SM1_2_CLASSICA_TREND_WDO',
            'asset': Asset.WDO,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'description': 'SM1.2 — Clássica de Tendência (WDO)',
            'params': {
                'regime_type': 'trend',
                'gate_macro': False,
                'gate_fluxo': False,
                'emendada': False,
                'body_ratio_min': 0.70,
                'range_multiplier': 1.50,
                'min_range_forca': 7.0,
                'zona_tolerancia': 2.0,
            },
        },
        'parquet': '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet',
        'parquet_2024': '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet',
    },
    {
        'id': 'SM1_3_CLASSICA_CONSOL_WIN',
        'asset': Asset.WIN,
        'grid': SM1_GRID_WIN,
        'base_config': {
            'id': 'SM1_3_CLASSICA_CONSOL_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'description': 'SM1.3 — Clássica de Consolidação (WIN)',
            'params': {
                'regime_type': 'consolidation',
                'gate_macro': False,
                'gate_fluxo': False,
                'emendada': False,
                'body_ratio_min': 0.70,
                'range_multiplier': 1.50,
                'min_range_forca': 150,
                'zona_tolerancia': 25,
            },
        },
        'parquet': '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet',
        'parquet_2024': '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
    },
    {
        'id': 'SM1_4_CLASSICA_CONSOL_WDO',
        'asset': Asset.WDO,
        'grid': SM1_GRID_WDO,
        'base_config': {
            'id': 'SM1_4_CLASSICA_CONSOL_WDO',
            'asset': Asset.WDO,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'description': 'SM1.4 — Clássica de Consolidação (WDO)',
            'params': {
                'regime_type': 'consolidation',
                'gate_macro': False,
                'gate_fluxo': False,
                'emendada': False,
                'body_ratio_min': 0.70,
                'range_multiplier': 1.50,
                'min_range_forca': 7.0,
                'zona_tolerancia': 2.0,
            },
        },
        'parquet': '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet',
        'parquet_2024': '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet',
    },
    {
        'id': 'SM1_9_CLASSICA_EMENDADA_WIN',
        'asset': Asset.WIN,
        'grid': SM1_GRID_WIN,
        'base_config': {
            'id': 'SM1_9_CLASSICA_EMENDADA_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 3,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'description': 'SM1.9 — Clássica Emendada (WIN)',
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
        'parquet': '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet',
        'parquet_2024': '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
    },
    {
        'id': 'SM1_10_CLASSICA_EMENDADA_WDO',
        'asset': Asset.WDO,
        'grid': SM1_GRID_WDO,
        'base_config': {
            'id': 'SM1_10_CLASSICA_EMENDADA_WDO',
            'asset': Asset.WDO,
            'lot_size': 1,
            'max_daily_trades': 3,
            'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'description': 'SM1.10 — Clássica Emendada (WDO)',
            'params': {
                'regime_type': 'trend',
                'gate_macro': False,
                'gate_fluxo': False,
                'emendada': True,
                'body_ratio_min': 0.70,
                'range_multiplier': 1.50,
                'min_range_forca': 7.0,
                'zona_tolerancia': 2.0,
            },
        },
        'parquet': '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet',
        'parquet_2024': '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet',
    },
]


# ================================================================
# EXECUÇÃO
# ================================================================

def main():
    """Roda a calibração de todas as instâncias SM1 operáveis."""
    
    print("=" * 70)
    print("  CALIBRAÇÃO SM1 — GRID SEARCH IN-SAMPLE (Passo 9)")
    print("  Período IS: Jul/2023 a Dez/2024")
    print("=" * 70)
    
    # Para o IS, precisamos concatenar 2023 + 2024 em um único Parquet temporário
    # OU rodar contra cada ano separadamente e combinar os trades.
    # Melhor abordagem: concatenar os Parquets em memória antes de rodar.
    
    import pandas as pd
    
    engine = GridSearchEngine(max_workers=2)  # Sandbox tem 2 cores
    
    results: List[CalibrationResult] = []
    
    for inst in INSTANCES:
        # Concatenar 2023 + 2024 em um Parquet temporário
        parquet_2023 = inst['parquet']
        parquet_2024 = inst['parquet_2024']
        
        df_2023 = pd.read_parquet(parquet_2023)
        df_2024 = pd.read_parquet(parquet_2024)
        df_is = pd.concat([df_2023, df_2024], ignore_index=True)
        df_is = df_is.sort_values(['date', 'time_start']).reset_index(drop=True)
        
        # Salvar temporariamente
        tmp_path = f"/tmp/IS_{inst['asset'].value}_{inst['id']}.parquet"
        df_is.to_parquet(tmp_path)
        
        # Calibrar
        result = engine.calibrate_instance(
            instance_id=inst['id'],
            strategy_module='sm1_a_classica',
            strategy_class='SM1Base',
            base_config=inst['base_config'],
            param_grid=inst['grid'],
            parquet_path=tmp_path,
            asset=inst['asset'],
        )
        
        results.append(result)
    
    # Gerar relatório consolidado
    print("\n\n" + "=" * 70)
    print("  RESUMO FINAL — CALIBRAÇÃO SM1")
    print("=" * 70)
    
    for r in results:
        print(f"  {r.instance_id}: {r.status} | "
              f"PF={r.calibrated_pf:.2f} | Trades={r.calibrated_trades}")
    
    # Salvar relatórios individuais
    output_dir = Path("/home/ubuntu/projeto_trading/framework/calibracao_resultados")
    output_dir.mkdir(exist_ok=True)
    
    for r in results:
        report = engine.generate_report(r)
        report_path = output_dir / f"CALIBRACAO_{r.instance_id}.md"
        report_path.write_text(report)
    
    # Salvar JSON com todos os resultados
    json_data = []
    for r in results:
        json_data.append({
            'instance_id': r.instance_id,
            'asset': r.asset,
            'status': r.status,
            'baseline_pf': r.baseline_pf,
            'baseline_trades': r.baseline_trades,
            'calibrated_pf': r.calibrated_pf,
            'calibrated_trades': r.calibrated_trades,
            'calibrated_win_rate': r.calibrated_win_rate,
            'calibrated_max_dd': r.calibrated_max_dd,
            'calibrated_net_pnl': r.calibrated_net_pnl,
            'default_params': r.default_params,
            'calibrated_params': {k: (float(v) if isinstance(v, (int, float)) else v) 
                                  for k, v in r.calibrated_params.items()},
            'grid_density_pct': r.grid_density_pct,
            'total_combinations': r.total_combinations,
        })
    
    json_path = output_dir / "SM1_calibracao_resultados.json"
    json_path.write_text(json.dumps(json_data, indent=2, ensure_ascii=False))
    
    print(f"\n  Relatórios salvos em: {output_dir}")
    print(f"  JSON consolidado: {json_path}")


if __name__ == "__main__":
    main()
