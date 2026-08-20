"""
Simulação mês a mês das instâncias aprovadas da SM12 (Onda 5)
para gerar dados no formato do relatório de 4 ondas.
"""
import sys, json
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from engines.data_engine import DataEngine
from core.models import Asset
from strategies.sm12_spike_channel import (
    SM12_TFO, SM12_SpikeChannel, SM12_RetornoOrigem,
    SM12_MicroCanal, SM12_DuelingLines
)
import pandas as pd
from datetime import datetime

# Meses do período de teste (mesmos do relatório de 4 ondas)
MESES = [
    ('Mai/2024', '2024-05-01', '2024-05-31'),
    ('Ago/2024', '2024-08-01', '2024-08-31'),
    ('Out/2024', '2024-10-01', '2024-10-31'),
    ('Dez/2024', '2024-12-01', '2024-12-31'),
    ('Fev/2025', '2025-02-01', '2025-02-28'),
    ('Jul/2025', '2025-07-01', '2025-07-31'),
]

# Instâncias aprovadas com parâmetros calibrados
INSTANCES = [
    {
        'name': 'SM12.1 — Trend From Open',
        'class': SM12_TFO,
        'asset': Asset.WIN,
        'lot_size': 10,
        'params': {
            'spike_max_bar_index': 5, 'spike_body_pct': 0.5, 'spike_min_range_atr': 0.5,
            'stop_atr_mult': 0.8, 'target_rr': 2.5, 'time_stop_bars': 20,
            'spike_min_bars': 2, 'use_spike_midpoint_stop': True,
            'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
        }
    },
    {
        'name': 'SM12.1 — Trend From Open',
        'class': SM12_TFO,
        'asset': Asset.WDO,
        'lot_size': 10,
        'params': {
            'spike_max_bar_index': 5, 'spike_body_pct': 0.5, 'spike_min_range_atr': 0.5,
            'stop_atr_mult': 0.8, 'target_rr': 1.5, 'time_stop_bars': 15,
            'spike_min_bars': 2, 'use_spike_midpoint_stop': True,
            'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
        }
    },
    {
        'name': 'SM12.3 — Spike & Channel',
        'class': SM12_SpikeChannel,
        'asset': Asset.WIN,
        'lot_size': 10,
        'params': {
            'spike_min_bars': 3, 'spike_body_pct': 0.45, 'spike_min_range_atr': 0.7,
            'spike_same_dir_pct': 0.75, 'channel_min_bars': 6, 'pullback_max_depth_atr': 1.5,
            'stop_atr_mult': 1.2, 'target_rr': 2.5, 'tight_ema_side_pct': 0.65,
            'signal_min_body_pct': 0.3, 'signal_close_favor': True, 'use_measured_move': False,
            'trail_trigger_mult': 1.0, 'time_stop_bars': 25, 'expiracao_barras': 2,
            'veto_three_pushes': True, 'max_trades_per_channel': 2,
        }
    },
    {
        'name': 'SM12.3 — Spike & Channel',
        'class': SM12_SpikeChannel,
        'asset': Asset.WDO,
        'lot_size': 10,
        'params': {
            'spike_min_bars': 2, 'spike_body_pct': 0.55, 'spike_min_range_atr': 0.5,
            'spike_same_dir_pct': 0.75, 'channel_min_bars': 8, 'pullback_max_depth_atr': 1.5,
            'stop_atr_mult': 1.2, 'target_rr': 2.5, 'tight_ema_side_pct': 0.65,
            'signal_min_body_pct': 0.3, 'signal_close_favor': True, 'use_measured_move': False,
            'trail_trigger_mult': 1.0, 'time_stop_bars': 25, 'expiracao_barras': 2,
            'veto_three_pushes': True, 'max_trades_per_channel': 2,
        }
    },
    {
        'name': 'SM12.6 — Retorno à Origem',
        'class': SM12_RetornoOrigem,
        'asset': Asset.WIN,
        'lot_size': 10,
        'params': {
            'channel_min_bars': 10, 'channel_ema_side_pct': 0.55, 'max_bars_for_signal': 5,
            'stop_atr_mult': 1.2, 'target_rr': 2.5, 'time_stop_bars': 20,
            'tl_break_ema_cross': True, 'max_bars_for_tl_break': 20,
            'signal_min_body_pct': 0.3, 'use_origin_target': True,
            'trail_trigger_mult': 1.0, 'expiracao_barras': 3,
        }
    },
    {
        'name': 'SM12.2 — Micro Canal',
        'class': SM12_MicroCanal,
        'asset': Asset.WIN,
        'lot_size': 10,
        'params': {
            'micro_min_bars': 5, 'micro_max_bars': 8, 'micro_max_range_atr': 2.5,
            'stop_atr_mult': 1.2, 'target_rr': 2.0, 'use_micro_range_stop': False,
            'trail_trigger_mult': 1.0, 'expiracao_barras': 2, 'time_stop_bars': 20,
        }
    },
    {
        'name': 'SM12.4 — Dueling Lines',
        'class': SM12_DuelingLines,
        'asset': Asset.WDO,
        'lot_size': 10,
        'params': {
            'trend_min_bars': 12, 'trend_ema_side_pct': 0.6, 'wedge_min_bars': 4,
            'stop_atr_mult': 1.2, 'target_rr': 2.5, 'use_wedge_range_stop': False,
            'trail_trigger_mult': 1.0, 'time_stop_bars': 20, 'expiracao_barras': 2,
            'wedge_max_bars': 12, 'wedge_convergence_min': 0.25,
        }
    },
]

