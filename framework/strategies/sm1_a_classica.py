"""
SM1 — A Clássica (10 instâncias) — VERSÃO REFATORADA
======================================================
Tradução fiel do CI_SM1_A_CLASSICA.md para código Python.
Agora usa os helpers compartilhados (pattern_detection, regime_classifier, pr_calculator).

Instâncias:
  1.1  Clássica de Tendência — WIN
  1.2  Clássica de Tendência — WDO
  1.3  Clássica de Consolidação — WIN
  1.4  Clássica de Consolidação — WDO
  1.5  Clássica + Maré Macro M1 — WIN  [GATE_CEREBRO_PENDENTE]
  1.6  Clássica + Maré Macro M1 — WDO  [GATE_CEREBRO_PENDENTE]
  1.7  Clássica + Absorção F1 — WIN    [GATE_CEREBRO_PENDENTE]
  1.8  Clássica + Absorção F1 — WDO    [GATE_CEREBRO_PENDENTE]
  1.9  Clássica Emendada — WIN
  1.10 Clássica Emendada — WDO

Decisões de Design:
- As instâncias 1.5-1.8 possuem gates do Cérebro que ainda não estão implementados.
  Conforme Blueprint V4 Cap. 8.3, esses gates ficam DESLIGADOS na primeira rodada de
  backtest. Portanto, 1.5/1.6 se comportam como 1.1/1.2 e 1.7/1.8 também.

- A Geometria 30/20/50, a Clonada e a Renegada são variações OPCIONAIS ativadas pelo
  Cérebro. Na primeira rodada, usamos a versão base (lote cheio na zona de briga).

- A Emendada (1.9/1.10) é a única variação que muda o comportamento da gestão de posição
  (adiciona lote se nova barra de força aparece enquanto posicionado).

[FONTE]: CI_SM1_A_CLASSICA.md — Todas as regras rastreáveis.
"""

import sys
from typing import Optional, List
from datetime import time

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason, ContractSpecs,
    DailyReference
)
from strategies.base_strategy import BaseStrategy
from helpers.pattern_detection import is_candle_forca, CandleForceResult
from helpers.regime_classifier import classify_regime, RegimeResult, MarketRegime
from helpers.pr_calculator import (
    build_pr_list, find_entry_pr, find_target_pr, find_trailing_pr,
    crosses_pr, get_pr_prices, calculate_payoff_ratio, PRLevel
)


# ================================================================
# CONSTANTES DA SM1
# ================================================================

# Zona de briga: PR +/- tolerância
WIN_ZONA_TOLERANCIA = 25    # pontos
WDO_ZONA_TOLERANCIA = 2.0  # pontos

# Candle de Força: tamanho mínimo
WIN_MIN_RANGE_FORCA = 150   # pontos
WDO_MIN_RANGE_FORCA = 7.0  # pontos

# Candle de Força: body ratio mínimo
BODY_RATIO_MIN = 0.70

# Candle de Força: range vs últimas 5 barras
RANGE_MULTIPLIER = 1.50

# Horários vetados (Veto 6)
VETO_HORARIOS = [
    (time(9, 55), time(10, 15)),
    (time(10, 25), time(10, 35)),
]

# Time stop padrão (barras máximas posicionado)
DEFAULT_TIME_STOP = 20  # 20 barras = 100 minutos

# Buffer de barras para regime_classifier
REGIME_BUFFER_SIZE = 20  # últimas 20 barras para classificar regime

# Payoff mínimo para aceitar o trade
MIN_PAYOFF_RATIO = 1.5


# ================================================================
# CLASSE BASE SM1
# ================================================================

