"""
Etapa 9 — Calibração SM6_2_WDO (Pullback Trend no Dólar)
==========================================================
Testa múltiplas configurações para encontrar os parâmetros que fazem
o SM6 funcionar no WDO.

Hipóteses a testar:
1. Alvo mais curto (RR 1.5 em vez de 2.0)
2. Trailing mais agressivo (trigger 0.7 em vez de 1.0)
3. Sinal mais forte (body_pct 0.50 em vez de 0.40)
4. Stop mais apertado (atr_mult 0.8 em vez de 1.0)
5. Combinações das acima
"""

import sys
import numpy as np
import pandas as pd
from datetime import date
from itertools import product

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from strategies.sm6_pullback_trend import SM6Base
from engines.dual_asset_runner import DualAssetRunner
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


def run_single_config(config_params, df_win, df_wdo):
    """Roda o backtest com uma única configuração do SM6 WDO."""
    tmp_win = '/tmp/win_cal.parquet'
    tmp_wdo = '/tmp/wdo_cal.parquet'
    df_win.to_parquet(tmp_win)
    df_wdo.to_parquet(tmp_wdo)
    
    instance = SM6Base({
        'id': 'SM6_2_PULLBACK_TREND_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 4,
        'time_stop_bars': config_params.get('time_stop_bars', 20),
        'allowed_directions': [1, -1],
        'description': 'SM6.2 — Pullback Trend (WDO) [CALIBRAÇÃO]',
        'params': config_params,
    })
    
    # Precisamos de pelo menos uma instância WIN para o DualAssetRunner
    from strategies.sm5_segunda_barra import SM5Base
    dummy_win = SM5Base({
        'id': 'SM5_DUMMY_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 0,  # Nunca opera
        'time_stop_bars': 20,
        'allowed_directions': [],
        'description': 'Dummy WIN',
        'params': {'regime_filter': None, 'tamanho_min_mult': 999},
    })
    
    runner_config = {
        'parquet_win': tmp_win,
        'parquet_wdo': tmp_wdo,
        'strategies_win': [dummy_win],
        'strategies_wdo': [instance],
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_precedence_rules': False,
            'enable_correlation_reduction': False,
            'enable_regime_gate': False,
        },
    }
    
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    trades = [t for t in result.get('trades', []) if t.instance_id == 'SM6_2_PULLBACK_TREND_WDO']
    
    if not trades:
        return {'trades': 0, 'pnl': 0, 'wr': 0, 'pf': 0, 'avg_win': 0, 'avg_loss': 0, 'rr': 0}
    
    pnl = sum(t.net_pnl for t in trades)
    winners = [t for t in trades if t.net_pnl > 0]
    losers = [t for t in trades if t.net_pnl <= 0]
    wr = len(winners) / len(trades)
    avg_win = np.mean([t.net_pnl for t in winners]) if winners else 0
    avg_loss = abs(np.mean([t.net_pnl for t in losers])) if losers else 1
    rr = avg_win / avg_loss if avg_loss > 0 else 0
    gross_w = sum(t.net_pnl for t in winners)
    gross_l = abs(sum(t.net_pnl for t in losers))
    pf = gross_w / gross_l if gross_l > 0 else 99
    
    return {
        'trades': len(trades),
        'pnl': pnl,
        'wr': wr,
        'pf': pf,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'rr': rr,
    }


