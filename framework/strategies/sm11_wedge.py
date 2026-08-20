"""
SM11 — Wedge (3 Pushes)
========================
Bloco 3 (Al Brooks) — Setup-Mãe 11
Instâncias: 11.1 (WIN) e 11.2 (WDO)

CONCEITO CENTRAL:
- Operar reversões de WEDGE (3 pushes progressivos com momentum decrescente)
- Wedge = padrão de exaustão: cada push faz novo extremo mas com menos força
- Pode ser Flag (a favor da tendência maior) ou Reversal (contra)
- Entrada na signal bar após o 3º push (contra a wedge)
- Stop = extremo do 3º push + margem
- Alvo = base da wedge (measured move) ou R:R fixo

DIFERENÇA DA SM10:
- SM10 exige TL break + teste do extremo (mais confirmação)
- SM11 entra DIRETAMENTE no 3º push (mais agressivo, mais frequente)
- SM11 não precisa de tendência prévia longa (wedge pode formar em range)

[FONTE]: CI_SM11_WEDGE.md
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
from helpers.pattern_detection import is_three_pushes, _find_pivots

# ============================================================
# CONSTANTES
# ============================================================

STOP_EMERGENCIA_WIN = 350
STOP_EMERGENCIA_WDO = 18
BUFFER_SIZE = 50
SWING_LOOKBACK = 3


# ============================================================
# CLASSE BASE SM11
# ============================================================

class SM11Base(BaseStrategy):
    """
    SM11 Wedge — Classe base para todas as instâncias.
    
    Máquina de Estados:
    IDLE → (detecta 3 pushes + signal bar) → ARMED → POSITIONED → FINISHED
    
    A SM11 é mais simples que a SM10 porque não precisa de TL break + teste.
    Basta detectar os 3 pushes e a signal bar de reversão.
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros Calibráveis ===
        params = self.parameters
        
        # Detecção de Wedge
        self.wedge_lookback = params.get('wedge_lookback', 25)         # Barras para buscar 3 pushes
        self.min_wedge_bars = params.get('min_wedge_bars', 8)          # Mínimo de barras na wedge
        self.min_push_size_atr = params.get('min_push_size_atr', 0.3)  # Push mínimo em ATRs
        self.require_diminishing = params.get('require_diminishing', True)  # Exigir pushes decrescentes
        
        # Signal Bar
        self.signal_min_body_pct = params.get('signal_min_body_pct', 0.33)
        self.signal_min_range_atr = params.get('signal_min_range_atr', 0.3)
        self.signal_close_beyond_mid = params.get('signal_close_beyond_mid', True)  # Close na metade a favor
        
        # Stop e Alvo
        self.stop_atr_mult = params.get('stop_atr_mult', 1.0)
        self.stop_beyond_extreme = params.get('stop_beyond_extreme', True)  # Stop além do 3º push
        self.target_rr = params.get('target_rr', 2.0)
        self.use_measured_move = params.get('use_measured_move', True)  # Alvo = base da wedge
        
        # Gestão
        self.trail_trigger_mult = params.get('trail_trigger_mult', 1.0)
        self.expiracao_barras = params.get('expiracao_barras', 2)
        
        # Filtro de Horário
        self.time_start = params.get('time_start', dtime(9, 30))
        self.time_end = params.get('time_end', dtime(16, 30))
        
        # === Estado Interno ===
        self._bars_buffer: List[Bar] = []
        self._bar_count: int = 0
        
        # Wedge tracking
        self._wedge_direction: int = 0  # +1 = wedge para cima, -1 = wedge para baixo
        self._wedge_extreme: float = 0.0  # Extremo do 3º push
        self._wedge_base: float = 0.0  # Base da wedge (para measured move)
        self._wedge_detected_bar: int = 0
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    # ================================================================
    # ON_BAR — Lógica Principal
    # ================================================================

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Fluxo simplificado:
        1. Atualizar buffers
        2. Detectar wedge (3 pushes) no buffer
        3. Se wedge detectada + signal bar: armar entrada
        4. Se posicionado: gestão
        """
        self._bar_count += 1
        self._update_buffers(bar)
        
        # === IDLE: Procurar wedge + signal bar ===
        if self.state == State.IDLE and self.can_trade():
            self._check_wedge_and_signal(bar, indicators)
        
        # === ARMED: Ordem pendente ===
        elif self.state == State.ARMED:
            pass
        
        # === POSITIONED: Gestão ===
        elif self.state == State.POSITIONED:
            self._manage_position(bar, indicators)

    # ================================================================
    # BUFFERS
    # ================================================================

    def _update_buffers(self, bar: Bar) -> None:
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > BUFFER_SIZE:
            self._bars_buffer.pop(0)

    # ================================================================
    # DETECÇÃO DE WEDGE + SIGNAL BAR
    # ================================================================

    def _check_wedge_and_signal(self, bar: Bar, indicators: Indicators) -> None:
        """
        Detecta wedge (3 pushes) e verifica se a barra atual é signal bar.
        """
        atr = indicators.atr_14
        if atr <= 0 or not indicators.warmup_complete:
            return
        
        lookback = min(self.wedge_lookback, len(self._bars_buffer) - 1)
        if lookback < self.min_wedge_bars:
            return
        
        # Buscar wedge nas barras ANTERIORES à barra atual
        search_bars = self._bars_buffer[-(lookback+1):-1]  # Excluir barra atual
        
        # Testar wedge para cima (3 pushes up → reversão para baixo)
        if self._detect_wedge(search_bars, +1, atr):
            # Signal bar deve ser BEARISH (contra a wedge)
            if self._is_valid_signal(bar, indicators, -1):
                if not self._check_vetos(bar, indicators):
                    self._wedge_direction = +1  # Wedge era para cima
                    self._arm_entry(bar, indicators, -1)  # Entrar short
                    return
        
        # Testar wedge para baixo (3 pushes down → reversão para cima)
        if self._detect_wedge(search_bars, -1, atr):
            # Signal bar deve ser BULLISH (contra a wedge)
            if self._is_valid_signal(bar, indicators, +1):
                if not self._check_vetos(bar, indicators):
                    self._wedge_direction = -1  # Wedge era para baixo
                    self._arm_entry(bar, indicators, +1)  # Entrar long
                    return

    def _detect_wedge(self, bars: List[Bar], direction: int, atr: float) -> bool:
        """
        Detecta 3 pushes progressivos com momentum decrescente.
        Usa o helper is_three_pushes + validação adicional de tamanho.
        """
        if len(bars) < self.min_wedge_bars:
            return False
        
        # Usar helper existente
        if not is_three_pushes(bars, direction):
            return False
        
        # Validação adicional: os pushes devem ter tamanho mínimo
        pivots = _find_pivots(bars, direction)
        if len(pivots) < 3:
            return False
        
        # Encontrar 3 pivôs progressivos
        progressive = [pivots[0]]
        for p in pivots[1:]:
            if direction == 1 and p['price'] > progressive[-1]['price']:
                progressive.append(p)
            elif direction == -1 and p['price'] < progressive[-1]['price']:
                progressive.append(p)
        
        if len(progressive) < 3:
            return False
        
        # Verificar tamanho mínimo dos pushes
        for i in range(1, len(progressive)):
            push_size = abs(progressive[i]['price'] - progressive[i-1]['price'])
            if push_size < self.min_push_size_atr * atr:
                return False
        
        # Registrar extremos da wedge
        if direction == 1:
            self._wedge_extreme = progressive[-1]['price']  # Topo do 3º push
            self._wedge_base = min(b.low for b in bars)     # Base da wedge
        else:
            self._wedge_extreme = progressive[-1]['price']  # Fundo do 3º push
            self._wedge_base = max(b.high for b in bars)    # Topo da wedge
        
        return True

    # ================================================================
    # SIGNAL BAR
    # ================================================================

    def _is_valid_signal(self, bar: Bar, indicators: Indicators, direction: int) -> bool:
        """Signal bar válida para reversão da wedge."""
        atr = indicators.atr_14
        
        # Direção correta (contra a wedge)
        if direction == 1 and not bar.is_bullish:
            return False
        if direction == -1 and not bar.is_bearish:
            return False
        
        if bar.range_size <= 0:
            return False
        
        # Corpo mínimo
        body_ratio = bar.body_size / bar.range_size
        if body_ratio < self.signal_min_body_pct:
            return False
        
        # Range mínimo em ATRs
        if atr > 0 and bar.range_size < self.signal_min_range_atr * atr:
            return False
        
        # Close na metade a favor
        if self.signal_close_beyond_mid:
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
        """Retorna True se algum veto está ativo."""
        atr = indicators.atr_14
        
        if atr <= 0:
            return True
        
        # Veto 1: Horário
        if bar.time_start < self.time_start or bar.time_start > self.time_end:
            return True
        if dtime(12, 0) <= bar.time_start <= dtime(13, 30):
            return True
        
        # Veto 2: Wedge muito pequena (amplitude total < 1 ATR)
        wedge_amplitude = abs(self._wedge_extreme - self._wedge_base)
        if wedge_amplitude < 1.0 * atr:
            return True
        
        # Veto 3: Barra de sinal é clímax (muito grande — pode reverter de novo)
        if bar.range_size > 2.5 * atr:
            return True
        
        return False

    # ================================================================
    # ENTRADA
    # ================================================================

    def _arm_entry(self, bar: Bar, indicators: Indicators, direction: int) -> None:
        """Submete ordem STOP para entrada contra a wedge."""
        tick = self._specs['tick_size']
        atr = indicators.atr_14
        
        # Preço de entrada: 1 tick além da signal bar
        if direction == 1:
            entry_price = bar.high + tick
        else:
            entry_price = bar.low - tick
        
        # Stop
        if self.stop_beyond_extreme:
            # Stop além do extremo do 3º push
            if direction == 1:
                # Long: stop abaixo do extremo da wedge (que era para baixo)
                stop_price = self._wedge_extreme - tick
            else:
                # Short: stop acima do extremo da wedge (que era para cima)
                stop_price = self._wedge_extreme + tick
            stop_distance = abs(entry_price - stop_price)
        else:
            # Stop baseado em ATR
            stop_distance = atr * self.stop_atr_mult
            stop_distance = round(stop_distance / tick) * tick
            if direction == 1:
                stop_price = entry_price - stop_distance
            else:
                stop_price = entry_price + stop_distance
        
        # Clamp stop
        min_stop = atr * 0.3
        max_stop = atr * 3.0
        stop_distance = max(min_stop, min(stop_distance, max_stop))
        
        # Stop emergência
        max_emergency = STOP_EMERGENCIA_WIN if self.asset == Asset.WIN else STOP_EMERGENCIA_WDO
        stop_distance = min(stop_distance, max_emergency)
        
        # Recalcular stop_price após clamp
        stop_distance = round(stop_distance / tick) * tick
        if stop_distance <= 0:
            return
        
        if direction == 1:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance
        
        # Alvo
        if self.use_measured_move:
            # Measured move: altura da wedge projetada a partir da entrada
            wedge_height = abs(self._wedge_extreme - self._wedge_base)
            target_distance = max(wedge_height * 0.618, stop_distance * self.target_rr)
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
    # CALLBACKS
    # ================================================================

    def on_day_start(self, current_date) -> None:
        super().on_day_start(current_date)
        self._wedge_direction = 0
        self._wedge_extreme = 0.0
        self._wedge_base = 0.0

    def on_order_expired(self, order: Order) -> None:
        super().on_order_expired(order)


# ============================================================
# FÁBRICA DE INSTÂNCIAS
# ============================================================

def create_sm11_instances() -> list:
    """Cria as instâncias da SM11 conforme CI."""
    instances = []
    
    # 11.1: Wedge WIN
    instances.append(SM11Base({
        'id': 'SM11_1_WEDGE_WIN',
        'asset': Asset.WIN,
        'description': 'Wedge Reversal WIN — 3 pushes com momentum decrescente',
        'params': {
            'wedge_lookback': 25,
            'min_wedge_bars': 8,
            'min_push_size_atr': 0.3,
            'require_diminishing': True,
            'signal_min_body_pct': 0.33,
            'signal_min_range_atr': 0.3,
            'signal_close_beyond_mid': True,
            'stop_atr_mult': 1.0,
            'stop_beyond_extreme': True,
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
    
    # 11.2: Wedge WDO
    instances.append(SM11Base({
        'id': 'SM11_2_WEDGE_WDO',
        'asset': Asset.WDO,
        'description': 'Wedge Reversal WDO — 3 pushes com momentum decrescente',
        'params': {
            'wedge_lookback': 25,
            'min_wedge_bars': 8,
            'min_push_size_atr': 0.3,
            'require_diminishing': True,
            'signal_min_body_pct': 0.33,
            'signal_min_range_atr': 0.3,
            'signal_close_beyond_mid': True,
            'stop_atr_mult': 1.0,
            'stop_beyond_extreme': True,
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