class SM1Base(BaseStrategy):
    """
    Classe base para todas as instâncias da SM1 A Clássica.
    
    Implementa a lógica comum usando os helpers compartilhados:
    - pattern_detection.is_candle_forca() para detecção
    - regime_classifier.classify_regime() para classificação de regime
    - pr_calculator.build_pr_list() para Pontos de Referência
    
    Subclasses (instâncias) parametrizam:
    - Regime ativo (tendência vs consolidação)
    - Gates do Cérebro (macro, fluxo)
    - Emendada (adicionar lote)
    
    [FONTE]: CI_SM1_A_CLASSICA.md
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros específicos SM1 ===
        self.regime_type: str = config.get('params', {}).get('regime_type', 'trend')
        self.gate_macro_enabled: bool = config.get('params', {}).get('gate_macro', False)
        self.gate_fluxo_enabled: bool = config.get('params', {}).get('gate_fluxo', False)
        self.emendada_enabled: bool = config.get('params', {}).get('emendada', False)
        
        # === Parâmetros CALIBRÁVEIS (aceitos via config, com defaults globais) ===
        self.body_ratio_min: float = config.get('params', {}).get(
            'body_ratio_min', BODY_RATIO_MIN
        )
        self.range_multiplier: float = config.get('params', {}).get(
            'range_multiplier', RANGE_MULTIPLIER
        )
        
        # Tolerância da zona de briga (por ativo, overridable via config)
        if self.asset == Asset.WIN:
            self.zona_tolerancia = config.get('params', {}).get(
                'zona_tolerancia', WIN_ZONA_TOLERANCIA
            )
            self.min_range_forca = config.get('params', {}).get(
                'min_range_forca', WIN_MIN_RANGE_FORCA
            )
        else:
            self.zona_tolerancia = config.get('params', {}).get(
                'zona_tolerancia', WDO_ZONA_TOLERANCIA
            )
            self.min_range_forca = config.get('params', {}).get(
                'min_range_forca', WDO_MIN_RANGE_FORCA
            )
        
        # === Estado interno SM1 ===
        self._candle_forca_result: Optional[CandleForceResult] = None
        self._candle_forca_bar: Optional[Bar] = None
        self._entry_direction: int = 0
        self._meio_da_barra: float = 0.0
        self._zona_de_briga_price: float = 0.0
        self._alvo_pr: float = 0.0
        self._touched_target: bool = False  # Para regra "Panguou"
        
        # === Buffers ===
        self._last_5_ranges: List[float] = []  # Buffer das últimas 5 barras
        self._bars_buffer: List[Bar] = []  # Buffer para regime_classifier
        self._prs_list: List[PRLevel] = []  # Lista de PRs estruturados
        self._pr_prices: List[float] = []  # Lista de preços dos PRs (para compatibilidade)

    # ================================================================
    # ON_BAR — LÓGICA PRINCIPAL
    # ================================================================

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Lógica principal da SM1 A Clássica.
        
        Fluxo:
        1. Atualizar buffers (ranges e barras).
        2. Construir PRs para esta barra.
        3. Se IDLE: Verificar regime → detectar candle de força → armar.
        4. Se ARMED: Verificar vetos → aguardar preenchimento.
        5. Se POSITIONED: Trailing stop por PR + regra "Panguou" + Emendada.
        
        [FONTE]: CI_SM1_A_CLASSICA.md, seção FLUXO PRINCIPAL
        """
        # Atualizar buffer de ranges (últimas 5 barras)
        self._last_5_ranges.append(bar.range_size)
        if len(self._last_5_ranges) > 6:  # Mantém 6 para ter 5 anteriores + atual
            self._last_5_ranges.pop(0)
        
        # Atualizar buffer de barras para regime_classifier
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > REGIME_BUFFER_SIZE:
            self._bars_buffer.pop(0)
        
        # Construir lista de PRs para esta barra
        self._build_prs(bar, indicators)
        
        # === ESTADO IDLE: Procurar setup ===
        if self.state == State.IDLE and self.can_trade():
            self._check_setup(bar, indicators)
        
        # === ESTADO ARMED: Verificar vetos (antes do fill) ===
        elif self.state == State.ARMED:
            self._check_vetos(bar, indicators)
        
        # === ESTADO POSITIONED: Gestão ativa ===
        elif self.state == State.POSITIONED and self.position is not None:
            self._manage_position(bar, indicators)

    # ================================================================
    # CONSTRUÇÃO DE PRs (usando helper)
    # ================================================================

    def _build_prs(self, bar: Bar, indicators: Indicators) -> None:
        """
        Constrói a lista de PRs usando o helper pr_calculator.
        
        [FONTE]: CI_SM1_A_CLASSICA.md, seção PONTOS DE REFERÊNCIA
        """
        self._prs_list = build_pr_list(bar, indicators)
        self._pr_prices = get_pr_prices(self._prs_list)

    # ================================================================
    # DETECÇÃO DE SETUP
    # ================================================================

    def _check_setup(self, bar: Bar, indicators: Indicators) -> None:
        """
        Verifica se a barra atual é um candle de força válido no regime correto.
        
        [FONTE]: CI_SM1_A_CLASSICA.md, seção ARMAMENTO
        """
        # 1. Verificar regime usando regime_classifier
        if not self._is_regime_valid(bar, indicators):
            return
        
        # 2. Verificar se é candle de força usando helper
        recent_ranges = self._last_5_ranges[:-1] if len(self._last_5_ranges) > 1 else []
        
        result = is_candle_forca(
            bar=bar,
            recent_ranges=recent_ranges,
            prs_list=self._pr_prices,
            min_body_pct=self.body_ratio_min,
            range_multiplier=self.range_multiplier,
            min_range_pts=self.min_range_forca,
        )
        
        if not result.is_valid:
            return
        
        # 3. Verificar gates do Cérebro (se habilitados)
        if self.gate_macro_enabled and not self._check_gate_macro(indicators):
            return
        if self.gate_fluxo_enabled and not self._check_gate_fluxo(bar):
            return
        
        # 4. Determinar direção
        direction = result.direction
        
        # 5. Verificar se a direção é permitida
        if direction not in self.allowed_directions:
            return
        
        # 6. Salvar estado do candle de força
        self._candle_forca_result = result
        self._candle_forca_bar = bar
        self._entry_direction = direction
        
        # 7. Calcular meio da barra (stop)
        # Se é a primeira barra com gap, movimento_total = gap + bar_size
        if bar.is_first_bar and abs(bar.open - indicators.daily_ref.prev_close) > self.min_range_forca * 0.5:
            gap_size = abs(bar.open - indicators.daily_ref.prev_close)
            movimento_total = gap_size + bar.range_size
            if direction == 1:
                start_of_movement = bar.open - gap_size
            else:
                start_of_movement = bar.open + gap_size
            self._meio_da_barra = start_of_movement + (0.50 * movimento_total * direction)
        else:
            self._meio_da_barra = result.midpoint
        
        # 8. Zona de briga (entrada): PR mais próximo na direção do recuo
        entry_pr = find_entry_pr(self._prs_list, bar.close, direction)
        
        if entry_pr is None:
            return  # Nenhum PR válido encontrado
        
        self._zona_de_briga_price = entry_pr.price
        
        # 9. Alvo: próximo PR na direção do trade
        # min_distance = risco mínimo para evitar alvos triviais
        risco = abs(self._zona_de_briga_price - self._meio_da_barra)
        target_pr = find_target_pr(self._prs_list, bar.close, direction, min_distance=risco * 0.5)
        
        if target_pr is None:
            return  # Nenhum alvo válido
        
        self._alvo_pr = target_pr.price
        
        # 10. Verificar payoff mínimo (risco vs retorno)
        # calculate_payoff_ratio espera PRLevel objects, mas aqui temos preços.
        # Calcular payoff manualmente (retorno/risco)
        if direction == 1:
            risco = self._zona_de_briga_price - self._meio_da_barra
            retorno = self._alvo_pr - self._zona_de_briga_price
        else:
            risco = self._meio_da_barra - self._zona_de_briga_price
            retorno = self._zona_de_briga_price - self._alvo_pr
        payoff = retorno / risco if risco > 0 else 0.0
        
        if payoff < MIN_PAYOFF_RATIO:
            return  # Payoff insuficiente (mínimo 1.5:1 para SM1)
        
        # 11. Verificar vetos imediatos
        if self._has_immediate_vetos(bar, indicators):
            return
        
        # 12. Submeter ordem LIMIT na zona de briga
        order = Order(
            instance_id=self.instance_id,
            direction=direction,
            order_type=OrderType.LIMIT,
            qty=self.lot_size,
            price=self._zona_de_briga_price,
            stop_loss=self._meio_da_barra,
            take_profit=self._alvo_pr,
            bars_valid=5,  # Ordem válida por 5 barras (25 min)
        )
        
        self.submit_order(order)
        self._touched_target = False

    # ================================================================
    # VERIFICAÇÃO DE REGIME (usando helper)
    # ================================================================

    def _is_regime_valid(self, bar: Bar, indicators: Indicators) -> bool:
        """
        Verifica se o regime de mercado é válido para esta instância.
        Usa o regime_classifier para detecção mais sofisticada.
        
        [FONTE]: CI_SM1_A_CLASSICA.md, seção CLASSIFICAÇÃO DE REGIME
        """
        # Precisa de pelo menos 10 barras para classificar
        if len(self._bars_buffer) < 10:
            return False
        
        # Classificar regime usando helper
        regime_result = classify_regime(
            bars=self._bars_buffer,
            indicators=indicators,
        )
        
        # Vetar regime inválido (spike violento ou micro consolidação)
        if regime_result.regime == MarketRegime.INVALID:
            return False
        
        if self.regime_type == 'trend':
            # Instâncias 1.1/1.2: Regime de tendência
            # Aceita TREND_BULL, TREND_BEAR, ou TRANSITION (para não perder oportunidades)
            return regime_result.regime in (
                MarketRegime.TREND_BULL,
                MarketRegime.TREND_BEAR,
                MarketRegime.TRANSITION,
            )
        elif self.regime_type == 'consolidation':
            # Instâncias 1.3/1.4: Regime de consolidação (trading range)
            return regime_result.regime == MarketRegime.CONSOLIDATION
        else:
            return True

    # ================================================================
    # SISTEMA DE VETOS
    # ================================================================

    def _has_immediate_vetos(self, bar: Bar, indicators: Indicators) -> bool:
        """
        Verifica os 8 vetos do CI SM1.
        Retorna True se QUALQUER veto está ativo (abortar entrada).
        
        [FONTE]: CI_SM1_A_CLASSICA.md, seção VETOS
        """
        # Veto 1: Barra Absurda / Risco longo demais
        risco = abs(self._zona_de_briga_price - self._meio_da_barra)
        max_risco = indicators.atr_14 * 2.0  # Risco máximo = 2x ATR
        if risco > max_risco:
            return True
        
        # Veto 2: Movimento Esticado (exaustão)
        # Se a barra é > 3x ATR, provavelmente é exaustão
        if bar.range_size > indicators.atr_14 * 3.0:
            return True
        
        # Veto 3: Devolução Imediata (pavio de rejeição > 30% do range)
        if self._entry_direction == 1:
            rejection_wick = bar.upper_wick
        else:
            rejection_wick = bar.lower_wick
        if bar.range_size > 0 and rejection_wick / bar.range_size > 0.30:
            return True
        
        # Veto 4: VWAP inclinada contra (simplificado)
        # Se é manhã e o preço está contra a VWAP diária
        # [NOTA]: Veto suave — não aborta sozinho, apenas reduz confiança
        # Na primeira rodada, desligado para não filtrar demais
        
        # Veto 5: Notícias (Payroll)
        # [GATE_CEREBRO_PENDENTE] — Desligado na primeira rodada
        
        # Veto 6: Horário vetado
        for start_h, end_h in VETO_HORARIOS:
            if start_h <= bar.time_start <= end_h:
                return True
        
        # Veto 7: Recuo profundo demais antes da ordem
        # Verificado barra a barra enquanto ARMED (em _check_vetos)
        
        # Veto 8: Correlação quebrada (SP500 vs WIN)
        # [GATE_CEREBRO_PENDENTE] — Desligado na primeira rodada
        
        return False

    def _check_vetos(self, bar: Bar, indicators: Indicators) -> None:
        """
        Verifica vetos enquanto ARMED (aguardando preenchimento).
        
        [FONTE]: CI_SM1_A_CLASSICA.md, seção VETOS (Veto 7)
        """
        if self._candle_forca_bar is None:
            return
        
        # Veto 7: Preço violou o meio da barra (recuo profundo demais)
        if self._entry_direction == 1:
            # Long: se o preço caiu abaixo do meio da barra
            if bar.low < self._meio_da_barra:
                self.cancel_pending_orders()
                self._reset_setup_state()
                return
        else:
            # Short: se o preço subiu acima do meio da barra
            if bar.high > self._meio_da_barra:
                self.cancel_pending_orders()
                self._reset_setup_state()
                return

    # ================================================================
    # GESTÃO DE POSIÇÃO
    # ================================================================

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """
        Gestão ativa da posição:
        1. Trailing stop por PR intermediário (usando helper).
        2. Regra "Panguou" (tocou alvo mas voltou).
        3. Emendada (se habilitada).
        
        [FONTE]: CI_SM1_A_CLASSICA.md, seção GESTÃO
        """
        if self.position is None:
            return
        
        direction = self.position.direction
        
        # === Trailing Stop por PR intermediário (usando helper) ===
        trailing_pr = find_trailing_pr(
            prs=self._prs_list,
            entry_price=self.position.entry_price,
            current_price=bar.close,
            direction=direction,
        )
        
        if trailing_pr is not None:
            new_stop = trailing_pr.price - (self.zona_tolerancia * direction)
            self.update_stop(new_stop)
        
        # === Regra "Panguou" ===
        # Se tocou o alvo mas não saiu e agora voltou ao preço de entrada → sair breakeven
        if direction == 1:
            if bar.high >= self._alvo_pr:
                self._touched_target = True
            if self._touched_target and bar.close <= self.position.entry_price:
                self.close_position(reason=ExitReason.MANUAL)
                return
        else:
            if bar.low <= self._alvo_pr:
                self._touched_target = True
            if self._touched_target and bar.close >= self.position.entry_price:
                self.close_position(reason=ExitReason.MANUAL)
                return
        
        # === Emendada (instâncias 1.9/1.10) ===
        if self.emendada_enabled:
            self._check_emendada(bar, indicators)

    def _check_emendada(self, bar: Bar, indicators: Indicators) -> None:
        """
        Verifica se apareceu uma nova barra de força enquanto posicionado.
        Se sim, adiciona lote e renova alvo/stop.
        
        [FONTE]: CI_SM1_A_CLASSICA.md, seção EMENDADA
        """
        # Usar helper para detectar candle de força
        recent_ranges = self._last_5_ranges[:-1] if len(self._last_5_ranges) > 1 else []
        
        result = is_candle_forca(
            bar=bar,
            recent_ranges=recent_ranges,
            prs_list=self._pr_prices,
            min_body_pct=0.60,  # Relaxado para emendada (60% vs 70% normal)
            range_multiplier=1.20,  # Relaxado para emendada (1.2x vs 1.5x normal)
            min_range_pts=self.min_range_forca * 0.80,  # 80% do mínimo normal
        )
        
        if not result.is_valid:
            return
        
        # A nova barra de força deve ser na mesma direção da posição
        if result.direction != self.position.direction:
            return
        
        # Adicionar lote ao preço atual (close da barra de força)
        self.add_to_position(qty=self.lot_size, price=bar.close)
        
        # Renovar stop para o meio da NOVA barra
        new_stop = result.midpoint
        
        # Atualizar stop (só se apertar — a BaseStrategy já garante isso)
        self.update_stop(new_stop)
        
        # Renovar alvo para o próximo PR após a nova barra
        risco = abs(bar.close - new_stop)
        new_target_pr = find_target_pr(
            self._prs_list, bar.close, result.direction, min_distance=risco * 0.5
        )
        if new_target_pr is not None:
            self.update_target(new_target_pr.price)
            self._alvo_pr = new_target_pr.price

    # ================================================================
    # GATES DO CÉREBRO (Desligados na primeira rodada)
    # ================================================================

    def _check_gate_macro(self, indicators: Indicators) -> bool:
        """
        Gate Macro: EWZ/SP500 alinhados (WIN) ou DXY/Juros alinhados (WDO).
        [GATE_CEREBRO_PENDENTE] — Retorna True (desligado) na primeira rodada.
        
        [FONTE]: CI_SM1_A_CLASSICA.md, seção GATES
        """
        if indicators.macro.ewz_close is None:
            return True  # Sem dados macro = gate desligado
        return True

    def _check_gate_fluxo(self, bar: Bar) -> bool:
        """
        Gate Fluxo: Absorção passiva defendendo a zona de briga.
        [GATE_CEREBRO_PENDENTE] — Retorna True (desligado) na primeira rodada.
        
        [FONTE]: CI_SM1_A_CLASSICA.md, seção GATES
        """
        return True

    # ================================================================
    # CALLBACKS SOBRESCRITOS
    # ================================================================

    def on_order_filled(self, order: Order, fill_price: float) -> None:
        """Registra a entrada e inicializa tracking."""
        super().on_order_filled(order, fill_price)
        self._touched_target = False

    def on_order_expired(self, order: Order) -> None:
        """Quando a ordem expira, reseta o estado do setup."""
        super().on_order_expired(order)
        self._reset_setup_state()

    def on_position_closed(self, trade: Trade) -> None:
        """Quando a posição fecha, reseta o estado do setup."""
        super().on_position_closed(trade)
        self._reset_setup_state()

    def on_day_start(self, current_date) -> None:
        """Reset diário: limpa estado do setup mas mantém buffer de barras."""
        super().on_day_start(current_date)
        self._reset_setup_state()
        self._last_5_ranges = []
        # NÃO limpar _bars_buffer — o regime precisa de continuidade entre dias

    # ================================================================
    # HELPERS INTERNOS
    # ================================================================

    def _reset_setup_state(self) -> None:
        """Reseta o estado interno do setup."""
        self._candle_forca_result = None
        self._candle_forca_bar = None
        self._entry_direction = 0
        self._meio_da_barra = 0.0
        self._zona_de_briga_price = 0.0
        self._alvo_pr = 0.0
        self._touched_target = False


