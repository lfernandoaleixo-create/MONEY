"""
Teste de Melhorias de Calibração — SM6 e SM7
=============================================
Testa 3 frentes de melhoria isoladamente e combinadas:
1. Filtro de Horário (janelas de operação)
2. Saída Inteligente (trailing progressivo, saída parcial)
3. Filtro de Volatilidade Diária (ATR do dia)

Para cada melhoria, roda o backtest com e sem, medindo o impacto.
"""
import sys, time, json
from datetime import time as dtime
from multiprocessing import Pool
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset, Bar, Indicators, State, ExitReason, Order, OrderType

# ============================================================
# WRAPPERS COM MELHORIAS
# ============================================================

class SM6WithImprovements(SM6Base):
    """SM6 com melhorias parametrizáveis."""
    
    def __init__(self, config: dict):
        super().__init__(config)
        improvements = config.get('improvements', {})
        
        # Filtro de Horário
        self.time_filter_enabled = improvements.get('time_filter', False)
        self.time_start = improvements.get('time_start', dtime(9, 30))
        self.time_end = improvements.get('time_end', dtime(16, 30))
        self.veto_first_bar = improvements.get('veto_first_bar', False)
        self.veto_last_bars = improvements.get('veto_last_bars', 0)
        
        # Saída Inteligente
        self.trailing_mode = improvements.get('trailing_mode', 'be')  # 'be', 'progressive', 'bar_by_bar'
        self.partial_exit = improvements.get('partial_exit', False)
        self.partial_at_rr = improvements.get('partial_at_rr', 1.0)
        self.partial_pct = improvements.get('partial_pct', 0.50)
        self._partial_done = False
        
        # Filtro de Volatilidade
        self.vol_filter_enabled = improvements.get('vol_filter', False)
        self.vol_min_percentile = improvements.get('vol_min_percentile', 0.30)
        self._daily_atrs = []
        self._current_day_atr = 0
    
    def _check_vetos(self, bar: Bar, indicators: Indicators) -> bool:
        """Override com filtros adicionais."""
        # Filtros originais
        if super()._check_vetos(bar, indicators):
            return True
        
        # Filtro de Horário Parametrizável
        if self.time_filter_enabled:
            if bar.time_start < self.time_start or bar.time_start > self.time_end:
                return True
        
        # Veto primeira barra
        if self.veto_first_bar and bar.bar_number == 1:
            return True
        
        # Veto últimas barras
        if self.veto_last_bars > 0 and bar.time_start >= dtime(17, 55 - self.veto_last_bars * 5):
            return True
        
        # Filtro de Volatilidade
        if self.vol_filter_enabled:
            atr = indicators.atr_14
            if len(self._daily_atrs) >= 5:
                sorted_atrs = sorted(self._daily_atrs)
                threshold_idx = int(len(sorted_atrs) * self.vol_min_percentile)
                if atr < sorted_atrs[threshold_idx]:
                    return True
        
        return False
    
    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Override com gestão melhorada."""
        if self.position is None:
            return
        
        # Trailing progressivo (mover stop para mínima/máxima das últimas N barras)
        if self.trailing_mode == 'progressive':
            self._trailing_progressive(bar, indicators)
        elif self.trailing_mode == 'bar_by_bar':
            self._trailing_bar_by_bar(bar, indicators)
        else:
            # Trailing breakeven padrão
            self._aplicar_trailing_be(bar, trail_trigger_mult=self.trail_trigger_mult)
        
        # Time stop
        if self.time_stop_bars > 0 and self._bars_since_entry >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)
    
    def _trailing_progressive(self, bar: Bar, indicators: Indicators) -> None:
        """Trailing que move stop para mínima das últimas 3 barras após 1R."""
        if self.position is None:
            return
        
        risco = abs(self.position.entry_price - self.position.original_stop_loss)
        if risco <= 0:
            return
        
        # Primeiro: breakeven após 1R
        self._aplicar_trailing_be(bar, trail_trigger_mult=1.0)
        
        # Depois: trailing por mínima/máxima das últimas 3 barras
        if len(self._bars_buffer) >= 3:
            if self.position.direction == 1:
                excursao = bar.high - self.position.entry_price
                if excursao >= risco * 1.5:
                    trail_level = min(b.low for b in self._bars_buffer[-3:])
                    if trail_level > self.position.stop_loss:
                        self.update_stop(trail_level)
            else:
                excursao = self.position.entry_price - bar.low
                if excursao >= risco * 1.5:
                    trail_level = max(b.high for b in self._bars_buffer[-3:])
                    if trail_level < self.position.stop_loss:
                        self.update_stop(trail_level)
    
    def _trailing_bar_by_bar(self, bar: Bar, indicators: Indicators) -> None:
        """Trailing agressivo: move stop para extremo da barra anterior após 1R."""
        if self.position is None:
            return
        
        risco = abs(self.position.entry_price - self.position.original_stop_loss)
        if risco <= 0:
            return
        
        # Primeiro: breakeven após 1R
        self._aplicar_trailing_be(bar, trail_trigger_mult=1.0)
        
        # Depois: trail pela barra anterior
        if len(self._bars_buffer) >= 2:
            prev_bar = self._bars_buffer[-2]
            if self.position.direction == 1:
                excursao = bar.high - self.position.entry_price
                if excursao >= risco * 1.5:
                    trail_level = prev_bar.low
                    if trail_level > self.position.stop_loss:
                        self.update_stop(trail_level)
            else:
                excursao = self.position.entry_price - bar.low
                if excursao >= risco * 1.5:
                    trail_level = prev_bar.high
                    if trail_level < self.position.stop_loss:
                        self.update_stop(trail_level)
    
    def on_day_start(self, current_date) -> None:
        """Registrar ATR do dia anterior para filtro de volatilidade."""
        super().on_day_start(current_date)
        if self._current_day_atr > 0:
            self._daily_atrs.append(self._current_day_atr)
            if len(self._daily_atrs) > 20:
                self._daily_atrs.pop(0)
        self._partial_done = False
    
    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """Override para registrar ATR do dia."""
        self._current_day_atr = indicators.atr_14
        super().on_bar(bar, indicators)


class SM7WithImprovements(SM7Base):
    """SM7 com melhorias parametrizáveis."""
    
    def __init__(self, config: dict):
        super().__init__(config)
        improvements = config.get('improvements', {})
        
        # Filtro de Horário
        self.time_filter_enabled = improvements.get('time_filter', False)
        self.time_start = improvements.get('time_start', dtime(9, 30))
        self.time_end = improvements.get('time_end', dtime(16, 30))
        self.veto_first_bar = improvements.get('veto_first_bar', False)
        
        # Saída Inteligente
        self.trailing_mode = improvements.get('trailing_mode', 'be')
        
        # Filtro de Volatilidade
        self.vol_filter_enabled = improvements.get('vol_filter', False)
        self.vol_min_percentile = improvements.get('vol_min_percentile', 0.30)
        self._daily_atrs = []
        self._current_day_atr = 0
    
    def _check_vetos(self, bar: Bar, indicators: Indicators, direction: int) -> bool:
        """Override com filtros adicionais."""
        if super()._check_vetos(bar, indicators, direction):
            return True
        
        # Filtro de Horário
        if self.time_filter_enabled:
            if bar.time_start < self.time_start or bar.time_start > self.time_end:
                return True
        
        # Veto primeira barra
        if self.veto_first_bar and bar.bar_number == 1:
            return True
        
        # Filtro de Volatilidade
        if self.vol_filter_enabled:
            atr = indicators.atr_14
            if len(self._daily_atrs) >= 5:
                sorted_atrs = sorted(self._daily_atrs)
                threshold_idx = int(len(sorted_atrs) * self.vol_min_percentile)
                if atr < sorted_atrs[threshold_idx]:
                    return True
        
        return False
    
    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Override com gestão melhorada."""
        if self.position is None:
            return
        
        if self.trailing_mode == 'progressive':
            self._trailing_progressive(bar, indicators)
        elif self.trailing_mode == 'bar_by_bar':
            self._trailing_bar_by_bar(bar, indicators)
        else:
            self._aplicar_trailing_be(bar, trail_trigger_mult=self.trail_trigger_mult)
        
        if self.time_stop_bars > 0 and self._bars_since_entry >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)
    
    def _trailing_progressive(self, bar: Bar, indicators: Indicators) -> None:
        """Trailing progressivo — mínima das últimas 3 barras após 1.5R."""
        if self.position is None:
            return
        risco = abs(self.position.entry_price - self.position.original_stop_loss)
        if risco <= 0:
            return
        self._aplicar_trailing_be(bar, trail_trigger_mult=1.0)
        if len(self._bars_buffer) >= 3:
            if self.position.direction == 1:
                excursao = bar.high - self.position.entry_price
                if excursao >= risco * 1.5:
                    trail_level = min(b.low for b in self._bars_buffer[-3:])
                    if trail_level > self.position.stop_loss:
                        self.update_stop(trail_level)
            else:
                excursao = self.position.entry_price - bar.low
                if excursao >= risco * 1.5:
                    trail_level = max(b.high for b in self._bars_buffer[-3:])
                    if trail_level < self.position.stop_loss:
                        self.update_stop(trail_level)
    
    def _trailing_bar_by_bar(self, bar: Bar, indicators: Indicators) -> None:
        """Trailing agressivo — extremo da barra anterior após 1.5R."""
        if self.position is None:
            return
        risco = abs(self.position.entry_price - self.position.original_stop_loss)
        if risco <= 0:
            return
        self._aplicar_trailing_be(bar, trail_trigger_mult=1.0)
        if len(self._bars_buffer) >= 2:
            prev_bar = self._bars_buffer[-2]
            if self.position.direction == 1:
                excursao = bar.high - self.position.entry_price
                if excursao >= risco * 1.5:
                    trail_level = prev_bar.low
                    if trail_level > self.position.stop_loss:
                        self.update_stop(trail_level)
            else:
                excursao = self.position.entry_price - bar.low
                if excursao >= risco * 1.5:
                    trail_level = prev_bar.high
                    if trail_level < self.position.stop_loss:
                        self.update_stop(trail_level)
    
    def on_day_start(self, current_date) -> None:
        """Registrar ATR do dia anterior."""
        super().on_day_start(current_date)
        if self._current_day_atr > 0:
            self._daily_atrs.append(self._current_day_atr)
            if len(self._daily_atrs) > 20:
                self._daily_atrs.pop(0)
    
    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """Override para registrar ATR do dia."""
        self._current_day_atr = indicators.atr_14
        super().on_bar(bar, indicators)