def main():
    print("=" * 80)
    print("CALIBRAÇÃO SM6_2_WDO — PULLBACK TREND NO DÓLAR")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/3] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    df_win = df_win.sort_values(['date', 'bar_number']).reset_index(drop=True)
    df_wdo = df_wdo.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    print(f"  WDO: {len(df_wdo)} barras")
    
    # Definir grid de parâmetros
    print("\n[2/3] Testando configurações...")
    
    configs = [
        # Config 0: ORIGINAL (espelho do WIN — o que falhou)
        {
            'name': 'ORIGINAL (espelho WIN)',
            'regime_filter': 'trend',
            'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
            'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.8,
            'require_ema_touch': True, 'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.40, 'signal_min_range_atr': 0.25,
            'stop_atr_mult': 1.0, 'target_rr': 2.0,
            'use_measured_move': True, 'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
        },
        # Config 1: Alvo mais curto (RR 1.5)
        {
            'name': 'Alvo Curto (RR 1.5)',
            'regime_filter': 'trend',
            'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
            'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.8,
            'require_ema_touch': True, 'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.40, 'signal_min_range_atr': 0.25,
            'stop_atr_mult': 1.0, 'target_rr': 1.5,
            'use_measured_move': True, 'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
        },
        # Config 2: Trailing agressivo (trigger 0.7)
        {
            'name': 'Trail Agressivo (0.7)',
            'regime_filter': 'trend',
            'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
            'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.8,
            'require_ema_touch': True, 'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.40, 'signal_min_range_atr': 0.25,
            'stop_atr_mult': 1.0, 'target_rr': 2.0,
            'use_measured_move': True, 'trail_trigger_mult': 0.7, 'expiracao_barras': 2,
        },
        # Config 3: Sinal forte (body 0.55)
        {
            'name': 'Sinal Forte (body 0.55)',
            'regime_filter': 'trend',
            'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
            'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.8,
            'require_ema_touch': True, 'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.55, 'signal_min_range_atr': 0.30,
            'stop_atr_mult': 1.0, 'target_rr': 2.0,
            'use_measured_move': True, 'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
        },
        # Config 4: COMBO (alvo curto + trail agressivo + sinal forte)
        {
            'name': 'COMBO (1.5 + trail 0.7 + body 0.55)',
            'regime_filter': 'trend',
            'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
            'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.8,
            'require_ema_touch': True, 'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.55, 'signal_min_range_atr': 0.30,
            'stop_atr_mult': 1.0, 'target_rr': 1.5,
            'use_measured_move': True, 'trail_trigger_mult': 0.7, 'expiracao_barras': 2,
        },
        # Config 5: COMBO + stop apertado
        {
            'name': 'COMBO + Stop 0.8',
            'regime_filter': 'trend',
            'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
            'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.8,
            'require_ema_touch': True, 'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.55, 'signal_min_range_atr': 0.30,
            'stop_atr_mult': 0.8, 'target_rr': 1.5,
            'use_measured_move': True, 'trail_trigger_mult': 0.7, 'expiracao_barras': 2,
        },
        # Config 6: SCALP (RR 1.2 + trail 0.5 + sinal forte + stop curto)
        {
            'name': 'SCALP (RR 1.2 + trail 0.5)',
            'regime_filter': 'trend',
            'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
            'min_pullback_bars': 3, 'max_pullback_bars': 15, 'max_depth_pct': 0.65,
            'require_ema_touch': True, 'ema_proximity_atr': 0.3,
            'signal_min_body_pct': 0.55, 'signal_min_range_atr': 0.30,
            'stop_atr_mult': 0.7, 'target_rr': 1.2,
            'use_measured_move': False, 'trail_trigger_mult': 0.5, 'expiracao_barras': 2,
        },
        # Config 7: Tendência forte (min_trend_bars 12 + sinal forte)
        {
            'name': 'Tendência Forte (12 bars + body 0.55)',
            'regime_filter': 'trend',
            'min_swings': 2, 'min_trend_bars': 12, 'macro_filter': True,
            'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.7,
            'require_ema_touch': True, 'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.55, 'signal_min_range_atr': 0.30,
            'stop_atr_mult': 1.0, 'target_rr': 1.5,
            'use_measured_move': True, 'trail_trigger_mult': 0.8, 'expiracao_barras': 2,
        },
    ]
    
    # Rodar cada configuração
    results = []
    for i, cfg in enumerate(configs):
        name = cfg.pop('name')
        print(f"\n  Config {i}: {name}...", end=' ')
        r = run_single_config(cfg, df_win, df_wdo)
        r['name'] = name
        results.append(r)
        pnl_str = f"R$ {r['pnl']:>10,.0f}" if r['trades'] > 0 else "SEM TRADES"
        print(f"Trades: {r['trades']:>3} | PnL: {pnl_str} | WR: {r['wr']*100:.1f}% | PF: {r['pf']:.2f}")
    
    # Resultado final
    print("\n\n[3/3] RESULTADO COMPARATIVO")
    print("=" * 80)
    print(f"{'#':<3} {'Config':<35} {'Trades':>6} {'PnL (R$)':>12} {'WR':>6} {'PF':>6} {'RR':>5}")
    print("-" * 80)
    
    for i, r in enumerate(results):
        ind = '🟢' if r['pnl'] > 0 else '🔴'
        print(f"{ind} {i:<2} {r['name']:<35} {r['trades']:>6} {r['pnl']:>12,.0f} {r['wr']*100:>5.1f}% {r['pf']:>6.2f} {r['rr']:>5.2f}")
    
    print("\n" + "=" * 80)
    print("CALIBRAÇÃO CONCLUÍDA")
    print("=" * 80)


if __name__ == '__main__':
    main()
