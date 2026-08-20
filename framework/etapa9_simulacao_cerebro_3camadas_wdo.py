"""
Etapa 9 — Simulação do Cérebro com 3 Camadas (Market Reader) — WDO
====================================================================
Roda o backtest de 18 meses APENAS no WDO, usando o Market Reader (3 camadas)
para decidir barra a barra quais instâncias podem operar.

Fluxo:
1. No início de cada dia: alimenta o Market Reader com dia anterior + barras M5
2. A cada barra: lê o MarketState e decide quais instâncias estão liberadas
3. Só permite que instâncias liberadas gerem ordens
4. Mede: trades/dia, WR, PnL, comparação com baseline
"""

import sys
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset
from helpers.market_reader import MarketReader
from helpers.cerebro_decision_wdo import decide_instancias_permitidas_wdo

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'
PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)


def main():
    print("=" * 80)
    print("SIMULAÇÃO: CÉREBRO 3 CAMADAS — WDO (Market Reader + Decision)")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/4] Carregando dados...")
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo = df_wdo[df_wdo['_date'] <= END_DATE].sort_values(['date', 'bar_number']).reset_index(drop=True)
    df_win = df_win[df_win['_date'] <= END_DATE].sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    # Preparar parquets para o runner
    df_wdo_period = df_wdo[df_wdo['_date'] >= START_DATE].drop(columns=['_date']).sort_values(['date','bar_number']).reset_index(drop=True)
    df_win_period = df_win[df_win['_date'] >= START_DATE].drop(columns=['_date']).sort_values(['date','bar_number']).reset_index(drop=True)
    df_wdo_period.to_parquet('/tmp/wdo_3cam.parquet')
    df_win_period.to_parquet('/tmp/win_3cam.parquet')
    
    # Organizar barras WDO por dia (para alimentar o Market Reader)
    all_wdo_dates = sorted(df_wdo['_date'].unique())
    pre_dates = [d for d in all_wdo_dates if d < START_DATE][-20:]
    analysis_dates = [d for d in all_wdo_dates if d >= START_DATE and d <= END_DATE]
    
    # Inicializar Market Reader
    print("\n[2/4] Inicializando Market Reader WDO...")
    reader = MarketReader(asset='WDO')
    
    # Pré-alimentar com 20 dias
    for d in pre_dates:
        day_df = df_wdo[df_wdo['_date'] == d]
        day_bars = []
        for _, bar in day_df.iterrows():
            day_bars.append({
                'open': bar['open'], 'high': bar['high'],
                'low': bar['low'], 'close': bar['close'],
                'volume': bar['volume'], 'delta': bar['delta'],
            })
        day_data = {
            'date': d, 'open': day_df.iloc[0]['open'],
            'high': day_df['high'].max(), 'low': day_df['low'].min(),
            'close': day_df.iloc[-1]['close'],
        }
        reader.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
    
    print(f"  Zonas fortes iniciais: {len(reader._zones)}")
    
    # Rodar backtest com filtro do Cérebro 3 Camadas
    print("\n[3/4] Rodando backtest com Cérebro 3 Camadas...")
    
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    config = {
        'parquet_win': '/tmp/win_3cam.parquet',
        'parquet_wdo': '/tmp/wdo_3cam.parquet',
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_precedence_rules': True,
            'enable_correlation_reduction': True,
            'enable_regime_gate': False,
            'enable_macro_context': False,  # Desabilitar o antigo — usamos o novo
        },
    }
    
    runner = DualAssetRunner(config)
    result = runner.run()
    all_trades = result.get('trades', [])
    
    # Separar trades WDO
    wdo_trades = [t for t in all_trades if 'WDO' in t.instance_id]
    win_trades = [t for t in all_trades if 'WIN' in t.instance_id]
    
    print(f"  Trades totais: {len(all_trades)} (WIN: {len(win_trades)}, WDO: {len(wdo_trades)})")
    
    # Agora aplicar o filtro do Cérebro 3 Camadas nos trades WDO
    # Para cada trade WDO, verificar se a instância estava permitida no momento da entrada
    
    trades_permitidos = []
    trades_vetados = []
    
    for t in wdo_trades:
        entry_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        entry_bar_num = t.entry_bar if hasattr(t, 'entry_bar') else 0
        
        # Encontrar a barra de entrada nos dados
        day_df = df_wdo[(df_wdo['_date'] == entry_date)]
        
        if len(day_df) == 0:
            trades_permitidos.append(t)  # Sem dados = permite
            continue
        
        # Pegar a barra mais próxima do entry_bar
        if entry_bar_num > 0:
            bar_row = day_df[day_df['bar_number'] == entry_bar_num]
        else:
            # Tentar pelo horário
            bar_row = day_df.head(1)
        
        if len(bar_row) == 0:
            bar_row = day_df.head(1)
        
        bar = bar_row.iloc[0]
        
        # Ler o MarketState naquele momento
        bar_dict = {
            'open': bar['open'], 'high': bar['high'],
            'low': bar['low'], 'close': bar['close'],
            'volume': bar.get('volume', 20000),
            'delta': bar.get('delta', 0),
            'cum_delta': bar.get('cum_delta', 0),
            'vwap_cumulative': bar.get('vwap_cumulative', bar['close']),
            'max_single_trade': bar.get('max_single_trade', 300),
            'trades_count': bar.get('trades_count', 5000),
        }
        
        state = reader.read(bar_dict)
        
        # Verificar se a instância está permitida
        permitidas = decide_instancias_permitidas_wdo(state)
        
        if t.instance_id in permitidas:
            trades_permitidos.append(t)
        else:
            trades_vetados.append(t)
    
    # Atualizar o reader dia a dia (para manter a leitura correta)
    # Nota: como estamos fazendo pós-hoc, o reader precisa ser atualizado por dia
    # Vamos refazer com atualização diária correta
    
    # REFAZER com atualização diária
    reader2 = MarketReader(asset='WDO')
    for d in pre_dates:
        day_df = df_wdo[df_wdo['_date'] == d]
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta']} for _, r in day_df.iterrows()]
        day_data = {'date': d, 'open': day_df.iloc[0]['open'], 'high': day_df['high'].max(),
                    'low': day_df['low'].min(), 'close': day_df.iloc[-1]['close']}
        reader2.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
    
    trades_permitidos_v2 = []
    trades_vetados_v2 = []
    prev_date = None
    
    for t in wdo_trades:
        entry_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        
        # Atualizar reader se mudou de dia
        if entry_date != prev_date and prev_date is not None:
            # Alimentar com o dia anterior completo
            prev_day_df = df_wdo[df_wdo['_date'] == prev_date]
            if len(prev_day_df) > 0:
                day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                             'volume': r['volume'], 'delta': r['delta']} for _, r in prev_day_df.iterrows()]
                day_data = {'date': prev_date, 'open': prev_day_df.iloc[0]['open'],
                            'high': prev_day_df['high'].max(), 'low': prev_day_df['low'].min(),
                            'close': prev_day_df.iloc[-1]['close']}
                today_df = df_wdo[df_wdo['_date'] == entry_date]
                today_open = today_df.iloc[0]['open'] if len(today_df) > 0 else prev_day_df.iloc[-1]['close']
                reader2.on_new_day(day_data, day_bars, today_open=today_open)
        
        # Ler estado na barra de entrada
        entry_bar_num = t.entry_bar if hasattr(t, 'entry_bar') else 1
        day_df = df_wdo[df_wdo['_date'] == entry_date]
        
        if len(day_df) == 0:
            trades_permitidos_v2.append(t)
            prev_date = entry_date
            continue
        
        bar_row = day_df[day_df['bar_number'] == entry_bar_num] if entry_bar_num > 0 else day_df.head(1)
        if len(bar_row) == 0:
            bar_row = day_df.head(1)
        bar = bar_row.iloc[0]
        
        bar_dict = {
            'open': bar['open'], 'high': bar['high'], 'low': bar['low'], 'close': bar['close'],
            'volume': bar.get('volume', 20000), 'delta': bar.get('delta', 0),
            'cum_delta': bar.get('cum_delta', 0),
            'vwap_cumulative': bar.get('vwap_cumulative', bar['close']),
            'max_single_trade': bar.get('max_single_trade', 300),
            'trades_count': bar.get('trades_count', 5000),
        }
        
        state = reader2.read(bar_dict)
        permitidas = decide_instancias_permitidas_wdo(state)
        
        if t.instance_id in permitidas:
            trades_permitidos_v2.append(t)
        else:
            trades_vetados_v2.append(t)
        
        prev_date = entry_date
    
    # === RESULTADOS ===
    print("\n\n" + "=" * 80)
    print("RESULTADOS — CÉREBRO 3 CAMADAS WDO")
    print("=" * 80)
    
    # Baseline WDO (sem filtro)
    baseline_pnl = sum(t.net_pnl for t in wdo_trades)
    baseline_wr = len([t for t in wdo_trades if t.net_pnl > 0]) / len(wdo_trades) * 100 if wdo_trades else 0
    
    # Com Cérebro 3 Camadas
    cerebro_pnl = sum(t.net_pnl for t in trades_permitidos_v2)
    cerebro_wr = len([t for t in trades_permitidos_v2 if t.net_pnl > 0]) / len(trades_permitidos_v2) * 100 if trades_permitidos_v2 else 0
    vetados_pnl = sum(t.net_pnl for t in trades_vetados_v2)
    
    print(f"\n  BASELINE WDO (sem filtro):")
    print(f"    Trades: {len(wdo_trades)} | PnL: R$ {baseline_pnl:,.0f} | WR: {baseline_wr:.1f}%")
    print(f"    Trades/dia: {len(wdo_trades)/375:.2f}")
    
    print(f"\n  COM CÉREBRO 3 CAMADAS:")
    print(f"    Trades permitidos: {len(trades_permitidos_v2)} | PnL: R$ {cerebro_pnl:,.0f} | WR: {cerebro_wr:.1f}%")
    print(f"    Trades vetados: {len(trades_vetados_v2)} | PnL vetado: R$ {vetados_pnl:,.0f}")
    print(f"    Trades/dia: {len(trades_permitidos_v2)/375:.2f}")
    print(f"    Melhoria: +R$ {cerebro_pnl - baseline_pnl:,.0f}")
    
    # Mês a mês (WDO com Cérebro)
    print(f"\n  MÊS A MÊS (WDO com Cérebro 3 Camadas):")
    monthly = defaultdict(list)
    for t in trades_permitidos_v2:
        entry_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        month_key = f"{entry_date.year}-{entry_date.month:02d}"
        monthly[month_key].append(t.net_pnl)
    
    meses_pos = 0
    for month in sorted(monthly.keys()):
        pnls = monthly[month]
        pnl = sum(pnls)
        wr = len([p for p in pnls if p > 0]) / len(pnls) * 100
        mark = "✅" if pnl > 0 else "❌"
        if pnl > 0: meses_pos += 1
        print(f"    {mark} {month}: {len(pnls):>3} trades | R$ {pnl:>10,.0f} | WR {wr:.1f}%")
    
    print(f"\n    Meses positivos: {meses_pos}/{len(monthly)}")
    print(f"    PnL/mês WDO: R$ {cerebro_pnl/18:,.0f}")
    
    # WIN (sem mudança)
    win_pnl = sum(t.net_pnl for t in win_trades)
    print(f"\n  WIN (sem alteração): R$ {win_pnl:,.0f}")
    print(f"\n  TOTAL (WIN + WDO com Cérebro): R$ {win_pnl + cerebro_pnl:,.0f}")
    
    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
