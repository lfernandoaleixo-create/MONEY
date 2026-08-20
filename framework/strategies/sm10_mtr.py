"""
SM10 — Major Trend Reversal (MTR)
==================================
Bloco 3 (Al Brooks) — Setup-Mãe 10
Instâncias: 10.1 (WIN) e 10.2 (WDO)

CONCEITO CENTRAL:
- Operar REVERSÕES de tendência confirmadas
- Sequência: Tendência clara → Exaustão → TL Break → Teste do extremo → Signal bar
- A exaustão pode ser: Clímax (barra gigante), Wedge (3 pushes), ou Parabólica (aceleração)
- O TL Break confirma que a tendência perdeu força (close cruza EMA20)
- O Teste do extremo é o "higher low" ou "lower high" que confirma a reversão
- A signal bar no teste é o gatilho final

DIFERENÇA DE OUTROS SETUPS:
- SM6 opera A FAVOR da tendência (pullback)
- SM10 opera CONTRA a tendência (reversão)
- SM10 exige MAIS confirmação (exaustão + TL break + teste)
- Menor frequência mas maior payoff por trade

[FONTE]: CI_SM10_MTR.md
"""

import sys
from typing import Optional, List
from datetime import time as dtime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.base_strategy import BaseStrategy
from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason, ContractSpecs
)
from helpers.regime_classifier import classify_regime, MarketRegime, RegimeResult
from helpers.pattern_detection import is_three_pushes, is_tl_break

# ============================================================
# CONSTANTES
# ============================================================

STOP_EMERGENCIA_WIN = 400   # Pontos máximos de stop (WIN) — MTR precisa de mais respiro
STOP_EMERGENCIA_WDO = 20    # Pontos máximos de stop (WDO)
BUFFER_SIZE = 60            # Barras no buffer (MTR precisa de mais contexto)
SWING_LOOKBACK = 3          # Barras para confirmar pivot


# ============================================================
# CLASSE BASE SM10
# ============================================================

