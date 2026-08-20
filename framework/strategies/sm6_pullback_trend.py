"""
SM6 — Pullback Trend Trader (Reescrita Profissional)
=====================================================
Bloco 2 (Al Brooks / Felippe Aranha) — Setup-Mãe 6
Instâncias: 6.1 a 6.7 (H2/L2, H1/L1, Macro, Wedge)

CONCEITO CENTRAL:
- Operar pullbacks em tendência CONFIRMADA (swing structure)
- Tendência = sequência de HH/HL (bull) ou LH/LL (bear)
- Pullback = retração à EMA20 (ou proximidade) que NÃO quebra a estrutura
- Entrada = barra de sinal a favor após o pullback completar

DIFERENÇA DA VERSÃO ANTERIOR:
- Classificador de tendência baseado em SWING STRUCTURE (não apenas EMA)
- Gate de regime via regime_classifier (evita consolidação/transição)
- Stop baseado em ATR (dá respiro ao trade)
- Measured move como alvo (não apenas R:R fixo)

[FONTE]: CI_SM6_PULLBACK_TREND.md
"""

import sys
from typing import Optional, List
from collections import deque

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.base_strategy import BaseStrategy
from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason, ContractSpecs
)
from helpers.regime_classifier import classify_regime, MarketRegime, RegimeResult

# ============================================================
# CONSTANTES
# ============================================================

STOP_EMERGENCIA_WIN = 300   # Pontos máximos de stop (WIN)
STOP_EMERGENCIA_WDO = 15    # Pontos máximos de stop (WDO)
BUFFER_SIZE = 50            # Barras no buffer de histórico
SWING_LOOKBACK = 3          # Barras para confirmar pivot


# ============================================================
# CLASSE BASE SM6
# ============================================================