# ============================================================
# FUNÇÃO DE BACKTEST
# ============================================================

def run_scenario(args):
    """Roda um cenário de backtest."""
    strategy_cls, asset, base_params, improvements, scenario_name = args
    
    config = {
        'id': scenario_name,
        'asset': asset,
        'description': scenario_name,
        'params': base_params,
        'improvements': improvements,
        'max_daily_trades': 4,
        'time_stop_bars': 20 if 'SM6' in scenario_name else 15,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }
    
    try:
        strategy = strategy_cls(config)
        parquet = 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
        runner = BacktestRunner({
            'parquet_path': parquet,
            'asset': asset,
            'strategies': [strategy],
            'verbose': False,
        })
        result = runner.run()
        return {
            'scenario': scenario_name,
            'trades': result.get('total_trades', 0),
            'pf': result.get('profit_factor', 0),
            'wr': result.get('win_rate', 0) * 100,
            'net': result.get('equity_final', 0),
            'dd': result.get('max_drawdown', 0),
        }
    except Exception as e:
        return {'scenario': scenario_name, 'trades': 0, 'pf': 0, 'wr': 0, 'net': 0, 'dd': 0, 'error': str(e)}


# ============================================================
# CENÁRIOS
# ============================================================

SM6_BASE = {
    'min_swings': 2, 'min_trend_bars': 8, 'macro_filter': True,
    'min_pullback_bars': 3, 'max_pullback_bars': 20, 'max_depth_pct': 0.80,
    'require_ema_touch': True, 'ema_proximity_atr': 0.5,
    'signal_min_body_pct': 0.45, 'signal_min_range_atr': 0.25,
    'stop_atr_mult': 1.0, 'target_rr': 2.0, 'use_measured_move': True,
    'trail_trigger_mult': 1.0, 'expiracao_barras': 2,
}

