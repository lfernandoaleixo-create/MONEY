"""Debug SM7 v3 — entender por que _get_breakout_direction retorna 0.
O problema: a consolidação inclui a barra atual no cálculo do range,
então a barra nunca pode fechar ACIMA do consolidation_high (ela É o high).
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset, Bar, Indicators, State

class SM7Debug3(SM7Base):
    """SM7 instrumentada para debug detalhado."""
    
    def __init__(self, config):
        super().__init__(config)
        self.debug_calls = 0
        self.debug_ignitions_with_details = []
    
    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        self.debug_calls += 1
        self._update_buffers(bar)
        self._detect_consolidation(bar, indicators)
        
        if self.state == State.IDLE and self.can_trade():
            if self._consolidation_detected:
                if self._is_ignition_bar(bar, indicators):
                    # Registrar detalhes para entender o problema
                    if len(self.debug_ignitions_with_details) < 10:
                        self.debug_ignitions_with_details.append({
                            'bar_close': bar.close,
                            'bar_high': bar.high,
                            'bar_low': bar.low,
                            'bar_bullish': bar.is_bullish,
                            'cons_high': self._consolidation_high,
                            'cons_low': self._consolidation_low,
                            'cons_bars': self._consolidation_bars_count,
                            'direction_result': self._get_breakout_direction(bar),
                            'close_gt_high': bar.close > self._consolidation_high,
                            'close_lt_low': bar.close < self._consolidation_low,
                        })
        
        elif self.state == State.POSITIONED:
            self._manage_position(bar, indicators)


# Testar com must_break_range=False para que _is_ignition_bar passe
config = {
    'id': 'SM7_debug3',
    'asset': Asset.WIN,
    'description': 'SM7 Debug3',
    'params': {
        'min_consolidation_bars': 3,
        'max_consolidation_atr': 3.0,
        'min_overlap_pct': 0.30,
        'min_body_ratio': 0.50,
        'max_tail_contra': 0.30,
        'min_range_atr': 0.5,
        'must_break_range': False,  # Não exigir rompimento na _is_ignition_bar
        'entry_mode': 'market',
        'stop_atr_mult': 1.0,
        'target_rr': 1.5,
        'use_measured_move': True,
        'trail_trigger_mult': 1.0,
        'rubber_band_mult': 5.0,
        'veto_climax': False,
    },
    'max_daily_trades': 10,
    'time_stop_bars': 15,
    'allowed_directions': [1, -1],
    'lot_size': 1,
}

strategy = SM7Debug3(config)
runner = BacktestRunner({
    'parquet_path': 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
    'asset': Asset.WIN,
    'strategies': [strategy],
    'verbose': False,
})
result = runner.run()

print(f"on_bar calls: {strategy.debug_calls}")
print(f"Ignitions com detalhes: {len(strategy.debug_ignitions_with_details)}")
print()

for i, d in enumerate(strategy.debug_ignitions_with_details):
    print(f"  #{i+1}: close={d['bar_close']:.0f} high={d['bar_high']:.0f} low={d['bar_low']:.0f} "
          f"bull={d['bar_bullish']} | cons_high={d['cons_high']:.0f} cons_low={d['cons_low']:.0f} "
          f"cons_bars={d['cons_bars']} | dir={d['direction_result']} "
          f"close>high={d['close_gt_high']} close<low={d['close_lt_low']}")

print(f"\n→ O PROBLEMA: A consolidação INCLUI a barra atual no buffer!")
print(f"   Quando _detect_consolidation roda, a barra atual já foi adicionada ao buffer.")
print(f"   Portanto, consolidation_high >= bar.high >= bar.close, e bar.close NUNCA > consolidation_high!")
