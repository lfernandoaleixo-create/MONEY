"""
SM12 — Spike & Channel
========================
Bloco 4 (Al Brooks) — Setup-Mãe 12
Instâncias: 12.1 (TFO), 12.2 (Micro Canal), 12.3 (Padrão), 12.4 (Dueling Lines),
            12.5 (Fade Overshoot), 12.6 (Retorno à Origem)

CONCEITO CENTRAL:
- O mercado se move em CICLOS de Spike → Channel → Exaustão → Reversão
- Spike = impulso forte (barras de tendência consecutivas)
- Channel = continuação mais lenta (tight ou broad)
- Cada instância opera uma FASE diferente desse ciclo

BLOCO A (implementado aqui): 12.1, 12.3, 12.6
BLOCO B (implementar depois): 12.2, 12.4, 12.5

[FONTE]: CI_SM12_SPIKE_CHANNEL.md
"""

import sys
from typing import Optional, List, Tuple
from datetime import time as dtime
from enum import Enum

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.base_strategy import BaseStrategy
from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason, ContractSpecs
)
from helpers.regime_classifier import classify_regime, MarketRegime, RegimeResult
from helpers.pattern_detection import is_three_pushes, is_tl_break, is_broad_channel

# ============================================================
# CONSTANTES
# ============================================================

STOP_EMERGENCIA_WIN = 400
STOP_EMERGENCIA_WDO = 20
BUFFER_SIZE = 60
SWING_LOOKBACK = 3


# ============================================================
# ENUMS INTERNOS
# ============================================================

class ChannelPhase(Enum):
    NONE = "none"
    SPIKE_DETECTED = "spike_detected"
    CHANNEL_TIGHT = "channel_tight"
    CHANNEL_BROAD = "channel_broad"
    EXHAUSTION = "exhaustion"


# ============================================================
# INSTÂNCIA 12.1 — TREND FROM THE OPEN (TFO)
# ============================================================

class SM12_TFO(BaseStrategy):
    """
    SM12.1 — Trend from the Open.
    
    Detecta spike nas primeiras barras do dia e entra a favor.
    Conceito: quando o mercado abre com barras de tendência fortes,
    a probabilidade de continuação é alta.
    
    Máquina de Estados:
    IDLE → (spike detectado nas primeiras barras) → ARMED → POSITIONED → FINISHED
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        params = self.parameters
        
        # Detecção de Spike
        self.spike_max_bar_index = params.get('spike_max_bar_index', 4)   # Spike deve ocorrer até a barra N
        self.spike_min_bars = params.get('spike_min_bars', 2)             # Mínimo de barras no spike
        self.spike_body_pct = params.get('spike_body_pct', 0.60)          # Corpo mínimo (% do range)
        self.spike_min_range_atr = params.get('spike_min_range_atr', 0.8) # Range mínimo por barra (ATRs)
        
        # Stop e Alvo
        self.stop_atr_mult = params.get('stop_atr_mult', 1.2)
        self.target_rr = params.get('target_rr', 2.0)
        self.use_spike_midpoint_stop = params.get('use_spike_midpoint_stop', True)
        
        # Gestão
        self.trail_trigger_mult = params.get('trail_trigger_mult', 1.0)
        self.time_stop_bars = params.get('time_stop_bars', 20)
        self.expiracao_barras = params.get('expiracao_barras', 2)
        
        # Filtro de Horário
        self.time_start = params.get('time_start', dtime(9, 5))
        self.time_end = params.get('time_end', dtime(10, 0))  # TFO só opera na abertura
        
        # Estado Interno
        self._bars_buffer: List[Bar] = []
        self._bar_count_today: int = 0
        self._spike_direction: int = 0
        self._spike_origin: float = 0.0
        self._spike_extreme: float = 0.0
        self._spike_midpoint: float = 0.0
        self._day_traded: bool = False
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """Lógica principal barra a barra."""
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > BUFFER_SIZE:
            self._bars_buffer.pop(0)
        self._bar_count_today += 1
        
        # Se já posicionado, gerenciar
        if self.is_positioned():
            self._manage_position(bar, indicators)
            return
        
        # Se armado, esperar fill
        if self.state == State.ARMED:
            return
        
        # Já operou hoje? Não repetir
        if self._day_traded:
            return
        
        # Filtro de horário — TFO só opera na abertura
        if bar.time_start < self.time_start or bar.time_start > self.time_end:
            return
        
        # Só detectar spike nas primeiras N barras do dia
        if self._bar_count_today > self.spike_max_bar_index:
            return
        
        # Precisa de pelo menos spike_min_bars para detectar
        if self._bar_count_today < self.spike_min_bars:
            return
        
        # Detectar spike
        spike_dir = self._detect_opening_spike(indicators)
        if spike_dir != 0:
            self._submit_tfo_entry(bar, indicators, spike_dir)

    def _detect_opening_spike(self, indicators: Indicators) -> int:
        """
        Detecta spike na abertura — barras consecutivas fortes na mesma direção.
        Retorna: +1 (spike bull), -1 (spike bear), 0 (sem spike)
        """
        atr = indicators.atr_14
        if atr <= 0:
            return 0
        
        # Pegar as barras do dia (excluindo a atual para evitar include-current-bar bug)
        day_bars = self._bars_buffer[-self._bar_count_today:]
        if len(day_bars) < self.spike_min_bars:
            return 0
        
        # Verificar se todas as barras são fortes e na mesma direção
        bull_count = 0
        bear_count = 0
        
        for b in day_bars:
            bar_range = b.high - b.low
            if bar_range <= 0:
                return 0
            
            body = abs(b.close - b.open)
            body_pct = body / bar_range
            range_atr = bar_range / atr
            
            # Barra deve ter corpo forte e range significativo
            if body_pct < self.spike_body_pct or range_atr < self.spike_min_range_atr:
                return 0
            
            if b.close > b.open:
                bull_count += 1
            else:
                bear_count += 1
        
        # Todas as barras na mesma direção?
        if bull_count == len(day_bars):
            return 1
        elif bear_count == len(day_bars):
            return -1
        
        return 0

    def _submit_tfo_entry(self, bar: Bar, indicators: Indicators, direction: int) -> None:
        """Submete ordem STOP para entrada no TFO."""
        tick = self._specs['tick_size']
        atr = indicators.atr_14
        
        # Registrar spike
        day_bars = self._bars_buffer[-self._bar_count_today:]
        if direction == 1:
            self._spike_origin = day_bars[0].low
            self._spike_extreme = max(b.high for b in day_bars)
        else:
            self._spike_origin = day_bars[0].high
            self._spike_extreme = min(b.low for b in day_bars)
        self._spike_midpoint = (self._spike_origin + self._spike_extreme) / 2
        self._spike_direction = direction
        
        # Preço de entrada: 1 tick além da barra atual
        if direction == 1:
            entry_price = bar.high + tick
        else:
            entry_price = bar.low - tick
        
        # Stop: midpoint do spike ou baseado em ATR
        if self.use_spike_midpoint_stop:
            if direction == 1:
                stop_price = self._spike_midpoint
            else:
                stop_price = self._spike_midpoint
            stop_distance = abs(entry_price - stop_price)
        else:
            stop_distance = atr * self.stop_atr_mult
        
        # Clamp stop
        min_stop = atr * 0.5
        max_stop = atr * 3.0
        stop_distance = max(min_stop, min(stop_distance, max_stop))
        
        max_emergency = STOP_EMERGENCIA_WIN if self.asset == Asset.WIN else STOP_EMERGENCIA_WDO
        stop_distance = min(stop_distance, max_emergency)
        stop_distance = round(stop_distance / tick) * tick
        if stop_distance <= 0:
            return
        
        if direction == 1:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance
        
        # Alvo
        target_distance = stop_distance * self.target_rr
        target_distance = round(target_distance / tick) * tick
        
        if direction == 1:
            target_price = entry_price + target_distance
        else:
            target_price = entry_price - target_distance
        
        # Verificar R:R mínimo
        if target_distance < stop_distance * 1.5:
            return
        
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
        self._day_traded = True

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Gestão: trailing BE + time stop."""
        if self.position is None:
            return
        self._aplicar_trailing_be(bar, trail_trigger_mult=self.trail_trigger_mult)
        if self.time_stop_bars > 0 and self._bars_since_entry >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)

    def on_day_start(self, current_date) -> None:
        super().on_day_start(current_date)
        self._bar_count_today = 0
        self._spike_direction = 0
        self._spike_origin = 0.0
        self._spike_extreme = 0.0
        self._spike_midpoint = 0.0
        self._day_traded = False

    def on_position_closed(self, trade: Trade) -> None:
        super().on_position_closed(trade)
        self.state = State.IDLE


