"""
SM7 — Momentum / Breakout Trader (Reescrita Profissional)
==========================================================
Bloco 2 (Al Brooks / Felippe Aranha) — Setup-Mãe 7
Instâncias: 7.1 a 7.6

CONCEITO CENTRAL:
- Operar breakouts de COMPRESSÃO (range apertado → explosão direcional)
- O edge vem da COMPRESSÃO PRÉVIA: quanto mais apertado o range antes do breakout,
  maior a probabilidade de follow-through
- Barra de ignição: corpo grande, pavio contra pequeno, rompe nível claro
- Entrada: a mercado no fechamento da barra de ignição OU stop acima dela

DIFERENÇA DA VERSÃO ANTERIOR:
- Filtro de consolidação prévia OBRIGATÓRIO (sem ele, breakout é aleatório)
- Breakout score simplificado (3 critérios objetivos ao invés de 8)
- Stop baseado em ATR (não em range da barra)
- Regime classifier como gate (evita entrar em tendência já estabelecida)

[FONTE]: CI_SM7_MOMENTUM_BREAKOUT.md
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


# ============================================================
# CLASSE BASE SM7
# ============================================================

class SM7Base(BaseStrategy):
    """
    SM7 Momentum Breakout — Classe base para todas as instâncias.
    
    Máquina de Estados:
    IDLE → (consolidação detectada + barra de ignição) → ARMED/POSITIONED → FINISHED
    
    O conceito chave é:
    1. Detectar COMPRESSÃO (range apertado por N barras)
    2. Esperar BARRA DE IGNIÇÃO (rompe a compressão com força)
    3. Entrar a mercado ou via stop
    4. Stop abaixo do spike, alvo em measured move
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros Calibráveis ===
        params = self.parameters
        
        # Consolidação Prévia
        self.min_consolidation_bars = params.get('min_consolidation_bars', 8)   # Barras mínimas de compressão
        self.max_consolidation_atr = params.get('max_consolidation_atr', 1.5)  # Amplitude máxima em ATRs para ser "apertado"
        self.min_overlap_pct = params.get('min_overlap_pct', 0.50)             # Overlap mínimo entre barras consecutivas
        
        # Barra de Ignição
        self.min_body_ratio = params.get('min_body_ratio', 0.60)      # Corpo mínimo (% do range)
        self.max_tail_contra = params.get('max_tail_contra', 0.20)    # Pavio contra máximo (% do range)
        self.min_range_atr = params.get('min_range_atr', 0.8)        # Range mínimo em ATRs (barra significativa)
        self.must_break_range = params.get('must_break_range', True)  # Deve romper o range de consolidação
        
        # Entrada
        self.entry_mode = params.get('entry_mode', 'market')  # 'market' ou 'stop'
        
        # Stop e Alvo
        self.stop_atr_mult = params.get('stop_atr_mult', 1.0)     # Stop em múltiplos de ATR
        self.target_rr = params.get('target_rr', 2.0)              # Target em múltiplos do risco
        self.use_measured_move = params.get('use_measured_move', True)  # Usar measured move
        
        # Gestão
        self.trail_trigger_mult = params.get('trail_trigger_mult', 1.0)  # Trigger para breakeven
        
        # Vetos
        self.rubber_band_mult = params.get('rubber_band_mult', 2.5)  # Distância máxima da EMA20 em ATRs
        self.veto_climax = params.get('veto_climax', True)           # Vetar se barra é clímax
        
        # === Estado Interno ===
        self._bars_buffer: List[Bar] = []
        self._consolidation_detected: bool = False
        self._consolidation_high: float = 0.0
        self._consolidation_low: float = 0.0
        self._consolidation_bars_count: int = 0
        
        # Specs
        self._specs = ContractSpecs.get_specs(self.asset)

    # ================================================================
    # ON_BAR — Lógica Principal
    # ================================================================

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Fluxo:
        1. Atualizar buffers
        2. Detectar consolidação (range apertado)
        3. Se consolidação ativa: verificar barra de ignição
        4. Se barra de ignição: entrar (market ou stop)
        5. Se posicionado: gestão (trailing BE)
        """
        self._update_buffers(bar)
        self._detect_consolidation(bar, indicators)
        
        # === IDLE: Procurar breakout ===
        if self.state == State.IDLE and self.can_trade():
            if self._consolidation_detected:
                if self._is_ignition_bar(bar, indicators):
                    direction = self._get_breakout_direction(bar)
                    if direction != 0 and direction in self.allowed_directions:
                        if not self._check_vetos(bar, indicators, direction):
                            self._enter_trade(bar, indicators, direction)
        
        # === ARMED: Ordem STOP pendente ===
        elif self.state == State.ARMED:
            pass  # Engine gerencia
        
        # === POSITIONED: Gestão ===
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
    # DETECÇÃO DE CONSOLIDAÇÃO
    # ================================================================

    def _detect_consolidation(self, bar: Bar, indicators: Indicators) -> None:
        """
        Detecta se o mercado está em consolidação (range apertado).
        
        IMPORTANTE: A consolidação é calculada EXCLUINDO a barra atual.
        A barra atual é a candidata a "barra de ignição" que ROMPE a consolidação.
        
        Critérios:
        1. Amplitude das últimas N barras (antes da atual) <= max_consolidation_atr * ATR
        2. Alto overlap entre barras consecutivas (barras se sobrepõem)
        3. Pelo menos min_consolidation_bars de compressão
        """
        atr = indicators.atr_14
        # Precisamos de pelo menos min_consolidation_bars + 1 no buffer
        # (min_consolidation_bars para a consolidação + 1 que é a barra atual)
        if atr <= 0 or len(self._bars_buffer) < self.min_consolidation_bars + 1:
            self._consolidation_detected = False
            return
        
        # EXCLUIR a barra atual — ela é a candidata a breakout
        history = self._bars_buffer[:-1]
        
        # Encontrar a janela de consolidação mais recente
        best_window = 0
        best_high = 0
        best_low = 0
        
        for window_size in range(self.min_consolidation_bars, min(30, len(history)) + 1):
            window = history[-window_size:]
            w_high = max(b.high for b in window)
            w_low = min(b.low for b in window)
            amplitude = w_high - w_low
            
            # Verificar se amplitude é apertada
            if amplitude > self.max_consolidation_atr * atr:
                break  # Janela ficou grande demais
            
            # Verificar overlap entre barras consecutivas
            overlap_count = 0
            for i in range(1, len(window)):
                prev_bar = window[i-1]
                curr_bar = window[i]
                overlap = min(prev_bar.high, curr_bar.high) - max(prev_bar.low, curr_bar.low)
                if overlap > 0:
                    max_range = max(prev_bar.range_size, curr_bar.range_size)
                    if max_range > 0 and overlap / max_range >= self.min_overlap_pct:
                        overlap_count += 1
            
            overlap_ratio = overlap_count / (len(window) - 1) if len(window) > 1 else 0
            
            if overlap_ratio >= 0.60:  # 60% das barras se sobrepõem
                best_window = window_size
                best_high = w_high
                best_low = w_low
        
        if best_window >= self.min_consolidation_bars:
            self._consolidation_detected = True
            self._consolidation_high = best_high
            self._consolidation_low = best_low
            self._consolidation_bars_count = best_window
        else:
            self._consolidation_detected = False

    # ================================================================
    # BARRA DE IGNIÇÃO
    # ================================================================

    def _is_ignition_bar(self, bar: Bar, indicators: Indicators) -> bool:
        """
        Barra de ignição (breakout bar):
        1. Corpo >= min_body_ratio do range
        2. Pavio contra <= max_tail_contra do range
        3. Range >= min_range_atr * ATR (barra significativa)
        4. Rompe o range de consolidação (se exigido)
        """
        atr = indicators.atr_14
        
        if bar.range_size <= 0 or atr <= 0:
            return False
        
        # Corpo mínimo
        body_ratio = bar.body_size / bar.range_size
        if body_ratio < self.min_body_ratio:
            return False
        
        # Pavio contra
        if bar.is_bullish:
            tail_contra = bar.lower_wick / bar.range_size
        else:
            tail_contra = bar.upper_wick / bar.range_size
        
        if tail_contra > self.max_tail_contra:
            return False
        
        # Range mínimo (barra significativa)
        if bar.range_size < self.min_range_atr * atr:
            return False
        
        # Deve romper o range de consolidação
        if self.must_break_range:
            if bar.is_bullish and bar.close <= self._consolidation_high:
                return False
            if bar.is_bearish and bar.close >= self._consolidation_low:
                return False
        
        return True

    def _get_breakout_direction(self, bar: Bar) -> int:
        """Determina a direção do breakout baseado na barra."""
        if bar.is_bullish and bar.close > self._consolidation_high:
            return 1
        elif bar.is_bearish and bar.close < self._consolidation_low:
            return -1
        return 0

    # ================================================================
    # VETOS
    # ================================================================

    def _check_vetos(self, bar: Bar, indicators: Indicators, direction: int) -> bool:
        """
        Vetos que impedem a entrada. Retorna True se algum veto está ativo.
        """
        atr = indicators.atr_14
        ema20 = indicators.ema_20
        
        if atr <= 0:
            return True
        
        # Veto 1: Rubber band (preço muito longe da EMA20)
        if ema20 > 0:
            distance = abs(bar.close - ema20)
            if distance > self.rubber_band_mult * atr:
                return True
        
        # Veto 2: Clímax (barra é a maior das últimas 20)
        if self.veto_climax and len(self._bars_buffer) >= 20:
            max_range_20 = max(b.range_size for b in self._bars_buffer[-20:])
            if bar.range_size >= max_range_20 * 0.98:
                # Só veta se já houve tendência longa antes (clímax de exaustão)
                # Se é breakout de consolidação, a barra grande é ESPERADA
                trend_bars_before = 0
                for b in self._bars_buffer[-20:-1]:
                    if direction == 1 and b.is_bullish:
                        trend_bars_before += 1
                    elif direction == -1 and b.is_bearish:
                        trend_bars_before += 1
                
                if trend_bars_before >= 10:  # Já estava em tendência → clímax
                    return True
        
        # Veto 3: Horário proibido
        from datetime import time as dtime
        if dtime(12, 0) <= bar.time_start <= dtime(13, 30):
            return True
        if bar.time_start >= dtime(17, 0):
            return True
        
        # Veto 4: Regime inválido
        if len(self._bars_buffer) >= 20:
            regime = classify_regime(self._bars_buffer[-20:], indicators)
            if regime.regime == MarketRegime.INVALID:
                return True
        
        return False

    # ================================================================
    # ENTRADA
    # ================================================================

    def _enter_trade(self, bar: Bar, indicators: Indicators, direction: int) -> None:
        """Entra no trade via market ou stop."""
        tick = self._specs['tick_size']
        atr = indicators.atr_14
        
        # Stop baseado em ATR
        stop_distance = atr * self.stop_atr_mult
        
        # Clamp
        min_stop = atr * 0.5
        max_stop = atr * 3.0
        stop_distance = max(min_stop, min(stop_distance, max_stop))
        
        # Stop emergência
        max_emergency = STOP_EMERGENCIA_WIN if self.asset == Asset.WIN else STOP_EMERGENCIA_WDO
        stop_distance = min(stop_distance, max_emergency)
        
        # Arredondar
        stop_distance = round(stop_distance / tick) * tick
        
        if stop_distance <= 0:
            return
        
        # Alvo
        if self.use_measured_move:
            # Measured move: tamanho da consolidação projetado
            consolidation_size = self._consolidation_high - self._consolidation_low
            target_distance = max(consolidation_size, stop_distance * self.target_rr)
        else:
            target_distance = stop_distance * self.target_rr
        
        target_distance = round(target_distance / tick) * tick
        
        # Verificar R:R mínimo (1.0:1)
        if target_distance < stop_distance * 1.0:
            return
        
        if self.entry_mode == 'market':
            # Entrada a mercado no fechamento da barra de ignição
            entry_price = bar.close
            
            if direction == 1:
                stop_price = entry_price - stop_distance
                target_price = entry_price + target_distance
            else:
                stop_price = entry_price + stop_distance
                target_price = entry_price - target_distance
            
            order = Order(
                instance_id=self.instance_id,
                direction=direction,
                order_type=OrderType.MARKET,
                qty=self.lot_size,
                price=0.0,
                stop_loss=stop_price,
                take_profit=target_price,
                bars_valid=0,
            )
        else:
            # Entrada via STOP (acima da barra de ignição)
            if direction == 1:
                entry_price = bar.high + tick
                stop_price = entry_price - stop_distance
                target_price = entry_price + target_distance
            else:
                entry_price = bar.low - tick
                stop_price = entry_price + stop_distance
                target_price = entry_price - target_distance
            
            order = Order(
                instance_id=self.instance_id,
                direction=direction,
                order_type=OrderType.STOP,
                qty=self.lot_size,
                price=entry_price,
                stop_loss=stop_price,
                take_profit=target_price,
                bars_valid=2,
            )
        
        self.submit_order(order)
        
        # Reset consolidação
        self._consolidation_detected = False

    # ================================================================
    # GESTÃO
    # ================================================================

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """Gestão: trailing breakeven + time stop."""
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
        self._consolidation_detected = False

    def on_order_expired(self, order: Order) -> None:
        """Quando ordem expira, volta para IDLE."""
        super().on_order_expired(order)


# ============================================================
# FÁBRICA DE INSTÂNCIAS
# ============================================================

def create_sm7_instances() -> list:
    """Cria as 6 instâncias da SM7 conforme CI."""
    instances = []
    
    # 7.1: Buy/Sell The Close — Tendência Forte [WIN]
    instances.append(SM7Base({
        'id': 'SM7_1_BTC_WIN',
        'asset': Asset.WIN,
        'description': 'Buy/Sell The Close WIN — Breakout de compressão a mercado',
        'params': {
            'min_consolidation_bars': 8,
            'max_consolidation_atr': 1.5,
            'min_overlap_pct': 0.50,
            'min_body_ratio': 0.60,
            'max_tail_contra': 0.20,
            'min_range_atr': 0.8,
            'must_break_range': True,
            'entry_mode': 'market',
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'rubber_band_mult': 2.5,
            'veto_climax': True,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 7.2: Buy/Sell The Close — Tendência Forte [WDO]
    instances.append(SM7Base({
        'id': 'SM7_2_BTC_WDO',
        'asset': Asset.WDO,
        'description': 'Buy/Sell The Close WDO — Breakout de compressão a mercado',
        'params': {
            'min_consolidation_bars': 8,
            'max_consolidation_atr': 1.5,
            'min_overlap_pct': 0.50,
            'min_body_ratio': 0.60,
            'max_tail_contra': 0.20,
            'min_range_atr': 0.8,
            'must_break_range': True,
            'entry_mode': 'market',
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'rubber_band_mult': 2.5,
            'veto_climax': True,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 7.3: Breakout de Range/Compressão [WIN]
    instances.append(SM7Base({
        'id': 'SM7_3_RANGE_WIN',
        'asset': Asset.WIN,
        'description': 'Breakout de Range WIN — Compressão longa + stop order',
        'params': {
            'min_consolidation_bars': 15,    # Range mais longo
            'max_consolidation_atr': 2.0,
            'min_overlap_pct': 0.50,
            'min_body_ratio': 0.55,
            'max_tail_contra': 0.25,
            'min_range_atr': 0.7,
            'must_break_range': True,
            'entry_mode': 'stop',
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'rubber_band_mult': 3.0,
            'veto_climax': True,
        },
        'max_daily_trades': 2,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 7.4: Breakout de Range/Compressão [WDO]
    instances.append(SM7Base({
        'id': 'SM7_4_RANGE_WDO',
        'asset': Asset.WDO,
        'description': 'Breakout de Range WDO — Compressão longa + stop order',
        'params': {
            'min_consolidation_bars': 15,
            'max_consolidation_atr': 2.0,
            'min_overlap_pct': 0.50,
            'min_body_ratio': 0.55,
            'max_tail_contra': 0.25,
            'min_range_atr': 0.7,
            'must_break_range': True,
            'entry_mode': 'stop',
            'stop_atr_mult': 1.0,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'rubber_band_mult': 3.0,
            'veto_climax': True,
        },
        'max_daily_trades': 2,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 7.5: Gap Spike and Channel — Abertura [WIN]
    instances.append(SM7Base({
        'id': 'SM7_5_GAP_WIN',
        'asset': Asset.WIN,
        'description': 'Gap Spike WIN — Breakout na abertura com gap',
        'params': {
            'min_consolidation_bars': 5,     # Consolidação mais curta (abertura)
            'max_consolidation_atr': 1.2,
            'min_overlap_pct': 0.40,
            'min_body_ratio': 0.65,
            'max_tail_contra': 0.15,
            'min_range_atr': 1.0,            # Barra forte
            'must_break_range': True,
            'entry_mode': 'market',
            'stop_atr_mult': 1.2,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'rubber_band_mult': 3.0,
            'veto_climax': False,            # Na abertura, barra grande é esperada
        },
        'max_daily_trades': 2,
        'time_stop_bars': 12,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    # 7.6: Breakout Pullback — 1ª Pausa [WIN]
    instances.append(SM7Base({
        'id': 'SM7_6_BOPB_WIN',
        'asset': Asset.WIN,
        'description': 'Breakout Pullback WIN — 1ª pausa após spike',
        'params': {
            'min_consolidation_bars': 3,     # Pausa curta
            'max_consolidation_atr': 1.0,    # Muito apertado
            'min_overlap_pct': 0.60,
            'min_body_ratio': 0.55,
            'max_tail_contra': 0.25,
            'min_range_atr': 0.6,
            'must_break_range': True,
            'entry_mode': 'stop',
            'stop_atr_mult': 0.8,
            'target_rr': 2.0,
            'use_measured_move': True,
            'trail_trigger_mult': 1.0,
            'rubber_band_mult': 3.0,
            'veto_climax': True,
        },
        'max_daily_trades': 3,
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'lot_size': 1,
    }))
    
    return instances