# Paths dos parquets
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

# Pré-carregar DataFrames
print("Carregando dados...")
df_win = pd.read_parquet(PARQUET_WIN)
df_wdo = pd.read_parquet(PARQUET_WDO)
print(f"  WIN: {len(df_win)} barras, WDO: {len(df_wdo)} barras")
print(f"  Colunas: {list(df_win.columns)[:10]}")

results = []

for inst in INSTANCES:
    asset_name = 'WIN' if inst['asset'] == Asset.WIN else 'WDO'
    df_full = df_win if inst['asset'] == Asset.WIN else df_wdo
    
    print(f"\n--- {inst['name']} ({asset_name}) ---")
    
    monthly_results = []
    total_trades = 0
    total_pnl = 0.0
    max_dd = 0.0
    total_wins = 0
    
    for mes_name, start, end in MESES:
        # Filtrar dados do mês
        date_col = 'date' if 'date' in df_full.columns else df_full.columns[0]
        mask = (df_full[date_col] >= start) & (df_full[date_col] <= end)
        df_mes = df_full[mask].copy()
        
        if len(df_mes) == 0:
            monthly_results.append({'mes': mes_name, 'trades': 0, 'resultado': 0, 'acertos': 0})
            continue
        
        # Criar instância da estratégia
        strat_config = {
            'id': f"sim_{inst['name']}_{asset_name}",
            'asset': inst['asset'],
            'description': inst['name'],
            'params': inst['params'],
            'max_daily_trades': 3,
            'allowed_directions': [1, -1],
            'lot_size': inst['lot_size'],
        }
        strategy = inst['class'](strat_config)
        
        # Configurar BacktestRunner
        parquet_path = PARQUET_WIN if inst['asset'] == Asset.WIN else PARQUET_WDO
        runner_config = {
            'parquet_path': parquet_path,
            'asset': inst['asset'],
            'strategies': [strategy],
            'verbose': False,
        }
        runner = BacktestRunner(runner_config)
        # Monkey-patch para usar apenas os dados do mês
        runner.data_engine.df = df_mes
        result = runner.run()
        
        trades_count = result.get('total_trades', 0)
        wins = result.get('total_wins', 0)
        # Calcular PnL a partir dos trades individuais
        trade_list = result.get('trades', [])
        pnl = sum(t.net_pnl for t in trade_list) if trade_list else 0
        wr = (wins / trades_count * 100) if trades_count > 0 else 0
        dd = result.get('max_drawdown', 0)
        
        monthly_results.append({
            'mes': mes_name,
            'trades': trades_count,
            'resultado': pnl,
            'acertos': wr
        })
        
        total_trades += trades_count
        total_pnl += pnl
        total_wins += wins
        if dd > max_dd:
            max_dd = dd
        
        print(f"  {mes_name}: {trades_count}t, R${pnl:+.0f}, WR={wr:.0f}%")
    
    total_wr = (total_wins / total_trades * 100) if total_trades > 0 else 0
    
    results.append({
        'name': inst['name'],
        'asset': asset_name,
        'lot_size': inst['lot_size'],
        'monthly': monthly_results,
        'total_trades': total_trades,
        'total_pnl': total_pnl,
        'max_dd': max_dd,
        'total_wr': total_wr,
        'media_mensal': total_pnl / 6
    })
    
    print(f"  TOTAL: {total_trades}t, R${total_pnl:+.0f}, WR={total_wr:.0f}%, MaxDD=R${max_dd:.0f}")

# Salvar resultado
with open('/home/ubuntu/projeto_trading/framework/sim_sm12_mensal_resultado.json', 'w') as f:
    json.dump(results, f, indent=2, default=str)

print("\n\n=== RESULTADO FINAL SALVO ===")
print(f"Total instâncias: {len(results)}")
total_eq = sum(r['total_pnl'] for r in results)
total_t = sum(r['total_trades'] for r in results)
print(f"Equity Total Onda 5: R${total_eq:+.0f}")
print(f"Trades Totais Onda 5: {total_t}")
print(f"Média Mensal Onda 5: R${total_eq/6:+.0f}")
