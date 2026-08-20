"""
FACTORY DO CÉREBRO — 21 Instâncias com Parametrização HÍBRIDA Otimizada
========================================================================
Cada instância usa a parametrização que produziu o MELHOR resultado entre
a versão oficial (ondas originais) e a versão nova (calibração refinada).

Decisões documentadas em: ANALISE_HIBRIDO_RESULTADO.md

Autores: Manos e Fernando
Data: 03/08/2026
"""

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from typing import List
from core.models import Asset
from strategies.base_strategy import BaseStrategy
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
from strategies.sm12_spike_channel import (
    SM12_TFO, SM12_SpikeChannel, SM12_RetornoOrigem,
    SM12_MicroCanal, SM12_DuelingLines, SM12_FadeOvershoot
)
from datetime import time as dtime


def create_cerebro_instances() -> List[BaseStrategy]:
    """
    Cria as 21 instâncias aprovadas do Cérebro com parametrização HÍBRIDA.
    
    Para cada instância, usa a config que produziu melhor resultado:
    - OFICIAL: SM2 WIN, SM8 WDO
    - NOVA: SM2 WDO, SM3 WDO, SM5 WIN, SM5 WDO, SM7 WIN, SM11 WIN
    - IGUAL: SM1 WIN, SM1 WDO, SM6 WIN, SM9 WIN, SM9 WDO, SM10 WIN
    
    Returns:
        Lista com 21 instâncias configuradas e prontas para o Cérebro.
    """
    instances = []
    
    # =========================================================================
    # ONDA 1 — SM1, SM2, SM3, SM5
    # =========================================================================
    
    # --- SM1 WIN (Clássica) --- [IGUAL — configs produzem mesmo resultado]
    # Resultado: 35 trades, PF=2.40, PnL=R$ +1.668
    instances.append(SM1Base({
        'id': 'SM1_1_CLASSICA_TREND_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'description': 'SM1.1 — Clássica de Tendência (WIN)',
        'params': {
            'body_ratio_min': 0.65,
            'range_multiplier': 2.0,
            'regime_filter': None,
            'mult_atr': 0.3,
            'mult_range': 0.3,
            'trailing_trigger_r': 1.0,
        },
    }))
    
    # --- SM1 WDO (Clássica) --- [RELAXADA Etapa 9 — mais sinais]
    # Relaxado: body_ratio 0.70→0.50, max_daily 3→5, range_mult 2.0→1.5
    instances.append(SM1Base({
        'id': 'SM1_2_CLASSICA_TREND_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 5,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM1.2 — Clássica de Tendência (WDO) [RELAXADA]',
        'params': {
            'body_ratio_min': 0.50,
            'range_multiplier': 1.5,
            'regime_filter': None,
            'mult_atr': 0.3,
            'mult_range': 0.3,
            'trailing_trigger_r': 1.0,
        },
    }))
    
    # --- SM2 WIN (Trade da Bunda) --- [OFICIAL — ganha R$ 115]
    # Resultado: 12 trades, PF=1.23, PnL=R$ +719
    instances.append(SM2Base({
        'id': 'SM2_1_TDB_TREND_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'description': 'SM2.1 — Trade da Bunda (WIN) [OFICIAL]',
        'params': {
            'regime_filter': 'trend',
            'max_candles_bandeira': 8,
            'max_depth_pct': 0.65,
            'mult_atr': 1.0,
            'mult_range': 0.5,
            'trailing_trigger_r': 1.5,
        },
    }))
    
    # --- SM2 WDO (Trade da Bunda) --- [RECALIBRADA Etapa 9 — RR era 0.48, stop muito largo]
    # Correção: Reduzir stop (mult_atr 0.6→0.3) e exigir payoff mínimo 1.5
    instances.append(SM2Base({
        'id': 'SM2_2_TDB_TREND_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 2,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'description': 'SM2.2 — Trade da Bunda (WDO) [RECALIBRADA]',
        'params': {
            'regime_filter': 'trend',
            'regime_type': 'trend',
            'gate_macro': False,
            'max_candles_bandeira': 4,
            'max_depth_pct': 0.75,
            'min_payoff': 1.5,
            'mult_atr': 0.3,
            'mult_range': 0.4,
            'trailing_trigger_r': 1.0,
        },
    }))
    
    # --- SM3 WDO (Momentum Voltadinha) --- [RECALIBRADA Etapa 9 — RR era 1.03, stop largo]
    # Correção: Stop financeiro 10→7 pts, trailing 0.8→1.0
    instances.append(SM3Base({
        'id': 'SM3_2_MOMENTUM_VOLTADINHA_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 2,
        'time_stop_bars': 10,
        'allowed_directions': [1, -1],
        'description': 'SM3.2 — Voltadinha (WDO) [RECALIBRADA]',
        'params': {
            'regime_filter': 'trend',
            'entry_type': 'voltadinha',
            'limiar_assimetria': 4.0,
            'max_voltadinha_pct': 0.4,
            'stop_financeiro': 7.0,
            'lotes_clonados': False,
            'mult_atr': 0.4,
            'mult_range': 0.5,
            'trailing_trigger_r': 1.0,
        },
    }))
    
    # --- SM5 WIN (Segunda Barra) --- [NOVA — ganha R$ 6.408!]
    # Resultado: 38 trades, PF=1.97, PnL=R$ +13.955
    instances.append(SM5Base({
        'id': 'SM5_1_SEGUNDA_BARRA_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'lot_size_boost': 20,
        'max_daily_trades': 1,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM5.1 — Segunda Barra (WIN) [NOVA]',
        'params': {
            'regime_filter': 'trend',
            'tamanho_min_mult': 0.8,
            'body_ratio_min': 0.4,
            'stop_meia_barra_pct': 0.4,
            'min_payoff_ratio': 1.2,
            'max_amplitude_megabarra': 1000,
            'min_amplitude_absoluta': 100,
            'sniper_enabled': True,
            'sniper_body_ratio_min': 0.5,
            'sniper_stop_meia_barra_pct': 0.6,
            'sniper_min_payoff_ratio': 1.5,
            'sniper_min_amplitude': 200,
        },
    }))
    
    # --- SM5 WDO (Segunda Barra) --- [RELAXADA Etapa 9 — mais sinais]
    # Relaxado: max_daily 1→3, body_ratio 0.3→0.2, min_payoff 1.5→1.0, lot 8→10
    instances.append(SM5Base({
        'id': 'SM5_2_SEGUNDA_BARRA_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM5.2 — Segunda Barra (WDO) [RELAXADA]',
        'params': {
            'regime_filter': 'trend',
            'tamanho_min_mult': 0.6,
            'body_ratio_min': 0.2,
            'stop_meia_barra_pct': 0.6,
            'min_payoff_ratio': 1.0,
            'max_amplitude_megabarra': 60,
            'min_amplitude_absoluta': 3.0,
            'sniper_enabled': False,
        },
    }))
    
    # =========================================================================
    # ONDA 2 — SM6, SM7
    # =========================================================================
    
    # --- SM6 WIN (Pullback Trend) --- [IGUAL]
    # Resultado: 47 trades, PF=1.66, PnL=R$ +4.335
    instances.append(SM6Base({
        'id': 'SM6_1_PULLBACK_TREND_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 4,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM6.1 — Pullback Trend (WIN)',
        'params': {
            'regime_filter': 'trend',
            'min_swings': 2,
            'min_trend_bars': 8,
            'macro_filter': True,
            'min_pullback_bars': 3,
            'max_pullback_bars': 20,
            'max_depth_pct': 0.8,
            'require_ema_touch': True,
            'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.45,
            'signal_min_range_atr': 0.25,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
        },
    }))
    
    # --- SM7 WIN (Momentum Breakout) --- [NOVA — ganha R$ 120]
    # Resultado: 30 trades, PF=1.41, PnL=R$ +1.410
    instances.append(SM7Base({
        'id': 'SM7_1_MOMENTUM_BREAKOUT_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 4,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM7.1 — Momentum Breakout (WIN) [NOVA]',
        'params': {
            'regime_filter': 'both',  # Breakouts operam em qualquer regime (Etapa 6.5 v2)
            'min_consolidation_bars': 8,
            'max_consolidation_atr': 1.5,
            'min_overlap_pct': 0.45,
            'min_body_ratio': 0.55,
            'max_tail_contra': 0.22,
            'min_range_atr': 0.8,
            'must_break_range': True,
            'entry_mode': 'market',
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'rubber_band_mult': 3.0,
            'veto_climax': True,
        },
    }))
    
    # =========================================================================
    # ONDA 3 — SM8, SM9
    # =========================================================================
    
    # --- SM8 WDO (Range Fader) --- [RECALIBRADA Etapa 9 — overfitted nos 6 meses]
    # Correção: trail_be_trigger 0.5→0.8, max_rr 3.0→2.0 para generalizar melhor
    instances.append(SM8Base({
        'id': 'SM8_1_RANGE_FADER_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 8,
        'allowed_directions': [1, -1],
        'description': 'SM8.1 — Range Fader (WDO) [RECALIBRADA]',
        'params': {
            'regime_filter': 'consolidation',
            'stop_buffer_atr': 0.2,
            'target_mode': 'rr',
            'max_rr': 2.0,
            'trail_be_trigger': 0.8,
            'expiracao_barras': 2,
            'gate_absorcao': False,
            'tr_min_bars': 6,
            'tr_max_amplitude_atr': 2.5,
            'max_bars_to_fail': 2,
            'min_breakout_pct': 0.2,
            'min_body_pct': 0.4,
            'target_rr': 1.5,
            'time_stop_bars': 8,
        },
    }))
    
    # --- SM9 WIN (Breakout Mode) --- [IGUAL]
    # Resultado: 39 trades, PF=1.64, PnL=R$ +3.446
    instances.append(SM9Base({
        'id': 'SM9_1_BREAKOUT_MODE_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 7,
        'allowed_directions': [1, -1],
        'description': 'SM9.1 — Breakout Mode (WIN)',
        'params': {
            'regime_filter': 'both',  # Breakouts operam em qualquer regime (Etapa 6.5 v2)
            'compression_max_bars': 20,
            'entry_mode': 'bilateral_oco',
            'entry_buffer_ticks': 1,
            'expiracao_barras': 5,
            'stop_buffer_atr': 0.1,
            'target_mode': 'measured_move',
            'target_rr': 2.0,
            'trail_be_trigger': 1.0,
            'gate_macro': False,
            'compression_min_bars': 5,
            'compression_max_range_atr': 1.2,
            'compression_min_overlap': 0.6,
            'target_mm_mult': 1.0,
            'time_stop_bars': 7,
            'stop_mode': 'estrutural',
        },
    }))
    
    # --- SM9 WDO (Breakout Mode) --- [IGUAL]
    # Resultado: 51 trades, PF=1.94, PnL=R$ +11.062
    instances.append(SM9Base({
        'id': 'SM9_2_BREAKOUT_MODE_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 4,
        'allowed_directions': [1, -1],
        'description': 'SM9.2 — Breakout Mode (WDO)',
        'params': {
            'regime_filter': 'both',  # Breakouts operam em qualquer regime (Etapa 6.5 v2)
            'compression_max_bars': 20,
            'entry_mode': 'bilateral_oco',
            'entry_buffer_ticks': 1,
            'expiracao_barras': 5,
            'stop_buffer_atr': 0.1,
            'target_mode': 'measured_move',
            'target_rr': 2.0,
            'trail_be_trigger': 1.0,
            'gate_macro': False,
            'compression_min_bars': 5,
            'compression_max_range_atr': 1.2,
            'compression_min_overlap': 0.4,
            'target_mm_mult': 2.0,
            'time_stop_bars': 4,
            'stop_mode': 'estrutural',
        },
    }))
    
    # =========================================================================
    # ONDA 4 — SM10, SM11
    # =========================================================================
    
    # --- SM10 WIN (MTR) --- [IGUAL]
    # Resultado: 48 trades, PF=1.64, PnL=R$ +4.510
    instances.append(SM10Base({
        'id': 'SM10_1_MTR_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 2,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'description': 'SM10.1 — Major Trend Reversal (WIN)',
        'params': {
            'regime_filter': 'trend',
            'min_regime_confidence': 0.3,
            'climax_atr_mult': 2.0,
            'max_bars_after_exhaustion': 20,
            'test_proximity_atr': 1.5,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'trail_trigger_mult': 1.0,
            'min_trend_bars': 15,
            'wedge_lookback': 30,
            'require_wedge_or_climax': False,
            'tl_break_margin_atr': 0.1,
            'max_bars_for_test': 20,
            'test_must_hold': True,
            'signal_min_body_pct': 0.33,
            'signal_min_range_atr': 0.3,
            'use_measured_move': True,
            'expiracao_barras': 2,
        },
    }))
    
    # --- SM11 WIN (Wedge) --- [NOVA — ganha R$ 1.560]
    # Resultado: 71 trades, PF=1.89, PnL=R$ +10.165
    # NOTA: target_rr=2.5 + time_stop=25 (nova) vs target_rr=3.0 + time_stop=20 (oficial)
    instances.append(SM11Base({
        'id': 'SM11_1_WEDGE_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'description': 'SM11.1 — Wedge (WIN) [NOVA]',
        'params': {
            'regime_filter': 'trend',
            'wedge_lookback': 20,
            'min_wedge_bars': 6,
            'min_push_size_atr': 0.5,
            'signal_min_body_pct': 0.25,
            'stop_atr_mult': 0.8,
            'target_rr': 2.5,
            'trail_trigger_mult': 1.0,
            'require_diminishing': True,
            'signal_min_range_atr': 0.3,
            'signal_close_beyond_mid': True,
            'stop_beyond_extreme': True,
            'use_measured_move': True,
            'expiracao_barras': 2,
        },
    }))
    
    # =========================================================================
    # ONDA 5 — SM12 (Bloco A + Bloco B)
    # =========================================================================
    
    # --- SM12.1 TFO WIN ---
    # PF=1.80, trades=21
    instances.append(SM12_TFO({
        'id': 'SM12_1_TFO_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM12.1 — Trend From Open (WIN)',
        'params': {
            'regime_filter': 'both',
            'spike_max_bar_index': 5,
            'spike_body_pct': 0.5,
            'spike_min_range_atr': 0.5,
            'stop_atr_mult': 0.8,
            'target_rr': 2.5,
            'time_stop_bars': 20,
            'spike_min_bars': 2,
            'use_spike_midpoint_stop': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
            'time_start': dtime(9, 5),
            'time_end': dtime(10, 30),
        },
    }))
    
    # --- SM12.1 TFO WDO --- [RELAXADA Etapa 9 — mais sinais]
    # Relaxado: time_end 10:30→12:00, spike_body 0.5→0.35, max_daily 3→5
    instances.append(SM12_TFO({
        'id': 'SM12_1_TFO_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 5,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'description': 'SM12.1 — Trend From Open (WDO) [RELAXADA]',
        'params': {
            'regime_filter': 'both',
            'spike_max_bar_index': 8,
            'spike_body_pct': 0.35,
            'spike_min_range_atr': 0.3,
            'stop_atr_mult': 0.8,
            'target_rr': 1.5,
            'time_stop_bars': 15,
            'spike_min_bars': 1,
            'use_spike_midpoint_stop': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 3,
            'time_start': dtime(9, 5),
            'time_end': dtime(12, 0),
        },
    }))
    
    # --- SM12.3 SC WIN ---
    # PF=2.55, trades=24
    instances.append(SM12_SpikeChannel({
        'id': 'SM12_3_SC_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'description': 'SM12.3 — Spike & Channel (WIN)',
        'params': {
            'regime_filter': 'trend',
            'spike_min_bars': 3,
            'spike_body_pct': 0.45,
            'spike_min_range_atr': 0.7,
            'spike_same_dir_pct': 0.75,
            'channel_min_bars': 6,
            'pullback_max_depth_atr': 1.5,
            'stop_atr_mult': 1.2,
            'target_rr': 2.5,
            'tight_ema_side_pct': 0.65,
            'signal_min_body_pct': 0.3,
            'signal_close_favor': True,
            'use_measured_move': False,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 25,
            'expiracao_barras': 2,
            'veto_three_pushes': True,
            'max_trades_per_channel': 2,
            'time_start': dtime(9, 15),
            'time_end': dtime(16, 30),
        },
    }))
    
    # --- SM12.3 SC WDO --- [RELAXADA Etapa 9 — mais sinais]
    # Relaxado: channel_min 8→5, spike_body 0.55→0.40, max_per_channel 2→3, max_daily 3→5
    instances.append(SM12_SpikeChannel({
        'id': 'SM12_3_SC_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 5,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM12.3 — Spike & Channel (WDO) [RELAXADA]',
        'params': {
            'regime_filter': 'trend',
            'spike_min_bars': 2,
            'spike_body_pct': 0.40,
            'spike_min_range_atr': 0.4,
            'spike_same_dir_pct': 0.65,
            'channel_min_bars': 5,
            'pullback_max_depth_atr': 2.0,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'tight_ema_side_pct': 0.55,
            'signal_min_body_pct': 0.25,
            'signal_close_favor': True,
            'use_measured_move': False,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 20,
            'expiracao_barras': 3,
            'veto_three_pushes': False,
            'max_trades_per_channel': 3,
            'time_start': dtime(9, 10),
            'time_end': dtime(16, 30),
        },
    }))
    
    # --- SM12.6 RO WIN ---
    # PF=1.35, trades=136
    instances.append(SM12_RetornoOrigem({
        'id': 'SM12_6_RO_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM12.6 — Retorno à Origem (WIN)',
        'params': {
            'regime_filter': 'trend',
            'channel_min_bars': 10,
            'channel_ema_side_pct': 0.55,
            'max_bars_for_signal': 5,
            'stop_atr_mult': 1.2,
            'target_rr': 2.5,
            'time_stop_bars': 20,
            'tl_break_ema_cross': True,
            'max_bars_for_tl_break': 20,
            'signal_min_body_pct': 0.3,
            'use_origin_target': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 3,
            'time_start': dtime(9, 30),
            'time_end': dtime(16, 30),
        },
    }))
    
    # --- SM12.2 MC WIN ---
    # PF=1.32, trades=193
    instances.append(SM12_MicroCanal({
        'id': 'SM12_2_MC_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': 'SM12.2 — Micro Canal (WIN)',
        'params': {
            'regime_filter': 'both',
            'micro_min_bars': 5,
            'micro_max_bars': 8,
            'micro_max_range_atr': 2.5,
            'stop_atr_mult': 1.2,
            'target_rr': 2.0,
            'use_micro_range_stop': False,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
            'time_stop_bars': 20,
        },
    }))
    
    # --- SM12.4 DL WDO --- [RECALIBRADA Etapa 9 — 180 trades com WR 18%, entrando demais]
    # Correção: trend_min_bars 12→18, max_daily_trades 3→1, stop_atr_mult 1.2→0.8
    instances.append(SM12_DuelingLines({
        'id': 'SM12_4_DL_WDO',
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 1,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'description': 'SM12.4 — Dueling Lines (WDO) [RECALIBRADA]',
        'params': {
            'regime_filter': 'trend',
            'trend_min_bars': 18,
            'trend_ema_side_pct': 0.65,
            'wedge_min_bars': 5,
            'stop_atr_mult': 0.8,
            'target_rr': 2.0,
            'use_wedge_range_stop': False,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 15,
            'expiracao_barras': 2,
            'wedge_max_bars': 10,
            'wedge_convergence_min': 0.30,
        },
    }))
    
    # =========================================================================
    # CATEGORIA A — EXPANSÃO (Etapa 9)
    # Apenas instâncias WIN validadas. WDO requer calibração específica.
    # =========================================================================
    
    # --- SM12_5 FO WIN (Fade Overshoot) --- [NOVA - PnL +R$ 3.410, WR 38.3%]
    instances.append(SM12_FadeOvershoot({
        'id': 'SM12_5_FO_WIN',
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 10,
        'allowed_directions': [1, -1],
        'description': 'SM12.5 — Fade the Overshoot (WIN)',
        'params': {
            'regime_filter': 'trend',
            'channel_min_bars': 10,
            'channel_ema_side_pct': 0.60,
            'overshoot_min_range_atr': 1.0,
            'overshoot_body_pct': 0.45,
            'overshoot_exceed_atr': 0.20,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_ema_target': True,
            'time_stop_bars': 10,
            'expiracao_barras': 2,
        },
    }))
    
    # =========================================================================
    # NOTA: Instâncias WDO espelhadas (SM6_2, SM7_2, SM10_2, SM11_2, SM12_2_MC,
    # SM12_4_DL_WIN, SM12_5_FO_WDO, SM12_6_RO_WDO) foram REMOVIDAS após teste.
    # Resultado: TODAS destruíram valor massivamente (-R$ 257k total).
    # Causa: O WDO tem microestrutura diferente e requer calibração específica.
    # Próximo passo: Investigar e calibrar cada instância WDO individualmente.
    # =========================================================================
    
    return instances


