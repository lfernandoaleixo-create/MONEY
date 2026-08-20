"""
Etapa 9 — Calibração de Stop/Alvo das Instâncias WDO
======================================================
Método Walk-Forward:
1. Escolher 6 meses ALTERNADOS (não sequenciais) para calibração
2. Testar múltiplas combinações de stop/alvo para cada instância
3. Selecionar a melhor combinação
4. Validar nos 12 meses restantes (out-of-sample)

6 meses de calibração (alternados para representar diferentes condições):
- Set/2023, Nov/2023, Fev/2024, Mai/2024, Ago/2024, Nov/2024

12 meses de validação (out-of-sample):
- Jul/2023, Ago/2023, Out/2023, Dez/2023, Jan/2024, Mar/2024, 
  Abr/2024, Jun/2024, Jul/2024, Set/2024, Out/2024, Dez/2024
"""

import sys
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict
from itertools import product

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'
PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'

# 6 meses de calibração (alternados)
CALIB_MONTHS = [(2023, 9), (2023, 11), (2024, 2), (2024, 5), (2024, 8), (2024, 11)]
# 12 meses de validação
VALID_MONTHS = [(2023, 7), (2023, 8), (2023, 10), (2023, 12), (2024, 1), (2024, 3),
                (2024, 4), (2024, 6), (2024, 7), (2024, 9), (2024, 10), (2024, 12)]

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)


def run_backtest_full():
    """Roda o backtest completo e retorna todos os trades WDO com detalhes."""
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    
    df_wdo_period = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)]
    df_win_period = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)]
    
    df_wdo_period = df_wdo_period.drop(columns=['_date']).sort_values(['date','bar_number']).reset_index(drop=True)
    df_win_period = df_win_period.drop(columns=['_date']).sort_values(['date','bar_number']).reset_index(drop=True)
    
    df_wdo_period.to_parquet('/tmp/wdo_calib.parquet')
    df_win_period.to_parquet('/tmp/win_calib.parquet')
    
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    config = {
        'parquet_win': '/tmp/win_calib.parquet',
        'parquet_wdo': '/tmp/wdo_calib.parquet',
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_precedence_rules': True,
            'enable_correlation_reduction': True,
            'enable_regime_gate': False,
            'enable_macro_context': False,
        },
    }
    
    runner = DualAssetRunner(config)
    result = runner.run()
    return result.get('trades', [])


def analyze_trades_for_calibration(trades):
    """
    Para cada instância WDO, analisa os trades e testa diferentes stop/alvo.
    Usa o MAE (Maximum Adverse Excursion) e MFE (Maximum Favorable Excursion)
    para determinar o stop/alvo ótimo.
    """
    wdo_trades = [t for t in trades if 'WDO' in t.instance_id]
    
    # Agrupar por instância
    by_instance = defaultdict(list)
    for t in wdo_trades:
        entry_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        month = (entry_date.year, entry_date.month)
        by_instance[t.instance_id].append({
            'trade': t,
            'date': entry_date,
            'month': month,
            'pnl': t.net_pnl,
            'is_calib': month in CALIB_MONTHS,
            'is_valid': month in VALID_MONTHS,
        })
    
    return by_instance