class SM10Base(BaseStrategy):
    """
    SM10 Major Trend Reversal — Classe base para todas as instâncias.
    
    Máquina de Estados Estendida:
    IDLE → TREND_EXHAUSTED → TL_BREAK_CONFIRMED → TEST_IN_PROGRESS → ARMED → POSITIONED → FINISHED
    
    Cada transição exige confirmação específica:
    1. IDLE → TREND_EXHAUSTED: Tendência clara + sinal de exaustão
    2. TREND_EXHAUSTED → TL_BREAK_CONFIRMED: Close cruza EMA20 (TL break)
    3. TL_BREAK_CONFIRMED → TEST_IN_PROGRESS: Preço retorna ao extremo (teste)
    4. TEST_IN_PROGRESS → ARMED: Signal bar no teste
    5. ARMED → POSITIONED: Ordem preenchida
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros Calibráveis ===
        params = self.parameters
        
        # Detecção de Tendência
        self.min_trend_bars = params.get('min_trend_bars', 15)       # Barras mínimas em tendência
        self.min_regime_confidence = params.get('min_regime_confidence', 0.4)  # Confiança mínima do regime
        
        # Exaustão
        self.climax_atr_mult = params.get('climax_atr_mult', 2.0)    # Barra >= N*ATR = clímax
        self.wedge_lookback = params.get('wedge_lookback', 30)        # Barras para buscar 3 pushes
        self.require_wedge_or_climax = params.get('require_wedge_or_climax', False)  # Se True, exige pelo menos um
        
        # TL Break
        self.tl_break_margin_atr = params.get('tl_break_margin_atr', 0.1)  # Margem em ATRs para TL break
        self.max_bars_after_exhaustion = params.get('max_bars_after_exhaustion', 15)  # Timeout para TL break
        
        # Teste do Extremo
        self.test_proximity_atr = params.get('test_proximity_atr', 1.0)  # Proximidade do extremo em ATRs
        self.max_bars_for_test = params.get('max_bars_for_test', 20)     # Timeout para teste
        self.test_must_hold = params.get('test_must_hold', True)         # Teste não pode romper o extremo
        
        # Signal Bar
        self.signal_min_body_pct = params.get('signal_min_body_pct', 0.33)  # Corpo mínimo
        self.signal_min_range_atr = params.get('signal_min_range_atr', 0.3) # Range mínimo em ATRs
        
        # Stop e Alvo
        self.stop_atr_mult = params.get('stop_atr_mult', 1.2)      # Stop em múltiplos de ATR
        self.target_rr = params.get('target_rr', 2.0)               # Target em múltiplos do risco
        self.use_measured_move = params.get('use_measured_move', True)  # Usar measured move
        
        # Gestão
        self.trail_trigger_mult = params.get('trail_trigger_mult', 1.5)  # BE trigger (mais conservador)
        self.expiracao_barras = params.get('expiracao_barras', 2)
        
        # Filtro de Horário
        self.time_start = params.get('time_start', dtime(9, 30))
        self.time_end = params.get('time_end', dtime(16, 30))
        
        # === Estado Interno ===
        self._bars_buffer: List[Bar] = []
        self._bar_count: int = 0
        
        # Swings
        self._swing_highs: List[float] = []
        self._swing_lows: List[float] = []
        self._swing_high_bars: List[int] = []
        self._swing_low_bars: List[int] = []
        
        # Tendência detectada
        self._trend_direction: int = 0  # +1 bull, -1 bear
        self._trend_start_bar: int = 0
        self._trend_extreme: float = 0.0  # Extremo da tendência (high para bull, low para bear)
        
        # Exaustão
        self._exhaustion_bar: int = 0
        self._exhaustion_type: str = ""  # "climax", "wedge", "parabolic"
        
        # TL Break
        self._tl_break_bar: int = 0
        self._first_leg_extreme: float = 0.0  # Extremo da primeira perna de reversão
        
        # Teste
        self._test_start_bar: int = 0
        self._test_extreme: float = 0.0  # Extremo atingido durante o teste
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    # ================================================================
    # ON_BAR — Lógica Principal
    # ================================================================

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Máquina de estados estendida para MTR.
        """
        self._bar_count += 1
        self._update_buffers(bar)
        self._detect_swings(bar)
        
        # === IDLE: Procurar tendência + exaustão ===
        if self.state == State.IDLE and self.can_trade():
            self._check_exhaustion(bar, indicators)
        
        # === TREND_EXHAUSTED: Aguardar TL Break ===
        elif self.state == State.TREND_EXHAUSTED:
            self._check_tl_break(bar, indicators)
        
        # === TL_BREAK_CONFIRMED: Aguardar teste do extremo ===
        elif self.state == State.TL_BREAK_CONFIRMED:
            self._check_test(bar, indicators)
        
        # === TEST_IN_PROGRESS: Aguardar signal bar ===
        elif self.state == State.TEST_IN_PROGRESS:
            self._check_signal_bar(bar, indicators)
        
        # === ARMED: Ordem pendente ===
        elif self.state == State.ARMED:
            pass  # Engine gerencia
        
        # === POSITIONED: Gestão ===
        elif self.state == State.POSITIONED:
            self._manage_position(bar, indicators)

    # ================================================================
    # BUFFERS E SWINGS (idêntico à SM6)
    # ================================================================

    def _update_buffers(self, bar: Bar) -> None:
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > BUFFER_SIZE:
            self._bars_buffer.pop(0)

    def _detect_swings(self, bar: Bar) -> None:
        n = len(self._bars_buffer)
        if n < SWING_LOOKBACK * 2 + 1:
            return
        
        mid_idx = n - SWING_LOOKBACK - 1
        mid_bar = self._bars_buffer[mid_idx]
        
        # Swing High
        is_swing_high = True
        for i in range(1, SWING_LOOKBACK + 1):
            if self._bars_buffer[mid_idx - i].high >= mid_bar.high:
                is_swing_high = False
                break
            if self._bars_buffer[mid_idx + i].high >= mid_bar.high:
                is_swing_high = False
                break
        
        if is_swing_high:
            self._swing_highs.append(mid_bar.high)
            self._swing_high_bars.append(self._bar_count - SWING_LOOKBACK)
            if len(self._swing_highs) > 10:
                self._swing_highs.pop(0)
                self._swing_high_bars.pop(0)
        
        # Swing Low
        is_swing_low = True
        for i in range(1, SWING_LOOKBACK + 1):
            if self._bars_buffer[mid_idx - i].low <= mid_bar.low:
                is_swing_low = False
                break
            if self._bars_buffer[mid_idx + i].low <= mid_bar.low:
                is_swing_low = False
                break
        
        if is_swing_low:
            self._swing_lows.append(mid_bar.low)
            self._swing_low_bars.append(self._bar_count - SWING_LOOKBACK)
            if len(self._swing_lows) > 10:
                self._swing_lows.pop(0)
                self._swing_low_bars.pop(0)

    # ================================================================
    # FASE 1: DETECÇÃO DE EXAUSTÃO
    # ================================================================

    def _check_exhaustion(self, bar: Bar, indicators: Indicators) -> None:
        """
        Detecta tendência clara + sinal de exaustão.
        Transita para TREND_EXHAUSTED se encontrar.
        """
        atr = indicators.atr_14
        if atr <= 0 or not indicators.warmup_complete:
            return
        
        # 1. Classificar regime — precisa ser tendência
        if len(self._bars_buffer) < 20:
            return
        
        regime = classify_regime(self._bars_buffer[-20:], indicators)
        
        if regime.regime not in (MarketRegime.TREND_BULL, MarketRegime.TREND_BEAR):
            return
        if regime.confidence < self.min_regime_confidence:
            return
        
        trend_dir = regime.trend_direction  # +1 ou -1
        
        # 2. Verificar exaustão — pelo menos uma das condições:
        exhaustion_type = self._detect_exhaustion_signal(bar, indicators, trend_dir)
        
        if exhaustion_type:
            self.state = State.TREND_EXHAUSTED
            self._trend_direction = trend_dir
            self._exhaustion_bar = self._bar_count
            self._exhaustion_type = exhaustion_type
            
            # Registrar extremo da tendência
            if trend_dir == 1:
                self._trend_extreme = max(b.high for b in self._bars_buffer[-10:])
            else:
                self._trend_extreme = min(b.low for b in self._bars_buffer[-10:])

    def _detect_exhaustion_signal(self, bar: Bar, indicators: Indicators, trend_dir: int) -> str:
        """
        Detecta sinais de exaustão na tendência.
        Retorna tipo de exaustão ou "" se nenhum detectado.
        """
        atr = indicators.atr_14
        
        # A) Clímax: Barra muito grande na direção da tendência
        if bar.range_size >= self.climax_atr_mult * atr:
            # Deve ser na direção da tendência
            if trend_dir == 1 and bar.is_bullish:
                return "climax"
            if trend_dir == -1 and bar.is_bearish:
                return "climax"
        
        # B) Wedge: 3 pushes progressivos com momentum decrescente
        lookback = min(self.wedge_lookback, len(self._bars_buffer))
        if lookback >= 10:
            if is_three_pushes(self._bars_buffer[-lookback:], trend_dir):
                return "wedge"
        
        # C) Parabólica: Aceleração (últimas 5 barras todas na direção, cada vez maiores)
        if len(self._bars_buffer) >= 5:
            last5 = self._bars_buffer[-5:]
            all_same_dir = all(
                (b.is_bullish if trend_dir == 1 else b.is_bearish) for b in last5
            )
            if all_same_dir:
                ranges = [b.range_size for b in last5]
                # Acelerando: cada barra maior que a anterior (pelo menos 3 de 4 comparações)
                accelerating = sum(1 for i in range(1, 5) if ranges[i] > ranges[i-1] * 0.9)
                if accelerating >= 3:
                    return "parabolic"
        
        # D) Sem exigência estrita — qualquer tendência longa pode reverter
        if not self.require_wedge_or_climax:
            # Se a tendência tem muitas barras (>= 2x min_trend_bars), considerar exausta
            if len(self._swing_highs) >= 3 and len(self._swing_lows) >= 3:
                # Verificar que a tendência está madura (muitos swings)
                if trend_dir == 1:
                    # Bull: pelo menos 3 HH consecutivos
                    recent = self._swing_highs[-3:]
                    if all(recent[i] > recent[i-1] for i in range(1, 3)):
                        return "mature_trend"
                else:
                    recent = self._swing_lows[-3:]
                    if all(recent[i] < recent[i-1] for i in range(1, 3)):
                        return "mature_trend"
        
        return ""

    # ================================================================
    # FASE 2: TL BREAK
    # ================================================================

    def _check_tl_break(self, bar: Bar, indicators: Indicators) -> None:
        """
        Aguarda o rompimento da trendline (close cruza EMA20).
        Timeout: max_bars_after_exhaustion barras.
        """
        atr = indicators.atr_14
        ema20 = indicators.ema_20
        
        # Timeout
        if self._bar_count - self._exhaustion_bar > self.max_bars_after_exhaustion:
            self._reset_to_idle()
            return
        
        # TL Break = close cruza EMA20 CONTRA a tendência
        # Para bull trend: close < EMA20 (rompeu para baixo)
        # Para bear trend: close > EMA20 (rompeu para cima)
        reversal_dir = -self._trend_direction  # Direção da reversão
        
        tl_broken = is_tl_break(
            bar=bar,
            trendline_level=ema20,
            direction=reversal_dir,
            recent_bars=self._bars_buffer[-5:] if len(self._bars_buffer) >= 5 else None,
            ema20=ema20,
            min_close_beyond_pct=self.tl_break_margin_atr,
            atr=atr,
            require_ema_cross=False,  # O próprio is_tl_break já verifica close vs trendline
            require_gap_bar=False,
            require_trend_bars=0,
        )
        
        if tl_broken:
            self.state = State.TL_BREAK_CONFIRMED
            self._tl_break_bar = self._bar_count
            
            # Registrar extremo da primeira perna de reversão
            if reversal_dir == 1:  # Reversão para cima (era bear)
                self._first_leg_extreme = bar.high
            else:  # Reversão para baixo (era bull)
                self._first_leg_extreme = bar.low

    # ================================================================
    # FASE 3: TESTE DO EXTREMO
    # ================================================================

    def _check_test(self, bar: Bar, indicators: Indicators) -> None:
        """
        Aguarda o preço retornar ao extremo da tendência (teste).
        O teste é o "higher low" (se era bull) ou "lower high" (se era bear).
        """
        atr = indicators.atr_14
        
        # Timeout
        if self._bar_count - self._tl_break_bar > self.max_bars_for_test:
            self._reset_to_idle()
            return
        
        # Atualizar first_leg_extreme se preço continua na direção da reversão
        reversal_dir = -self._trend_direction
        if reversal_dir == 1:
            self._first_leg_extreme = max(self._first_leg_extreme, bar.high)
        else:
            self._first_leg_extreme = min(self._first_leg_extreme, bar.low)
        
        # Verificar se o preço está RETORNANDO ao extremo da tendência
        # (voltando na direção da tendência original = teste)
        if self._trend_direction == 1:
            # Era bull → extremo era um high → teste = preço sobe de volta perto do high
            distance_to_extreme = self._trend_extreme - bar.high
            if distance_to_extreme <= self.test_proximity_atr * atr:
                # Preço está perto do extremo — teste em andamento
                if self.test_must_hold and bar.high > self._trend_extreme:
                    # Rompeu o extremo — não é MTR, é continuação
                    self._reset_to_idle()
                    return
                self.state = State.TEST_IN_PROGRESS
                self._test_start_bar = self._bar_count
                self._test_extreme = bar.high
        else:
            # Era bear → extremo era um low → teste = preço cai de volta perto do low
            distance_to_extreme = bar.low - self._trend_extreme
            if distance_to_extreme <= self.test_proximity_atr * atr:
                if self.test_must_hold and bar.low < self._trend_extreme:
                    self._reset_to_idle()
                    return
                self.state = State.TEST_IN_PROGRESS
                self._test_start_bar = self._bar_count
                self._test_extreme = bar.low

    # ================================================================
    # FASE 4: SIGNAL BAR NO TESTE
    # ================================================================

    def _check_signal_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Aguarda signal bar durante o teste do extremo.
        A signal bar deve ser na direção da REVERSÃO (contra a tendência original).
        """
        atr = indicators.atr_14
        
        # Timeout (5 barras no teste é o máximo)
        if self._bar_count - self._test_start_bar > 5:
            # Teste falhou — voltar para TL_BREAK_CONFIRMED para tentar outro teste
            self.state = State.TL_BREAK_CONFIRMED
            return
        
        # Atualizar extremo do teste
        if self._trend_direction == 1:
            self._test_extreme = max(self._test_extreme, bar.high)
            # Se rompeu o extremo da tendência, abortar
            if self.test_must_hold and self._test_extreme > self._trend_extreme:
                self._reset_to_idle()
                return
        else:
            self._test_extreme = min(self._test_extreme, bar.low)
            if self.test_must_hold and self._test_extreme < self._trend_extreme:
                self._reset_to_idle()
                return
        
        # Verificar signal bar
        reversal_dir = -self._trend_direction
        
        if not self._is_valid_signal(bar, indicators, reversal_dir):
            return
        
        # Verificar vetos
        if self._check_vetos(bar, indicators):
            return
        
        # Signal bar válida — armar entrada
        self._arm_entry(bar, indicators, reversal_dir)

    def _is_valid_signal(self, bar: Bar, indicators: Indicators, direction: int) -> bool:
        """
        Verifica se a barra é uma signal bar válida para MTR.
        """
        atr = indicators.atr_14
        
        # Direção correta (a favor da reversão)
        if direction == 1 and not bar.is_bullish:
            return False
        if direction == -1 and not bar.is_bearish:
            return False
        
        # Range mínimo
        if bar.range_size <= 0:
            return False
        
        # Corpo mínimo
        body_ratio = bar.body_size / bar.range_size
        if body_ratio < self.signal_min_body_pct:
            return False
        
        # Range mínimo em ATRs
        if atr > 0 and bar.range_size < self.signal_min_range_atr * atr:
            return False
        
        # Fechar na metade a favor
        midpoint = (bar.high + bar.low) / 2
        if direction == 1 and bar.close < midpoint:
            return False
        if direction == -1 and bar.close > midpoint:
            return False
        
        return True

    # ================================================================
    # VETOS
    # ================================================================

    def _check_vetos(self, bar: Bar, indicators: Indicators) -> bool:
        """Retorna True se algum veto está ativo (NÃO entrar)."""
        atr = indicators.atr_14
        
        if atr <= 0:
            return True
        
        # Veto 1: Horário
        if bar.time_start < self.time_start or bar.time_start > self.time_end:
            return True
        # Veto almoço
        if dtime(12, 0) <= bar.time_start <= dtime(13, 30):
            return True
        
        # Veto 2: Rubber band (preço muito longe da EMA20 — contra a reversão)
        ema20 = indicators.ema_20
        if ema20 > 0:
            distance = abs(bar.close - ema20)
            if distance > 3.0 * atr:
                return True
        
        # Veto 3: R:R insuficiente (verificado na arm_entry, mas pré-filtro aqui)
        # Se o stop seria muito grande vs o alvo potencial
        tick = self._specs['tick_size']
        reversal_dir = -self._trend_direction
        if reversal_dir == 1:
            potential_stop = bar.low - tick - bar.close
        else:
            potential_stop = bar.close - (bar.high + tick)
        
        if abs(potential_stop) > 2.5 * atr:
            return True
        
        return False

    # ================================================================
    # ENTRADA
    # ================================================================

    def _arm_entry(self, bar: Bar, indicators: Indicators, direction: int) -> None:
        """Submete ordem STOP para entrada na reversão."""
        tick = self._specs['tick_size']
        atr = indicators.atr_14
        
        # Preço de entrada: 1 tick além da signal bar
        if direction == 1:
            entry_price = bar.high + tick
        else:
            entry_price = bar.low - tick
        
        # Stop baseado em ATR
        stop_distance = atr * self.stop_atr_mult
        
        # Clamp
        min_stop = atr * 0.5
        max_stop = atr * 3.0
        stop_distance = max(min_stop, min(stop_distance, max_stop))
        
        # Stop emergência
        max_emergency = STOP_EMERGENCIA_WIN if self.asset == Asset.WIN else STOP_EMERGENCIA_WDO
        stop_distance = min(stop_distance, max_emergency)
        
        # Arredondar para tick
        stop_distance = round(stop_distance / tick) * tick
        if stop_distance <= 0:
            return
        
        # Stop price
        if direction == 1:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance
        
        # Alvo
        if self.use_measured_move:
            # Measured move: tamanho da primeira perna de reversão
            first_leg_size = abs(self._first_leg_extreme - self._trend_extreme)
            target_distance = max(first_leg_size * 0.618, stop_distance * self.target_rr)
        else:
            target_distance = stop_distance * self.target_rr
        
        target_distance = round(target_distance / tick) * tick
        
        if direction == 1:
            target_price = entry_price + target_distance
        else:
            target_price = entry_price - target_distance
        
        # Verificar R:R mínimo (1.5:1)
        if target_distance < stop_distance * 1.5:
            return
        
        # Submeter ordem
        order = Order(
            instance_id=self.instance_id,
            direction=direction,
            order_type=OrderType.STOP,
            qty=self.lot_size,
            price=entry_price,
            stop_loss=stop_price,
            take_profit=target_price,
            bars_valid=self.expiracao_barras,
        )
        
        self.submit_order(order)

    # ================================================================
    # GESTÃO
    # ================================================================

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Gestão: trailing breakeven + time stop."""
        if self.position is None:
            return
        
        self._aplicar_trailing_be(bar, trail_trigger_mult=self.trail_trigger_mult)
        
        if self.time_stop_bars > 0 and self._bars_since_entry >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)

    # ================================================================
    # HELPERS
    # ================================================================

    def _reset_to_idle(self) -> None:
        """Reset completo para IDLE."""
        self.state = State.IDLE
        self._trend_direction = 0
        self._exhaustion_bar = 0
        self._exhaustion_type = ""
        self._tl_break_bar = 0
        self._test_start_bar = 0

    # ================================================================
    # CALLBACKS
    # ================================================================

    def on_day_start(self, current_date) -> None:
        super().on_day_start(current_date)
        self._reset_to_idle()

    def on_order_expired(self, order: Order) -> None:
        super().on_order_expired(order)
        # Após expiração, voltar para TL_BREAK_CONFIRMED para tentar outro teste
        self.state = State.TL_BREAK_CONFIRMED

    def on_position_closed(self, trade: Trade) -> None:
        super().on_position_closed(trade)
        self._reset_to_idle()