SM7_BASE = {
    'min_consolidation_bars': 8, 'max_consolidation_atr': 1.5,
    'min_overlap_pct': 0.45, 'min_body_ratio': 0.55, 'max_tail_contra': 0.22,
    'min_range_atr': 0.8, 'must_break_range': True, 'entry_mode': 'market',
    'stop_atr_mult': 1.0, 'target_rr': 2.0, 'use_measured_move': True,
    'trail_trigger_mult': 1.0, 'rubber_band_mult': 3.0, 'veto_climax': True,
}

scenarios = []

# --- BASELINE (sem melhorias) ---
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, {}, 'SM6_BASELINE'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, {}, 'SM7_BASELINE'))

# --- FILTRO DE HORÁRIO ---
# Janela 1: 9:30 - 16:30 (evita abertura e fechamento)
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'time_filter': True, 'time_start': dtime(9, 30), 'time_end': dtime(16, 30)}, 'SM6_HORA_9h30_16h30'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'time_filter': True, 'time_start': dtime(9, 30), 'time_end': dtime(16, 30)}, 'SM7_HORA_9h30_16h30'))

# Janela 2: 9:15 - 12:00 + 14:00 - 16:30 (evita almoço também)
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'time_filter': True, 'time_start': dtime(9, 15), 'time_end': dtime(11, 55)}, 'SM6_HORA_MANHA'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'time_filter': True, 'time_start': dtime(9, 15), 'time_end': dtime(11, 55)}, 'SM7_HORA_MANHA'))