# ============================================================
# INSTÂNCIA 12.3 — SPIKE AND CHANNEL PADRÃO
# ============================================================

class SM12_SpikeChannel(BaseStrategy):
    """
    SM12.3 — Spike and Channel Padrão (instância principal).
    
    Máquina de estados completa:
    IDLE → SPIKE_DETECTED → CHANNEL_FORMING → PULLBACK_SIGNAL → ARMED → POSITIONED
    
    Opera pullbacks dentro do canal (tight ou broad) na direção do spike original.
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        params = self.parameters
        
        # Detecção de Spike
        self.spike_min_bars = params.get('spike_min_bars', 3)
        self.spike_body_pct = params.get('spike_body_pct', 0.55)
        self.spike_min_range_atr = params.get('spike_min_range_atr', 0.7)
        self.spike_same_dir_pct = params.get('spike_same_dir_pct', 0.75)  # % barras na mesma direção
        
        # Channel Detection
        self.channel_min_bars = params.get('channel_min_bars', 8)         # Barras mínimas para canal
        self.tight_ema_side_pct = params.get('tight_ema_side_pct', 0.75)  # % barras de um lado da EMA
        self.pullback_max_depth_atr = params.get('pullback_max_depth_atr', 1.5)  # Pullback máximo em ATRs
        
        # Signal Bar
        self.signal_min_body_pct = params.get('signal_min_body_pct', 0.33)
        self.signal_close_favor = params.get('signal_close_favor', True)  # Close na metade a favor
        
        # Stop e Alvo
        self.stop_atr_mult = params.get('stop_atr_mult', 1.0)
        self.target_rr = params.get('target_rr', 2.0)
        self.use_measured_move = params.get('use_measured_move', False)  # Usar spike_size como alvo
        
        # Gestão
        self.trail_trigger_mult = params.get('trail_trigger_mult', 1.0)
        self.time_stop_bars = params.get('time_stop_bars', 25)
        self.expiracao_barras = params.get('expiracao_barras', 2)
        
        # Filtro de Horário
        self.time_start = params.get('time_start', dtime(9, 15))
        self.time_end = params.get('time_end', dtime(16, 30))
        
        # Vetos
        self.veto_three_pushes = params.get('veto_three_pushes', True)
        self.max_trades_per_channel = params.get('max_trades_per_channel', 2)
        
        # Estado Interno
        self._bars_buffer: List[Bar] = []
        self._bar_count: int = 0
        self._bar_count_today: int = 0
        
        # Spike tracking
        self._channel_phase: ChannelPhase = ChannelPhase.NONE
        self._spike_direction: int = 0
        self._spike_size: float = 0.0
        self._spike_end_bar: int = 0
        self._spike_extreme: float = 0.0
        self._spike_origin: float = 0.0
        
        # Channel tracking
        self._channel_start_bar: int = 0
        self._channel_extreme: float = 0.0
        self._channel_trades_count: int = 0
        self._last_pullback_low: float = 0.0
        self._last_pullback_high: float = 0.0
        self._in_pullback: bool = False
        self._pullback_extreme: float = 0.0
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """Lógica principal barra a barra."""
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > BUFFER_SIZE:
            self._bars_buffer.pop(0)
        self._bar_count += 1
        self._bar_count_today += 1
        
        # Se posicionado, gerenciar
        if self.is_positioned():
            self._manage_position(bar, indicators)
            return
        
        # Se armado, esperar fill
        if self.state == State.ARMED:
            return
        
        # Filtro de horário
        if bar.time_start < self.time_start or bar.time_start > self.time_end:
            return
        
        # Veto almoço
        if dtime(12, 0) <= bar.time_start <= dtime(13, 30):
            return
        
        # Máquina de estados
        if self._channel_phase == ChannelPhase.NONE:
            self._check_for_spike(bar, indicators)
        elif self._channel_phase == ChannelPhase.SPIKE_DETECTED:
            self._check_channel_forming(bar, indicators)
        elif self._channel_phase in (ChannelPhase.CHANNEL_TIGHT, ChannelPhase.CHANNEL_BROAD):
            self._check_pullback_entry(bar, indicators)

    def _check_for_spike(self, bar: Bar, indicators: Indicators) -> None:
        """Detecta spike — sequência de barras fortes na mesma direção."""
        atr = indicators.atr_14
        if atr <= 0 or len(self._bars_buffer) < self.spike_min_bars + 1:
            return
        
        # Verificar as últimas N barras (excluindo a atual)
        lookback = min(6, len(self._bars_buffer) - 1)
        candidates = self._bars_buffer[-(lookback + 1):-1]
        
        # Tentar encontrar spike de diferentes tamanhos
        for n in range(self.spike_min_bars, lookback + 1):
            window = candidates[-n:]
            direction = self._is_spike_sequence(window, atr)
            if direction != 0:
                # Spike detectado!
                self._channel_phase = ChannelPhase.SPIKE_DETECTED
                self._spike_direction = direction
                self._spike_end_bar = self._bar_count
                
                if direction == 1:
                    self._spike_origin = min(b.low for b in window)
                    self._spike_extreme = max(b.high for b in window)
                else:
                    self._spike_origin = max(b.high for b in window)
                    self._spike_extreme = min(b.low for b in window)
                
                self._spike_size = abs(self._spike_extreme - self._spike_origin)
                self._channel_extreme = self._spike_extreme
                self._channel_start_bar = self._bar_count
                return

    def _is_spike_sequence(self, bars: List[Bar], atr: float) -> int:
        """
        Verifica se uma sequência de barras constitui um spike.
        Retorna: +1 (spike bull), -1 (spike bear), 0 (não é spike)
        """
        if len(bars) < self.spike_min_bars:
            return 0
        
        bull_count = 0
        bear_count = 0
        strong_count = 0
        
        for b in bars:
            bar_range = b.high - b.low
            if bar_range <= 0:
                return 0
            
            body = abs(b.close - b.open)
            body_pct = body / bar_range
            range_atr = bar_range / atr
            
            # Corpo forte?
            if body_pct >= self.spike_body_pct and range_atr >= self.spike_min_range_atr:
                strong_count += 1
            
            if b.close > b.open:
                bull_count += 1
            elif b.close < b.open:
                bear_count += 1
        
        n = len(bars)
        
        # Pelo menos spike_same_dir_pct das barras na mesma direção
        if bull_count / n >= self.spike_same_dir_pct and strong_count >= self.spike_min_bars:
            return 1
        elif bear_count / n >= self.spike_same_dir_pct and strong_count >= self.spike_min_bars:
            return -1
        
        return 0

    def _check_channel_forming(self, bar: Bar, indicators: Indicators) -> None:
        """Verifica se o canal está se formando após o spike."""
        bars_since_spike = self._bar_count - self._spike_end_bar
        
        # Timeout: se não formou canal em 30 barras, resetar
        if bars_since_spike > 30:
            self._reset_channel()
            return
        
        # Atualizar extremo do canal
        if self._spike_direction == 1:
            if bar.high > self._channel_extreme:
                self._channel_extreme = bar.high
        else:
            if bar.low < self._channel_extreme:
                self._channel_extreme = bar.low
        
        # Precisa de pelo menos channel_min_bars para classificar
        if bars_since_spike < self.channel_min_bars:
            return
        
        # Classificar como tight ou broad
        ema = indicators.ema_20
        atr = indicators.atr_14
        if ema <= 0 or atr <= 0:
            return
        
        # Pegar barras do canal (após o spike)
        channel_bars = self._bars_buffer[-(bars_since_spike):]
        if len(channel_bars) < self.channel_min_bars:
            return
        
        # Tight: maioria das barras de um lado da EMA
        if self._spike_direction == 1:
            same_side = sum(1 for b in channel_bars if b.low > ema)
        else:
            same_side = sum(1 for b in channel_bars if b.high < ema)
        
        same_side_pct = same_side / len(channel_bars) if channel_bars else 0
        
        if same_side_pct >= self.tight_ema_side_pct:
            self._channel_phase = ChannelPhase.CHANNEL_TIGHT
        else:
            self._channel_phase = ChannelPhase.CHANNEL_BROAD

    def _check_pullback_entry(self, bar: Bar, indicators: Indicators) -> None:
        """Verifica se há pullback válido para entrada no canal."""
        atr = indicators.atr_14
        ema = indicators.ema_20
        if atr <= 0 or ema <= 0:
            return
        
        # Veto: máximo de trades por canal
        if self._channel_trades_count >= self.max_trades_per_channel:
            return
        
        # Veto: 3 pushes = exaustão
        if self.veto_three_pushes and len(self._bars_buffer) >= 15:
            if is_three_pushes(self._bars_buffer[-20:], self._spike_direction):
                self._channel_phase = ChannelPhase.EXHAUSTION
                return
        
        # Detectar pullback
        if self._spike_direction == 1:
            # Bull: pullback = barra com close abaixo da EMA ou low se aproxima
            pullback_depth = self._channel_extreme - bar.low
            is_pullback = bar.low <= ema + atr * 0.5  # Pullback toca ou se aproxima da EMA
            is_signal = (bar.close > bar.open and  # Barra bull
                        abs(bar.close - bar.open) / max(bar.high - bar.low, 0.01) >= self.signal_min_body_pct)
        else:
            # Bear: pullback = barra com close acima da EMA ou high se aproxima
            pullback_depth = bar.high - self._channel_extreme
            is_pullback = bar.high >= ema - atr * 0.5
            is_signal = (bar.close < bar.open and  # Barra bear
                        abs(bar.close - bar.open) / max(bar.high - bar.low, 0.01) >= self.signal_min_body_pct)
        
        # Pullback não pode ser muito profundo
        if pullback_depth > self.pullback_max_depth_atr * atr:
            # Pullback muito profundo — canal pode ter quebrado
            self._reset_channel()
            return
        
        # Se tem pullback + signal bar → armar entrada
        if is_pullback and is_signal:
            self._submit_channel_entry(bar, indicators)

    def _submit_channel_entry(self, bar: Bar, indicators: Indicators) -> None:
        """Submete ordem STOP para entrada no canal."""
        tick = self._specs['tick_size']
        atr = indicators.atr_14
        direction = self._spike_direction
        
        # Preço de entrada: 1 tick além da signal bar
        if direction == 1:
            entry_price = bar.high + tick
        else:
            entry_price = bar.low - tick
        
        # Stop baseado em ATR
        stop_distance = atr * self.stop_atr_mult
        
        # Clamp
        min_stop = atr * 0.4
        max_stop = atr * 2.5
        stop_distance = max(min_stop, min(stop_distance, max_stop))
        
        max_emergency = STOP_EMERGENCIA_WIN if self.asset == Asset.WIN else STOP_EMERGENCIA_WDO
        stop_distance = min(stop_distance, max_emergency)
        stop_distance = round(stop_distance / tick) * tick
        if stop_distance <= 0:
            return
        
        if direction == 1:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance
        
        # Alvo
        if self.use_measured_move and self._spike_size > 0:
            target_distance = max(self._spike_size * 0.618, stop_distance * self.target_rr)
        else:
            target_distance = stop_distance * self.target_rr
        
        target_distance = round(target_distance / tick) * tick
        
        if direction == 1:
            target_price = entry_price + target_distance
        else:
            target_price = entry_price - target_distance
        
        # Verificar R:R mínimo
        if target_distance < stop_distance * 1.5:
            return
        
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
        self._channel_trades_count += 1

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Gestão: trailing BE + time stop."""
        if self.position is None:
            return
        self._aplicar_trailing_be(bar, trail_trigger_mult=self.trail_trigger_mult)
        if self.time_stop_bars > 0 and self._bars_since_entry >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)

    def _reset_channel(self) -> None:
        """Reset da máquina de estados do canal."""
        self._channel_phase = ChannelPhase.NONE
        self._spike_direction = 0
        self._spike_size = 0.0
        self._spike_end_bar = 0
        self._spike_extreme = 0.0
        self._spike_origin = 0.0
        self._channel_start_bar = 0
        self._channel_extreme = 0.0
        self._channel_trades_count = 0
        self._in_pullback = False
        self._pullback_extreme = 0.0

    def on_day_start(self, current_date) -> None:
        super().on_day_start(current_date)
        self._reset_channel()
        self._bar_count_today = 0

    def on_position_closed(self, trade: Trade) -> None:
        super().on_position_closed(trade)
        self.state = State.IDLE