# ============================================================
# FÁBRICA DE INSTÂNCIAS
# ============================================================

def create_sm10_instances() -> list:
    """Cria as instâncias da SM10 conforme CI."""
    instances = []
    
    # 10.1: MTR WIN
    instances.append(SM10Base({
        'id': 'SM10_1_MTR_WIN',
        'asset': Asset.WIN,
        'description': 'Major Trend Reversal WIN — Reversão de tendência confirmada',
        'params': {
            'min_trend_bars': 15,
            'min_regime_confidence': 0.4,
            'climax_atr_mult': 2.0,
            'wedge_lookback': 30,
            'require_wedge_or_climax': False,
            'tl_break_margin_atr': 0.1,
            'max_bars_after_exhaustion': 15,
            'test_proximity_atr': 1.0,
            'max_bars_for_test': 20,
            'test_must_hold': True,
            'signal_min_body_pct': 0.33,
            'signal_min_range_atr': 0.3,
            'stop_atr_mult': 1.2,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.5,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 2,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 10.2: MTR WDO
    instances.append(SM10Base({
        'id': 'SM10_2_MTR_WDO',
        'asset': Asset.WDO,
        'description': 'Major Trend Reversal WDO — Reversão de tendência confirmada',
        'params': {
            'min_trend_bars': 15,
            'min_regime_confidence': 0.4,
            'climax_atr_mult': 2.0,
            'wedge_lookback': 30,
            'require_wedge_or_climax': False,
            'tl_break_margin_atr': 0.1,
            'max_bars_after_exhaustion': 15,
            'test_proximity_atr': 1.0,
            'max_bars_for_test': 20,
            'test_must_hold': True,
            'signal_min_body_pct': 0.33,
            'signal_min_range_atr': 0.3,
            'stop_atr_mult': 1.2,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.5,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 2,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    return instances
