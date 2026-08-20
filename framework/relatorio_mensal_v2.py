"""
Relatório Mensal v2 — Roda backtest completo nos 6 meses e separa trades por mês.
Preserva aquecimento de indicadores e dá resultados reais.
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import json
import pandas as pd
import numpy as np
from engines.backtest_runner import BacktestRunner
from strategies.sm1_a_classica import SM1Base
from strategies.sm2_trade_da_bunda import SM2Base
from strategies.sm3_momentum import SM3Base
from strategies.sm5_segunda_barra import SM5Base
from core.models import Asset

DATA_DIR = '/home/ubuntu/projeto_trading/framework/calibracao_dados'

IS_MONTHS = ['2023-03', '2023-07', '2023-11', '2024-02', '2024-06', '2024-10']
MONTH_NAMES = {
    '2023-03': 'Mar/2023', '2023-07': 'Jul/2023', '2023-11': 'Nov/2023',
    '2024-02': 'Fev/2024', '2024-06': 'Jun/2024', '2024-10': 'Out/2024'
}


def run_full_and_split_by_month(strategy_class, strat_config, parquet_path, asset_enum):
    """Roda backtest completo e separa trades por mês de ocorrência."""
    
    # Criar strategy
    strategy = strategy_class(strat_config)
    
    # Rodar backtest completo
    runner_config = {
        'parquet_path': parquet_path,
        'asset': asset_enum,
        'strategies': [strategy],
    }
    runner = BacktestRunner(runner_config)
    results = runner.run()
    
    # Extrair lista de trades individuais
    trades_list = results.get('trades', [])
    
    # Se trades_list é uma lista de objetos Trade, extrair dados
    monthly_data = {m: {'trades': 0, 'pnl': 0.0, 'wins': 0, 'losses': 0, 'max_dd': 0.0} for m in IS_MONTHS}
    
    # Tentar acessar os trades do execution engine
    if hasattr(runner, 'exec_engine') and hasattr(runner.exec_engine, 'closed_positions'):
        positions = runner.exec_engine.closed_positions
    elif 'closed_positions' in results:
        positions = results['closed_positions']
    else:
        positions = []
    
    # Se não temos acesso direto aos trades, usar a equity curve
    if not positions and hasattr(runner, 'exec_engine'):
        positions = getattr(runner.exec_engine, 'trade_log', [])
    
    # Tentar via results keys
    print(f"  Results keys: {list(results.keys())}", flush=True)
    print(f"  Total trades: {results.get('total_trades', 0)}", flush=True)
    print(f"  Equity final: {results.get('equity_final', 0)}", flush=True)
    
    # Acessar trade_log do runner
    trade_log = []
    if hasattr(runner, 'trade_log'):
        trade_log = runner.trade_log
    elif hasattr(runner, 'exec_engine') and hasattr(runner.exec_engine, 'trade_log'):
        trade_log = runner.exec_engine.trade_log
    
    # Tentar acessar via metrics
    if not trade_log:
        # Verificar se há um atributo de trades no runner
        for attr in dir(runner):
            if 'trade' in attr.lower() or 'position' in attr.lower():
                val = getattr(runner, attr, None)
                if isinstance(val, list) and len(val) > 0:
                    trade_log = val
                    print(f"  Found trades in runner.{attr}: {len(val)} items", flush=True)
                    break
    
    if not trade_log:
        for attr in dir(runner.exec_engine):
            if 'trade' in attr.lower() or 'position' in attr.lower() or 'closed' in attr.lower():
                val = getattr(runner.exec_engine, attr, None)
                if isinstance(val, list) and len(val) > 0:
                    trade_log = val
                    print(f"  Found trades in exec_engine.{attr}: {len(val)} items", flush=True)
                    break
    
    print(f"  Trade log length: {len(trade_log)}", flush=True)
    
    if trade_log:
        # Separar por mês
        for trade in trade_log:
            # Determinar o mês do trade
            trade_date = None
            if hasattr(trade, 'entry_time'):
                trade_date = trade.entry_time
            elif hasattr(trade, 'entry_bar_time'):
                trade_date = trade.entry_bar_time
            elif hasattr(trade, 'open_time'):
                trade_date = trade.open_time
            elif isinstance(trade, dict):
                trade_date = trade.get('entry_time') or trade.get('date')
            
            if trade_date is None:
                continue
            
            # Converter para year-month
            if hasattr(trade_date, 'strftime'):
                ym = trade_date.strftime('%Y-%m')
            else:
                ym = str(trade_date)[:7]
            
            if ym not in monthly_data:
                continue
            
            # Extrair PnL
            pnl = 0
            if hasattr(trade, 'net_pnl'):
                pnl = trade.net_pnl
            elif hasattr(trade, 'pnl'):
                pnl = trade.pnl
            elif isinstance(trade, dict):
                pnl = trade.get('net_pnl', 0) or trade.get('pnl', 0)
            
            monthly_data[ym]['trades'] += 1
            monthly_data[ym]['pnl'] += pnl
            if pnl > 0:
                monthly_data[ym]['wins'] += 1
            else:
                monthly_data[ym]['losses'] += 1
    
    # Calcular WR e formatar resultado
    result_list = []
    for month in IS_MONTHS:
        d = monthly_data[month]
        wr = (d['wins'] / d['trades'] * 100) if d['trades'] > 0 else 0
        result_list.append({
            'month': MONTH_NAMES[month],
            'trades': d['trades'],
            'pnl': round(d['pnl'], 2),
            'wr': round(wr, 1),
        })
    
    # Totais
    total_trades = results.get('total_trades', 0)
    total_pnl = results.get('equity_final', 0)
    total_wr = results.get('win_rate', 0)
    if total_wr <= 1:
        total_wr *= 100
    max_dd = abs(results.get('max_drawdown', 0))
    
    return {
        'monthly': result_list,
        'total': {
            'trades': total_trades,
            'pnl': round(total_pnl, 2),
            'wr': round(total_wr, 1),
            'max_dd': round(max_dd, 2),
        }
    }


def main():
    all_results = {}
    
    # SM1 WIN
    print("Rodando SM1 WIN...", flush=True)
    config_sm1_win = {
        'id': 'SM1_WIN', 'asset': Asset.WIN, 'lot_size': 10,
        'max_daily_trades': 3, 'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'params': {'body_ratio_min': 0.65, 'range_multiplier': 2.0, 'regime_filter': None},
        'stop': {'mult_atr': 0.3, 'mult_range': 0.3},
        'trailing': {'trigger_r': 1.0},
    }
    all_results['SM1 WIN'] = run_full_and_split_by_month(
        SM1Base, config_sm1_win,
        f'{DATA_DIR}/WIN_6MESES_REPRESENTATIVOS.parquet', Asset.WIN
    )
    
    # SM1 WDO
    print("Rodando SM1 WDO...", flush=True)
    config_sm1_wdo = {
        'id': 'SM1_WDO', 'asset': Asset.WDO, 'lot_size': 10,
        'max_daily_trades': 3, 'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'params': {'body_ratio_min': 0.70, 'range_multiplier': 2.0, 'regime_filter': None},
        'stop': {'mult_atr': 0.3, 'mult_range': 0.3},
        'trailing': {'trigger_r': 1.0},
    }
    all_results['SM1 WDO'] = run_full_and_split_by_month(
        SM1Base, config_sm1_wdo,
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', Asset.WDO
    )
    
    # SM2 WIN
    print("Rodando SM2 WIN...", flush=True)
    config_sm2_win = {
        'id': 'SM2_WIN', 'asset': Asset.WIN, 'lot_size': 10,
        'max_daily_trades': 3, 'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'params': {'max_candles_bandeira': 8, 'max_depth_pct': 0.65},
        'stop': {'mult_atr': 1.0, 'mult_range': 0.5},
        'trailing': {'trigger_r': 1.5},
    }
    all_results['SM2 WIN'] = run_full_and_split_by_month(
        SM2Base, config_sm2_win,
        f'{DATA_DIR}/WIN_6MESES_REPRESENTATIVOS.parquet', Asset.WIN
    )
    
    # SM2 WDO
    print("Rodando SM2 WDO...", flush=True)
    config_sm2_wdo = {
        'id': 'SM2_WDO', 'asset': Asset.WDO, 'lot_size': 10,
        'max_daily_trades': 3, 'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'params': {'max_candles_bandeira': 4, 'max_depth_pct': 0.75},
        'stop': {'mult_atr': 0.6, 'mult_range': 0.7},
        'trailing': {'trigger_r': 1.0},
    }
    all_results['SM2 WDO'] = run_full_and_split_by_month(
        SM2Base, config_sm2_wdo,
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', Asset.WDO
    )
    
    # SM3 WDO
    print("Rodando SM3 WDO...", flush=True)
    config_sm3_wdo = {
        'id': 'SM3_WDO', 'asset': Asset.WDO, 'lot_size': 10,
        'max_daily_trades': 2, 'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'params': {'limiar_assimetria': 4.0, 'volatility_pct': 0.40, 'stop_financeiro': 10.0},
    }
    all_results['SM3 WDO'] = run_full_and_split_by_month(
        SM3Base, config_sm3_wdo,
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', Asset.WDO
    )
    
    # SM5 WIN (com boost)
    print("Rodando SM5 WIN...", flush=True)
    config_sm5_win = {
        'id': 'SM5_WIN', 'asset': Asset.WIN, 'lot_size': 10,
        'max_daily_trades': 3, 'time_stop_bars': 12,
        'allowed_directions': [1, -1],
        'params': {
            'tamanho_min_mult': 0.8, 'body_ratio_min': 0.40,
            'stop_meia_barra_pct': 0.40, 'min_payoff_ratio': 1.2,
            'boost_enabled': True, 'boost_lot_size': 20,
            'boost_body_ratio_min': 0.50, 'boost_stop_max_pct': 0.60, 'boost_payoff_min': 1.5,
        },
    }
    all_results['SM5 WIN'] = run_full_and_split_by_month(
        SM5Base, config_sm5_win,
        f'{DATA_DIR}/WIN_6MESES_REPRESENTATIVOS.parquet', Asset.WIN
    )
    
    # SM5 WDO (sem boost, 8 minis)
    print("Rodando SM5 WDO...", flush=True)
    config_sm5_wdo = {
        'id': 'SM5_WDO', 'asset': Asset.WDO, 'lot_size': 8,
        'max_daily_trades': 3, 'time_stop_bars': 12,
        'allowed_directions': [1, -1],
        'params': {
            'tamanho_min_mult': 0.8, 'body_ratio_min': 0.30,
            'stop_meia_barra_pct': 0.60, 'min_payoff_ratio': 1.5,
            'boost_enabled': False,
        },
    }
    all_results['SM5 WDO'] = run_full_and_split_by_month(
        SM5Base, config_sm5_wdo,
        f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet', Asset.WDO
    )
    
    # Salvar resultados
    output_path = '/home/ubuntu/projeto_trading/framework/relatorio_mensal_resultados_v2.json'
    with open(output_path, 'w') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    
    print(f"\nResultados salvos em: {output_path}", flush=True)
    
    # Imprimir resumo
    print("\n" + "="*80, flush=True)
    print("RESUMO MENSAL — TODAS AS ESTRATÉGIAS (6 MESES IS)", flush=True)
    print("="*80, flush=True)
    
    for name, data in all_results.items():
        print(f"\n{'='*40}", flush=True)
        print(f"  {name}", flush=True)
        print(f"{'='*40}", flush=True)
        for m in data['monthly']:
            pnl_str = f"R$ {m['pnl']:>+10,.2f}"
            print(f"  {m['month']}: {m['trades']:>2} trades | {pnl_str} | WR {m['wr']:>5.1f}%", flush=True)
        t = data['total']
        print(f"  {'─'*40}", flush=True)
        print(f"  TOTAL:    {t['trades']:>2} trades | R$ {t['pnl']:>+10,.2f} | WR {t['wr']:>5.1f}% | MaxDD R$ {t['max_dd']:,.2f}", flush=True)


if __name__ == '__main__':
    main()
