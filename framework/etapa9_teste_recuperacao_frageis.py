"""
Etapa 9 — Teste de Recuperação das Instâncias Frágeis
======================================================
Para cada instância frágil, vamos verificar:
1. Qual é o edge TEÓRICO do setup? (se o setup tem edge, é recuperável com recalibração)
2. O problema é o stop muito apertado? (testar com stop 2x mais largo)
3. O problema é o alvo muito ambicioso? (testar com alvo reduzido)
4. O problema é o filtro de entrada? (verificar quantos sinais são gerados vs executados)

Se o setup NÃO tem edge teórico em 18 meses, ele deve ser DESCARTADO.
Se tem edge mas com parâmetros diferentes, deve ser RECALIBRADO.
"""

import sys
import json
import pandas as pd
import numpy as np
from collections import defaultdict
from datetime import datetime
from copy import deepcopy

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances


def run_single_instance_backtest(instance, parquet_win, parquet_wdo):
    """Roda backtest com uma única instância (sem PM) para ver o resultado puro."""
    asset = 'WIN' if 'WIN' in instance.instance_id else 'WDO'
    
    config = {
        'strategies_win': [instance] if asset == 'WIN' else [],
        'strategies_wdo': [instance] if asset == 'WDO' else [],
        'parquet_win': parquet_win,
        'parquet_wdo': parquet_wdo,
        'portfolio_config': {
            'max_positions_win': 5,
            'max_positions_wdo': 5,
            'max_total_positions': 10,
            'enable_regime_gate': False,
        },
    }
    
    runner = DualAssetRunner(config)
    result = runner.run()
    return result


def main():
    print("=" * 70)
    print("  TESTE DE RECUPERAÇÃO — INSTÂNCIAS FRÁGEIS")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)
    
    # Preparar dados 18 meses
    win_23 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet')
    win_24 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet')
    win_all = pd.concat([win_23, win_24], ignore_index=True)
    win_path = '/tmp/WIN_18MESES_M5.parquet'
    win_all.to_parquet(win_path)
    
    wdo_23 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet')
    wdo_24 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet')
    wdo_all = pd.concat([wdo_23, wdo_24], ignore_index=True)
    wdo_path = '/tmp/WDO_18MESES_M5.parquet'
    wdo_all.to_parquet(wdo_path)
    
    # Criar todas as instâncias
    all_instances = create_cerebro_instances()
    
    frageis_ids = ['SM12_4_DL_WDO', 'SM3_2_MOMENTUM_VOLTADINHA_WDO', 
                   'SM6_1_PULLBACK_TREND_WIN', 'SM2_2_TDB_TREND_WDO', 'SM2_1_TDB_TREND_WIN']
    
    # Para cada instância frágil, rodar individualmente sem PM
    print("\n  TESTE 1: Resultado INDIVIDUAL (sem PM, sem conflitos)")
    print("  Se o resultado individual também é ruim, o setup é fraco.")
    print("  Se o resultado individual é bom mas o integrado é ruim, o PM está matando.")
    print("=" * 70)
    
    for inst_id in frageis_ids:
        instance = next((s for s in all_instances if s.instance_id == inst_id), None)
        if not instance:
            print(f"  {inst_id}: NÃO ENCONTRADA")
            continue
        
        result = run_single_instance_backtest(instance, win_path, wdo_path)
        trades = result.get('trades', [])
        
        if not trades:
            print(f"\n  {inst_id}: 0 TRADES (setup não gera sinais)")
            continue
        
        pnl = sum(t.net_pnl for t in trades)
        wins = [t for t in trades if t.net_pnl > 0]
        losses = [t for t in trades if t.net_pnl <= 0]
        wr = len(wins) / len(trades) * 100
        gp = sum(t.net_pnl for t in wins)
        gl = abs(sum(t.net_pnl for t in losses))
        pf = gp / gl if gl > 0 else 0
        avg_win = np.mean([t.net_pnl for t in wins]) if wins else 0
        avg_loss = np.mean([abs(t.net_pnl) for t in losses]) if losses else 0
        
        # Meses positivos
        monthly = defaultdict(float)
        for t in trades:
            monthly[t.entry_time.strftime('%Y-%m')] += t.net_pnl
        meses_pos = sum(1 for v in monthly.values() if v > 0)
        
        # Verificar parâmetros
        params = instance.params if hasattr(instance, 'params') else {}
        stop = params.get('stop_loss', params.get('stop_pts', 'N/A'))
        target = params.get('take_profit', params.get('target_pts', 'N/A'))
        
        print(f"\n  {'─'*60}")
        print(f"  {inst_id} (INDIVIDUAL, sem PM)")
        print(f"  {'─'*60}")
        print(f"  Params: stop={stop}, target={target}")
        print(f"  Trades: {len(trades)} | WR: {wr:.1f}% | PF: {pf:.2f}")
        print(f"  PnL: R$ {pnl:,.2f} | AvgWin: R$ {avg_win:,.2f} | AvgLoss: R$ {avg_loss:,.2f}")
        print(f"  Payoff (AvgW/AvgL): {avg_win/avg_loss:.2f}" if avg_loss > 0 else "  Payoff: N/A")
        print(f"  Meses positivos: {meses_pos}/{len(monthly)}")
        
        # Veredicto
        if pf >= 1.30:
            print(f"  >>> VEREDICTO: SETUP TEM EDGE! PF {pf:.2f} >= 1.30. Problema é o PM.")
        elif pf >= 1.00:
            print(f"  >>> VEREDICTO: SETUP MARGINAL. PF {pf:.2f}. Pode ser recuperável com recalibração.")
        else:
            print(f"  >>> VEREDICTO: SETUP FRACO. PF {pf:.2f} < 1.00. NÃO tem edge nos 18 meses.")
    
    # --- TESTE 2: Verificar se as robustas também perdem individualmente ---
    print("\n\n" + "=" * 70)
    print("  CONTROLE: INSTÂNCIAS ROBUSTAS (individual, sem PM)")
    print("=" * 70)
    
    robustas_ids = ['SM12_6_RO_WIN', 'SM5_1_SEGUNDA_BARRA_WIN', 'SM12_2_MC_WIN']
    
    for inst_id in robustas_ids:
        instance = next((s for s in all_instances if s.instance_id == inst_id), None)
        if not instance:
            continue
        
        result = run_single_instance_backtest(instance, win_path, wdo_path)
        trades = result.get('trades', [])
        
        if not trades:
            continue
        
        pnl = sum(t.net_pnl for t in trades)
        wins = [t for t in trades if t.net_pnl > 0]
        losses = [t for t in trades if t.net_pnl <= 0]
        wr = len(wins) / len(trades) * 100
        gp = sum(t.net_pnl for t in wins)
        gl = abs(sum(t.net_pnl for t in losses))
        pf = gp / gl if gl > 0 else 0
        avg_win = np.mean([t.net_pnl for t in wins]) if wins else 0
        avg_loss = np.mean([abs(t.net_pnl) for t in losses]) if losses else 0
        
        print(f"\n  {inst_id}: {len(trades)} trades | WR {wr:.1f}% | PF {pf:.2f} | PnL R$ {pnl:,.2f} | Payoff {avg_win/avg_loss:.2f}" if avg_loss > 0 else f"\n  {inst_id}: {len(trades)} trades")


if __name__ == '__main__':
    main()
