"""
Relatório Mensal — Resultados mês a mês de cada estratégia aprovada
Extrai PnL, trades, WR e drawdown por mês para cada instância.
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import json
import pandas as pd
import numpy as np
from engines.backtest_runner import BacktestRunner
from strategies.sm1_a_classica import SM1Base as SM1AClassica
from strategies.sm2_trade_da_bunda import SM2Base as SM2TradeDaBunda
from strategies.sm3_momentum import SM3Base as SM3Momentum
from strategies.sm5_segunda_barra import SM5Base as SM5SegundaBarra
from core.models import Asset

# Meses IS representativos
IS_MONTHS = ['2023-03', '2023-07', '2023-11', '2024-02', '2024-06', '2024-10']
MONTH_NAMES = {
    '2023-03': 'Mar/2023', '2023-07': 'Jul/2023', '2023-11': 'Nov/2023',
    '2024-02': 'Fev/2024', '2024-06': 'Jun/2024', '2024-10': 'Out/2024'
}

DATA_DIR = '/home/ubuntu/projeto_trading/framework/calibracao_dados'

# Custos padrão
COSTS = {'slippage_pts': 0.5, 'commission_per_trade': 0.50}

def run_month_by_month(strategy_class, strat_config, parquet_path, asset_name, asset_enum):
    """Roda backtest mês a mês e retorna resultados por mês."""
    df_full = pd.read_parquet(parquet_path)
    
    # Garantir coluna de data
    if 'date' not in df_full.columns:
        if 'datetime' in df_full.columns:
            df_full['date'] = pd.to_datetime(df_full['datetime']).dt.date
        elif 'time_end' in df_full.columns:
            df_full['date'] = pd.to_datetime(df_full['time_end']).dt.date
    
    # Criar coluna year_month
    df_full['year_month'] = pd.to_datetime(df_full['date']).dt.to_period('M').astype(str)
    
    results_by_month = []
    
    for month in IS_MONTHS:
        df_month = df_full[df_full['year_month'] == month].copy()
        if len(df_month) == 0:
            results_by_month.append({
                'month': MONTH_NAMES[month],
                'trades': 0, 'pnl': 0, 'wr': 0, 'max_dd': 0
            })
            continue
        
        # Salvar temporariamente
        temp_path = f'/tmp/temp_month_{asset_name}_{month}.parquet'
        df_month.to_parquet(temp_path, index=False)
        
        # Criar strategy
        strategy = strategy_class(strat_config)
        
        # Rodar backtest com interface correta
        runner_config = {
            'parquet_path': temp_path,
            'asset': asset_enum,
            'strategies': [strategy],
        }
        runner = BacktestRunner(runner_config)
        results = runner.run()
        
        # Extrair métricas
        trades = results.get('total_trades', 0)
        pnl = results.get('equity_final', 0)
        wr = results.get('win_rate', 0) * 100 if results.get('win_rate', 0) <= 1 else results.get('win_rate', 0)
        max_dd = abs(results.get('max_drawdown', 0))
        
        results_by_month.append({
            'month': MONTH_NAMES[month],
            'trades': trades,
            'pnl': round(pnl, 2),
            'wr': round(wr, 1),
            'max_dd': round(max_dd, 2)
        })
    
    return results_by_month


def main():
    all_results = {}
    
    # ============================================================
    # SM1 WIN — A Clássica
    # ============================================================
    print("Rodando SM1 WIN...", flush=True)
    config_sm1_win = {
        'id': 'SM1_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'params': {
            'body_ratio_min': 0.65,
            'range_multiplier': 2.0,
            'regime_filter': None,
        },
        'stop': {'mult_atr': 0.3, 'mult_range': 0.3},
        'trailing': {'trigger_r': 1.0},
    }
    all_results['SM1 WIN'] = run_month_by_month(
        SM1AClassica, config_sm1_win,
        f'{DATA_DIR}/WIN_6MESES_REPRESENTATIVOS.parquet', 'WIN', Asset.WIN
    )
    
    # ============================================================
    # SM1 WDO — A Clássica
    # ============================================================
    print("Rodando SM1 WDO...", flush=True)
    config_sm1_wdo = {
        'id': 'SM1_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'params': {
            'body_ratio_min': 0.70,
            'range_multiplier': 2.0,
            'regime_filter': None,
        },
        'stop': {'mult_atr': 0.3, 'mult_range': 0.3},
        'trailing': {'trigger_r': 1.0},
    }
    all_results['SM1 WDO'] = run_month_by_month(
        SM1AClassica, config_sm1_wdo,
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', 'WDO', Asset.WDO
    )
    
    # ============================================================
    # SM2 WIN — Trade da Bunda
    # ============================================================
    print("Rodando SM2 WIN...", flush=True)
    config_sm2_win = {
        'id': 'SM2_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'params': {
            'max_candles_bandeira': 8,
            'max_depth_pct': 0.65,
        },
        'stop': {'mult_atr': 1.0, 'mult_range': 0.5},
        'trailing': {'trigger_r': 1.5},
    }
    all_results['SM2 WIN'] = run_month_by_month(
        SM2TradeDaBunda, config_sm2_win,
        f'{DATA_DIR}/WIN_6MESES_REPRESENTATIVOS.parquet', 'WIN', Asset.WIN
    )
    
    # ============================================================
    # SM2 WDO — Trade da Bunda
    # ============================================================
    print("Rodando SM2 WDO...", flush=True)
    config_sm2_wdo = {
        'id': 'SM2_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'params': {
            'max_candles_bandeira': 4,
            'max_depth_pct': 0.75,
        },
        'stop': {'mult_atr': 0.6, 'mult_range': 0.7},
        'trailing': {'trigger_r': 1.0},
    }
    all_results['SM2 WDO'] = run_month_by_month(
        SM2TradeDaBunda, config_sm2_wdo,
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', 'WDO', Asset.WDO
    )
    
    # ============================================================
    # SM3 WDO — Momentum
    # ============================================================
    print("Rodando SM3 WDO...", flush=True)
    config_sm3_wdo = {
        'id': 'SM3_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 2,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'params': {
            'limiar_assimetria': 4.0,
            'volatility_pct': 0.40,
            'stop_financeiro': 10.0,
        },
    }
    all_results['SM3 WDO'] = run_month_by_month(
        SM3Momentum, config_sm3_wdo,
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', 'WDO', Asset.WDO
    )
    
    # ============================================================
    # SM5 WIN — Segunda Barra (com boost)
    # ============================================================
    print("Rodando SM5 WIN...", flush=True)
    config_sm5_win = {
        'id': 'SM5_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 12,
        'allowed_directions': [1, -1],
        'params': {
            'tamanho_min_mult': 0.8,
            'body_ratio_min': 0.40,
            'stop_meia_barra_pct': 0.40,
            'min_payoff_ratio': 1.2,
            'boost_enabled': True,
            'boost_lot_size': 20,
            'boost_body_ratio_min': 0.50,
            'boost_stop_max_pct': 0.60,
            'boost_payoff_min': 1.5,
        },
    }
    all_results['SM5 WIN'] = run_month_by_month(
        SM5SegundaBarra, config_sm5_win,
        f'{DATA_DIR}/WIN_6MESES_REPRESENTATIVOS.parquet', 'WIN', Asset.WIN
    )
    
    # ============================================================
    # SM5 WDO — Segunda Barra (sem boost, 8 minis)
    # ============================================================
    print("Rodando SM5 WDO...", flush=True)
    config_sm5_wdo = {
        'id': 'SM5_WDO',
        'asset': Asset.WDO,
        'lot_size': 8,
        'max_daily_trades': 3,
        'time_stop_bars': 12,
        'allowed_directions': [1, -1],
        'params': {
            'tamanho_min_mult': 0.8,
            'body_ratio_min': 0.30,
            'stop_meia_barra_pct': 0.60,
            'min_payoff_ratio': 1.5,
            'boost_enabled': False,
        },
    }
    all_results['SM5 WDO'] = run_month_by_month(
        SM5SegundaBarra, config_sm5_wdo,
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', 'WDO', Asset.WDO
    )
    
    # Salvar resultados
    output_path = '/home/ubuntu/projeto_trading/framework/relatorio_mensal_resultados.json'
    with open(output_path, 'w') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    
    print(f"\nResultados salvos em: {output_path}", flush=True)
    
    # Imprimir resumo
    print("\n" + "="*80, flush=True)
    print("RESUMO MENSAL — TODAS AS ESTRATÉGIAS", flush=True)
    print("="*80, flush=True)
    
    for name, months in all_results.items():
        print(f"\n--- {name} ---", flush=True)
        total_pnl = 0
        total_trades = 0
        max_dd_global = 0
        for m in months:
            print(f"  {m['month']}: {m['trades']} trades | PnL R$ {m['pnl']:,.2f} | WR {m['wr']:.0f}% | MaxDD R$ {m['max_dd']:,.2f}", flush=True)
            total_pnl += m['pnl']
            total_trades += m['trades']
            max_dd_global = max(max_dd_global, m['max_dd'])
        print(f"  TOTAL: {total_trades} trades | PnL R$ {total_pnl:,.2f} | MaxDD R$ {max_dd_global:,.2f}", flush=True)


if __name__ == '__main__':
    main()
