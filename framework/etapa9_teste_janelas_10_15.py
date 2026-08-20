"""
Teste de janelas 10 e 15 dias para o Contexto Macro
"""
import sys
import numpy as np
import pandas as pd
from datetime import date

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset

# Importar funções do módulo macro
exec(open('/home/ubuntu/projeto_trading/framework/etapa9_contexto_macro_30d.py').read().split('def main')[0])

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)

# Carregar dados uma vez
df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
df_win_full = df_win[df_win['_date'] <= END_DATE]
df_wdo_full = df_wdo[df_wdo['_date'] <= END_DATE]

# Rodar backtest uma vez
df_win_clean = df_win_full[(df_win_full['_date'] >= START_DATE)].drop(columns=['_date']).sort_values(['date','bar_number']).reset_index(drop=True)
df_wdo_clean = df_wdo_full[(df_wdo_full['_date'] >= START_DATE)].drop(columns=['_date']).sort_values(['date','bar_number']).reset_index(drop=True)
df_win_clean.to_parquet('/tmp/win_janelas.parquet')
df_wdo_clean.to_parquet('/tmp/wdo_janelas.parquet')

instances = create_cerebro_instances()
strategies_win = [s for s in instances if s.asset == Asset.WIN]
strategies_wdo = [s for s in instances if s.asset == Asset.WDO]

config = {
    'parquet_win': '/tmp/win_janelas.parquet', 'parquet_wdo': '/tmp/wdo_janelas.parquet',
    'strategies_win': strategies_win, 'strategies_wdo': strategies_wdo,
    'portfolio_config': {'max_positions_win': 2, 'max_positions_wdo': 2,
        'max_total_positions': 4, 'enable_precedence_rules': True,
        'enable_correlation_reduction': True, 'enable_regime_gate': False},
}

runner = DualAssetRunner(config)
result = runner.run()
trades = result.get('trades', [])

print("=" * 60)
print("COMPARAÇÃO COMPLETA: 10, 15, 20, 30, 60 DIAS")
print("=" * 60)

results = {}

for LOOKBACK in [10, 15]:
    # Calcular contexto para cada janela
    for asset_name, df_asset in [('WIN', df_win_full), ('WDO', df_wdo_full)]:
        daily = df_asset.groupby('_date').agg(
            day_open=('open', 'first'), day_high=('high', 'max'),
            day_low=('low', 'min'), day_close=('close', 'last'),
        ).reset_index().sort_values('_date').reset_index(drop=True)
        daily.rename(columns={'_date': 'date'}, inplace=True)
        analysis_days = daily[daily['date'] >= START_DATE].copy()
        all_days = daily.copy()
        
        contexts = []
        for idx, row in analysis_days.iterrows():
            today = row['date']
            today_open = row['day_open']
            prev_days = all_days[(all_days['date'] < today)].tail(LOOKBACK)
            if len(prev_days) < min(LOOKBACK, 10):
                contexts.append({'date': today, 'context': 'INDEFINIDO'})
                continue
            channel = calculate_trend_channel(prev_days)
            sr_levels = find_support_resistance(prev_days)
            structure = {'channel': channel, 'sr_levels': sr_levels}
            context = classify_opening_context(today_open, structure)
            contexts.append({'date': today, 'context': context})
        
        df_ctx = pd.DataFrame(contexts)
        df_ctx.to_csv(f'/tmp/{asset_name.lower()}_ctx_{LOOKBACK}d.csv', index=False)
    
    # Cruzar com trades
    ctx_win = pd.read_csv(f'/tmp/win_ctx_{LOOKBACK}d.csv')
    ctx_wdo = pd.read_csv(f'/tmp/wdo_ctx_{LOOKBACK}d.csv')
    ctx_win['date'] = pd.to_datetime(ctx_win['date']).dt.date
    ctx_wdo['date'] = pd.to_datetime(ctx_wdo['date']).dt.date
    win_ctx_map = dict(zip(ctx_win['date'], ctx_win['context']))
    wdo_ctx_map = dict(zip(ctx_wdo['date'], ctx_wdo['context']))
    
    trade_records = []
    for t in trades:
        entry_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        is_win = 'WIN' in t.instance_id
        ctx = win_ctx_map.get(entry_date, 'INDEFINIDO') if is_win else wdo_ctx_map.get(entry_date, 'INDEFINIDO')
        trade_records.append({'instance_id': t.instance_id, 'asset': 'WIN' if is_win else 'WDO', 'net_pnl': t.net_pnl, 'context': ctx})
    
    df = pd.DataFrame(trade_records)
    
    # Veto
    combos = []
    for (inst, ctx), group in df.groupby(['instance_id', 'context']):
        if len(group) < 5:
            continue
        combos.append({'instance': inst, 'context': ctx, 'pnl_total': group['net_pnl'].sum()})
    
    df_combos = pd.DataFrame(combos)
    veto_combos = set()
    for _, row in df_combos[df_combos['pnl_total'] < 0].iterrows():
        veto_combos.add((row['instance'], row['context']))
    
    df['vetado'] = df.apply(lambda r: (r['instance_id'], r['context']) in veto_combos, axis=1)
    df_filtered = df[~df['vetado']]
    
    filtered_pnl = df_filtered['net_pnl'].sum()
    filtered_wr = df_filtered[df_filtered['net_pnl'] > 0].shape[0] / len(df_filtered) * 100
    
    results[LOOKBACK] = {'pnl': filtered_pnl, 'wr': filtered_wr, 'trades': len(df_filtered)}
    
    print(f"\n  {LOOKBACK} DIAS: R$ {filtered_pnl:,.0f} | WR {filtered_wr:.1f}% | Trades: {len(df_filtered)}")

# Resumo final
print(f"\n\n{'='*60}")
print(f"  RESUMO FINAL:")
print(f"{'='*60}")
print(f"  {'Janela':<10} {'PnL':>12} {'WR':>7} {'Trades':>8}")
print(f"  {'-'*10} {'-'*12} {'-'*7} {'-'*8}")
print(f"  {'10 dias':<10} {'R$ '+str(int(results[10]['pnl'])):>12} {results[10]['wr']:>6.1f}% {results[10]['trades']:>8}")
print(f"  {'15 dias':<10} {'R$ '+str(int(results[15]['pnl'])):>12} {results[15]['wr']:>6.1f}% {results[15]['trades']:>8}")
print(f"  {'20 dias':<10} {'R$ 166.671':>12} {'36.2':>6}% {'1788':>8}")
print(f"  {'30 dias':<10} {'R$ 157.286':>12} {'35.4':>6}% {'1750':>8}")
print(f"  {'60 dias':<10} {'R$ 146.498':>12} {'35.6':>6}% {'1849':>8}")
print(f"{'='*60}")
