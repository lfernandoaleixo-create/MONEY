"""
SM9 — Breakout Mode / Compressão (4 instâncias)
=================================================
Bloco 2 (Al Brooks / Felippe Aranha) — Setup-Mãe 9
Instâncias: 9.1 WIN, 9.2 WDO, 9.3 WIN [GATE], 9.4 WDO [GATE]

CONCEITO CENTRAL:
- Operar rompimentos de zonas de compressão (ii, TTR, triângulo, opening range)
- Modo bilateral: OCO (compra acima + venda abaixo da compressão)
- Stop: extremo oposto da compressão (estrutural) ou barra de ignição (apertado)
- Alvo: measured move (1x-2x altura da compressão)
- Tempo máximo: 3-5 barras (expansão deve ser rápida)

LÓGICA:
1. Detectar zona de compressão (barras com range apertado e alto overlap)
2. Calcular extremos da compressão (high/low)
3. Armar OCO: buy stop acima + sell stop abaixo
4. Quando uma perna preenche, a outra cancela automaticamente (engine OCO)
5. Stop no extremo oposto da compressão
6. Alvo = measured move (1x altura da compressão)

[FONTE]: CI_SM9_BREAKOUT_MODE.md — Todas as regras rastreáveis.
"""

import sys
import uuid
from typing import Optional, List
from datetime import time as dtime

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

BUFFER_SIZE = 30            # Barras no buffer de histórico
DEFAULT_TIME_STOP = 5       # Barras máximas posicionado (expansão rápida)
WARMUP_BARS = 20            # Barras de warmup para indicadores

# Tamanho mínimo da compressão (filtro de ruído)
WIN_MIN_COMPRESSION_PTS = 150   # Pontos mínimos de amplitude (WIN)
WDO_MIN_COMPRESSION_PTS = 6.0  # Pontos mínimos de amplitude (WDO)

# Horários vetados
VETO_ALMOCO_START = dtime(12, 0)
VETO_ALMOCO_END = dtime(13, 0)
VETO_FIM_DIA = dtime(17, 15)


# ============================================================
# CLASSE BASE SM9
# ============================================================

