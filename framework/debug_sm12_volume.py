"""
Debug de Volume SM12 — Testar variações de parâmetros para SM12.1 (TFO) e SM12.3 (Spike&Channel)
para encontrar configurações que gerem volume adequado (>= 30 trades em 6 meses).
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from datetime import time as dtime
from engines.backtest_runner import BacktestRunner
from strategies.sm12_spike_channel import SM12_TFO, SM12_SpikeChannel, SM12_RetornoOrigem
from core.models import Asset

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


def test_instance(inst, parquet):
    config = {
        'parquet_path': parquet,
        'asset': inst.asset,
        'strategies': [inst],
        'capital_inicial': 100000,
        'custo_por_contrato': 0.5 if inst.asset == Asset.WDO else 0.31,
    }
    runner = BacktestRunner(config)
    result = runner.run()
    return result.get('total_trades', 0), result.get('profit_factor', 0), result.get('equity_final', 0)


def test_tfo_variations():
    """Testar variações da SM12.1 TFO para aumentar volume."""
    print("\n" + "=" * 60)
    print("SM12.1 TFO — VARIAÇÕES DE PARÂMETROS (WIN)")
    print("=" * 60)
    
    variations = [
        # (spike_max_bar_index, spike_min_bars, spike_body_pct, spike_min_range_atr, time_end)
        (4, 2, 0.60, 0.8, dtime(10, 0)),    # Default
        (6, 2, 0.50, 0.6, dtime(10, 30)),    # Relaxado
        (8, 2, 0.45, 0.5, dtime(11, 0)),     # Muito relaxado
        (6, 2, 0.55, 0.7, dtime(10, 30)),    # Moderado
        (5, 2, 0.50, 0.5, dtime(10, 0)),     # Relaxado corpo+range
        (6, 3, 0.50, 0.5, dtime(10, 30)),    # 3 barras mínimas, relaxado
        (8, 2, 0.40, 0.4, dtime(11, 0)),     # Ultra relaxado
    ]
    
    for i, (max_idx, min_bars, body_pct, range_atr, t_end) in enumerate(variations):
        inst = SM12_TFO({
            'id': f'TFO_v{i}',
            'asset': Asset.WIN,
            'params': {
                'spike_max_bar_index': max_idx,
                'spike_min_bars': min_bars,
                'spike_body_pct': body_pct,
                'spike_min_range_atr': range_atr,
                'stop_atr_mult': 1.2,
                'target_rr': 2.0,
                'use_spike_midpoint_stop': True,
                'trail_trigger_mult': 1.0,
                'time_stop_bars': 20,
                'expiracao_barras': 2,
                'time_start': dtime(9, 5),
                'time_end': t_end,
            },
            'max_daily_trades': 1,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        })
        
        trades, pf, eq = test_instance(inst, PARQUET_WIN)
        label = f"idx={max_idx} min={min_bars} body={body_pct} rng={range_atr} end={t_end}"
        print(f"  v{i}: {label:50s} → Trades={trades:3d} PF={pf:.2f} Eq=R${eq:.0f}")


def test_sc_variations():
    """Testar variações da SM12.3 Spike&Channel para aumentar volume."""
    print("\n" + "=" * 60)
    print("SM12.3 SPIKE&CHANNEL — VARIAÇÕES DE PARÂMETROS (WIN)")
    print("=" * 60)
    
    variations = [
        # (spike_min_bars, spike_body_pct, spike_min_range_atr, spike_same_dir_pct, channel_min_bars, pullback_max_depth_atr)
        (3, 0.55, 0.7, 0.75, 8, 1.5),     # Default
        (2, 0.50, 0.6, 0.70, 6, 2.0),     # Relaxado
        (2, 0.45, 0.5, 0.65, 5, 2.5),     # Muito relaxado
        (3, 0.50, 0.5, 0.65, 6, 2.0),     # Moderado
        (2, 0.40, 0.4, 0.60, 4, 3.0),     # Ultra relaxado
        (2, 0.50, 0.6, 0.75, 5, 2.0),     # Spike relaxado, canal strict
        (3, 0.45, 0.5, 0.70, 5, 2.0),     # Balanceado
    ]
    
    for i, (min_bars, body_pct, range_atr, same_dir, ch_min, pb_depth) in enumerate(variations):
        inst = SM12_SpikeChannel({
            'id': f'SC_v{i}',
            'asset': Asset.WIN,
            'params': {
                'spike_min_bars': min_bars,
                'spike_body_pct': body_pct,
                'spike_min_range_atr': range_atr,
                'spike_same_dir_pct': same_dir,
                'channel_min_bars': ch_min,
                'tight_ema_side_pct': 0.65,
                'pullback_max_depth_atr': pb_depth,
                'signal_min_body_pct': 0.30,
                'signal_close_favor': True,
                'stop_atr_mult': 1.0,
                'target_rr': 2.0,
                'use_measured_move': False,
                'trail_trigger_mult': 1.0,
                'time_stop_bars': 25,
                'expiracao_barras': 2,
                'veto_three_pushes': False,
                'max_trades_per_channel': 3,
            },
            'max_daily_trades': 3,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        })
        
        trades, pf, eq = test_instance(inst, PARQUET_WIN)
        label = f"spk={min_bars} body={body_pct} rng={range_atr} dir={same_dir} ch={ch_min} pb={pb_depth}"
        print(f"  v{i}: {label:55s} → Trades={trades:3d} PF={pf:.2f} Eq=R${eq:.0f}")


if __name__ == '__main__':
    test_tfo_variations()
    test_sc_variations()
    print("\n\nCONCLUÍDO!")