# Janela 3: 14:00 - 16:30 (só tarde)
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'time_filter': True, 'time_start': dtime(14, 0), 'time_end': dtime(16, 30)}, 'SM6_HORA_TARDE'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'time_filter': True, 'time_start': dtime(14, 0), 'time_end': dtime(16, 30)}, 'SM7_HORA_TARDE'))

# Veto primeira barra
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'veto_first_bar': True}, 'SM6_VETO_1BARRA'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'veto_first_bar': True}, 'SM7_VETO_1BARRA'))

# --- SAÍDA INTELIGENTE ---
# Trailing progressivo (mínima das últimas 3 barras)
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'trailing_mode': 'progressive'}, 'SM6_TRAIL_PROGRESSIVE'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'trailing_mode': 'progressive'}, 'SM7_TRAIL_PROGRESSIVE'))

# Trailing bar-by-bar (extremo da barra anterior)
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'trailing_mode': 'bar_by_bar'}, 'SM6_TRAIL_BARBYBAR'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'trailing_mode': 'bar_by_bar'}, 'SM7_TRAIL_BARBYBAR'))

# Target 1.5:1 (mais conservador)
sm6_target15 = dict(SM6_BASE); sm6_target15['target_rr'] = 1.5
sm7_target15 = dict(SM7_BASE); sm7_target15['target_rr'] = 1.5
scenarios.append((SM6WithImprovements, Asset.WIN, sm6_target15, {}, 'SM6_TARGET_1.5'))
scenarios.append((SM7WithImprovements, Asset.WIN, sm7_target15, {}, 'SM7_TARGET_1.5'))

# Target 2.5:1 (mais agressivo)
sm6_target25 = dict(SM6_BASE); sm6_target25['target_rr'] = 2.5
sm7_target25 = dict(SM7_BASE); sm7_target25['target_rr'] = 2.5
scenarios.append((SM6WithImprovements, Asset.WIN, sm6_target25, {}, 'SM6_TARGET_2.5'))
scenarios.append((SM7WithImprovements, Asset.WIN, sm7_target25, {}, 'SM7_TARGET_2.5'))

# Target 3:1 (muito agressivo)
sm6_target30 = dict(SM6_BASE); sm6_target30['target_rr'] = 3.0
sm7_target30 = dict(SM7_BASE); sm7_target30['target_rr'] = 3.0
scenarios.append((SM6WithImprovements, Asset.WIN, sm6_target30, {}, 'SM6_TARGET_3.0'))
scenarios.append((SM7WithImprovements, Asset.WIN, sm7_target30, {}, 'SM7_TARGET_3.0'))

# --- FILTRO DE VOLATILIDADE ---
# Percentil 30 (só opera quando ATR > 30% dos dias)
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'vol_filter': True, 'vol_min_percentile': 0.30}, 'SM6_VOL_P30'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'vol_filter': True, 'vol_min_percentile': 0.30}, 'SM7_VOL_P30'))

