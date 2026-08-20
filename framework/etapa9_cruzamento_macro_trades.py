"""
Etapa 9 — Cruzamento: Contexto Macro × Performance dos Trades
================================================================
Agora que temos o contexto macro de cada dia (30 dias rolling),
vamos cruzar com os trades para provar que o Cérebro pode usar
essa informação para decidir quais instâncias operar.
"""

import sys
import numpy as np
import pandas as pd
from datetime import date

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)


def main():
    print("=" * 80)
    print("CRUZAMENTO: CONTEXTO MACRO × PERFORMANCE DOS TRADES")
    print("=" * 80)
    
    # Carregar contextos macro já calculados
    print("\n[1/3] Carregando contextos macro...")
    ctx_win = pd.read_csv('/home/ubuntu/projeto_trading/etapa9_win_contexto_macro.csv')
    ctx_wdo = pd.read_csv('/home/ubuntu/projeto_trading/etapa9_wdo_contexto_macro.csv')
    ctx_win['date'] = pd.to_datetime(ctx_win['date']).dt.date
    ctx_wdo['date'] = pd.to_datetime(ctx_wdo['date']).dt.date
    
    win_ctx_map = dict(zip(ctx_win['date'], ctx_win['context']))
    wdo_ctx_map = dict(zip(ctx_wdo['date'], ctx_wdo['context']))
    win_dir_map = dict(zip(ctx_win['date'], ctx_win['direction']))
    wdo_dir_map = dict(zip(ctx_wdo['date'], ctx_wdo['direction']))
    win_pos_map = dict(zip(ctx_win['date'], ctx_win['position_in_channel']))
    wdo_pos_map = dict(zip(ctx_wdo['date'], ctx_wdo['position_in_channel']))
    
    # Rodar backtest
    print("\n[2/3] Rodando backtest...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date']).sort_values(['date','bar_number']).reset_index(drop=True)
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date']).sort_values(['date','bar_number']).reset_index(drop=True)
    
    df_win.to_parquet('/tmp/win_macro.parquet')
    df_wdo.to_parquet('/tmp/wdo_macro.parquet')
    
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    config = {
        'parquet_win': '/tmp/win_macro.parquet',
        'parquet_wdo': '/tmp/wdo_macro.parquet',
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 2, 'max_positions_wdo': 2,
            'max_total_positions': 4, 'enable_precedence_rules': True,
            'enable_correlation_reduction': True, 'enable_regime_gate': False,
        },
    }
    
    runner = DualAssetRunner(config)
    result = runner.run()
    trades = result.get('trades', [])
    print(f"  Total trades: {len(trades)}")
    
    # Associar cada trade ao contexto macro do dia
    print("\n[3/3] Cruzando trades com contexto macro...")
    
    trade_records = []
    for t in trades:
        entry_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        is_win = 'WIN' in t.instance_id
        
        if is_win:
            ctx = win_ctx_map.get(entry_date, 'INDEFINIDO')
            direction = win_dir_map.get(entry_date, 'INDEFINIDO')
            pos_channel = win_pos_map.get(entry_date, 0.5)
        else:
            ctx = wdo_ctx_map.get(entry_date, 'INDEFINIDO')
            direction = wdo_dir_map.get(entry_date, 'INDEFINIDO')
            pos_channel = wdo_pos_map.get(entry_date, 0.5)
        
        trade_records.append({
            'instance_id': t.instance_id,
            'asset': 'WIN' if is_win else 'WDO',
            'date': entry_date,
            'net_pnl': t.net_pnl,
            'is_winner': t.net_pnl > 0,
            'context': ctx,
            'direction_30d': direction,
            'position_in_channel': pos_channel,
        })
    
    df = pd.DataFrame(trade_records)
    
    # === ANÁLISE ===
    print("\n\n" + "=" * 80)
    print("  PERFORMANCE POR CONTEXTO MACRO")
    print("=" * 80)
    
    for asset in ['WIN', 'WDO']:
        subset = df[df['asset'] == asset]
        print(f"\n\n  ═══ {asset} ═══")
        print(f"  {'Contexto':<25} {'Trades':>7} {'WR':>7} {'PnL/Trade':>10} {'PnL Total':>12}")
        print(f"  {'-'*25} {'-'*7} {'-'*7} {'-'*10} {'-'*12}")
        
        for ctx in subset['context'].value_counts().index:
            s = subset[subset['context'] == ctx]
            wr = s['is_winner'].mean() * 100
            pnl_med = s['net_pnl'].mean()
            pnl_tot = s['net_pnl'].sum()
            mark = "✅" if pnl_tot > 0 else "❌"
            print(f"  {mark} {ctx:<23} {len(s):>7} {wr:>6.1f}% {pnl_med:>10,.0f} {pnl_tot:>12,.0f}")
    
    # === PERFORMANCE POR DIREÇÃO MACRO ===
    print("\n\n" + "=" * 80)
    print("  PERFORMANCE POR DIREÇÃO MACRO (30 dias)")
    print("=" * 80)
    
    for asset in ['WIN', 'WDO']:
        subset = df[df['asset'] == asset]
        print(f"\n  {asset}:")
        print(f"  {'Direção 30d':<15} {'Trades':>7} {'WR':>7} {'PnL/Trade':>10} {'PnL Total':>12}")
        print(f"  {'-'*15} {'-'*7} {'-'*7} {'-'*10} {'-'*12}")
        
        for direction in ['ALTA', 'BAIXA', 'LATERAL']:
            s = subset[subset['direction_30d'] == direction]
            if len(s) == 0:
                continue
            wr = s['is_winner'].mean() * 100
            pnl_med = s['net_pnl'].mean()
            pnl_tot = s['net_pnl'].sum()
            print(f"  {direction:<15} {len(s):>7} {wr:>6.1f}% {pnl_med:>10,.0f} {pnl_tot:>12,.0f}")
    
    # === POR INSTÂNCIA × CONTEXTO ===
    print("\n\n" + "=" * 80)
    print("  TOP COMBINAÇÕES INSTÂNCIA × CONTEXTO (melhores e piores)")
    print("=" * 80)
    
    combos = []
    for (inst, ctx), group in df.groupby(['instance_id', 'context']):
        if len(group) < 5:  # Mínimo de 5 trades para ser relevante
            continue
        combos.append({
            'instance': inst,
            'context': ctx,
            'trades': len(group),
            'wr': group['is_winner'].mean() * 100,
            'pnl_total': group['net_pnl'].sum(),
            'pnl_medio': group['net_pnl'].mean(),
        })
    
    df_combos = pd.DataFrame(combos)
    
    # Top 15 melhores
    print("\n  TOP 15 MELHORES COMBINAÇÕES:")
    print(f"  {'Instância':<30} {'Contexto':<25} {'Trades':>6} {'WR':>6} {'PnL Total':>10}")
    print(f"  {'-'*30} {'-'*25} {'-'*6} {'-'*6} {'-'*10}")
    
    top = df_combos.nlargest(15, 'pnl_total')
    for _, row in top.iterrows():
        print(f"  {row['instance']:<30} {row['context']:<25} {row['trades']:>6} {row['wr']:>5.1f}% {row['pnl_total']:>10,.0f}")
    
    # Top 15 piores
    print("\n  TOP 15 PIORES COMBINAÇÕES:")
    print(f"  {'Instância':<30} {'Contexto':<25} {'Trades':>6} {'WR':>6} {'PnL Total':>10}")
    print(f"  {'-'*30} {'-'*25} {'-'*6} {'-'*6} {'-'*10}")
    
    bottom = df_combos.nsmallest(15, 'pnl_total')
    for _, row in bottom.iterrows():
        print(f"  {row['instance']:<30} {row['context']:<25} {row['trades']:>6} {row['wr']:>5.1f}% {row['pnl_total']:>10,.0f}")
    
    # === SIMULAÇÃO: VETAR PIORES COMBINAÇÕES ===
    print("\n\n" + "=" * 80)
    print("  SIMULAÇÃO: VETAR AS PIORES COMBINAÇÕES")
    print("=" * 80)
    
    baseline_pnl = df['net_pnl'].sum()
    baseline_trades = len(df)
    print(f"\n  BASELINE: {baseline_trades} trades | PnL: R$ {baseline_pnl:,.0f}")
    
    # Vetar todas as combinações com PnL negativo e >= 5 trades
    veto_combos = set()
    for _, row in df_combos[df_combos['pnl_total'] < 0].iterrows():
        veto_combos.add((row['instance'], row['context']))
    
    # Aplicar veto
    df['vetado'] = df.apply(lambda r: (r['instance_id'], r['context']) in veto_combos, axis=1)
    df_filtered = df[~df['vetado']]
    
    filtered_pnl = df_filtered['net_pnl'].sum()
    filtered_trades = len(df_filtered)
    filtered_wr = df_filtered['is_winner'].mean() * 100
    vetados = baseline_trades - filtered_trades
    
    print(f"  COM VETO: {filtered_trades} trades | PnL: R$ {filtered_pnl:,.0f} | WR: {filtered_wr:.1f}%")
    print(f"  Trades vetados: {vetados} ({vetados/baseline_trades*100:.1f}%)")
    print(f"  MELHORIA: +R$ {filtered_pnl - baseline_pnl:,.0f}")
    
    # Projeção
    pnl_per_day = filtered_pnl / 375
    pnl_18m = filtered_pnl
    print(f"\n  PnL/dia: R$ {pnl_per_day:,.0f}")
    print(f"  PnL/mês: R$ {pnl_18m/18:,.0f}")
    print(f"  PnL 18 meses: R$ {pnl_18m:,.0f}")
    
    print("\n" + "=" * 80)
    print("ANÁLISE CONCLUÍDA")
    print("=" * 80)


if __name__ == '__main__':
    main()