# ============================================================
# INSTÂNCIA 12.6 — RETORNO À ORIGEM
# ============================================================

class SM12_RetornoOrigem(BaseStrategy):
    """
    SM12.6 — Retorno à Origem.
    
    Opera a reversão após o canal se esgotar — o preço tende a retornar
    à origem do canal (primeiro pullback do canal original).
    
    Sequência: Canal detectado → TL Break → Pullback → Signal bar → Entrada contra o canal
    
    Máquina de Estados:
    IDLE → CHANNEL_DETECTED → TL_BREAK → PULLBACK_WAIT → ARMED → POSITIONED
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        params = self.parameters
        
        # Detecção de Canal (para depois reverter)
        self.channel_min_bars = params.get('channel_min_bars', 15)
        self.channel_ema_side_pct = params.get('channel_ema_side_pct', 0.65)
        
        # TL Break
        self.tl_break_ema_cross = params.get('tl_break_ema_cross', True)  # Exigir cruzamento da EMA
        self.max_bars_for_tl_break = params.get('max_bars_for_tl_break', 20)
        
        # Signal Bar
        self.signal_min_body_pct = params.get('signal_min_body_pct', 0.33)
        self.max_bars_for_signal = params.get('max_bars_for_signal', 10)
        
        # Stop e Alvo
        self.stop_atr_mult = params.get('stop_atr_mult', 1.2)
        self.target_rr = params.get('target_rr', 2.0)
        self.use_origin_target = params.get('use_origin_target', True)  # Alvo = origem do canal
        
        # Gestão
        self.trail_trigger_mult = params.get('trail_trigger_mult', 1.0)
        self.time_stop_bars = params.get('time_stop_bars', 30)
        self.expiracao_barras = params.get('expiracao_barras', 3)
        
        # Filtro de Horário
        self.time_start = params.get('time_start', dtime(9, 30))
        self.time_end = params.get('time_end', dtime(16, 30))
        
        # Estado Interno
        self._bars_buffer: List[Bar] = []
        self._bar_count: int = 0
        self._bar_count_today: int = 0
        
        # Channel tracking
        self._channel_detected: bool = False
        self._channel_direction: int = 0  # Direção do canal (vamos reverter contra)
        self._channel_origin: float = 0.0  # Alvo magnético
        self._channel_extreme: float = 0.0
        
        # TL Break tracking
        self._tl_break_detected: bool = False
        self._tl_break_bar: int = 0
        
        # Reversal state
        self._waiting_signal: bool = False
        self._signal_wait_start: int = 0
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """Lógica principal barra a barra."""
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > BUFFER_SIZE:
            self._bars_buffer.pop(0)
        self._bar_count += 1
        self._bar_count_today += 1
        
        # Se posicionado, gerenciar
        if self.is_positioned():
            self._manage_position(bar, indicators)
            return
        
        # Se armado, esperar fill
        if self.state == State.ARMED:
            return
        
        # Filtro de horário
        if bar.time_start < self.time_start or bar.time_start > self.time_end:
            return
        
        # Veto almoço
        if dtime(12, 0) <= bar.time_start <= dtime(13, 30):
            return
        
        # Máquina de estados
        if not self._channel_detected:
            self._check_for_channel(bar, indicators)
        elif not self._tl_break_detected:
            self._check_for_tl_break(bar, indicators)
        elif self._waiting_signal:
            self._check_for_signal(bar, indicators)

    def _check_for_channel(self, bar: Bar, indicators: Indicators) -> None:
        """Detecta canal estabelecido (para depois reverter)."""
        ema = indicators.ema_20
        atr = indicators.atr_14
        if ema <= 0 or atr <= 0 or len(self._bars_buffer) < self.channel_min_bars + 1:
            return
        
        # Verificar as últimas N barras (excluindo a atual)
        window = self._bars_buffer[-(self.channel_min_bars + 1):-1]
        
        # Contar barras de cada lado da EMA
        above = sum(1 for b in window if b.close > ema)
        below = len(window) - above
        
        if above / len(window) >= self.channel_ema_side_pct:
            # Canal bull detectado
            self._channel_detected = True
            self._channel_direction = 1
            self._channel_extreme = max(b.high for b in window)
            # Origem = low do primeiro pullback (simplificado: mínima da primeira metade)
            first_half = window[:len(window)//2]
            self._channel_origin = min(b.low for b in first_half)
        elif below / len(window) >= self.channel_ema_side_pct:
            # Canal bear detectado
            self._channel_detected = True
            self._channel_direction = -1
            self._channel_extreme = min(b.low for b in window)
            first_half = window[:len(window)//2]
            self._channel_origin = max(b.high for b in first_half)

    def _check_for_tl_break(self, bar: Bar, indicators: Indicators) -> None:
        """Detecta TL break — close cruza a EMA20 contra o canal."""
        ema = indicators.ema_20
        
        # Timeout
        bars_since_channel = self._bar_count - (self._bar_count - 1)
        if self._bar_count_today > 70:  # Se passou muito tempo, resetar
            self._reset_state()
            return
        
        # TL Break: close cruza EMA contra o canal
        if self._channel_direction == 1:
            # Canal bull → break = close abaixo da EMA
            if bar.close < ema:
                self._tl_break_detected = True
                self._tl_break_bar = self._bar_count
                self._waiting_signal = True
                self._signal_wait_start = self._bar_count
        else:
            # Canal bear → break = close acima da EMA
            if bar.close > ema:
                self._tl_break_detected = True
                self._tl_break_bar = self._bar_count
                self._waiting_signal = True
                self._signal_wait_start = self._bar_count

    def _check_for_signal(self, bar: Bar, indicators: Indicators) -> None:
        """Busca signal bar após TL break para entrada na reversão."""
        atr = indicators.atr_14
        
        # Timeout
        bars_waiting = self._bar_count - self._signal_wait_start
        if bars_waiting > self.max_bars_for_signal:
            self._reset_state()
            return
        
        # Direção da entrada: CONTRA o canal
        entry_direction = -self._channel_direction
        
        # Signal bar: barra com corpo forte na direção da reversão
        bar_range = bar.high - bar.low
        if bar_range <= 0:
            return
        
        body = abs(bar.close - bar.open)
        body_pct = body / bar_range
        
        if body_pct < self.signal_min_body_pct:
            return
        
        # Verificar direção do corpo
        if entry_direction == 1 and bar.close <= bar.open:
            return
        if entry_direction == -1 and bar.close >= bar.open:
            return
        
        # Signal bar válida! Submeter entrada
        self._submit_reversal_entry(bar, indicators, entry_direction)

    def _submit_reversal_entry(self, bar: Bar, indicators: Indicators, direction: int) -> None:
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
        
        max_emergency = STOP_EMERGENCIA_WIN if self.asset == Asset.WIN else STOP_EMERGENCIA_WDO
        stop_distance = min(stop_distance, max_emergency)
        stop_distance = round(stop_distance / tick) * tick
        if stop_distance <= 0:
            return
        
        if direction == 1:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance
        
        # Alvo: origem do canal ou R:R fixo
        if self.use_origin_target and self._channel_origin > 0:
            target_distance = abs(entry_price - self._channel_origin)
            # Garantir mínimo de R:R
            if target_distance < stop_distance * 1.5:
                target_distance = stop_distance * self.target_rr
        else:
            target_distance = stop_distance * self.target_rr
        
        target_distance = round(target_distance / tick) * tick
        
        if direction == 1:
            target_price = entry_price + target_distance
        else:
            target_price = entry_price - target_distance
        
        # Verificar R:R mínimo
        if target_distance < stop_distance * 1.5:
            return
        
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

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Gestão: trailing BE + time stop."""
        if self.position is None:
            return
        self._aplicar_trailing_be(bar, trail_trigger_mult=self.trail_trigger_mult)
        if self.time_stop_bars > 0 and self._bars_since_entry >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)

    def _reset_state(self) -> None:
        """Reset completo."""
        self._channel_detected = False
        self._channel_direction = 0
        self._channel_origin = 0.0
        self._channel_extreme = 0.0
        self._tl_break_detected = False
        self._tl_break_bar = 0
        self._waiting_signal = False
        self._signal_wait_start = 0

    def on_day_start(self, current_date) -> None:
        super().on_day_start(current_date)
        self._reset_state()
        self._bar_count_today = 0

    def on_position_closed(self, trade: Trade) -> None:
        super().on_position_closed(trade)
        self.state = State.IDLE
        self._reset_state()


