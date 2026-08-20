"""Debug SM7 — entender por que 0 trades com o BacktestRunner.
O problema pode ser que o BacktestRunner não está chamando on_bar corretamente,
ou que a lógica de consolidação nunca detecta nada.

Vou instrumentar a estratégia para contar internamente."""
import sys, time
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset, Bar, Indicators, State

class SM7Debug(SM7Base):
    """SM7 instrumentada para debug."""
    
    def __init__(self, config):
        super().__init__(config)
        self.debug_on_bar_calls = 0
        self.debug_consolidations = 0
        self.debug_ignitions = 0
        self.debug_directions = 0
        self.debug_vetos = 0
        self.debug_entries = 0
    
    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        self.debug_on_bar_calls += 1
        self._update_buffers(bar)
        self._detect_consolidation(bar, indicators)
        
        if self.state == State.IDLE and self.can_trade():
            if self._consolidation_detected:
                self.debug_consolidations += 1
                
                if self._is_ignition_bar(bar, indicators):
                    self.debug_ignitions += 1
                    
                    direction = self._get_breakout_direction(bar)
                    if direction != 0 and direction in self.allowed_directions:
                        self.debug_directions += 1
                        
                        vetoed = self._check_vetos(bar, indicators, direction)
                        if vetoed:
                            self.debug_vetos += 1
                        else:
                            self.debug_entries += 1
                            self._enter_trade(bar, indicators, direction)
        
        elif self.state == State.ARMED:
            pass
        
        elif self.state == State.POSITIONED:
            self._manage_position(bar, indicators)


# Testar com vários configs
configs = [
    ('default', {
        'min_consolidation_bars': 8, 'max_consolidation_atr': 1.5,
        'min_overlap_pct': 0.50, 'min_body_ratio': 0.60,
        'max_tail_contra': 0.20, 'min_range_atr': 0.8,
        'must_break_range': True, 'entry_mode': 'market',
        'stop_atr_mult': 1.0, 'target_rr': 2.0,
        'use_measured_move': True, 'trail_trigger_mult': 1.0,
        'rubber_band_mult': 2.5, 'veto_climax': True,
    }),
    ('very_relaxed', {
        'min_consolidation_bars': 3, 'max_consolidation_atr': 3.0,
        'min_overlap_pct': 0.30, 'min_body_ratio': 0.50,
        'max_tail_contra': 0.30, 'min_range_atr': 0.5,
        'must_break_range': False, 'entry_mode': 'market',
        'stop_atr_mult': 1.0, 'target_rr': 1.5,
        'use_measured_move': True, 'trail_trigger_mult': 1.0,
        'rubber_band_mult': 5.0, 'veto_climax': False,
    }),
]

for name, params in configs:
    config = {
        'id': f'SM7_{name}',
        'asset': Asset.WIN,
        'description': f'SM7 {name}',
        'params': params,
        'max_daily_trades': 10,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }
    
    strategy = SM7Debug(config)
    runner = BacktestRunner({
        'parquet_path': 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'asset': Asset.WIN,
        'strategies': [strategy],
        'verbose': False,
    })
    result = runner.run()
    
    print(f"\n=== {name} ===")
    print(f"  on_bar calls: {strategy.debug_on_bar_calls}")
    print(f"  Consolidações (IDLE + detected): {strategy.debug_consolidations}")
    print(f"  Barras de ignição: {strategy.debug_ignitions}")
    print(f"  Com direção válida: {strategy.debug_directions}")
    print(f"  Vetados: {strategy.debug_vetos}")
    print(f"  Entradas submetidas: {strategy.debug_entries}")
    print(f"  Trades finais: {result.get('total_trades', 0)}")
    print(f"  PF: {result.get('profit_factor', 0):.2f}")