def get_sm12_configs() -> list:
    """
    Retorna as configurações SM12 como dicionários (para recriação mês a mês).
    Cada item contém 'class', 'config' e 'asset'.
    """
    from datetime import time as dtime
    return [
        {
            'class': SM12_TFO,
            'id': 'SM12_1_TFO_WIN',
            'asset': Asset.WIN,
            'config': {
                'id': 'SM12_1_TFO_WIN',
                'asset': Asset.WIN,
                'lot_size': 10,
                'max_daily_trades': 3,
                'time_stop_bars': 20,
                'allowed_directions': [1, -1],
                'description': 'SM12.1 — Trend From Open (WIN)',
                'params': {
                    'spike_max_bar_index': 5, 'spike_body_pct': 0.5, 'spike_min_range_atr': 0.5,
                    'stop_atr_mult': 0.8, 'target_rr': 2.5, 'time_stop_bars': 20,
                    'spike_min_bars': 2, 'use_spike_midpoint_stop': True,
                    'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
                    'time_start': dtime(9, 5), 'time_end': dtime(10, 30),
                },
            },
        },
        {
            'class': SM12_TFO,
            'id': 'SM12_1_TFO_WDO',
            'asset': Asset.WDO,
            'config': {
                'id': 'SM12_1_TFO_WDO',
                'asset': Asset.WDO,
                'lot_size': 10,
                'max_daily_trades': 3,
                'time_stop_bars': 15,
                'allowed_directions': [1, -1],
                'description': 'SM12.1 — Trend From Open (WDO)',
                'params': {
                    'spike_max_bar_index': 5, 'spike_body_pct': 0.5, 'spike_min_range_atr': 0.5,
                    'stop_atr_mult': 0.8, 'target_rr': 1.5, 'time_stop_bars': 15,
                    'spike_min_bars': 2, 'use_spike_midpoint_stop': True,
                    'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
                    'time_start': dtime(9, 5), 'time_end': dtime(10, 30),
                },
            },
        },
        {
            'class': SM12_SpikeChannel,
            'id': 'SM12_3_SC_WIN',
            'asset': Asset.WIN,
            'config': {
                'id': 'SM12_3_SC_WIN',
                'asset': Asset.WIN,
                'lot_size': 10,
                'max_daily_trades': 3,
                'time_stop_bars': 25,
                'allowed_directions': [1, -1],
                'description': 'SM12.3 — Spike & Channel (WIN)',
                'params': {
                    'spike_min_bars': 3, 'spike_body_pct': 0.45, 'spike_min_range_atr': 0.7,
                    'spike_same_dir_pct': 0.75, 'channel_min_bars': 6, 'pullback_max_depth_atr': 1.5,
                    'stop_atr_mult': 1.2, 'target_rr': 2.5, 'tight_ema_side_pct': 0.65,
                    'signal_min_body_pct': 0.3, 'signal_close_favor': True, 'use_measured_move': False,
                    'trail_trigger_mult': 1.0, 'time_stop_bars': 25, 'expiracao_barras': 2,
                    'veto_three_pushes': True, 'max_trades_per_channel': 2,
                    'time_start': dtime(9, 15), 'time_end': dtime(16, 30),
                },
            },
        },
        {
            'class': SM12_SpikeChannel,
            'id': 'SM12_3_SC_WDO',
            'asset': Asset.WDO,
            'config': {
                'id': 'SM12_3_SC_WDO',
                'asset': Asset.WDO,
                'lot_size': 10,
                'max_daily_trades': 3,
                'time_stop_bars': 25,
                'allowed_directions': [1, -1],
                'description': 'SM12.3 — Spike & Channel (WDO)',
                'params': {
                    'spike_min_bars': 2, 'spike_body_pct': 0.55, 'spike_min_range_atr': 0.5,
                    'spike_same_dir_pct': 0.75, 'channel_min_bars': 8, 'pullback_max_depth_atr': 1.5,
                    'stop_atr_mult': 1.2, 'target_rr': 2.5, 'tight_ema_side_pct': 0.65,
                    'signal_min_body_pct': 0.3, 'signal_close_favor': True, 'use_measured_move': False,
                    'trail_trigger_mult': 1.0, 'time_stop_bars': 25, 'expiracao_barras': 2,
                    'veto_three_pushes': True, 'max_trades_per_channel': 2,
                    'time_start': dtime(9, 15), 'time_end': dtime(16, 30),
                },
            },
        },
        {
            'class': SM12_RetornoOrigem,
            'id': 'SM12_6_RO_WIN',
            'asset': Asset.WIN,
            'config': {
                'id': 'SM12_6_RO_WIN',
                'asset': Asset.WIN,
                'lot_size': 10,
                'max_daily_trades': 3,
                'time_stop_bars': 20,
                'allowed_directions': [1, -1],
                'description': 'SM12.6 — Retorno à Origem (WIN)',
                'params': {
                    'channel_min_bars': 10, 'channel_ema_side_pct': 0.55,
                    'max_bars_for_signal': 5, 'stop_atr_mult': 1.2, 'target_rr': 2.5,
                    'time_stop_bars': 20, 'tl_break_ema_cross': True,
                    'max_bars_for_tl_break': 20, 'signal_min_body_pct': 0.3,
                    'use_origin_target': True, 'trail_trigger_mult': 1.0,
                    'expiracao_barras': 3, 'time_start': dtime(9, 30), 'time_end': dtime(16, 30),
                },
            },
        },
        {
            'class': SM12_MicroCanal,
            'id': 'SM12_2_MC_WIN',
            'asset': Asset.WIN,
            'config': {
                'id': 'SM12_2_MC_WIN',
                'asset': Asset.WIN,
                'lot_size': 10,
                'max_daily_trades': 3,
                'time_stop_bars': 20,
                'allowed_directions': [1, -1],
                'description': 'SM12.2 — Micro Canal (WIN)',
                'params': {
                    'micro_min_bars': 5, 'micro_max_bars': 8, 'micro_max_range_atr': 2.5,
                    'stop_atr_mult': 1.2, 'target_rr': 2.0, 'use_micro_range_stop': False,
                    'trail_trigger_mult': 1.0, 'expiracao_barras': 2, 'time_stop_bars': 20,
                },
            },
        },
        {
            'class': SM12_DuelingLines,
            'id': 'SM12_4_DL_WDO',
            'asset': Asset.WDO,
            'config': {
                'id': 'SM12_4_DL_WDO',
                'asset': Asset.WDO,
                'lot_size': 10,
                'max_daily_trades': 3,
                'time_stop_bars': 20,
                'allowed_directions': [1, -1],
                'description': 'SM12.4 — Dueling Lines (WDO)',
                'params': {
                    'trend_min_bars': 12, 'trend_ema_side_pct': 0.6, 'wedge_min_bars': 4,
                    'stop_atr_mult': 1.2, 'target_rr': 2.5, 'use_wedge_range_stop': False,
                    'trail_trigger_mult': 1.0, 'time_stop_bars': 20, 'expiracao_barras': 2,
                    'wedge_max_bars': 12, 'wedge_convergence_min': 0.25,
                },
            },
        },
    ]


# =========================================================================
# VALIDAÇÃO RÁPIDA
# =========================================================================
if __name__ == '__main__':
    instances = create_cerebro_instances()
    print(f"Total de instâncias criadas: {len(instances)}")
    print()
    win_count = sum(1 for i in instances if i.asset == Asset.WIN)
    wdo_count = sum(1 for i in instances if i.asset == Asset.WDO)
    print(f"WIN: {win_count} | WDO: {wdo_count}")
    print()
    for i, inst in enumerate(instances, 1):
        print(f"  {i:2d}. {inst.instance_id} ({inst.description})")