# Percentil 50 (só opera quando ATR > mediana)
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'vol_filter': True, 'vol_min_percentile': 0.50}, 'SM6_VOL_P50'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'vol_filter': True, 'vol_min_percentile': 0.50}, 'SM7_VOL_P50'))

# --- COMBINAÇÕES ---
# Melhor horário + trailing progressivo
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'time_filter': True, 'time_start': dtime(9, 30), 'time_end': dtime(16, 30), 
     'trailing_mode': 'progressive'}, 'SM6_COMBO_HORA+TRAIL'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'time_filter': True, 'time_start': dtime(9, 30), 'time_end': dtime(16, 30), 
     'trailing_mode': 'progressive'}, 'SM7_COMBO_HORA+TRAIL'))

# Horário + volatilidade
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'time_filter': True, 'time_start': dtime(9, 30), 'time_end': dtime(16, 30), 
     'vol_filter': True, 'vol_min_percentile': 0.30}, 'SM6_COMBO_HORA+VOL'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'time_filter': True, 'time_start': dtime(9, 30), 'time_end': dtime(16, 30), 
     'vol_filter': True, 'vol_min_percentile': 0.30}, 'SM7_COMBO_HORA+VOL'))

# Tudo junto
scenarios.append((SM6WithImprovements, Asset.WIN, SM6_BASE, 
    {'time_filter': True, 'time_start': dtime(9, 30), 'time_end': dtime(16, 30), 
     'trailing_mode': 'progressive', 'vol_filter': True, 'vol_min_percentile': 0.30}, 
    'SM6_COMBO_TUDO'))
scenarios.append((SM7WithImprovements, Asset.WIN, SM7_BASE, 
    {'time_filter': True, 'time_start': dtime(9, 30), 'time_end': dtime(16, 30), 
     'trailing_mode': 'progressive', 'vol_filter': True, 'vol_min_percentile': 0.30}, 
    'SM7_COMBO_TUDO'))

# ============================================================
# EXECUÇÃO
# ============================================================

if __name__ == '__main__':
    print(f"{'='*100}")
    print(f"TESTE DE MELHORIAS DE CALIBRAÇÃO — SM6 + SM7")
    print(f"{'='*100}")
    print(f"Total de cenários: {len(scenarios)}")
    print()
    
    t0 = time.time()
    
    # Rodar sequencialmente (mais confiável)
    results = []
    for i, scenario in enumerate(scenarios):
        r = run_scenario(scenario)
        results.append(r)
        if (i + 1) % 5 == 0:
            print(f"  Progresso: {i+1}/{len(scenarios)} cenários...")
    
    elapsed = time.time() - t0
    print(f"\nConcluído em {elapsed:.0f}s")
    
    # Separar SM6 e SM7
    sm6_results = [r for r in results if 'SM6' in r['scenario']]
    sm7_results = [r for r in results if 'SM7' in r['scenario']]
    
    # Imprimir resultados SM6
    print(f"\n{'='*100}")
    print(f"{'SM6 — RESULTADOS':^100}")
    print(f"{'='*100}")
    print(f"{'Cenário':<30} {'PF':>6} {'WR':>6} {'T':>4} {'Net':>8} {'DD':>7}")
    print(f"{'-'*100}")
    for r in sm6_results:
        marker = " ★" if r['pf'] > 1.54 else ""  # Melhor que baseline
        print(f"{r['scenario']:<30} {r['pf']:6.2f} {r['wr']:5.1f}% {r['trades']:4d} {r['net']:8.0f} {r['dd']:7.0f}{marker}")
    
    # Imprimir resultados SM7
    print(f"\n{'='*100}")
    print(f"{'SM7 — RESULTADOS':^100}")
    print(f"{'='*100}")
    print(f"{'Cenário':<30} {'PF':>6} {'WR':>6} {'T':>4} {'Net':>8} {'DD':>7}")
    print(f"{'-'*100}")
    for r in sm7_results:
        marker = " ★" if r['pf'] > 1.37 else ""  # Melhor que baseline
        print(f"{r['scenario']:<30} {r['pf']:6.2f} {r['wr']:5.1f}% {r['trades']:4d} {r['net']:8.0f} {r['dd']:7.0f}{marker}")
    
    # Salvar JSON
    with open('resultado_melhorias_calibracao.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\nResultados salvos em: resultado_melhorias_calibracao.json")