# ============================================================
# FÁBRICA DE INSTÂNCIAS — BLOCO A
# ============================================================

def create_sm12_bloco_a_instances() -> list:
    """Cria as instâncias do Bloco A da SM12 conforme CI."""
    instances = []
    
    # 12.1: TFO WIN
    instances.append(SM12_TFO({
        'id': 'SM12_1_TFO_WIN',
        'asset': Asset.WIN,
        'description': 'Trend from the Open WIN — Spike nas primeiras barras',
        'params': {
            'spike_max_bar_index': 6,
            'spike_min_bars': 2,
            'spike_body_pct': 0.50,
            'spike_min_range_atr': 0.6,
            'stop_atr_mult': 1.2,
            'target_rr': 2.0,
            'use_spike_midpoint_stop': True,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 20,
            'expiracao_barras': 2,
            'time_start': dtime(9, 5),
            'time_end': dtime(10, 30),
        },
        'max_daily_trades': 1,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 12.1: TFO WDO
    instances.append(SM12_TFO({
        'id': 'SM12_1_TFO_WDO',
        'asset': Asset.WDO,
        'description': 'Trend from the Open WDO — Spike nas primeiras barras',
        'params': {
            'spike_max_bar_index': 6,
            'spike_min_bars': 2,
            'spike_body_pct': 0.50,
            'spike_min_range_atr': 0.6,
            'stop_atr_mult': 1.2,
            'target_rr': 2.0,
            'use_spike_midpoint_stop': True,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 20,
            'expiracao_barras': 2,
            'time_start': dtime(9, 5),
            'time_end': dtime(10, 30),
        },
        'max_daily_trades': 1,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 12.3: Spike & Channel Padrão WIN
    instances.append(SM12_SpikeChannel({
        'id': 'SM12_3_SC_WIN',
        'asset': Asset.WIN,
        'description': 'Spike & Channel Padrão WIN — Pullback no canal',
        'params': {
            'spike_min_bars': 3,
            'spike_body_pct': 0.55,
            'spike_min_range_atr': 0.7,
            'spike_same_dir_pct': 0.75,
            'channel_min_bars': 8,
            'tight_ema_side_pct': 0.75,
            'pullback_max_depth_atr': 1.5,
            'signal_min_body_pct': 0.33,
            'signal_close_favor': True,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': False,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 25,
            'expiracao_barras': 2,
            'veto_three_pushes': True,
            'max_trades_per_channel': 2,
        },
        'max_daily_trades': 3,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 12.3: Spike & Channel Padrão WDO
    instances.append(SM12_SpikeChannel({
        'id': 'SM12_3_SC_WDO',
        'asset': Asset.WDO,
        'description': 'Spike & Channel Padrão WDO — Pullback no canal',
        'params': {
            'spike_min_bars': 3,
            'spike_body_pct': 0.55,
            'spike_min_range_atr': 0.7,
            'spike_same_dir_pct': 0.75,
            'channel_min_bars': 8,
            'tight_ema_side_pct': 0.75,
            'pullback_max_depth_atr': 1.5,
            'signal_min_body_pct': 0.33,
            'signal_close_favor': True,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': False,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 25,
            'expiracao_barras': 2,
            'veto_three_pushes': True,
            'max_trades_per_channel': 2,
        },
        'max_daily_trades': 3,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 12.6: Retorno à Origem WIN
    instances.append(SM12_RetornoOrigem({
        'id': 'SM12_6_RO_WIN',
        'asset': Asset.WIN,
        'description': 'Retorno à Origem WIN — Reversão após TL break',
        'params': {
            'channel_min_bars': 15,
            'channel_ema_side_pct': 0.65,
            'tl_break_ema_cross': True,
            'max_bars_for_tl_break': 20,
            'signal_min_body_pct': 0.33,
            'max_bars_for_signal': 10,
            'stop_atr_mult': 1.2,
            'target_rr': 2.0,
            'use_origin_target': True,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 30,
            'expiracao_barras': 3,
        },
        'max_daily_trades': 2,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 12.6: Retorno à Origem WDO
    instances.append(SM12_RetornoOrigem({
        'id': 'SM12_6_RO_WDO',
        'asset': Asset.WDO,
        'description': 'Retorno à Origem WDO — Reversão após TL break',
        'params': {
            'channel_min_bars': 15,
            'channel_ema_side_pct': 0.65,
            'tl_break_ema_cross': True,
            'max_bars_for_tl_break': 20,
            'signal_min_body_pct': 0.33,
            'max_bars_for_signal': 10,
            'stop_atr_mult': 1.2,
            'target_rr': 2.0,
            'use_origin_target': True,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 30,
            'expiracao_barras': 3,
        },
        'max_daily_trades': 2,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    return instances


# ============================================================
# INSTÂNCIA 12.2 — MICRO CANAL DE IGNIÇÃO
# ============================================================

class SM12_MicroCanal(BaseStrategy):
    """
    SM12.2 — Micro Canal de Ignição.
    
    Detecta micro canal (4+ barras sem violar extremos) e entra no breakout.
    Conceito: após uma TR, o micro canal é a "ignição" — sequência de barras
    que não violam o extremo da anterior, indicando acumulação/distribuição.
    
    Máquina de Estados:
    IDLE → MICRO_CANAL_DETECTED → ARMED → POSITIONED → FINISHED
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        params = self.parameters
        
        # Detecção de Micro Canal
        self.micro_min_bars = params.get('micro_min_bars', 4)        # Mínimo de barras no micro canal
        self.micro_max_bars = params.get('micro_max_bars', 12)       # Máximo de barras (senão vira TR)
        self.micro_max_range_atr = params.get('micro_max_range_atr', 2.0)  # Range máx do micro canal em ATRs
        self.micro_body_shrink = params.get('micro_body_shrink', True)  # Corpos devem diminuir
        
        # Contexto (TR prévia)
        self.require_prior_tr = params.get('require_prior_tr', False)  # Exigir TR antes do micro canal
        self.tr_min_bars = params.get('tr_min_bars', 10)
        
        # Stop e Alvo
        self.stop_atr_mult = params.get('stop_atr_mult', 1.0)
        self.target_rr = params.get('target_rr', 2.0)
        self.use_micro_range_stop = params.get('use_micro_range_stop', True)  # Stop = range do micro canal
        
        # Gestão
        self.trail_trigger_mult = params.get('trail_trigger_mult', 1.0)
        self.time_stop_bars = params.get('time_stop_bars', 20)
        self.expiracao_barras = params.get('expiracao_barras', 2)
        
        # Filtro de Horário
        self.time_start = params.get('time_start', dtime(9, 15))
        self.time_end = params.get('time_end', dtime(16, 30))
        
        # Estado Interno
        self._bars_buffer: List[Bar] = []
        self._bar_count_today: int = 0
        self._day_traded: bool = False
        self._day_trade_count: int = 0
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """Lógica principal barra a barra."""
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > BUFFER_SIZE:
            self._bars_buffer.pop(0)
        self._bar_count_today += 1
        
        # Se posicionado, gerenciar
        if self.is_positioned():
            self._manage_position(bar, indicators)
            return
        
        # Se armado, esperar fill
        if self.state == State.ARMED:
            return
        
        # Filtro de horário
        if bar.time_start < self.time_start or bar.time_start > self.time_end:
            return
        
        # Veto almoço
        if dtime(12, 0) <= bar.time_start <= dtime(13, 30):
            return
        
        # Max trades por dia
        if self._day_trade_count >= 2:
            return
        
        # Detectar micro canal e breakout
        self._check_micro_canal_breakout(bar, indicators)

    def _check_micro_canal_breakout(self, bar: Bar, indicators: Indicators) -> None:
        """Detecta micro canal e verifica se a barra atual é um breakout."""
        atr = indicators.atr_14
        if atr <= 0 or len(self._bars_buffer) < self.micro_min_bars + 1:
            return
        
        # Procurar micro canal nas barras anteriores (excluindo a atual)
        # Testar diferentes tamanhos de micro canal
        for n in range(self.micro_min_bars, min(self.micro_max_bars + 1, len(self._bars_buffer))):
            window = self._bars_buffer[-(n + 1):-1]  # Excluir barra atual
            
            micro_dir = self._is_micro_canal(window, atr)
            if micro_dir == 0:
                continue
            
            # Micro canal detectado! Verificar se barra atual é breakout
            micro_high = max(b.high for b in window)
            micro_low = min(b.low for b in window)
            
            # Breakout na direção do micro canal
            if micro_dir == 1 and bar.close > micro_high:
                self._submit_micro_entry(bar, indicators, 1, micro_high, micro_low)
                return
            elif micro_dir == -1 and bar.close < micro_low:
                self._submit_micro_entry(bar, indicators, -1, micro_high, micro_low)
                return

    def _is_micro_canal(self, bars: List[Bar], atr: float) -> int:
        """
        Verifica se uma sequência de barras forma um micro canal.
        Micro canal = cada barra NÃO viola o extremo da anterior na direção oposta.
        Retorna: +1 (micro canal bull), -1 (micro canal bear), 0 (não é)
        """
        if len(bars) < self.micro_min_bars:
            return 0
        
        # Range total do micro canal não pode ser muito grande
        total_high = max(b.high for b in bars)
        total_low = min(b.low for b in bars)
        total_range = total_high - total_low
        
        if total_range > self.micro_max_range_atr * atr:
            return 0
        
        # Verificar se é micro canal bull (highs crescentes, lows não violam)
        bull_valid = True
        bear_valid = True
        
        for i in range(1, len(bars)):
            # Bull: cada barra não viola o LOW da anterior
            if bars[i].low < bars[i-1].low - atr * 0.1:  # Tolerância de 10% ATR
                bull_valid = False
            # Bear: cada barra não viola o HIGH da anterior
            if bars[i].high > bars[i-1].high + atr * 0.1:
                bear_valid = False
        
        # Verificar tendência geral
        if bull_valid:
            # Confirmar que os closes estão subindo
            first_half_close = sum(b.close for b in bars[:len(bars)//2]) / (len(bars)//2)
            second_half_close = sum(b.close for b in bars[len(bars)//2:]) / (len(bars) - len(bars)//2)
            if second_half_close > first_half_close:
                return 1
        
        if bear_valid:
            first_half_close = sum(b.close for b in bars[:len(bars)//2]) / (len(bars)//2)
            second_half_close = sum(b.close for b in bars[len(bars)//2:]) / (len(bars) - len(bars)//2)
            if second_half_close < first_half_close:
                return -1
        
        return 0

    def _submit_micro_entry(self, bar: Bar, indicators: Indicators, direction: int,
                            micro_high: float, micro_low: float) -> None:
        """Submete ordem para entrada no breakout do micro canal."""
        tick = self._specs['tick_size']
        atr = indicators.atr_14
        
        # Preço de entrada: close da barra atual (já rompeu)
        entry_price = bar.close
        
        # Stop: range do micro canal ou ATR
        if self.use_micro_range_stop:
            stop_distance = micro_high - micro_low
        else:
            stop_distance = atr * self.stop_atr_mult
        
        # Clamp
        min_stop = atr * 0.4
        max_stop = atr * 2.5
        stop_distance = max(min_stop, min(stop_distance, max_stop))
        
        max_emergency = STOP_EMERGENCIA_WIN if self.asset == Asset.WIN else STOP_EMERGENCIA_WDO
        stop_distance = min(stop_distance, max_emergency)
        stop_distance = round(stop_distance / tick) * tick
        if stop_distance <= 0:
            return
        
        if direction == 1:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance
        
        # Alvo
        target_distance = stop_distance * self.target_rr
        target_distance = round(target_distance / tick) * tick
        
        if direction == 1:
            target_price = entry_price + target_distance
        else:
            target_price = entry_price - target_distance
        
        # Verificar R:R mínimo
        if target_distance < stop_distance * 1.5:
            return
        
        order = Order(
            instance_id=self.instance_id,
            direction=direction,
            order_type=OrderType.MARKET,
            qty=self.lot_size,
            price=entry_price,
            stop_loss=stop_price,
            take_profit=target_price,
            bars_valid=self.expiracao_barras,
        )
        
        self.submit_order(order)
        self._day_trade_count += 1

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Gestão: trailing BE + time stop."""
        if self.position is None:
            return
        self._aplicar_trailing_be(bar, trail_trigger_mult=self.trail_trigger_mult)
        if self.time_stop_bars > 0 and self._bars_since_entry >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)

    def on_day_start(self, current_date) -> None:
        super().on_day_start(current_date)
        self._bar_count_today = 0
        self._day_traded = False
        self._day_trade_count = 0

    def on_position_closed(self, trade: Trade) -> None:
        super().on_position_closed(trade)
        self.state = State.IDLE


# ============================================================
# INSTÂNCIA 12.4 — DUELING LINES (WEDGE FLAG)
# ============================================================

class SM12_DuelingLines(BaseStrategy):
    """
    SM12.4 — Dueling Lines (Wedge Flag).
    
    Detecta pullback em forma de wedge dentro de um canal/tendência.
    O wedge = 3 pushes convergentes (lower highs + higher lows formando triângulo).
    Entrada na direção da tendência principal quando o wedge é rompido.
    
    Máquina de Estados:
    IDLE → TREND_DETECTED → WEDGE_FORMING → BREAKOUT → POSITIONED
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        params = self.parameters
        
        # Detecção de Tendência
        self.trend_min_bars = params.get('trend_min_bars', 10)
        self.trend_ema_side_pct = params.get('trend_ema_side_pct', 0.65)
        
        # Detecção de Wedge
        self.wedge_min_bars = params.get('wedge_min_bars', 5)
        self.wedge_max_bars = params.get('wedge_max_bars', 15)
        self.wedge_convergence_min = params.get('wedge_convergence_min', 0.3)  # Convergência mínima (30%)
        
        # Stop e Alvo
        self.stop_atr_mult = params.get('stop_atr_mult', 1.0)
        self.target_rr = params.get('target_rr', 2.0)
        self.use_wedge_range_stop = params.get('use_wedge_range_stop', True)
        
        # Gestão
        self.trail_trigger_mult = params.get('trail_trigger_mult', 1.0)
        self.time_stop_bars = params.get('time_stop_bars', 20)
        self.expiracao_barras = params.get('expiracao_barras', 2)
        
        # Filtro de Horário
        self.time_start = params.get('time_start', dtime(9, 30))
        self.time_end = params.get('time_end', dtime(16, 30))
        
        # Estado Interno
        self._bars_buffer: List[Bar] = []
        self._bar_count_today: int = 0
        self._day_trade_count: int = 0
        
        # Trend tracking
        self._trend_direction: int = 0
        self._trend_extreme: float = 0.0
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """Lógica principal barra a barra."""
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > BUFFER_SIZE:
            self._bars_buffer.pop(0)
        self._bar_count_today += 1
        
        # Se posicionado, gerenciar
        if self.is_positioned():
            self._manage_position(bar, indicators)
            return
        
        # Se armado, esperar fill
        if self.state == State.ARMED:
            return
        
        # Filtro de horário
        if bar.time_start < self.time_start or bar.time_start > self.time_end:
            return
        
        # Veto almoço
        if dtime(12, 0) <= bar.time_start <= dtime(13, 30):
            return
        
        # Max trades por dia
        if self._day_trade_count >= 2:
            return
        
        # Detectar tendência + wedge + breakout
        self._check_wedge_breakout(bar, indicators)

    def _check_wedge_breakout(self, bar: Bar, indicators: Indicators) -> None:
        """Detecta tendência, wedge pullback e breakout."""
        ema = indicators.ema_20
        atr = indicators.atr_14
        if ema <= 0 or atr <= 0 or len(self._bars_buffer) < self.trend_min_bars + self.wedge_min_bars + 1:
            return
        
        # 1. Detectar tendência nas barras anteriores ao wedge
        trend_end = -(self.wedge_min_bars + 1)
        trend_start = trend_end - self.trend_min_bars
        
        if abs(trend_start) > len(self._bars_buffer):
            return
        
        trend_bars = self._bars_buffer[trend_start:trend_end]
        
        # Classificar tendência
        above_ema = sum(1 for b in trend_bars if b.close > ema)
        below_ema = len(trend_bars) - above_ema
        
        trend_dir = 0
        if above_ema / len(trend_bars) >= self.trend_ema_side_pct:
            trend_dir = 1
        elif below_ema / len(trend_bars) >= self.trend_ema_side_pct:
            trend_dir = -1
        
        if trend_dir == 0:
            return
        
        # 2. Detectar wedge nas últimas barras (excluindo a atual)
        for wedge_len in range(self.wedge_min_bars, min(self.wedge_max_bars + 1, len(self._bars_buffer) - self.trend_min_bars)):
            wedge_bars = self._bars_buffer[-(wedge_len + 1):-1]
            
            if self._is_wedge(wedge_bars, trend_dir, atr):
                # 3. Verificar breakout na barra atual
                wedge_high = max(b.high for b in wedge_bars)
                wedge_low = min(b.low for b in wedge_bars)
                
                # Breakout na direção da tendência
                if trend_dir == 1 and bar.close > wedge_high:
                    self._submit_wedge_entry(bar, indicators, 1, wedge_high, wedge_low)
                    return
                elif trend_dir == -1 and bar.close < wedge_low:
                    self._submit_wedge_entry(bar, indicators, -1, wedge_high, wedge_low)
                    return

    def _is_wedge(self, bars: List[Bar], trend_dir: int, atr: float) -> bool:
        """
        Verifica se uma sequência de barras forma um wedge (pullback convergente).
        Wedge = range diminuindo ao longo do tempo (convergência).
        """
        if len(bars) < self.wedge_min_bars:
            return False
        
        # Dividir em 2 metades e comparar ranges
        mid = len(bars) // 2
        first_half = bars[:mid]
        second_half = bars[mid:]
        
        if not first_half or not second_half:
            return False
        
        first_range = max(b.high for b in first_half) - min(b.low for b in first_half)
        second_range = max(b.high for b in second_half) - min(b.low for b in second_half)
        
        if first_range <= 0:
            return False
        
        # Convergência: segunda metade deve ter range menor
        convergence = 1 - (second_range / first_range)
        if convergence < self.wedge_convergence_min:
            return False
        
        # O wedge deve ser CONTRA a tendência (pullback)
        wedge_move = bars[-1].close - bars[0].open
        if trend_dir == 1 and wedge_move > 0:
            return False  # Wedge subindo em tendência de alta = não é pullback
        if trend_dir == -1 and wedge_move < 0:
            return False  # Wedge caindo em tendência de baixa = não é pullback
        
        # Range total do wedge não pode ser excessivo
        total_range = max(b.high for b in bars) - min(b.low for b in bars)
        if total_range > 3.0 * atr:
            return False
        
        return True

    def _submit_wedge_entry(self, bar: Bar, indicators: Indicators, direction: int,
                           wedge_high: float, wedge_low: float) -> None:
        """Submete ordem para entrada no breakout do wedge."""
        tick = self._specs['tick_size']
        atr = indicators.atr_14
        
        entry_price = bar.close
        
        # Stop: range do wedge ou ATR
        if self.use_wedge_range_stop:
            stop_distance = wedge_high - wedge_low
        else:
            stop_distance = atr * self.stop_atr_mult
        
        # Clamp
        min_stop = atr * 0.4
        max_stop = atr * 2.5
        stop_distance = max(min_stop, min(stop_distance, max_stop))
        
        max_emergency = STOP_EMERGENCIA_WIN if self.asset == Asset.WIN else STOP_EMERGENCIA_WDO
        stop_distance = min(stop_distance, max_emergency)
        stop_distance = round(stop_distance / tick) * tick
        if stop_distance <= 0:
            return
        
        if direction == 1:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance
        
        # Alvo
        target_distance = stop_distance * self.target_rr
        target_distance = round(target_distance / tick) * tick
        
        if direction == 1:
            target_price = entry_price + target_distance
        else:
            target_price = entry_price - target_distance
        
        if target_distance < stop_distance * 1.5:
            return
        
        order = Order(
            instance_id=self.instance_id,
            direction=direction,
            order_type=OrderType.MARKET,
            qty=self.lot_size,
            price=entry_price,
            stop_loss=stop_price,
            take_profit=target_price,
            bars_valid=self.expiracao_barras,
        )
        
        self.submit_order(order)
        self._day_trade_count += 1

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Gestão: trailing BE + time stop."""
        if self.position is None:
            return
        self._aplicar_trailing_be(bar, trail_trigger_mult=self.trail_trigger_mult)
        if self.time_stop_bars > 0 and self._bars_since_entry >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)

    def on_day_start(self, current_date) -> None:
        super().on_day_start(current_date)
        self._bar_count_today = 0
        self._day_trade_count = 0

    def on_position_closed(self, trade: Trade) -> None:
        super().on_position_closed(trade)
        self.state = State.IDLE


# ============================================================
# INSTÂNCIA 12.5 — FADE THE OVERSHOOT
# ============================================================

class SM12_FadeOvershoot(BaseStrategy):
    """
    SM12.5 — Fade the Overshoot.
    
    Scalp contra a barra climática que rompe a channel line.
    Conceito: quando o canal se estende demais e uma barra climática
    rompe o extremo, há alta probabilidade de reversão imediata.
    
    Máquina de Estados:
    IDLE → CHANNEL_DETECTED → OVERSHOOT_DETECTED → POSITIONED → FINISHED
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        params = self.parameters
        
        # Detecção de Canal
        self.channel_min_bars = params.get('channel_min_bars', 12)
        self.channel_ema_side_pct = params.get('channel_ema_side_pct', 0.65)
        
        # Detecção de Overshoot
        self.overshoot_min_range_atr = params.get('overshoot_min_range_atr', 1.2)  # Barra climática mínima
        self.overshoot_body_pct = params.get('overshoot_body_pct', 0.55)           # Corpo forte
        self.overshoot_exceed_atr = params.get('overshoot_exceed_atr', 0.3)        # Quanto excede o canal
        
        # Stop e Alvo
        self.stop_atr_mult = params.get('stop_atr_mult', 0.8)   # Stop curto (scalp)
        self.target_rr = params.get('target_rr', 1.5)           # Alvo modesto (scalp)
        self.use_ema_target = params.get('use_ema_target', True) # Alvo = EMA20
        
        # Gestão
        self.time_stop_bars = params.get('time_stop_bars', 8)    # Saída rápida se não reverter
        self.expiracao_barras = params.get('expiracao_barras', 1)
        
        # Filtro de Horário
        self.time_start = params.get('time_start', dtime(9, 30))
        self.time_end = params.get('time_end', dtime(16, 30))
        
        # Estado Interno
        self._bars_buffer: List[Bar] = []
        self._bar_count_today: int = 0
        self._day_trade_count: int = 0
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """Lógica principal barra a barra."""
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > BUFFER_SIZE:
            self._bars_buffer.pop(0)
        self._bar_count_today += 1
        
        # Se posicionado, gerenciar
        if self.is_positioned():
            self._manage_position(bar, indicators)
            return
        
        # Se armado, esperar fill
        if self.state == State.ARMED:
            return
        
        # Filtro de horário
        if bar.time_start < self.time_start or bar.time_start > self.time_end:
            return
        
        # Veto almoço
        if dtime(12, 0) <= bar.time_start <= dtime(13, 30):
            return
        
        # Max trades por dia
        if self._day_trade_count >= 2:
            return
        
        # Detectar canal + overshoot
        self._check_overshoot(bar, indicators)

    def _check_overshoot(self, bar: Bar, indicators: Indicators) -> None:
        """Detecta canal e barra de overshoot climático."""
        ema = indicators.ema_20
        atr = indicators.atr_14
        if ema <= 0 or atr <= 0 or len(self._bars_buffer) < self.channel_min_bars + 2:
            return
        
        # 1. Detectar canal nas barras anteriores (excluindo a atual)
        channel_bars = self._bars_buffer[-(self.channel_min_bars + 1):-1]
        
        above_ema = sum(1 for b in channel_bars if b.close > ema)
        below_ema = len(channel_bars) - above_ema
        
        channel_dir = 0
        if above_ema / len(channel_bars) >= self.channel_ema_side_pct:
            channel_dir = 1
        elif below_ema / len(channel_bars) >= self.channel_ema_side_pct:
            channel_dir = -1
        
        if channel_dir == 0:
            return
        
        # 2. Verificar se a barra atual é um overshoot climático
        bar_range = bar.high - bar.low
        if bar_range <= 0:
            return
        
        body = abs(bar.close - bar.open)
        body_pct = body / bar_range
        range_atr = bar_range / atr
        
        # Barra deve ser forte e grande
        if range_atr < self.overshoot_min_range_atr:
            return
        if body_pct < self.overshoot_body_pct:
            return
        
        # Barra deve estar NA DIREÇÃO do canal (é o overshoot do canal)
        if channel_dir == 1 and bar.close <= bar.open:
            return
        if channel_dir == -1 and bar.close >= bar.open:
            return
        
        # 3. Verificar que excede o extremo do canal
        channel_high = max(b.high for b in channel_bars)
        channel_low = min(b.low for b in channel_bars)
        
        if channel_dir == 1:
            exceed = bar.high - channel_high
        else:
            exceed = channel_low - bar.low
        
        if exceed < self.overshoot_exceed_atr * atr:
            return
        
        # Overshoot detectado! Entrar CONTRA (fade)
        fade_direction = -channel_dir
        self._submit_fade_entry(bar, indicators, fade_direction, ema)

    def _submit_fade_entry(self, bar: Bar, indicators: Indicators, direction: int, ema: float) -> None:
        """Submete ordem MARKET para fade do overshoot."""
        tick = self._specs['tick_size']
        atr = indicators.atr_14
        
        # Entrada no close da barra de overshoot
        entry_price = bar.close
        
        # Stop: baseado em ATR (curto, é scalp)
        stop_distance = atr * self.stop_atr_mult
        
        # Clamp
        min_stop = atr * 0.3
        max_stop = atr * 2.0
        stop_distance = max(min_stop, min(stop_distance, max_stop))
        
        max_emergency = STOP_EMERGENCIA_WIN if self.asset == Asset.WIN else STOP_EMERGENCIA_WDO
        stop_distance = min(stop_distance, max_emergency)
        stop_distance = round(stop_distance / tick) * tick
        if stop_distance <= 0:
            return
        
        if direction == 1:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance
        
        # Alvo: EMA20 ou R:R fixo
        if self.use_ema_target:
            target_distance = abs(entry_price - ema)
            # Garantir mínimo de R:R
            if target_distance < stop_distance * 1.0:
                target_distance = stop_distance * self.target_rr
        else:
            target_distance = stop_distance * self.target_rr
        
        target_distance = round(target_distance / tick) * tick
        
        if direction == 1:
            target_price = entry_price + target_distance
        else:
            target_price = entry_price - target_distance
        
        # Verificar R:R mínimo (relaxado para scalp)
        if target_distance < stop_distance * 0.8:
            return
        
        order = Order(
            instance_id=self.instance_id,
            direction=direction,
            order_type=OrderType.MARKET,
            qty=self.lot_size,
            price=entry_price,
            stop_loss=stop_price,
            take_profit=target_price,
            bars_valid=self.expiracao_barras,
        )
        
        self.submit_order(order)
        self._day_trade_count += 1

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Gestão: time stop rápido (scalp)."""
        if self.position is None:
            return
        # Scalp: se não reverter em N barras, sair
        if self.time_stop_bars > 0 and self._bars_since_entry >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)

    def on_day_start(self, current_date) -> None:
        super().on_day_start(current_date)
        self._bar_count_today = 0
        self._day_trade_count = 0

    def on_position_closed(self, trade: Trade) -> None:
        super().on_position_closed(trade)
        self.state = State.IDLE


# ============================================================
# FÁBRICA DE INSTÂNCIAS — BLOCO B
# ============================================================

def create_sm12_bloco_b_instances() -> list:
    """Cria as instâncias do Bloco B da SM12 com parâmetros CALIBRADOS."""
    instances = []
    
    # 12.2: Micro Canal WIN - APROVADO (PF=1.32, t=193)
    instances.append(SM12_MicroCanal({
        'id': 'SM12_2_MC_WIN',
        'asset': Asset.WIN,
        'description': 'Micro Canal de Ignição WIN - CALIBRADO',
        'params': {
            'micro_min_bars': 5,
            'micro_max_bars': 8,
            'micro_max_range_atr': 2.5,
            'micro_body_shrink': True,
            'require_prior_tr': False,
            'stop_atr_mult': 1.2,
            'target_rr': 2.0,
            'use_micro_range_stop': False,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 20,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 3,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 12.2: Micro Canal WDO - OBSERVAÇÃO
    instances.append(SM12_MicroCanal({
        'id': 'SM12_2_MC_WDO',
        'asset': Asset.WDO,
        'description': 'Micro Canal de Ignição WDO - OBSERVAÇÃO',
        'params': {
            'micro_min_bars': 4,
            'micro_max_bars': 10,
            'micro_max_range_atr': 2.0,
            'micro_body_shrink': True,
            'require_prior_tr': False,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_micro_range_stop': True,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 20,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 2,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 12.4: Dueling Lines WIN - OBSERVAÇÃO
    instances.append(SM12_DuelingLines({
        'id': 'SM12_4_DL_WIN',
        'asset': Asset.WIN,
        'description': 'Dueling Lines WIN - OBSERVAÇÃO',
        'params': {
            'trend_min_bars': 10,
            'trend_ema_side_pct': 0.65,
            'wedge_min_bars': 5,
            'wedge_max_bars': 12,
            'wedge_convergence_min': 0.3,
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_wedge_range_stop': True,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 20,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 2,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 12.4: Dueling Lines WDO - APROVADO (PF=1.55, t=74)
    instances.append(SM12_DuelingLines({
        'id': 'SM12_4_DL_WDO',
        'asset': Asset.WDO,
        'description': 'Dueling Lines WDO - CALIBRADO',
        'params': {
            'trend_min_bars': 12,
            'trend_ema_side_pct': 0.60,
            'wedge_min_bars': 4,
            'wedge_max_bars': 12,
            'wedge_convergence_min': 0.25,
            'stop_atr_mult': 1.2,
            'target_rr': 2.5,
            'use_wedge_range_stop': False,
            'trail_trigger_mult': 1.0,
            'time_stop_bars': 20,
            'expiracao_barras': 2,
        },
        'max_daily_trades': 2,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 12.5: Fade Overshoot WIN - OBSERVAÇÃO
    instances.append(SM12_FadeOvershoot({
        'id': 'SM12_5_FO_WIN',
        'asset': Asset.WIN,
        'description': 'Fade the Overshoot WIN - OBSERVAÇÃO',
        'params': {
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
        'max_daily_trades': 3,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 12.5: Fade Overshoot WDO - OBSERVAÇÃO
    instances.append(SM12_FadeOvershoot({
        'id': 'SM12_5_FO_WDO',
        'asset': Asset.WDO,
        'description': 'Fade the Overshoot WDO - OBSERVAÇÃO',
        'params': {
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
        'max_daily_trades': 3,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    return instances