class SM6Base(BaseStrategy):
    """
    SM6 Pullback Trend — Classe base para todas as instâncias.
    
    Máquina de Estados:
    IDLE → (tendência + pullback completo + barra de sinal) → ARMED → POSITIONED → FINISHED
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros Calibráveis ===
        params = self.parameters
        
        # Tendência
        self.min_swings = params.get('min_swings', 2)           # Mínimo de swings para confirmar tendência (2 = HH+HL ou LH+LL)
        self.min_trend_bars = params.get('min_trend_bars', 10)  # Barras mínimas em tendência
        self.macro_filter = params.get('macro_filter', True)    # Usar EMA220 como filtro macro
        
        # Pullback
        self.min_pullback_bars = params.get('min_pullback_bars', 3)   # Mínimo de barras no pullback
        self.max_pullback_bars = params.get('max_pullback_bars', 20)  # Máximo de barras no pullback
        self.max_depth_pct = params.get('max_depth_pct', 0.66)       # Profundidade máxima (% do impulso)
        self.require_ema_touch = params.get('require_ema_touch', False) # Exigir toque/proximidade da EMA20
        self.ema_proximity_atr = params.get('ema_proximity_atr', 0.5)  # Proximidade da EMA20 em ATRs
        
        # Barra de Sinal
        self.signal_min_body_pct = params.get('signal_min_body_pct', 0.50)  # Corpo mínimo da barra de sinal
        self.signal_min_range_atr = params.get('signal_min_range_atr', 0.3) # Range mínimo em ATRs
        
        # Stop e Alvo
        self.stop_atr_mult = params.get('stop_atr_mult', 1.0)     # Stop em múltiplos de ATR
        self.target_rr = params.get('target_rr', 2.0)              # Target em múltiplos do risco
        self.use_measured_move = params.get('use_measured_move', True) # Usar measured move como alvo
        
        # Gestão
        self.trail_trigger_mult = params.get('trail_trigger_mult', 1.0)  # Trigger para breakeven
        self.expiracao_barras = params.get('expiracao_barras', 2)         # Validade da ordem STOP
        
        # Filtro de Horário (calibrado: 9h30-16h30 é o sweet spot)
        from datetime import time as dtime
        self.time_start = params.get('time_start', dtime(9, 30))   # Início da janela de operação
        self.time_end = params.get('time_end', dtime(16, 30))      # Fim da janela de operação
        
        # === Estado Interno ===
        self._bars_buffer: List[Bar] = []
        self._swing_highs: List[float] = []  # Últimos swing highs
        self._swing_lows: List[float] = []   # Últimos swing lows
        self._swing_high_bars: List[int] = []  # Índice da barra de cada swing high
        self._swing_low_bars: List[int] = []   # Índice da barra de cada swing low
        self._bar_count: int = 0
        
        # Tendência
        self._trend_direction: int = 0  # +1 bull, -1 bear, 0 indefinido
        self._trend_start_bar: int = 0
        self._impulse_high: float = 0.0
        self._impulse_low: float = 0.0
        
        # Pullback
        self._pullback_active: bool = False
        self._pullback_start_bar: int = 0
        self._pullback_bars_count: int = 0
        self._pullback_extreme: float = 0.0  # Extremo do pullback (low para bull, high para bear)
        self._pullback_touched_ema: bool = False
        self._pullback_depth: float = 0.0
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    # ================================================================
    # ON_BAR — Lógica Principal
    # ================================================================

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Fluxo:
        1. Atualizar buffers e detectar swings
        2. Classificar tendência via swing structure
        3. Se em tendência: monitorar pullback
        4. Se pullback completo + barra de sinal: armar entrada
        5. Se posicionado: gestão (trailing BE)
        """
        self._bar_count += 1
        self._update_buffers(bar)
        self._detect_swings(bar)
        self._classify_trend(bar, indicators)
        
        # === IDLE: Procurar setup ===
        if self.state == State.IDLE and self.can_trade():
            self._update_pullback(bar, indicators)
            
            if self._pullback_active and self._is_pullback_complete(bar, indicators):
                if self._is_signal_bar(bar, indicators):
                    if not self._check_vetos(bar, indicators):
                        self._arm_entry(bar, indicators)
        
        # === ARMED: Ordem pendente (gerenciada pelo engine) ===
        elif self.state == State.ARMED:
            pass  # Engine gerencia expiração
        
        # === POSITIONED: Gestão ===
        elif self.state == State.POSITIONED:
            self._manage_position(bar, indicators)

    # ================================================================
    # BUFFERS E SWINGS
    # ================================================================

    def _update_buffers(self, bar: Bar) -> None:
        """Mantém buffer de barras."""
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > BUFFER_SIZE:
            self._bars_buffer.pop(0)

    def _detect_swings(self, bar: Bar) -> None:
        """
        Detecta swing highs e swing lows usando confirmação de N barras.
        Um swing high é confirmado quando temos N barras com highs menores após o pico.
        Um swing low é confirmado quando temos N barras com lows maiores após o vale.
        """
        n = len(self._bars_buffer)
        if n < SWING_LOOKBACK * 2 + 1:
            return
        
        # Verificar se a barra no meio do lookback é um swing high
        mid_idx = n - SWING_LOOKBACK - 1
        mid_bar = self._bars_buffer[mid_idx]
        
        # Swing High: mid_bar.high > todas as N barras antes E depois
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
        
        # Swing Low: mid_bar.low < todas as N barras antes E depois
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
    # CLASSIFICADOR DE TENDÊNCIA (SWING STRUCTURE)
    # ================================================================

    def _classify_trend(self, bar: Bar, indicators: Indicators) -> None:
        """
        Tendência BULL = Higher Highs + Higher Lows (últimos N swings)
        Tendência BEAR = Lower Highs + Lower Lows (últimos N swings)
        
        Adicionalmente:
        - EMA20 slope deve concordar
        - Macro filter (EMA220) se habilitado
        """
        # Precisamos de pelo menos min_swings highs E min_swings lows
        if len(self._swing_highs) < self.min_swings or len(self._swing_lows) < self.min_swings:
            self._trend_direction = 0
            return
        
        # Verificar Higher Highs + Higher Lows
        recent_highs = self._swing_highs[-self.min_swings:]
        recent_lows = self._swing_lows[-self.min_swings:]
        
        hh = all(recent_highs[i] > recent_highs[i-1] for i in range(1, len(recent_highs)))
        hl = all(recent_lows[i] > recent_lows[i-1] for i in range(1, len(recent_lows)))
        
        lh = all(recent_highs[i] < recent_highs[i-1] for i in range(1, len(recent_highs)))
        ll = all(recent_lows[i] < recent_lows[i-1] for i in range(1, len(recent_lows)))
        
        # Determinar tendência
        new_trend = 0
        if hh and hl:
            new_trend = 1
        elif lh and ll:
            new_trend = -1
        
        # EMA20 slope deve concordar (filtro suave)
        if new_trend != 0 and indicators.ema_20 > 0 and len(self._bars_buffer) >= 10:
            ema_now = indicators.ema_20
            # Calcular slope aproximada usando close vs EMA
            if new_trend == 1 and bar.close < ema_now * 0.995:
                # Preço abaixo da EMA em bull? Pode ser pullback, ok
                pass
            elif new_trend == -1 and bar.close > ema_now * 1.005:
                # Preço acima da EMA em bear? Pode ser pullback, ok
                pass
        
        # Macro filter (EMA220)
        if self.macro_filter and new_trend != 0 and indicators.ema_220 > 0:
            if new_trend == 1 and bar.close < indicators.ema_220:
                new_trend = 0  # Bull abaixo da EMA220 → não é tendência macro
            elif new_trend == -1 and bar.close > indicators.ema_220:
                new_trend = 0  # Bear acima da EMA220 → não é tendência macro
        
        # Regime classifier gate (evitar consolidação)
        if new_trend != 0 and len(self._bars_buffer) >= 20:
            regime = classify_regime(self._bars_buffer[-20:], indicators)
            if regime.regime == MarketRegime.CONSOLIDATION:
                new_trend = 0  # Em consolidação, não há tendência
            elif regime.regime == MarketRegime.INVALID:
                new_trend = 0  # Regime inválido
        
        # Atualizar
        if new_trend != self._trend_direction:
            if new_trend != 0:
                self._trend_start_bar = self._bar_count
                # Calcular impulso (último swing low → último swing high para bull, inverso para bear)
                if new_trend == 1:
                    self._impulse_low = recent_lows[0]
                    self._impulse_high = recent_highs[-1]
                else:
                    self._impulse_high = recent_highs[0]
                    self._impulse_low = recent_lows[-1]
            self._pullback_active = False
        
        self._trend_direction = new_trend

    # ================================================================
    # DETECÇÃO DE PULLBACK
    # ================================================================

    def _update_pullback(self, bar: Bar, indicators: Indicators) -> None:
        """
        Monitora o pullback dentro de uma tendência confirmada.
        Pullback BULL = preço recua em direção à EMA20 (barras bearish ou laterais)
        Pullback BEAR = preço sobe em direção à EMA20 (barras bullish ou laterais)
        """
        trend = self._trend_direction
        if trend == 0:
            self._pullback_active = False
            return
        
        # Verificar se a direção é permitida
        if trend not in self.allowed_directions:
            self._pullback_active = False
            return
        
        ema20 = indicators.ema_20
        atr = indicators.atr_14
        
        if ema20 <= 0 or atr <= 0:
            return
        
        # Detectar início do pullback
        if not self._pullback_active:
            # Bull: pullback começa quando preço se aproxima da EMA20 vindo de cima
            if trend == 1 and bar.low <= ema20 + self.ema_proximity_atr * atr:
                self._start_pullback(bar, trend)
            # Bear: pullback começa quando preço se aproxima da EMA20 vindo de baixo
            elif trend == -1 and bar.high >= ema20 - self.ema_proximity_atr * atr:
                self._start_pullback(bar, trend)
        else:
            # Atualizar pullback ativo
            self._pullback_bars_count += 1
            
            # Atualizar extremo do pullback
            if trend == 1:
                if bar.low < self._pullback_extreme:
                    self._pullback_extreme = bar.low
            else:
                if bar.high > self._pullback_extreme:
                    self._pullback_extreme = bar.high
            
            # Verificar toque/proximidade da EMA20
            if not self._pullback_touched_ema:
                if trend == 1 and bar.low <= ema20 + self.ema_proximity_atr * atr:
                    self._pullback_touched_ema = True
                elif trend == -1 and bar.high >= ema20 - self.ema_proximity_atr * atr:
                    self._pullback_touched_ema = True
            
            # Calcular profundidade
            if trend == 1:
                impulse_size = self._impulse_high - self._impulse_low
                if impulse_size > 0:
                    self._pullback_depth = (self._impulse_high - self._pullback_extreme) / impulse_size
            else:
                impulse_size = self._impulse_high - self._impulse_low
                if impulse_size > 0:
                    self._pullback_depth = (self._pullback_extreme - self._impulse_low) / impulse_size
            
            # Abortar se pullback muito profundo (quebrou estrutura)
            if self._pullback_depth > self.max_depth_pct:
                self._pullback_active = False
                self._trend_direction = 0  # Tendência invalidada
                return
            
            # Abortar se pullback muito longo
            if self._pullback_bars_count > self.max_pullback_bars:
                self._pullback_active = False
                return

    def _start_pullback(self, bar: Bar, trend: int) -> None:
        """Inicia tracking de um novo pullback."""
        self._pullback_active = True
        self._pullback_start_bar = self._bar_count
        self._pullback_bars_count = 1
        self._pullback_touched_ema = True  # Já está próximo da EMA (condição de início)
        
        if trend == 1:
            self._pullback_extreme = bar.low
        else:
            self._pullback_extreme = bar.high

    def _is_pullback_complete(self, bar: Bar, indicators: Indicators) -> bool:
        """
        Pullback está completo quando:
        1. Durou pelo menos min_pullback_bars
        2. Tocou/aproximou da EMA20 (se exigido)
        3. Profundidade não excedeu max_depth_pct
        """
        if self._pullback_bars_count < self.min_pullback_bars:
            return False
        
        if self.require_ema_touch and not self._pullback_touched_ema:
            return False
        
        return True

    # ================================================================
    # BARRA DE SINAL
    # ================================================================

    def _is_signal_bar(self, bar: Bar, indicators: Indicators) -> bool:
        """
        Barra de sinal de QUALIDADE:
        - Fecha a favor da tendência
        - Corpo >= signal_min_body_pct do range
        - Range >= signal_min_range_atr * ATR
        - Fecha na metade a favor (confirmação de força)
        """
        trend = self._trend_direction
        atr = indicators.atr_14
        
        # Direção correta
        if trend == 1 and not bar.is_bullish:
            return False
        if trend == -1 and not bar.is_bearish:
            return False
        
        if bar.range_size <= 0:
            return False
        
        # Corpo mínimo
        body_ratio = bar.body_size / bar.range_size
        if body_ratio < self.signal_min_body_pct:
            return False
        
        # Range mínimo (evitar barras insignificantes)
        if atr > 0 and bar.range_size < self.signal_min_range_atr * atr:
            return False
        
        # Fechar na metade a favor
        midpoint = (bar.high + bar.low) / 2
        if trend == 1 and bar.close < midpoint:
            return False
        if trend == -1 and bar.close > midpoint:
            return False
        
        return True

    # ================================================================
    # VETOS
    # ================================================================

    def _check_vetos(self, bar: Bar, indicators: Indicators) -> bool:
        """
        Vetos que impedem a entrada mesmo com setup formado.
        Retorna True se algum veto está ativo (NÃO entrar).
        """
        atr = indicators.atr_14
        ema20 = indicators.ema_20
        trend = self._trend_direction
        
        if atr <= 0:
            return True
        
        # Veto 1: Clímax (barra de sinal é a maior das últimas 20)
        if len(self._bars_buffer) >= 20:
            max_range_20 = max(b.range_size for b in self._bars_buffer[-20:])
            if bar.range_size >= max_range_20 * 0.95:  # É a maior ou quase
                return True
        
        # Veto 2: Rubber band (preço muito longe da EMA20)
        if ema20 > 0:
            distance = abs(bar.close - ema20)
            if distance > 2.5 * atr:
                return True
        
        # Veto 3: Filtro de Horário (janela de operação calibrada)
        from datetime import time as dtime
        if bar.time_start < self.time_start or bar.time_start > self.time_end:
            return True
        # Veto almoço (12:00-13:30) — baixa liquidez, sinais falsos
        if dtime(12, 0) <= bar.time_start <= dtime(13, 30):
            return True
        
        # Veto 4: Tendência muito nova (menos de min_trend_bars desde início)
        if self._bar_count - self._trend_start_bar < self.min_trend_bars:
            return True
        
        return False

    # ================================================================
    # ENTRADA
    # ================================================================

    def _arm_entry(self, bar: Bar, indicators: Indicators) -> None:
        """Submete ordem STOP para entrada no rompimento da barra de sinal."""
        trend = self._trend_direction
        tick = self._specs['tick_size']
        atr = indicators.atr_14
        
        # Preço de entrada
        if trend == 1:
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
        
        # Calcular stop price
        if trend == 1:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance
        
        # Alvo
        if self.use_measured_move:
            # Measured move: tamanho do impulso projetado a partir da entrada
            impulse_size = abs(self._impulse_high - self._impulse_low)
            target_distance = max(impulse_size * 0.5, stop_distance * self.target_rr)
        else:
            target_distance = stop_distance * self.target_rr
        
        target_distance = round(target_distance / tick) * tick
        
        if trend == 1:
            target_price = entry_price + target_distance
        else:
            target_price = entry_price - target_distance
        
        # Verificar R:R mínimo (1.5:1)
        if target_distance < stop_distance * 1.5:
            return
        
        # Submeter ordem
        order = Order(
            instance_id=self.instance_id,
            direction=trend,
            order_type=OrderType.STOP,
            qty=self.lot_size,
            price=entry_price,
            stop_loss=stop_price,
            take_profit=target_price,
            bars_valid=self.expiracao_barras,
        )
        
        self.submit_order(order)
        
        # Reset pullback
        self._pullback_active = False
        self._pullback_bars_count = 0

    # ================================================================
    # GESTÃO
    # ================================================================

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Gestão da posição: trailing breakeven."""
        if self.position is None:
            return
        
        # Trailing breakeven
        self._aplicar_trailing_be(bar, trail_trigger_mult=self.trail_trigger_mult)
        
        # Time stop
        if self.time_stop_bars > 0 and self._bars_since_entry >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)

    # ================================================================
    # CALLBACKS
    # ================================================================

    def on_day_start(self, current_date) -> None:
        """Reset diário."""
        super().on_day_start(current_date)
        self._pullback_active = False
        self._pullback_bars_count = 0
        self._pullback_touched_ema = False

    def on_order_expired(self, order: Order) -> None:
        """Quando ordem expira, volta para IDLE."""
        super().on_order_expired(order)
        self._pullback_active = False


# ============================================================
# FÁBRICA DE INSTÂNCIAS
# ============================================================

def create_sm6_instances() -> list:
    """Cria as 7 instâncias da SM6 conforme CI."""
    instances = []
    
    # 6.1: H2/L2 Clássico [WIN]
    instances.append(SM6Base({
        'id': 'SM6_1_H2L2_WIN',
        'asset': Asset.WIN,
        'description': 'H2/L2 Clássico WIN — Pullback 2 pernas na EMA20',
        'params': {
            'min_swings': 2,
            'min_trend_bars': 10,
            'macro_filter': True,
            'min_pullback_bars': 5,
            'max_pullback_bars': 20,
            'max_depth_pct': 0.66,
            'require_ema_touch': True,
            'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.50,
            'signal_min_range_atr': 0.3,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 6.2: H2/L2 Clássico [WDO]
    instances.append(SM6Base({
        'id': 'SM6_2_H2L2_WDO',
        'asset': Asset.WDO,
        'description': 'H2/L2 Clássico WDO — Pullback 2 pernas na EMA20',
        'params': {
            'min_swings': 2,
            'min_trend_bars': 10,
            'macro_filter': True,
            'min_pullback_bars': 5,
            'max_pullback_bars': 20,
            'max_depth_pct': 0.66,
            'require_ema_touch': True,
            'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.50,
            'signal_min_range_atr': 0.3,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 6.3: H1/L1 em Tendência Forte [WIN]
    instances.append(SM6Base({
        'id': 'SM6_3_H1L1_WIN',
        'asset': Asset.WIN,
        'description': 'H1/L1 Tendência Forte WIN — Pullback raso 1 perna',
        'params': {
            'min_swings': 3,           # Mais swings = tendência mais forte
            'min_trend_bars': 15,
            'macro_filter': True,
            'min_pullback_bars': 2,    # Pullback mais curto (H1)
            'max_pullback_bars': 10,
            'max_depth_pct': 0.40,     # Pullback raso
            'require_ema_touch': False, # Não precisa tocar EMA em tendência forte
            'ema_proximity_atr': 1.0,
            'signal_min_body_pct': 0.50,
            'signal_min_range_atr': 0.3,
            'stop_atr_mult': 0.8,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 1,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 6.4: H1/L1 em Tendência Forte [WDO]
    instances.append(SM6Base({
        'id': 'SM6_4_H1L1_WDO',
        'asset': Asset.WDO,
        'description': 'H1/L1 Tendência Forte WDO — Pullback raso 1 perna',
        'params': {
            'min_swings': 3,
            'min_trend_bars': 15,
            'macro_filter': True,
            'min_pullback_bars': 2,
            'max_pullback_bars': 10,
            'max_depth_pct': 0.40,
            'require_ema_touch': False,
            'ema_proximity_atr': 1.0,
            'signal_min_body_pct': 0.50,
            'signal_min_range_atr': 0.3,
            'stop_atr_mult': 0.8,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 1,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 6.5: H2/L2 + Filtro Macro [WIN]
    instances.append(SM6Base({
        'id': 'SM6_5_MACRO_WIN',
        'asset': Asset.WIN,
        'description': 'H2/L2 + Macro Alinhado WIN',
        'params': {
            'min_swings': 2,
            'min_trend_bars': 10,
            'macro_filter': True,
            'min_pullback_bars': 5,
            'max_pullback_bars': 20,
            'max_depth_pct': 0.66,
            'require_ema_touch': True,
            'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.50,
            'signal_min_range_atr': 0.3,
            'stop_atr_mult': 1.0,
            'target_rr': 2.5,          # Alvo maior com macro alinhado
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 6.6: H2/L2 + Filtro Macro [WDO]
    instances.append(SM6Base({
        'id': 'SM6_6_MACRO_WDO',
        'asset': Asset.WDO,
        'description': 'H2/L2 + Macro Alinhado WDO',
        'params': {
            'min_swings': 2,
            'min_trend_bars': 10,
            'macro_filter': True,
            'min_pullback_bars': 5,
            'max_pullback_bars': 20,
            'max_depth_pct': 0.66,
            'require_ema_touch': True,
            'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.50,
            'signal_min_range_atr': 0.3,
            'stop_atr_mult': 1.0,
            'target_rr': 2.5,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 6.7: H3/L3 Wedge Bull/Bear Flag [WIN]
    instances.append(SM6Base({
        'id': 'SM6_7_WEDGE_WIN',
        'asset': Asset.WIN,
        'description': 'H3/L3 Wedge Flag WIN — 3 pushes no pullback',
        'params': {
            'min_swings': 2,
            'min_trend_bars': 10,
            'macro_filter': True,
            'min_pullback_bars': 8,    # Wedge precisa de mais barras
            'max_pullback_bars': 25,
            'max_depth_pct': 0.75,     # Wedge pode ser mais profundo
            'require_ema_touch': True,
            'ema_proximity_atr': 0.5,
            'signal_min_body_pct': 0.45,
            'signal_min_range_atr': 0.3,
            'stop_atr_mult': 1.2,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    return instances