class SM9Base(BaseStrategy):
    """
    SM9 Breakout Mode — Classe base para todas as instâncias.
    
    Máquina de Estados:
    IDLE → (detecta compressão válida) → ARMED (OCO armado)
    ARMED → (uma perna preenche, outra cancela) → POSITIONED
    ARMED → (expiração sem fill) → IDLE
    POSITIONED → (stop/alvo/time_stop) → FINISHED
    
    [FONTE]: CI_SM9_BREAKOUT_MODE.md
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros Calibráveis ===
        params = self.parameters
        
        # Detecção de Compressão
        self.compression_min_bars = params.get('compression_min_bars', 5)
        self.compression_max_bars = params.get('compression_max_bars', 20)
        self.compression_max_range_atr = params.get('compression_max_range_atr', 1.5)  # Amplitude max em ATRs
        self.compression_min_overlap = params.get('compression_min_overlap', 0.60)  # Overlap mínimo entre barras
        
        # Entrada
        self.entry_mode = params.get('entry_mode', 'bilateral_oco')  # 'bilateral_oco' ou 'direcional'
        self.entry_buffer_ticks = params.get('entry_buffer_ticks', 1)  # Ticks além do extremo
        self.expiracao_barras = params.get('expiracao_barras', 5)  # Validade das ordens OCO
        
        # Stop
        self.stop_mode = params.get('stop_mode', 'estrutural')  # 'estrutural' ou 'apertado'
        self.stop_buffer_atr = params.get('stop_buffer_atr', 0.1)  # Buffer além do extremo oposto
        
        # Alvo
        self.target_mode = params.get('target_mode', 'measured_move')  # 'measured_move' ou 'rr'
        self.target_mm_mult = params.get('target_mm_mult', 1.0)  # Multiplicador do measured move
        self.target_rr = params.get('target_rr', 2.0)  # R:R fixo (se target_mode == 'rr')
        
        # Gestão
        self.time_stop_bars = params.get('time_stop_bars', DEFAULT_TIME_STOP)
        self.trail_be_trigger = params.get('trail_be_trigger', 1.0)  # BE após N×R
        
        # Filtro de Horário
        self.time_start = params.get('time_start', dtime(9, 15))
        self.time_end = params.get('time_end', dtime(17, 0))
        
        # Gate Macro (instâncias 9.3/9.4 — DESLIGADO até implementação)
        self.gate_macro = params.get('gate_macro', False)
        
        # === Estado Interno ===
        self._bars_buffer: List[Bar] = []
        self._bar_count: int = 0
        
        # Compressão tracking
        self._compression_detected: bool = False
        self._compression_high: float = 0.0
        self._compression_low: float = 0.0
        self._compression_height: float = 0.0
        self._compression_bars_count: int = 0
        self._compression_start_bar: int = 0
        
        # OCO tracking
        self._oco_id: str = ""
        self._oco_submitted: bool = False
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)
        self._min_compression_pts = WIN_MIN_COMPRESSION_PTS if self.asset == Asset.WIN else WDO_MIN_COMPRESSION_PTS

    # ================================================================
    # ON_BAR — Lógica Principal
    # ================================================================

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Fluxo:
        1. Atualizar buffers
        2. Se IDLE: Detectar compressão e armar OCO
        3. Se ARMED: Engine gerencia OCO (auto-cancel da perna oposta)
        4. Se POSITIONED: Gestão (time stop, trailing BE)
        
        [FONTE]: CI_SM9_BREAKOUT_MODE.md, seção MÁQUINA DE ESTADOS
        """
        self._bar_count += 1
        self._update_buffers(bar)
        
        # Warmup
        if self._bar_count < WARMUP_BARS:
            return
        
        # === ESTADO IDLE: Procurar compressão ===
        if self.state == State.IDLE and self.can_trade():
            self._check_compression(bar, indicators)
        
        # === ESTADO ARMED: Engine gerencia OCO ===
        elif self.state == State.ARMED:
            pass  # Engine gerencia expiração e OCO cancel
        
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
    # DETECÇÃO DE COMPRESSÃO
    # ================================================================

    def _check_compression(self, bar: Bar, indicators: Indicators) -> None:
        """
        Detecta zona de compressão válida para armar OCO.
        
        Critérios:
        1. Últimas N barras têm range apertado (amplitude < compression_max_range_atr × ATR)
        2. Alto overlap entre barras consecutivas (> compression_min_overlap)
        3. Amplitude mínima (não é micro consolidação inútil)
        4. Sem vetos ativos
        
        [FONTE]: CI_SM9_BREAKOUT_MODE.md, seção CLASSIFICADOR
        """
        # Gate Macro: instâncias 9.3/9.4 estão BLOQUEADAS
        if self.gate_macro:
            return
        
        # Veto: horário
        if not self._is_valid_time(bar):
            return
        
        # Veto: regime inválido
        if len(self._bars_buffer) >= 10:
            regime = classify_regime(bars=self._bars_buffer, indicators=indicators)
            if regime.regime == MarketRegime.INVALID:
                return
        
        atr = indicators.atr_14
        if atr <= 0:
            return
        
        # Tentar detectar compressão com diferentes janelas
        best_compression = None
        
        for window_size in range(self.compression_min_bars, min(self.compression_max_bars + 1, len(self._bars_buffer))):
            # IMPORTANTE: excluir barra atual da compressão (ela é a barra de breakout potencial)
            window = self._bars_buffer[-(window_size + 1):-1]
            
            # Calcular amplitude da janela
            window_high = max(b.high for b in window)
            window_low = min(b.low for b in window)
            amplitude = window_high - window_low
            
            # Critério 1: Amplitude apertada
            if amplitude >= self.compression_max_range_atr * atr:
                continue
            
            # Critério 2: Amplitude mínima (não é micro consolidação)
            if amplitude < self._min_compression_pts:
                continue
            
            # Critério 3: Alto overlap entre barras consecutivas
            overlap_count = 0
            for i in range(1, len(window)):
                prev = window[i-1]
                curr = window[i]
                overlap_high = min(prev.high, curr.high)
                overlap_low = max(prev.low, curr.low)
                overlap = max(0, overlap_high - overlap_low)
                min_range = min(prev.range_size, curr.range_size)
                if min_range > 0 and overlap / min_range >= self.compression_min_overlap:
                    overlap_count += 1
            
            total_pairs = len(window) - 1
            if total_pairs > 0 and overlap_count / total_pairs >= 0.70:
                # Compressão válida encontrada — guardar a maior (mais barras = mais confiável)
                best_compression = {
                    'high': window_high,
                    'low': window_low,
                    'height': amplitude,
                    'bars': window_size,
                }
        
        if best_compression is None:
            return
        
        # Veto: meio de TR maior (sem espaço para expansão)
        if indicators.is_trading_range:
            range_height = indicators.range_high - indicators.range_low
            if range_height > 0:
                compression_center = (best_compression['high'] + best_compression['low']) / 2
                # Se a compressão está no terço do meio do TR maior, vetar
                tr_third = range_height / 3
                if (indicators.range_low + tr_third) < compression_center < (indicators.range_high - tr_third):
                    return
        
        # Compressão válida — armar OCO
        self._compression_detected = True
        self._compression_high = best_compression['high']
        self._compression_low = best_compression['low']
        self._compression_height = best_compression['height']
        self._compression_bars_count = best_compression['bars']
        
        self._submit_oco(bar, indicators)

    # ================================================================
    # SUBMISSÃO OCO
    # ================================================================

    def _submit_oco(self, bar: Bar, indicators: Indicators) -> None:
        """
        Submete par de ordens OCO (buy stop acima + sell stop abaixo).
        
        [FONTE]: CI_SM9_BREAKOUT_MODE.md, seção GATILHO (Modo Bilateral OCO)
        """
        tick = self._specs['tick_size']
        atr = indicators.atr_14
        
        # Preços de entrada
        buy_price = self._compression_high + tick * self.entry_buffer_ticks
        sell_price = self._compression_low - tick * self.entry_buffer_ticks
        
        # Stop (estrutural = extremo oposto da compressão)
        buffer = self.stop_buffer_atr * atr
        
        if self.stop_mode == 'estrutural':
            buy_stop = self._compression_low - buffer
            sell_stop = self._compression_high + buffer
        else:
            # Apertado: stop no meio da compressão (mais arriscado, mais reward)
            mid = (self._compression_high + self._compression_low) / 2
            buy_stop = mid - buffer
            sell_stop = mid + buffer
        
        # Alvos
        if self.target_mode == 'measured_move':
            mm = self._compression_height * self.target_mm_mult
            buy_target = buy_price + mm
            sell_target = sell_price - mm
        else:
            # R:R fixo
            buy_risk = buy_price - buy_stop
            sell_risk = sell_stop - sell_price
            buy_target = buy_price + buy_risk * self.target_rr
            sell_target = sell_price - sell_risk * self.target_rr
        
        # Verificar payoff mínimo (pelo menos 0.8:1)
        buy_risk = buy_price - buy_stop
        sell_risk = sell_stop - sell_price
        buy_reward = buy_target - buy_price
        sell_reward = sell_price - sell_target
        
        if buy_risk <= 0 or sell_risk <= 0:
            return
        if buy_reward / buy_risk < 0.8 or sell_reward / sell_risk < 0.8:
            return
        
        # Verificar direções permitidas
        can_buy = 1 in self.allowed_directions
        can_sell = -1 in self.allowed_directions
        
        if not can_buy and not can_sell:
            return
        
        # Gerar OCO ID único
        self._oco_id = f"OCO_SM9_{str(uuid.uuid4())[:6]}"
        
        # Submeter ordens OCO
        if self.entry_mode == 'bilateral_oco':
            if can_buy:
                buy_order = Order(
                    instance_id=self.instance_id,
                    direction=1,
                    order_type=OrderType.STOP,
                    qty=self.lot_size,
                    price=buy_price,
                    stop_loss=buy_stop,
                    take_profit=buy_target,
                    bars_valid=self.expiracao_barras,
                    oco_link_id=self._oco_id,
                )
                self.submit_order(buy_order)
            
            if can_sell:
                sell_order = Order(
                    instance_id=self.instance_id,
                    direction=-1,
                    order_type=OrderType.STOP,
                    qty=self.lot_size,
                    price=sell_price,
                    stop_loss=sell_stop,
                    take_profit=sell_target,
                    bars_valid=self.expiracao_barras,
                    oco_link_id=self._oco_id,
                )
                self.submit_order(sell_order)
        
        self._oco_submitted = True
        self.state = State.ARMED

    # ================================================================
    # GESTÃO DE POSIÇÃO
    # ================================================================

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """
        Gestão da posição aberta:
        1. Time stop (expansão deve ser rápida)
        2. Trailing BE (mover stop para breakeven após trail_be_trigger × R)
        
        [FONTE]: CI_SM9_BREAKOUT_MODE.md, seção GESTÃO
        """
        if self.position is None:
            return
        
        bars_held = self.get_bars_since_entry()
        
        # Time stop: expansão deve ser rápida
        if bars_held >= self.time_stop_bars:
            self.close_position(reason=ExitReason.TIME_STOP)
            return
        
        # Trailing BE
        if self.trail_be_trigger > 0:
            self._aplicar_trailing_be(bar, self.trail_be_trigger)

    # ================================================================
    # VETOS
    # ================================================================

    def _is_valid_time(self, bar: Bar) -> bool:
        """
        Verifica se o horário é válido para operar.
        
        [FONTE]: CI_SM9_BREAKOUT_MODE.md (implícito — mesmas regras gerais)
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

    def _reset_setup_state(self) -> None:
        """Reseta o estado interno do setup."""
        self._compression_detected = False
        self._compression_high = 0.0
        self._compression_low = 0.0
        self._compression_height = 0.0
        self._compression_bars_count = 0
        self._oco_id = ""
        self._oco_submitted = False


# ================================================================
# FÁBRICA DE INSTÂNCIAS
# ================================================================

def create_sm9_instances() -> List[BaseStrategy]:
    """
    Cria todas as 4 instâncias da SM9 Breakout Mode.
    
    Returns:
        Lista com 4 instâncias configuradas.
    """
    instances = []
    
    # 9.1 — Breakout Mode Bilateral WIN
    instances.append(SM9Base({
        'id': 'SM9_1_BREAKOUT_MODE_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM9.1 — Breakout Mode Bilateral (WIN)',
        'params': {
            'compression_min_bars': 5,
            'compression_max_bars': 20,
            'compression_max_range_atr': 1.0,
            'compression_min_overlap': 0.60,
            'entry_mode': 'bilateral_oco',
            'entry_buffer_ticks': 1,
            'expiracao_barras': 5,
            'stop_mode': 'estrutural',
            'stop_buffer_atr': 0.1,
            'target_mode': 'measured_move',
            'target_mm_mult': 1.0,
            'target_rr': 2.0,
            'time_stop_bars': 5,
            'trail_be_trigger': 1.0,
            'gate_macro': False,
        },
    }))
    
    # 9.2 — Breakout Mode Bilateral WDO
    instances.append(SM9Base({
        'id': 'SM9_2_BREAKOUT_MODE_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM9.2 — Breakout Mode Bilateral (WDO)',
        'params': {
            'compression_min_bars': 5,
            'compression_max_bars': 20,
            'compression_max_range_atr': 1.0,
            'compression_min_overlap': 0.60,
            'entry_mode': 'bilateral_oco',
            'entry_buffer_ticks': 1,
            'expiracao_barras': 5,
            'stop_mode': 'estrutural',
            'stop_buffer_atr': 0.1,
            'target_mode': 'measured_move',
            'target_mm_mult': 1.0,
            'target_rr': 2.0,
            'time_stop_bars': 5,
            'trail_be_trigger': 1.0,
            'gate_macro': False,
        },
    }))
    
    # 9.3 — Breakout Mode Direcional Macro WIN [GATE DESLIGADO]
    instances.append(SM9Base({
        'id': 'SM9_3_BREAKOUT_DIRECIONAL_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM9.3 — Breakout Mode Direcional Macro (WIN) [GATE DESLIGADO]',
        'params': {
            'compression_min_bars': 5,
            'compression_max_bars': 20,
            'compression_max_range_atr': 1.0,
            'compression_min_overlap': 0.60,
            'entry_mode': 'bilateral_oco',
            'entry_buffer_ticks': 1,
            'expiracao_barras': 5,
            'stop_mode': 'estrutural',
            'stop_buffer_atr': 0.1,
            'target_mode': 'measured_move',
            'target_mm_mult': 1.0,
            'target_rr': 2.0,
            'time_stop_bars': 5,
            'trail_be_trigger': 1.0,
            'gate_macro': True,  # BLOQUEADO
        },
    }))
    
    # 9.4 — Breakout Mode Direcional Macro WDO [GATE DESLIGADO]
    instances.append(SM9Base({
        'id': 'SM9_4_BREAKOUT_DIRECIONAL_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM9.4 — Breakout Mode Direcional Macro (WDO) [GATE DESLIGADO]',
        'params': {
            'compression_min_bars': 5,
            'compression_max_bars': 20,
            'compression_max_range_atr': 1.0,
            'compression_min_overlap': 0.60,
            'entry_mode': 'bilateral_oco',
            'entry_buffer_ticks': 1,
            'expiracao_barras': 5,
            'stop_mode': 'estrutural',
            'stop_buffer_atr': 0.1,
            'target_mode': 'measured_move',
            'target_mm_mult': 1.0,
            'target_rr': 2.0,
            'time_stop_bars': 5,
            'trail_be_trigger': 1.0,
            'gate_macro': True,  # BLOQUEADO
        },
    }))
    
    return instances
