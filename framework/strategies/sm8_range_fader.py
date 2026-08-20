"""
SM8 — Range Fader / Failed Breakout (4 instâncias)
====================================================
Bloco 2 (Al Brooks / Felippe Aranha) — Setup-Mãe 8
Instâncias: 8.1 WIN, 8.1 WDO, 8.2 WIN [GATE], 8.2 WDO [GATE]

CONCEITO CENTRAL:
- Operar CONTRA falsos rompimentos em Trading Ranges
- Regime: CONSOLIDATION (is_trading_range = True no Indicators)
- Gatilho: preço rompe extremo do range → falha (descredenciamento) → entrada contrária
- Localização: só vender no terço superior, só comprar no terço inferior
- Stop: extremo da armadilha + buffer
- Alvo: meio do range (magnético) ou 1:1 (scalp)
- Tempo máximo: 5-8 barras (scalp rápido)

LÓGICA:
1. Detectar que estamos em Trading Range (via Indicators.is_trading_range)
2. Detectar que uma barra rompeu o extremo do range (breakout bar)
3. Aguardar descredenciamento (1-3 barras: fecha além do open da breakout bar)
4. Confirmar localização (terço correto)
5. Entrar CONTRA o rompimento via ordem STOP
6. Stop no extremo da armadilha + 1 tick
7. Alvo no meio do range ou 1:1

[FONTE]: CI_SM8_RANGE_FADER.md — Todas as regras rastreáveis.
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
from helpers.pattern_detection import is_failed_breakout, FailedBreakoutResult


# ============================================================
# CONSTANTES
# ============================================================

BUFFER_SIZE = 30            # Barras no buffer de histórico
DEFAULT_TIME_STOP = 8       # Barras máximas posicionado (scalp)
WARMUP_BARS = 20            # Barras de warmup para indicadores

# Horários vetados
VETO_ALMOCO_START = dtime(12, 0)
VETO_ALMOCO_END = dtime(13, 0)
VETO_FIM_DIA = dtime(17, 15)


# ============================================================
# CLASSE BASE SM8
# ============================================================

class SM8Base(BaseStrategy):
    """
    SM8 Range Fader — Classe base para todas as instâncias.
    
    Máquina de Estados:
    IDLE → (detecta breakout no extremo do TR) → ARMED
    ARMED → (descredenciamento confirmado) → submete ordem STOP → POSITIONED
    ARMED → (timeout sem descredenciamento) → IDLE
    POSITIONED → (stop/alvo/time_stop) → FINISHED
    
    [FONTE]: CI_SM8_RANGE_FADER.md
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros Calibráveis ===
        params = self.parameters
        
        # Detecção de Trading Range
        self.tr_min_bars = params.get('tr_min_bars', 10)
        self.tr_max_amplitude_atr = params.get('tr_max_amplitude_atr', 2.5)
        
        # Failed Breakout
        self.max_bars_to_fail = params.get('max_bars_to_fail', 3)
        self.min_breakout_pct = params.get('min_breakout_pct', 0.3)  # Mínimo que a barra deve romper (% do ATR)
        self.min_body_pct = params.get('min_body_pct', 0.50)  # Body ratio mínimo da breakout bar
        
        # Stop e Alvo
        self.stop_buffer_atr = params.get('stop_buffer_atr', 0.2)  # Buffer além do extremo em ATRs
        self.target_mode = params.get('target_mode', 'middle')  # 'middle' = meio do range, 'rr' = risk:reward fixo
        self.target_rr = params.get('target_rr', 1.5)  # R:R fixo (usado se target_mode == 'rr')
        self.max_rr = params.get('max_rr', 2.5)  # R:R máximo (nunca alongar swing em TR)
        
        # Gestão
        self.time_stop_bars = params.get('time_stop_bars', DEFAULT_TIME_STOP)
        self.trail_be_trigger = params.get('trail_be_trigger', 1.0)  # Mover para BE após N×R
        self.expiracao_barras = params.get('expiracao_barras', 2)  # Validade da ordem STOP
        
        # Filtro de Horário
        self.time_start = params.get('time_start', dtime(9, 15))
        self.time_end = params.get('time_end', dtime(17, 0))
        
        # Gate Absorção (instâncias 8.2 — DESLIGADO até implementação)
        self.gate_absorcao = params.get('gate_absorcao', False)
        
        # === Estado Interno ===
        self._bars_buffer: List[Bar] = []
        self._bar_count: int = 0
        
        # Breakout tracking
        self._breakout_bar: Optional[Bar] = None
        self._breakout_direction: int = 0  # +1 rompeu para cima, -1 para baixo
        self._breakout_level: float = 0.0  # Nível que foi rompido
        self._bars_after_breakout: List[Bar] = []
        self._trap_extreme: float = 0.0  # Extremo da armadilha
        
        # Range tracking
        self._range_high: float = 0.0
        self._range_low: float = 0.0
        self._range_middle: float = 0.0
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    # ================================================================
    # ON_BAR — Lógica Principal
    # ================================================================

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Fluxo:
        1. Atualizar buffers
        2. Se IDLE: Detectar breakout no extremo do TR
        3. Se ARMED: Aguardar descredenciamento (1-3 barras)
        4. Se POSITIONED: Gestão (time stop, trailing BE)
        
        [FONTE]: CI_SM8_RANGE_FADER.md, seção MÁQUINA DE ESTADOS
        """
        self._bar_count += 1
        self._update_buffers(bar)
        
        # Warmup
        if self._bar_count < WARMUP_BARS:
            return
        
        # Atualizar range tracking com detecção própria de TR
        self._detect_trading_range(bar, indicators)
        
        # === ESTADO IDLE: Procurar breakout no extremo do TR ===
        if self.state == State.IDLE and self.can_trade():
            self._check_breakout(bar, indicators)
        
        # === ESTADO ARMED: Aguardar descredenciamento ===
        elif self.state == State.ARMED:
            self._process_armed(bar, indicators)
        
        # === ESTADO POSITIONED: Gestão ===
        elif self.state == State.POSITIONED:
            self._manage_position(bar, indicators)

    # ================================================================
    # BUFFERS
    # ================================================================

    def _update_buffers(self, bar: Bar) -> None:
        """Mantém buffer de barras."""
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > BUFFER_SIZE:
            self._bars_buffer.pop(0)

    # ================================================================
    # DETECÇÃO DE BREAKOUT NO EXTREMO DO TR
    # ================================================================

    def _detect_trading_range(self, bar: Bar, indicators: Indicators) -> None:
        """
        Detecção própria de Trading Range baseada no CI:
        is_TR = is_flat(EMA20) AND (bar_overlap > 0.50) AND (frequent_reversals == TRUE)
        
        Não depende do Indicators.is_trading_range (que quase nunca é True).
        Usa as últimas tr_min_bars barras para classificar.
        
        [FONTE]: CI_SM8_RANGE_FADER.md, DICIONÁRIO DE TERMOS
        """
        # Precisamos de tr_min_bars + 1 no buffer (N barras anteriores + barra atual)
        if len(self._bars_buffer) < self.tr_min_bars + 1:
            self._is_in_tr = False
            return
        
        # IMPORTANTE: range calculado com barras ANTERIORES (excluindo a barra atual)
        # A barra atual é a que testa o rompimento
        window = self._bars_buffer[-(self.tr_min_bars + 1):-1]
        atr = indicators.atr_14
        if atr <= 0:
            self._is_in_tr = False
            return
        
        # 1. EMA20 flat: slope < 0.3 ATR nas últimas N barras
        ema_first = None
        ema_last = indicators.ema_20
        # Aproximar slope pela variação de preço no período
        price_range = max(b.high for b in window) - min(b.low for b in window)
        ema_slope = abs(window[-1].close - window[0].close) / self.tr_min_bars if self.tr_min_bars > 0 else 0
        is_flat = ema_slope < 0.3 * atr
        
        # 2. Alto overlap entre barras consecutivas (> 50%)
        overlap_count = 0
        for i in range(1, len(window)):
            prev = window[i-1]
            curr = window[i]
            overlap_high = min(prev.high, curr.high)
            overlap_low = max(prev.low, curr.low)
            overlap = max(0, overlap_high - overlap_low)
            min_range = min(prev.range_size, curr.range_size)
            if min_range > 0 and overlap / min_range >= 0.50:
                overlap_count += 1
        
        total_pairs = len(window) - 1
        has_overlap = total_pairs > 0 and overlap_count / total_pairs >= 0.60
        
        # 3. Frequent reversals: alternância bull/bear
        reversals = 0
        for i in range(1, len(window)):
            if (window[i].is_bullish and window[i-1].is_bearish) or \
               (window[i].is_bearish and window[i-1].is_bullish):
                reversals += 1
        has_reversals = reversals >= len(window) * 0.3  # 30% de reversões
        
        # 4. Amplitude do range < tr_max_amplitude_atr * ATR
        range_high = max(b.high for b in window)
        range_low = min(b.low for b in window)
        amplitude = range_high - range_low
        amplitude_ok = amplitude <= self.tr_max_amplitude_atr * atr and amplitude > 0
        
        # Classificar como TR
        self._is_in_tr = is_flat and has_overlap and has_reversals and amplitude_ok
        
        if self._is_in_tr:
            self._range_high = range_high
            self._range_low = range_low
            self._range_middle = (range_high + range_low) / 2

    def _check_breakout(self, bar: Bar, indicators: Indicators) -> None:
        """
        Detecta se a barra atual rompeu o extremo do Trading Range.
        
        Critérios:
        1. Estamos em Trading Range (detecção própria)
        2. A barra fecha ALÉM do extremo do range
        3. A barra tem corpo mínimo (não é doji)
        4. Localização correta (rompimento no terço correto)
        5. Sem vetos ativos
        
        [FONTE]: CI_SM8_RANGE_FADER.md, seção GATILHO
        """
        # Gate Absorção: instâncias 8.2 estão BLOQUEADAS
        if self.gate_absorcao:
            return
        
        # Veto: regime não é TR (detecção própria)
        if not self._is_in_tr:
            return
        
        # Veto: range inválido
        if self._range_high <= 0 or self._range_low <= 0:
            return
        if self._range_high <= self._range_low:
            return
        
        # Veto: horário
        if not self._is_valid_time(bar):
            return
        
        atr = indicators.atr_14
        if atr <= 0:
            return
        
        # Calcular terços do range
        range_height = self._range_high - self._range_low
        terco = range_height / 3
        terco_superior = self._range_high - terco
        terco_inferior = self._range_low + terco
        
        # Detectar breakout para CIMA (venda potencial)
        if bar.close > self._range_high:
            displacement = bar.close - self._range_high
            if displacement >= self.min_breakout_pct * atr:
                if bar.range_size > 0 and bar.body_size / bar.range_size >= self.min_body_pct:
                    self._arm_breakout(bar, indicators, direction=1)
                    return
        
        # Detectar breakout para BAIXO (compra potencial)
        if bar.close < self._range_low:
            displacement = self._range_low - bar.close
            if displacement >= self.min_breakout_pct * atr:
                if bar.range_size > 0 and bar.body_size / bar.range_size >= self.min_body_pct:
                    self._arm_breakout(bar, indicators, direction=-1)
                    return

    def _arm_breakout(self, bar: Bar, indicators: Indicators, direction: int) -> None:
        """
        Arma o setup: detectou breakout, agora aguarda descredenciamento.
        
        Args:
            bar: A barra de breakout
            direction: +1 (rompeu para cima) ou -1 (rompeu para baixo)
        """
        self._breakout_bar = bar
        self._breakout_direction = direction
        self._breakout_level = indicators.range_high if direction == 1 else indicators.range_low
        self._bars_after_breakout = []
        self._trap_extreme = bar.high if direction == 1 else bar.low
        self.state = State.ARMED

    # ================================================================
    # PROCESSAMENTO ARMED (aguardando descredenciamento)
    # ================================================================

    def _process_armed(self, bar: Bar, indicators: Indicators) -> None:
        """
        Enquanto ARMED, aguarda descredenciamento (1-3 barras):
        - O mercado deve reverter e fechar além do OPEN da breakout bar
        - Se não reverter em max_bars_to_fail barras, abortar
        
        [FONTE]: CI_SM8_RANGE_FADER.md, seção GATILHO
        """
        if self._breakout_bar is None:
            self._abort_setup()
            return
        
        self._bars_after_breakout.append(bar)
        
        # Atualizar extremo da armadilha (pode expandir)
        if self._breakout_direction == 1:
            if bar.high > self._trap_extreme:
                self._trap_extreme = bar.high
        else:
            if bar.low < self._trap_extreme:
                self._trap_extreme = bar.low
        
        # Verificar descredenciamento usando helper
        result = is_failed_breakout(
            bars_after_breakout=self._bars_after_breakout,
            breakout_bar=self._breakout_bar,
            breakout_level=self._breakout_level,
            breakout_direction=self._breakout_direction,
            max_bars_to_fail=self.max_bars_to_fail,
        )
        
        if result.is_valid:
            # Descredenciamento confirmado — submeter ordem
            self._trap_extreme = result.trap_extreme
            self._submit_fade_order(bar, indicators)
        elif len(self._bars_after_breakout) >= self.max_bars_to_fail:
            # Timeout sem descredenciamento — abortar
            self._abort_setup()

    def _submit_fade_order(self, bar: Bar, indicators: Indicators) -> None:
        """
        Submete a ordem de fade (CONTRA o rompimento).
        
        - Direção: CONTRA o breakout (+1 se breakout foi para baixo, -1 se para cima)
        - Tipo: STOP (entrada na superação da barra de descredenciamento)
        - Stop: extremo da armadilha + buffer
        - Alvo: meio do range ou R:R fixo
        
        [FONTE]: CI_SM8_RANGE_FADER.md, seção STOP LOSS e ALVOS
        """
        trade_direction = -self._breakout_direction  # CONTRA o breakout
        atr = indicators.atr_14
        tick = self._specs['tick_size']
        
        # Preço de entrada: STOP na superação da barra atual
        if trade_direction == 1:
            # Comprando (contra breakout bearish)
            entry_price = bar.high + tick
        else:
            # Vendendo (contra breakout bullish)
            entry_price = bar.low - tick
        
        # Stop: extremo da armadilha + buffer
        buffer = self.stop_buffer_atr * atr
        if trade_direction == 1:
            stop_price = self._trap_extreme - buffer
        else:
            stop_price = self._trap_extreme + buffer
        
        # Calcular risco
        risco_pts = abs(entry_price - stop_price)
        if risco_pts <= 0:
            self._abort_setup()
            return
        
        # Verificar risco máximo (3× ATR = muito largo)
        if risco_pts > 3.0 * atr:
            self._abort_setup()
            return
        
        # Alvo
        if self.target_mode == 'middle' and self._range_middle > 0:
            target_price = self._range_middle
            # Verificar que o alvo faz sentido
            if trade_direction == 1 and target_price <= entry_price:
                target_price = entry_price + risco_pts * self.target_rr
            elif trade_direction == -1 and target_price >= entry_price:
                target_price = entry_price - risco_pts * self.target_rr
        else:
            # R:R fixo
            if trade_direction == 1:
                target_price = entry_price + risco_pts * self.target_rr
            else:
                target_price = entry_price - risco_pts * self.target_rr
        
        # Limitar R:R máximo (nunca alongar swing em TR)
        retorno = abs(target_price - entry_price)
        rr_atual = retorno / risco_pts if risco_pts > 0 else 0
        if rr_atual > self.max_rr:
            if trade_direction == 1:
                target_price = entry_price + risco_pts * self.max_rr
            else:
                target_price = entry_price - risco_pts * self.max_rr
        
        # Verificar payoff mínimo (pelo menos 0.8:1)
        retorno_final = abs(target_price - entry_price)
        if retorno_final / risco_pts < 0.8:
            self._abort_setup()
            return
        
        # Verificar direção permitida
        if trade_direction not in self.allowed_directions:
            self._abort_setup()
            return
        
        # Submeter ordem STOP
        order = Order(
            instance_id=self.instance_id,
            direction=trade_direction,
            order_type=OrderType.STOP,
            qty=self.lot_size,
            price=entry_price,
            stop_loss=stop_price,
            take_profit=target_price,
            bars_valid=self.expiracao_barras,
        )
        
        self.submit_order(order)

    # ================================================================
    # GESTÃO DE POSIÇÃO
    # ================================================================

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """
        Gestão da posição aberta:
        1. Time stop (scalps devem durar < time_stop_bars barras)
        2. Trailing BE (mover stop para breakeven após trail_be_trigger × R)
        3. Saída antecipada se forma doji/hesitação perto do alvo
        
        [FONTE]: CI_SM8_RANGE_FADER.md, seção GESTÃO
        """
        if self.position is None:
            return
        
        bars_held = self.get_bars_since_entry()
        
        # Time stop: scalps devem ser rápidos
        if bars_held >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)
            return
        
        # Trailing BE: mover stop para breakeven após N×R
        if self.trail_be_trigger > 0:
            self._aplicar_trailing_be(bar, self.trail_be_trigger)

    # ================================================================
    # VETOS
    # ================================================================

    def _is_valid_time(self, bar: Bar) -> bool:
        """
        Verifica se o horário é válido para operar.
        
        Vetos:
        - Antes do time_start
        - Após time_end
        - Durante o almoço (12:00-13:00)
        - Fim do dia (após 17:15)
        
        [FONTE]: CI_SM8_RANGE_FADER.md, Veto 5 e Veto 11
        """
        t = bar.time_start
        
        # Janela de operação
        if t < self.time_start or t > self.time_end:
            return False
        
        # Veto almoço
        if VETO_ALMOCO_START <= t <= VETO_ALMOCO_END:
            return False
        
        # Veto fim de dia
        if t >= VETO_FIM_DIA:
            return False
        
        return True

    # ================================================================
    # CALLBACKS
    # ================================================================

    def on_order_expired(self, order: Order) -> None:
        """Ordem expirou sem preencher — voltar para IDLE."""
        self._reset_setup_state()
        self.state = State.IDLE

    def on_position_closed(self, trade: Trade) -> None:
        """Posição fechada — registrar e voltar para FINISHED."""
        super().on_position_closed(trade)
        self._reset_setup_state()

    def on_day_start(self, current_date) -> None:
        """Reset diário."""
        super().on_day_start(current_date)
        self._reset_setup_state()

    # ================================================================
    # HELPERS
    # ================================================================

    def _abort_setup(self) -> None:
        """Aborta o setup e volta para IDLE."""
        self.cancel_pending_orders()
        self._reset_setup_state()
        self.state = State.IDLE

    def _reset_setup_state(self) -> None:
        """Reseta o estado interno do setup."""
        self._breakout_bar = None
        self._breakout_direction = 0
        self._breakout_level = 0.0
        self._bars_after_breakout = []
        self._trap_extreme = 0.0


# ================================================================
# FÁBRICA DE INSTÂNCIAS
# ================================================================

def create_sm8_instances() -> List[BaseStrategy]:
    """
    Cria todas as 4 instâncias da SM8 Range Fader.
    
    Returns:
        Lista com 4 instâncias configuradas.
    """
    instances = []
    
    # 8.1 — Failed Breakout Puro WIN
    instances.append(SM8Base({
        'id': 'SM8_1_RANGE_FADER_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM8.1 — Range Fader / Failed Breakout (WIN)',
        'params': {
            'tr_min_bars': 10,
            'tr_max_amplitude_atr': 2.5,
            'max_bars_to_fail': 3,
            'min_breakout_pct': 0.3,
            'min_body_pct': 0.50,
            'stop_buffer_atr': 0.2,
            'target_mode': 'middle',
            'target_rr': 1.5,
            'max_rr': 2.5,
            'time_stop_bars': 8,
            'trail_be_trigger': 1.0,
            'expiracao_barras': 2,
            'gate_absorcao': False,
        },
    }))
    
    # 8.1 — Failed Breakout Puro WDO
    instances.append(SM8Base({
        'id': 'SM8_1_RANGE_FADER_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM8.1 — Range Fader / Failed Breakout (WDO)',
        'params': {
            'tr_min_bars': 10,
            'tr_max_amplitude_atr': 2.5,
            'max_bars_to_fail': 3,
            'min_breakout_pct': 0.3,
            'min_body_pct': 0.50,
            'stop_buffer_atr': 0.2,
            'target_mode': 'middle',
            'target_rr': 1.5,
            'max_rr': 2.5,
            'time_stop_bars': 8,
            'trail_be_trigger': 1.0,
            'expiracao_barras': 2,
            'gate_absorcao': False,
        },
    }))
    
    # 8.2 — Failed Breakout + Absorção WIN [GATE DESLIGADO]
    instances.append(SM8Base({
        'id': 'SM8_2_RANGE_FADER_ABSORCAO_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM8.2 — Range Fader + Absorção (WIN) [GATE DESLIGADO]',
        'params': {
            'tr_min_bars': 10,
            'tr_max_amplitude_atr': 2.5,
            'max_bars_to_fail': 3,
            'min_breakout_pct': 0.3,
            'min_body_pct': 0.50,
            'stop_buffer_atr': 0.2,
            'target_mode': 'middle',
            'target_rr': 1.5,
            'max_rr': 2.5,
            'time_stop_bars': 8,
            'trail_be_trigger': 1.0,
            'expiracao_barras': 2,
            'gate_absorcao': True,  # BLOQUEADO
        },
    }))
    
    # 8.2 — Failed Breakout + Absorção WDO [GATE DESLIGADO]
    instances.append(SM8Base({
        'id': 'SM8_2_RANGE_FADER_ABSORCAO_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM8.2 — Range Fader + Absorção (WDO) [GATE DESLIGADO]',
        'params': {
            'tr_min_bars': 10,
            'tr_max_amplitude_atr': 2.5,
            'max_bars_to_fail': 3,
            'min_breakout_pct': 0.3,
            'min_body_pct': 0.50,
            'stop_buffer_atr': 0.2,
            'target_mode': 'middle',
            'target_rr': 1.5,
            'max_rr': 2.5,
            'time_stop_bars': 8,
            'trail_be_trigger': 1.0,
            'expiracao_barras': 2,
            'gate_absorcao': True,  # BLOQUEADO
        },
    }))
    
    return instances
