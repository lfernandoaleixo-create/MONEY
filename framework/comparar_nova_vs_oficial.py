"""
Comparação Nova vs Oficial — Roda cada instância SM1-SM11 com ambas as parametrizações
e identifica qual é mais vantajosa em cada caso.

Método: BacktestRunner contínuo (6 meses) — idêntico ao oficial.
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
import json
from engines.backtest_runner import BacktestRunner
from strategies.sm1_a_classica import SM1Base
from strategies.sm2_trade_da_bunda import SM2Base
from strategies.sm3_momentum import SM3Base
from strategies.sm5_segunda_barra import SM5Base
from strategies.sm6_pullback_trend import SM6Base
from strategies.sm7_momentum_breakout import SM7Base
from strategies.sm8_range_fader import SM8Base
from strategies.sm9_breakout_mode import SM9Base
from strategies.sm10_mtr import SM10Base
from strategies.sm11_wedge import SM11Base
from core.models import Asset
from datetime import time as dtime

DATA_DIR = '/home/ubuntu/projeto_trading/framework/calibracao_dados'
PARQUET_WIN = f'{DATA_DIR}/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = f'{DATA_DIR}/WDO_6MESES_REPRESENTATIVOS.parquet'

REAL_MONTHS = ['2024-05', '2024-08', '2024-10', '2024-12', '2025-02', '2025-07']
MONTH_LABELS = {
    '2024-05': 'Mai/2024', '2024-08': 'Ago/2024', '2024-10': 'Out/2024',
    '2024-12': 'Dez/2024', '2025-02': 'Fev/2025', '2025-07': 'Jul/2025',
}


def run_and_get_monthly(strategy_class, config, parquet_path, asset_enum):
    """Roda backtest contínuo e retorna resultados por mês."""
    strategy = strategy_class(config)
    runner_config = {
        'parquet_path': parquet_path,
        'asset': asset_enum,
        'strategies': [strategy],
    }
    runner = BacktestRunner(runner_config)
    results = runner.run()
    
    # Acessar trades
    trades = runner._all_trades
    
    monthly = {m: {'trades': 0, 'pnl': 0.0} for m in REAL_MONTHS}
    for t in trades:
        ym = t.entry_time.strftime('%Y-%m')
        if ym in monthly:
            monthly[ym]['trades'] += 1
            monthly[ym]['pnl'] += t.net_pnl
    
    monthly_list = []
    for m in REAL_MONTHS:
        d = monthly[m]
        monthly_list.append({
            'month': MONTH_LABELS[m],
            'trades': d['trades'],
            'pnl': round(d['pnl'], 2),
        })
    
    total_pnl = results.get('equity_final', 0)
    total_trades = results.get('total_trades', 0)
    pf = results.get('profit_factor', 0)
    wr = results.get('win_rate', 0)
    if wr <= 1:
        wr *= 100
    max_dd = abs(results.get('max_drawdown', 0))
    
    return {
        'monthly': monthly_list,
        'total_pnl': round(total_pnl, 2),
        'total_trades': total_trades,
        'pf': round(pf, 2),
        'wr': round(wr, 1),
        'max_dd': round(max_dd, 2),
    }


# ============================================================
# DEFINIÇÃO DAS CONFIGURAÇÕES: OFICIAL vs NOVA
# ============================================================

INSTANCES = [
    # SM1 WIN
    {
        'name': 'SM1 WIN',
        'class': SM1Base,
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'oficial': {
            'id': 'SM1_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {'body_ratio_min': 0.65, 'range_multiplier': 2.0, 'regime_filter': None,
                       'mult_atr': 0.3, 'mult_range': 0.3, 'trailing_trigger_r': 1.0},
        },
        'nova': {
            'id': 'SM1_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 2, 'time_stop_bars': 12,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'trend', 'gate_macro': False, 'gate_fluxo': False,
                       'emendada': False, 'body_ratio_min': 0.65, 'range_multiplier': 2.0,
                       'mult_atr': 0.3, 'mult_range': 0.3, 'trailing_trigger_r': 1.0},
        },
    },
    # SM1 WDO
    {
        'name': 'SM1 WDO',
        'class': SM1Base,
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'oficial': {
            'id': 'SM1_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {'body_ratio_min': 0.70, 'range_multiplier': 2.0, 'regime_filter': None,
                       'mult_atr': 0.3, 'mult_range': 0.3, 'trailing_trigger_r': 1.0},
        },
        'nova': {
            'id': 'SM1_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 2, 'time_stop_bars': 12,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'trend', 'gate_macro': False, 'gate_fluxo': False,
                       'emendada': False, 'body_ratio_min': 0.70, 'range_multiplier': 2.0,
                       'mult_atr': 0.3, 'mult_range': 0.3, 'trailing_trigger_r': 1.0},
        },
    },
    # SM2 WIN
    {
        'name': 'SM2 WIN',
        'class': SM2Base,
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'oficial': {
            'id': 'SM2_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {'max_candles_bandeira': 8, 'max_depth_pct': 0.65,
                       'mult_atr': 1.0, 'mult_range': 0.5, 'trailing_trigger_r': 1.5},
        },
        'nova': {
            'id': 'SM2_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 2, 'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'trend', 'gate_macro': False,
                       'max_candles_bandeira': 8, 'max_depth_pct': 0.65, 'min_payoff': 0.5,
                       'mult_atr': 1.0, 'mult_range': 0.5, 'trailing_trigger_r': 1.5},
        },
    },
    # SM2 WDO
    {
        'name': 'SM2 WDO',
        'class': SM2Base,
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'oficial': {
            'id': 'SM2_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {'max_candles_bandeira': 4, 'max_depth_pct': 0.75,
                       'mult_atr': 0.6, 'mult_range': 0.7, 'trailing_trigger_r': 1.0},
        },
        'nova': {
            'id': 'SM2_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 2, 'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'trend', 'gate_macro': False,
                       'max_candles_bandeira': 4, 'max_depth_pct': 0.75, 'min_payoff': 0.5,
                       'mult_atr': 0.6, 'mult_range': 0.7, 'trailing_trigger_r': 1.0},
        },
    },
    # SM3 WDO
    {
        'name': 'SM3 WDO',
        'class': SM3Base,
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'oficial': {
            'id': 'SM3_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 2, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {'limiar_assimetria': 4.0, 'max_voltadinha_pct': 0.40, 'stop_financeiro': 10.0},
        },
        'nova': {
            'id': 'SM3_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 2, 'time_stop_bars': 12,
            'allowed_directions': [1, -1],
            'params': {'entry_type': 'voltadinha', 'limiar_assimetria': 4.0,
                       'max_voltadinha_pct': 0.4, 'stop_financeiro': 10.0, 'lotes_clonados': False,
                       'mult_atr': 0.5, 'mult_range': 0.7, 'trailing_trigger_r': 0.8},
        },
    },
    # SM5 WIN
    {
        'name': 'SM5 WIN',
        'class': SM5Base,
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'oficial': {
            'id': 'SM5_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'lot_size_boost': 20,
            'max_daily_trades': 3, 'time_stop_bars': 12,
            'allowed_directions': [1, -1],
            'params': {
                'tamanho_min_mult': 0.8, 'body_ratio_min': 0.40,
                'stop_meia_barra_pct': 0.40, 'min_payoff_ratio': 1.2,
                'sniper_enabled': True,
                'sniper_body_ratio_min': 0.50, 'sniper_stop_meia_barra_pct': 0.60,
                'sniper_min_payoff_ratio': 1.5, 'sniper_min_amplitude': 200,
            },
        },
        'nova': {
            'id': 'SM5_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'lot_size_boost': 20,
            'max_daily_trades': 1, 'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {
                'tamanho_min_mult': 0.8, 'body_ratio_min': 0.4,
                'stop_meia_barra_pct': 0.4, 'min_payoff_ratio': 1.2,
                'max_amplitude_megabarra': 1000, 'min_amplitude_absoluta': 100,
                'sniper_enabled': True,
                'sniper_body_ratio_min': 0.5, 'sniper_stop_meia_barra_pct': 0.6,
                'sniper_min_payoff_ratio': 1.5, 'sniper_min_amplitude': 200,
            },
        },
    },
    # SM5 WDO
    {
        'name': 'SM5 WDO',
        'class': SM5Base,
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'oficial': {
            'id': 'SM5_WDO', 'asset': Asset.WDO, 'lot_size': 8,
            'max_daily_trades': 3, 'time_stop_bars': 12,
            'allowed_directions': [1, -1],
            'params': {
                'tamanho_min_mult': 0.8, 'body_ratio_min': 0.30,
                'stop_meia_barra_pct': 0.60, 'min_payoff_ratio': 1.5,
                'sniper_enabled': False,
            },
        },
        'nova': {
            'id': 'SM5_WDO', 'asset': Asset.WDO, 'lot_size': 8,
            'max_daily_trades': 1, 'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {
                'tamanho_min_mult': 0.8, 'body_ratio_min': 0.3,
                'stop_meia_barra_pct': 0.6, 'min_payoff_ratio': 1.5,
                'max_amplitude_megabarra': 50, 'min_amplitude_absoluta': 5.0,
                'sniper_enabled': False,
            },
        },
    },
    # SM6 WIN
    {
        'name': 'SM6 WIN',
        'class': SM6Base,
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'oficial': {
            'id': 'SM6_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 4, 'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {
                'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
                'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.80,
                'require_ema_touch': True, 'ema_proximity_atr': 0.5,
                'signal_min_body_pct': 0.45, 'signal_min_range_atr': 0.25,
                'stop_atr_mult': 1.0, 'target_rr': 2.0, 'use_measured_move': True,
                'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
            },
        },
        'nova': None,  # Mesma config
    },
    # SM7 WIN
    {
        'name': 'SM7 WIN',
        'class': SM7Base,
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'oficial': {
            'id': 'SM7_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 4, 'time_stop_bars': 15,
            'allowed_directions': [1, -1],
            'params': {
                'min_consolidation_bars': 8, 'max_consolidation_atr': 1.5,
                'min_overlap_pct': 0.45, 'min_body_ratio': 0.55,
                'max_tail_contra': 0.22, 'min_range_atr': 0.8,
                'must_break_range': True, 'entry_mode': 'market',
                'stop_atr_mult': 1.0, 'target_rr': 2.0, 'use_measured_move': True,
                'trail_trigger_mult': 1.0, 'rubber_band_mult': 3.0, 'veto_climax': True,
            },
        },
        'nova': {
            'id': 'SM7_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 4, 'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {
                'min_consolidation_bars': 8, 'max_consolidation_atr': 1.5,
                'min_overlap_pct': 0.45, 'min_body_ratio': 0.55,
                'max_tail_contra': 0.22, 'min_range_atr': 0.8,
                'must_break_range': True, 'entry_mode': 'market',
                'stop_atr_mult': 1.0, 'target_rr': 2.0, 'use_measured_move': True,
                'trail_trigger_mult': 1.0, 'rubber_band_mult': 3.0, 'veto_climax': True,
            },
        },
    },
    # SM8 WDO
    {
        'name': 'SM8 WDO',
        'class': SM8Base,
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'oficial': {
            'id': 'SM8_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 8,
            'allowed_directions': [1, -1],
            'params': {
                'stop_buffer_atr': 0.2, 'target_mode': 'rr', 'max_rr': 3.0,
                'trail_be_trigger': 0.5, 'expiracao_barras': 2, 'gate_absorcao': False,
                'tr_min_bars': 6, 'tr_max_amplitude_atr': 2.5, 'max_bars_to_fail': 2,
                'min_breakout_pct': 0.2, 'min_body_pct': 0.4, 'target_rr': 2.0, 'time_stop_bars': 8,
            },
        },
        'nova': {
            'id': 'SM8_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 8,
            'allowed_directions': [1, -1],
            'params': {
                'stop_buffer_atr': 0.2, 'target_mode': 'rr', 'max_rr': 3.0,
                'trail_be_trigger': 1.0, 'expiracao_barras': 2, 'gate_absorcao': False,
                'tr_min_bars': 6, 'tr_max_amplitude_atr': 2.5, 'max_bars_to_fail': 2,
                'min_breakout_pct': 0.2, 'min_body_pct': 0.4, 'target_rr': 2.0, 'time_stop_bars': 8,
            },
        },
    },
    # SM9 WIN
    {
        'name': 'SM9 WIN',
        'class': SM9Base,
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'oficial': {
            'id': 'SM9_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 7,
            'allowed_directions': [1, -1],
            'params': {
                'compression_max_bars': 20, 'entry_mode': 'bilateral_oco',
                'entry_buffer_ticks': 1, 'expiracao_barras': 5, 'stop_buffer_atr': 0.1,
                'target_mode': 'measured_move', 'target_rr': 2.0, 'trail_be_trigger': 1.0,
                'gate_macro': False, 'compression_min_bars': 5, 'compression_max_range_atr': 1.2,
                'compression_min_overlap': 0.6, 'target_mm_mult': 1.0, 'time_stop_bars': 7,
                'stop_mode': 'estrutural',
            },
        },
        'nova': None,  # Mesma config
    },
    # SM9 WDO
    {
        'name': 'SM9 WDO',
        'class': SM9Base,
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'oficial': {
            'id': 'SM9_WDO', 'asset': Asset.WDO, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 4,
            'allowed_directions': [1, -1],
            'params': {
                'compression_max_bars': 20, 'entry_mode': 'bilateral_oco',
                'entry_buffer_ticks': 1, 'expiracao_barras': 5, 'stop_buffer_atr': 0.1,
                'target_mode': 'measured_move', 'target_rr': 2.0, 'trail_be_trigger': 1.0,
                'gate_macro': False, 'compression_min_bars': 5, 'compression_max_range_atr': 1.2,
                'compression_min_overlap': 0.4, 'target_mm_mult': 2.0, 'time_stop_bars': 4,
                'stop_mode': 'estrutural',
            },
        },
        'nova': None,  # Mesma config
    },
    # SM10 WIN
    {
        'name': 'SM10 WIN',
        'class': SM10Base,
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'oficial': {
            'id': 'SM10_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 2, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {
                'min_regime_confidence': 0.3, 'climax_atr_mult': 2.0,
                'max_bars_after_exhaustion': 20, 'test_proximity_atr': 1.5,
                'stop_atr_mult': 1.0, 'target_rr': 2.0, 'trail_trigger_mult': 1.0,
                'min_trend_bars': 15, 'wedge_lookback': 30,
                'require_wedge_or_climax': False, 'tl_break_margin_atr': 0.1,
                'max_bars_for_test': 20, 'test_must_hold': True,
                'signal_min_body_pct': 0.33, 'signal_min_range_atr': 0.3,
                'use_measured_move': True, 'expiracao_barras': 2,
            },
        },
        'nova': None,  # Mesma config
    },
    # SM11 WIN
    {
        'name': 'SM11 WIN',
        'class': SM11Base,
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'oficial': {
            'id': 'SM11_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 20,
            'allowed_directions': [1, -1],
            'params': {
                'wedge_lookback': 20, 'min_wedge_bars': 6, 'min_push_size_atr': 0.5,
                'signal_min_body_pct': 0.25, 'stop_atr_mult': 0.8,
                'target_rr': 3.0, 'trail_trigger_mult': 1.0,
                'require_diminishing': True, 'signal_min_range_atr': 0.3,
                'signal_close_beyond_mid': True, 'stop_beyond_extreme': True,
                'use_measured_move': True, 'expiracao_barras': 2,
            },
        },
        'nova': {
            'id': 'SM11_WIN', 'asset': Asset.WIN, 'lot_size': 10,
            'max_daily_trades': 3, 'time_stop_bars': 25,
            'allowed_directions': [1, -1],
            'params': {
                'wedge_lookback': 20, 'min_wedge_bars': 6, 'min_push_size_atr': 0.5,
                'signal_min_body_pct': 0.25, 'stop_atr_mult': 0.8,
                'target_rr': 2.5, 'trail_trigger_mult': 1.0,
                'require_diminishing': True, 'signal_min_range_atr': 0.3,
                'signal_close_beyond_mid': True, 'stop_beyond_extreme': True,
                'use_measured_move': True, 'expiracao_barras': 2,
            },
        },
    },
]


def main():
    results = {}
    
    print("=" * 80)
    print("  COMPARAÇÃO NOVA vs OFICIAL — INSTÂNCIA POR INSTÂNCIA")
    print("=" * 80)
    print()
    
    for inst in INSTANCES:
        name = inst['name']
        cls = inst['class']
        asset = inst['asset']
        parquet = inst['parquet']
        
        print(f"  Rodando {name}...", flush=True)
        
        # Rodar OFICIAL
        r_oficial = run_and_get_monthly(cls, inst['oficial'], parquet, asset)
        
        # Rodar NOVA (se diferente)
        if inst['nova'] is not None:
            r_nova = run_and_get_monthly(cls, inst['nova'], parquet, asset)
        else:
            r_nova = r_oficial.copy()
        
        delta = r_nova['total_pnl'] - r_oficial['total_pnl']
        melhor = 'NOVA' if delta > 0 else ('OFICIAL' if delta < 0 else 'IGUAL')
        
        results[name] = {
            'oficial': r_oficial,
            'nova': r_nova,
            'delta_pnl': round(delta, 2),
            'delta_trades': r_nova['total_trades'] - r_oficial['total_trades'],
            'melhor': melhor,
        }
        
        print(f"    OFICIAL: {r_oficial['total_trades']} trades, PF={r_oficial['pf']:.2f}, "
              f"PnL=R$ {r_oficial['total_pnl']:+,.0f}, MaxDD=R$ {r_oficial['max_dd']:,.0f}")
        if inst['nova'] is not None:
            print(f"    NOVA:    {r_nova['total_trades']} trades, PF={r_nova['pf']:.2f}, "
                  f"PnL=R$ {r_nova['total_pnl']:+,.0f}, MaxDD=R$ {r_nova['max_dd']:,.0f}")
            print(f"    → MELHOR: {melhor} (Δ = R$ {delta:+,.0f})")
        else:
            print(f"    → CONFIGS IDÊNTICAS")
        print()
    
    # Resumo final
    print("\n" + "=" * 80)
    print("  RESUMO: MELHOR PARAMETRIZAÇÃO POR INSTÂNCIA")
    print("=" * 80)
    print(f"\n  {'Instância':<15} {'Oficial PnL':>12} {'Nova PnL':>12} {'Δ':>10} {'Melhor':>8}")
    print(f"  {'-'*15} {'-'*12} {'-'*12} {'-'*10} {'-'*8}")
    
    total_oficial = 0
    total_nova = 0
    total_hibrido = 0
    
    for name, data in results.items():
        of_pnl = data['oficial']['total_pnl']
        nv_pnl = data['nova']['total_pnl']
        delta = data['delta_pnl']
        melhor = data['melhor']
        hibrido_pnl = max(of_pnl, nv_pnl)
        
        total_oficial += of_pnl
        total_nova += nv_pnl
        total_hibrido += hibrido_pnl
        
        print(f"  {name:<15} R${of_pnl:>+10,.0f} R${nv_pnl:>+10,.0f} R${delta:>+8,.0f} {melhor:>8}")
    
    print(f"\n  {'TOTAL':<15} R${total_oficial:>+10,.0f} R${total_nova:>+10,.0f} R${total_nova-total_oficial:>+8,.0f}")
    print(f"  {'HÍBRIDO':<15} R${total_hibrido:>+10,.0f} (melhor de cada)")
    print(f"\n  Ganho do híbrido vs oficial: R$ {total_hibrido - total_oficial:+,.0f}")
    print(f"  Ganho do híbrido vs nova:    R$ {total_hibrido - total_nova:+,.0f}")
    
    # Salvar JSON
    output_path = '/home/ubuntu/projeto_trading/comparacao_nova_vs_oficial_resultado.json'
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n  Resultado salvo em: {output_path}")


if __name__ == '__main__':
    main()