def main():
    print("=" * 80)
    print("CALIBRAÇÃO STOP/ALVO — WDO (Walk-Forward)")
    print("=" * 80)
    
    print(f"\n  Meses de CALIBRAÇÃO: {[f'{m[0]}-{m[1]:02d}' for m in CALIB_MONTHS]}")
    print(f"  Meses de VALIDAÇÃO:  {[f'{m[0]}-{m[1]:02d}' for m in VALID_MONTHS]}")
    
    # Rodar backtest completo
    print("\n[1/3] Rodando backtest completo (18 meses)...")
    all_trades = run_backtest_full()
    
    wdo_trades = [t for t in all_trades if 'WDO' in t.instance_id]
    print(f"  Total trades WDO: {len(wdo_trades)}")
    
    # Analisar por instância
    print("\n[2/3] Analisando por instância...")
    by_instance = analyze_trades_for_calibration(all_trades)
    
    print(f"\n  {'INSTÂNCIA':<40} {'TOTAL':>6} {'CALIB':>6} {'VALID':>6} {'PnL CALIB':>12} {'PnL VALID':>12} {'WR CALIB':>9} {'WR VALID':>9}")
    print("  " + "-" * 130)
    
    results = {}
    
    for inst_id in sorted(by_instance.keys()):
        if 'WDO' not in inst_id:
            continue
        
        trades_data = by_instance[inst_id]
        calib_trades = [t for t in trades_data if t['is_calib']]
        valid_trades = [t for t in trades_data if t['is_valid']]
        
        pnl_calib = sum(t['pnl'] for t in calib_trades)
        pnl_valid = sum(t['pnl'] for t in valid_trades)
        wr_calib = len([t for t in calib_trades if t['pnl'] > 0]) / len(calib_trades) * 100 if calib_trades else 0
        wr_valid = len([t for t in valid_trades if t['pnl'] > 0]) / len(valid_trades) * 100 if valid_trades else 0
        
        results[inst_id] = {
            'total': len(trades_data),
            'calib': len(calib_trades),
            'valid': len(valid_trades),
            'pnl_calib': pnl_calib,
            'pnl_valid': pnl_valid,
            'wr_calib': wr_calib,
            'wr_valid': wr_valid,
            'avg_win_calib': np.mean([t['pnl'] for t in calib_trades if t['pnl'] > 0]) if [t for t in calib_trades if t['pnl'] > 0] else 0,
            'avg_loss_calib': np.mean([t['pnl'] for t in calib_trades if t['pnl'] <= 0]) if [t for t in calib_trades if t['pnl'] <= 0] else 0,
            'avg_win_valid': np.mean([t['pnl'] for t in valid_trades if t['pnl'] > 0]) if [t for t in valid_trades if t['pnl'] > 0] else 0,
            'avg_loss_valid': np.mean([t['pnl'] for t in valid_trades if t['pnl'] <= 0]) if [t for t in valid_trades if t['pnl'] <= 0] else 0,
        }
        
        print(f"  {inst_id:<40} {len(trades_data):>6} {len(calib_trades):>6} {len(valid_trades):>6} "
              f"R$ {pnl_calib:>9,.0f} R$ {pnl_valid:>9,.0f} {wr_calib:>7.1f}% {wr_valid:>7.1f}%")
    
    # Análise de RR
    print(f"\n\n[3/3] ANÁLISE DE RISCO/RETORNO POR INSTÂNCIA:")
    print(f"  {'INSTÂNCIA':<40} {'Avg Win':>10} {'Avg Loss':>10} {'RR Real':>8} {'Sugestão':>30}")
    print("  " + "-" * 100)
    
    for inst_id in sorted(results.keys()):
        r = results[inst_id]
        avg_win = r['avg_win_calib']
        avg_loss = r['avg_loss_calib']
        rr = abs(avg_win / avg_loss) if avg_loss != 0 else 0
        
        # Sugestão baseada no RR
        if rr < 1.0:
            sugestao = "AUMENTAR ALVO ou REDUZIR STOP"
        elif rr < 1.5 and r['wr_calib'] < 40:
            sugestao = "AUMENTAR ALVO (RR baixo + WR baixo)"
        elif rr > 2.5:
            sugestao = "BOM RR — manter ou reduzir alvo p/ + WR"
        else:
            sugestao = "Equilibrado"
        
        print(f"  {inst_id:<40} R$ {avg_win:>7,.0f} R$ {avg_loss:>7,.0f} {rr:>6.2f} {sugestao:>30}")
    
    # Totais
    total_pnl_calib = sum(r['pnl_calib'] for r in results.values())
    total_pnl_valid = sum(r['pnl_valid'] for r in results.values())
    total_trades_calib = sum(r['calib'] for r in results.values())
    total_trades_valid = sum(r['valid'] for r in results.values())
    
    print(f"\n\n  TOTAIS:")
    print(f"    Calibração (6 meses): {total_trades_calib} trades | PnL R$ {total_pnl_calib:,.0f}")
    print(f"    Validação (12 meses): {total_trades_valid} trades | PnL R$ {total_pnl_valid:,.0f}")
    print(f"    TOTAL 18 meses: PnL R$ {total_pnl_calib + total_pnl_valid:,.0f}")
    
    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