# ================================================================
# FÁBRICA DE INSTÂNCIAS
# ================================================================

def create_sm1_instances() -> List[BaseStrategy]:
    """
    Cria todas as 10 instâncias da SM1 A Clássica.
    
    Returns:
        Lista com 10 instâncias configuradas.
    """
    instances = []
    
    # 1.1 — Clássica de Tendência WIN
    instances.append(SM1Base({
        'id': 'SM1_1_CLASSICA_TREND_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM1.1 — Clássica de Tendência (WIN)',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': False,
        },
    }))
    
    # 1.2 — Clássica de Tendência WDO
    instances.append(SM1Base({
        'id': 'SM1_2_CLASSICA_TREND_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM1.2 — Clássica de Tendência (WDO)',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': False,
        },
    }))
    
    # 1.3 — Clássica de Consolidação WIN
    instances.append(SM1Base({
        'id': 'SM1_3_CLASSICA_CONSOL_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM1.3 — Clássica de Consolidação (WIN)',
        'params': {
            'regime_type': 'consolidation',
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': False,
        },
    }))
    
    # 1.4 — Clássica de Consolidação WDO
    instances.append(SM1Base({
        'id': 'SM1_4_CLASSICA_CONSOL_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM1.4 — Clássica de Consolidação (WDO)',
        'params': {
            'regime_type': 'consolidation',
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': False,
        },
    }))
    
    # 1.5 — Clássica + Maré Macro M1 WIN [GATE DESLIGADO]
    instances.append(SM1Base({
        'id': 'SM1_5_CLASSICA_MACRO_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM1.5 — Clássica + Maré Macro (WIN) [GATE DESLIGADO]',
        'params': {
            'regime_type': 'trend',
            'gate_macro': True,
            'gate_fluxo': False,
            'emendada': False,
        },
    }))
    
    # 1.6 — Clássica + Maré Macro M1 WDO [GATE DESLIGADO]
    instances.append(SM1Base({
        'id': 'SM1_6_CLASSICA_MACRO_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM1.6 — Clássica + Maré Macro (WDO) [GATE DESLIGADO]',
        'params': {
            'regime_type': 'trend',
            'gate_macro': True,
            'gate_fluxo': False,
            'emendada': False,
        },
    }))
    
    # 1.7 — Clássica + Absorção F1 WIN [GATE DESLIGADO]
    instances.append(SM1Base({
        'id': 'SM1_7_CLASSICA_FLUXO_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM1.7 — Clássica + Absorção (WIN) [GATE DESLIGADO]',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'gate_fluxo': True,
            'emendada': False,
        },
    }))
    
    # 1.8 — Clássica + Absorção F1 WDO [GATE DESLIGADO]
    instances.append(SM1Base({
        'id': 'SM1_8_CLASSICA_FLUXO_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM1.8 — Clássica + Absorção (WDO) [GATE DESLIGADO]',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'gate_fluxo': True,
            'emendada': False,
        },
    }))
    
    # 1.9 — Clássica Emendada WIN
    instances.append(SM1Base({
        'id': 'SM1_9_CLASSICA_EMENDADA_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 3,  # Emendada pode ter mais trades
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM1.9 — Clássica Emendada (WIN)',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': True,
        },
    }))
    
    # 1.10 — Clássica Emendada WDO
    instances.append(SM1Base({
        'id': 'SM1_10_CLASSICA_EMENDADA_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM1.10 — Clássica Emendada (WDO)',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': True,
        },
    }))
    
    return instances
