"""
Etapa 9 — Simulação Final com Cérebro Macro 20D Integrado
============================================================
Roda o backtest de 18 meses com o Portfolio Manager usando o
Contexto Macro 20D para vetar instâncias em contextos desfavoráveis.

Como o DualAssetRunner não alimenta o PM com dados diários automaticamente,
este script faz isso manualmente: antes de cada dia, calcula o OHLC do dia
anterior e a abertura de hoje, e passa ao PM via update_macro_context().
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
    print("SIMULAÇÃO FINAL — CÉREBRO COM CONTEXTO MACRO 20D")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/4] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    
    # Incluir dados desde Mai/2023 para ter 20 dias de lookback
    df_win_full = df_win[df_win['_date'] <= END_DATE]
    df_wdo_full = df_wdo[df_wdo['_date'] <= END_DATE]
    
    # Calcular dados diários (OHLC)
    daily_win = df_win_full.groupby('_date').agg(
        day_open=('open', 'first'), day_high=('high', 'max'),
        day_low=('low', 'min'), day_close=('close', 'last'),
    ).reset_index().sort_values('_date').reset_index(drop=True)
    daily_win.rename(columns={'_date': 'date'}, inplace=True)
    
    daily_wdo = df_wdo_full.groupby('_date').agg(
        day_open=('open', 'first'), day_high=('high', 'max'),
        day_low=('low', 'min'), day_close=('close', 'last'),
    ).reset_index().sort_values('_date').reset_index(drop=True)
    daily_wdo.rename(columns={'_date': 'date'}, inplace=True)
    
    # Preparar parquets para o período de análise
    df_win_period = df_win_full[df_win_full['_date'] >= START_DATE].drop(columns=['_date']).sort_values(['date','bar_number']).reset_index(drop=True)
    df_wdo_period = df_wdo_full[df_wdo_full['_date'] >= START_DATE].drop(columns=['_date']).sort_values(['date','bar_number']).reset_index(drop=True)
    
    tmp_win = '/tmp/win_macro_final.parquet'
    tmp_wdo = '/tmp/wdo_macro_final.parquet'
    df_win_period.to_parquet(tmp_win)
    df_wdo_period.to_parquet(tmp_wdo)
    
    # Criar instâncias
    print("\n[2/4] Configurando Cérebro com Macro Context...")
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    config = {
        'parquet_win': tmp_win,
        'parquet_wdo': tmp_wdo,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 99,   # LIVRE — sem limite
            'max_positions_wdo': 99,   # LIVRE — sem limite
            'max_total_positions': 99,  # LIVRE — sem limite
            'enable_precedence_rules': False,  # Sem precedência
            'enable_correlation_reduction': False,  # Sem redução
            'enable_regime_gate': False,  # Desabilitar o antigo
            'enable_macro_context': True,  # Macro Context 20D ativo
        },
    }
    
    # Pré-alimentar o MacroContextEngine com os dias anteriores ao período
    runner = DualAssetRunner(config)
    pm = runner.portfolio_manager  # Acessar o PM diretamente
    
    # Alimentar com os 20 dias anteriores ao START_DATE
    pre_days_win = daily_win[daily_win['date'] < START_DATE].tail(20)
    pre_days_wdo = daily_wdo[daily_wdo['date'] < START_DATE].tail(20)
    
    for _, row in pre_days_win.iterrows():
        pm._macro_engine_win.update_day({
            'date': row['date'], 'open': row['day_open'],
            'high': row['day_high'], 'low': row['day_low'], 'close': row['day_close']
        })
    
    for _, row in pre_days_wdo.iterrows():
        pm._macro_engine_wdo.update_day({
            'date': row['date'], 'open': row['day_open'],
            'high': row['day_high'], 'low': row['day_low'], 'close': row['day_close']
        })
    
    # Agora precisamos alimentar dia a dia durante o backtest
    # O DualAssetRunner processa dia a dia internamente
    # Vamos usar um hook: monkey-patch o on_day_start do PM
    
    analysis_days_win = daily_win[daily_win['date'] >= START_DATE].reset_index(drop=True)
    analysis_days_wdo = daily_wdo[daily_wdo['date'] >= START_DATE].reset_index(drop=True)
    
    # Criar lookup de dados diários
    win_daily_map = {}
    for _, row in daily_win.iterrows():
        win_daily_map[row['date']] = row
    
    wdo_daily_map = {}
    for _, row in daily_wdo.iterrows():
        wdo_daily_map[row['date']] = row
    
    # Guardar referência ao on_day_start original
    original_on_day_start = pm.on_day_start
    
    # Variável para rastrear o dia anterior
    prev_date_tracker = {'win': None, 'wdo': None}
    
    def patched_on_day_start(current_date):
        """On day start com alimentação do Macro Context."""
        # Chamar o original
        original_on_day_start(current_date)
        
        # Alimentar o Macro Context com o dia anterior
        # Encontrar o dia anterior no lookup
        win_dates = sorted(win_daily_map.keys())
        wdo_dates = sorted(wdo_daily_map.keys())
        
        # Dia anterior WIN
        prev_win_dates = [d for d in win_dates if d < current_date]
        if prev_win_dates:
            prev_win_date = prev_win_dates[-1]
            prev_win = win_daily_map[prev_win_date]
            
            # Só adicionar se é um dia novo
            if prev_date_tracker['win'] != prev_win_date:
                pm._macro_engine_win.update_day({
                    'date': prev_win_date, 'open': prev_win['day_open'],
                    'high': prev_win['day_high'], 'low': prev_win['day_low'],
                    'close': prev_win['day_close']
                })
                prev_date_tracker['win'] = prev_win_date
        
        # Dia anterior WDO
        prev_wdo_dates = [d for d in wdo_dates if d < current_date]
        if prev_wdo_dates:
            prev_wdo_date = prev_wdo_dates[-1]
            prev_wdo = wdo_daily_map[prev_wdo_date]
            
            if prev_date_tracker['wdo'] != prev_wdo_date:
                pm._macro_engine_wdo.update_day({
                    'date': prev_wdo_date, 'open': prev_wdo['day_open'],
                    'high': prev_wdo['day_high'], 'low': prev_wdo['day_low'],
                    'close': prev_wdo['day_close']
                })
                prev_date_tracker['wdo'] = prev_wdo_date
        
        # Classificar contexto com a abertura de hoje
        today_win = win_daily_map.get(current_date)
        today_wdo = wdo_daily_map.get(current_date)
        
        if today_win is not None:
            pm._macro_context_win = pm._macro_engine_win.classify_context(today_win['day_open'])
        if today_wdo is not None:
            pm._macro_context_wdo = pm._macro_engine_wdo.classify_context(today_wdo['day_open'])
    
    # Aplicar monkey-patch
    pm.on_day_start = patched_on_day_start
    
    # Rodar backtest
    print("\n[3/4] Rodando backtest com Cérebro Macro 20D...")
    result = runner.run()
    trades = result.get('trades', [])
    
    # Resultados
    print("\n[4/4] RESULTADOS")
    print("=" * 80)
    
    total_pnl = sum(t.net_pnl for t in trades)
    win_trades = [t for t in trades if 'WIN' in t.instance_id]
    wdo_trades = [t for t in trades if 'WDO' in t.instance_id]
    win_pnl = sum(t.net_pnl for t in win_trades)
    wdo_pnl = sum(t.net_pnl for t in wdo_trades)
    winners = [t for t in trades if t.net_pnl > 0]
    wr = len(winners) / len(trades) * 100 if trades else 0
    
    print(f"\n  TOTAL: {len(trades)} trades | PnL: R$ {total_pnl:,.0f} | WR: {wr:.1f}%")
    print(f"  WIN:   {len(win_trades)} trades | PnL: R$ {win_pnl:,.0f}")
    print(f"  WDO:   {len(wdo_trades)} trades | PnL: R$ {wdo_pnl:,.0f}")
    print(f"  Macro Gate Rejections: {pm._macro_gate_rejections}")
    
    # Mês a mês
    print(f"\n  MÊS A MÊS:")
    print(f"  {'Mês':<10} {'Trades':>7} {'PnL':>12} {'WR':>7}")
    print(f"  {'-'*10} {'-'*7} {'-'*12} {'-'*7}")
    
    monthly = defaultdict(list)
    for t in trades:
        entry_date = t.entry_time.date() if hasattr(t.entry_time, 'date') else t.entry_time
        month_key = f"{entry_date.year}-{entry_date.month:02d}"
        monthly[month_key].append(t.net_pnl)
    
    meses_positivos = 0
    for month in sorted(monthly.keys()):
        pnls = monthly[month]
        pnl = sum(pnls)
        wr_m = len([p for p in pnls if p > 0]) / len(pnls) * 100
        mark = "✅" if pnl > 0 else "❌"
        if pnl > 0:
            meses_positivos += 1
        print(f"  {mark} {month:<8} {len(pnls):>7} {pnl:>12,.0f} {wr_m:>6.1f}%")
    
    print(f"\n  Meses positivos: {meses_positivos}/{len(monthly)}")
    print(f"  PnL/mês: R$ {total_pnl/18:,.0f}")
    print(f"  PnL/dia: R$ {total_pnl/375:,.0f}")
    
    # Comparação com baseline
    print(f"\n  COMPARAÇÃO:")
    print(f"  Baseline (sem Macro): R$ 26.022 | 3.030 trades | WR 31.0%")
    print(f"  Com Macro 20D:        R$ {total_pnl:,.0f} | {len(trades)} trades | WR {wr:.1f}%")
    print(f"  Melhoria:             +R$ {total_pnl - 26022:,.0f}")
    
    print("\n" + "=" * 80)
    print("SIMULAÇÃO CONCLUÍDA")
    print("=" * 80)


if __name__ == '__main__':
    main()
