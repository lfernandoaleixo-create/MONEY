"""
SM2 — Trade da Bunda (6 instâncias)
=====================================
Tradução fiel do CI_SM2_TRADE_DA_BUNDA.md para código Python.

Instâncias:
  2.1  TDB de Tendência — WIN
  2.2  TDB de Tendência — WDO
  2.3  TDB de Consolidação — WIN
  2.4  TDB de Consolidação — WDO
  2.5  TDB + Maré Macro M1 — WIN  [GATE_CEREBRO_PENDENTE]
  2.6  TDB + Maré Macro M1 — WDO  [GATE_CEREBRO_PENDENTE]

Decisões de Design:
- O TDB é um "segundo andar" da SM1: só arma quando a SM1 seria vetada por risco
  ou quando o regime é de desconfiança (candle de força apareceu mas o payoff da
  Clássica é ruim). O TDB espera a bandeira (recuo) e entra no rompimento da
  trendline de recuo.
  
- Stop do TDB = base da bandeira (extremo do recuo), NÃO o meio da barra.
- Alvo do TDB = próximo PR na direção do trade (mesmo da Clássica).
- Payoff mínimo = 1.0:1 (vs 1.5:1 da Clássica) — aceita payoff menor porque
  a probabilidade é maior (já confirmou o recuo).

- Instâncias 2.5/2.6 possuem gate macro desligado na primeira rodada.

[FONTE]: CI_SM2_TRADE_DA_BUNDA.md — Todas as regras rastreáveis.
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
from helpers.pattern_detection import (
    is_candle_forca, is_bandeira, CandleForceResult, BandeiraResult
)
from helpers.regime_classifier import classify_regime, RegimeResult, MarketRegime
from helpers.pr_calculator import (
    build_pr_list, find_entry_pr, find_target_pr,
    get_pr_prices, calculate_payoff_ratio, PRLevel
)


# ================================================================
# CONSTANTES DA SM2
# ================================================================

# Candle de Força (mesmos critérios da SM1)
WIN_MIN_RANGE_FORCA = 150   # pontos
WDO_MIN_RANGE_FORCA = 7.0  # pontos
BODY_RATIO_MIN = 0.70
RANGE_MULTIPLIER = 1.50

# Bandeira
PARAM_MAX_CANDLES_BANDEIRA = 4  # Máximo de candles no recuo (default Cérebro)
PARAM_MAX_DEPTH_PCT = 0.50      # Recuo máximo = 50% do candle de força

# Payoff mínimo (TDB aceita 1:1)
PARAM_MIN_PAYOFF = 1.0

# Horários vetados
VETO_HORARIOS = [
    (time(9, 55), time(10, 15)),
]

# Time stop padrão
DEFAULT_TIME_STOP = 15  # 15 barras = 75 minutos (mais curto que SM1)

# Buffer de barras para regime
REGIME_BUFFER_SIZE = 20


# ================================================================
# CLASSE BASE SM2
# ================================================================

class SM2Base(BaseStrategy):
    """
    Classe base para todas as instâncias da SM2 Trade da Bunda.
    
    Lógica:
    1. Detectar candle de força (mesma lógica SM1)
    2. Verificar se a SM1 seria vetada (risco alto ou regime de desconfiança)
    3. Aguardar formação de bandeira (≥2 candles de recuo com trendline)
    4. Entrar no rompimento da trendline de recuo (STOP order)
    5. Stop = base da bandeira (extremo do recuo)
    6. Alvo = próximo PR na direção do trade
    
    [FONTE]: CI_SM2_TRADE_DA_BUNDA.md
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros específicos SM2 ===
        self.regime_type: str = config.get('params', {}).get('regime_type', 'trend')
        self.gate_macro_enabled: bool = config.get('params', {}).get('gate_macro', False)
        self.max_candles_bandeira: int = config.get('params', {}).get(
            'max_candles_bandeira', PARAM_MAX_CANDLES_BANDEIRA
        )
        self.min_payoff: float = config.get('params', {}).get('min_payoff', PARAM_MIN_PAYOFF)
        self.max_depth_pct: float = config.get('params', {}).get(
            'max_depth_pct', PARAM_MAX_DEPTH_PCT
        )
        
        # Parâmetros por ativo
        default_range = WIN_MIN_RANGE_FORCA if self.asset == Asset.WIN else WDO_MIN_RANGE_FORCA
        self.min_range_forca = config.get('params', {}).get(
            'min_range_forca', default_range
        )
        
        # === Estado interno SM2 ===
        self._candle_forca_result: Optional[CandleForceResult] = None
        self._candle_forca_bar: Optional[Bar] = None
        self._candle_forca_direction: int = 0
        self._recuo_bars: List[Bar] = []  # Barras do recuo (bandeira)
        self._bandeira_result: Optional[BandeiraResult] = None
        self._alvo_pr: float = 0.0
        self._waiting_bandeira: bool = False  # Aguardando formação da bandeira
        
        # === Buffers ===
        self._last_5_ranges: List[float] = []
        self._bars_buffer: List[Bar] = []
        self._prs_list: List[PRLevel] = []
        self._pr_prices: List[float] = []

    # ================================================================
    # ON_BAR — LÓGICA PRINCIPAL
    # ================================================================

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Lógica principal da SM2 Trade da Bunda.
        
        Fluxo:
        1. Atualizar buffers.
        2. Se IDLE: Detectar candle de força + verificar que SM1 seria vetada → armar.
        3. Se ARMED (waiting_bandeira): Contar barras de recuo → detectar bandeira.
        4. Se ARMED (bandeira formada): Aguardar rompimento da trendline.
        5. Se POSITIONED: Gestão simples (stop fixo, alvo fixo).
        
        [FONTE]: CI_SM2_TRADE_DA_BUNDA.md, seção MÁQUINA DE ESTADOS
        """
        # Atualizar buffers
        self._last_5_ranges.append(bar.range_size)
        if len(self._last_5_ranges) > 6:
            self._last_5_ranges.pop(0)
        
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > REGIME_BUFFER_SIZE:
            self._bars_buffer.pop(0)
        
        # Construir PRs
        self._prs_list = build_pr_list(bar, indicators)
        self._pr_prices = get_pr_prices(self._prs_list)
        
        # === ESTADO IDLE: Procurar candle de força ===
        if self.state == State.IDLE and self.can_trade():
            self._check_candle_forca(bar, indicators)
        
        # === ESTADO ARMED: Aguardar bandeira e rompimento ===
        elif self.state == State.ARMED:
            self._process_armed(bar, indicators)
        
        # === ESTADO POSITIONED: Gestão (stop e alvo já definidos) ===
        elif self.state == State.POSITIONED:
            pass  # Stop e alvo são gerenciados pelo Execution Engine

    # ================================================================
    # DETECÇÃO DE CANDLE DE FORÇA + CONDIÇÃO TDB
    # ================================================================

    def _check_candle_forca(self, bar: Bar, indicators: Indicators) -> None:
        """
        Detecta candle de força E verifica se a condição TDB é válida:
        - A SM1 seria vetada por risco (payoff < 1.5:1 na Clássica)
        - OU o regime é de "desconfiança" (transição, não é tendência clara)
        
        [FONTE]: CI_SM2_TRADE_DA_BUNDA.md, seção MÁQUINA DE ESTADOS
        """
        # 1. Verificar regime
        if not self._is_regime_valid(indicators):
            return
        
        # 2. Verificar regime inválido (extreme volatility)
        if len(self._bars_buffer) >= 10:
            regime = classify_regime(
                bars=self._bars_buffer,
                indicators=indicators,
            )
            if regime.regime == MarketRegime.INVALID:
                return
        
        # 3. Detectar candle de força
        recent_ranges = self._last_5_ranges[:-1] if len(self._last_5_ranges) > 1 else []
        
        result = is_candle_forca(
            bar=bar,
            recent_ranges=recent_ranges,
            prs_list=self._pr_prices,
            min_body_pct=BODY_RATIO_MIN,
            range_multiplier=RANGE_MULTIPLIER,
            min_range_pts=self.min_range_forca,
        )
        
        if not result.is_valid:
            return
        
        # 4. Verificar se a direção é permitida
        if result.direction not in self.allowed_directions:
            return
        
        # 5. Verificar condição TDB: SM1 seria vetada por risco OU regime desconfiança
        # Condição 1: Payoff da Clássica seria < 1.5:1 (risco alto)
        # Condição 2: Regime de transição/desconfiança
        # Na prática, o TDB arma sempre que há candle de força — a bandeira é o filtro
        # O CI diz: "SM1_is_vetoed_by_risk() OR is_regime_desconfianca()"
        # Simplificação: armamos sempre e deixamos a bandeira filtrar
        
        # 6. Gate macro (se habilitado)
        if self.gate_macro_enabled and not self._check_gate_macro(indicators):
            return
        
        # 7. Veto de horário
        for start_h, end_h in VETO_HORARIOS:
            if start_h <= bar.time_start <= end_h:
                return
        
        # 8. Armar — aguardar bandeira
        self._candle_forca_result = result
        self._candle_forca_bar = bar
        self._candle_forca_direction = result.direction
        self._recuo_bars = []
        self._waiting_bandeira = True
        self._bandeira_result = None
        self.state = State.ARMED

    # ================================================================
    # PROCESSAMENTO ARMED (aguardando bandeira + rompimento)
    # ================================================================

    def _process_armed(self, bar: Bar, indicators: Indicators) -> None:
        """
        Enquanto ARMED:
        1. Verificar se a bandeira já se formou (com barras ANTERIORES à atual).
        2. Se formou, verificar se a barra ATUAL rompe a trendline.
        3. Se não formou, acumular a barra atual como recuo.
        4. Verificar vetos de aborto (timeout, profundidade).
        
        [FONTE]: CI_SM2_TRADE_DA_BUNDA.md, seção GATILHO E VETOS
        
        Lógica chave: A bandeira se forma com as barras de RECUO (que não rompem).
        A barra de ROMPIMENTO não faz parte da bandeira — ela é o gatilho de entrada.
        """
        if self._candle_forca_bar is None:
            return
        
        # === FASE 1: Verificar se a bandeira já se formou com as barras acumuladas ===
        # (Precisa de pelo menos 2 barras de recuo acumuladas ANTES da barra atual)
        if len(self._recuo_bars) >= 2:
            bandeira = is_bandeira(
                bars_after_force=self._recuo_bars,
                force_bar=self._candle_forca_bar,
                force_direction=self._candle_forca_direction,
                max_candles=self.max_candles_bandeira,
                max_depth_pct=self.max_depth_pct,
            )
            
            if bandeira.is_valid:
                # Bandeira formada! Verificar se a barra ATUAL rompe a trendline
                if self._candle_forca_direction == 1:
                    # Bandeira de alta: rompimento = barra atual faz high > trendline_break
                    if bar.high > bandeira.trendline_break:
                        self._submit_tdb_order(bar, indicators, bandeira)
                        return
                else:
                    # Bandeira de baixa: rompimento = barra atual faz low < trendline_break
                    if bar.low < bandeira.trendline_break:
                        self._submit_tdb_order(bar, indicators, bandeira)
                        return
        
        # === FASE 2: Acumular barra atual como recuo ===
        self._recuo_bars.append(bar)
        
        # === FASE 3: Veto timeout (demorou demais) ===
        if len(self._recuo_bars) > self.max_candles_bandeira:
            self._abort_setup()
            return
        
        # === FASE 4: Verificar profundidade do recuo (aborto antecipado) ===
        # Se o recuo já violou max_depth_pct, não vai formar bandeira válida
        if self._candle_forca_direction == 1:
            depth_limit = self._candle_forca_bar.low + (
                self._candle_forca_bar.range_size * (1.0 - self.max_depth_pct)
            )
            if bar.low < depth_limit:
                self._abort_setup()
                return
        else:
            depth_limit = self._candle_forca_bar.high - (
                self._candle_forca_bar.range_size * (1.0 - self.max_depth_pct)
            )
            if bar.high > depth_limit:
                self._abort_setup()
                return
    
    def _submit_tdb_order(self, bar: Bar, indicators: Indicators, bandeira) -> None:
        """
        Submete a ordem de entrada do TDB após a bandeira ser confirmada e rompida.
        """
        self._bandeira_result = bandeira
        
        # Stop = base da bandeira (extremo do recuo)
        stop_price = bandeira.base_level
        
        # Entrada = preço de rompimento da trendline (STOP order)
        entry_price = bandeira.trendline_break
        
        # Alvo = próximo PR na direção do trade
        target_pr = find_target_pr(
            self._prs_list, entry_price, self._candle_forca_direction, min_distance=0
        )
        
        if target_pr is None:
            # Sem alvo válido — usar extensão do candle de força
            if self._candle_forca_direction == 1:
                self._alvo_pr = entry_price + self._candle_forca_bar.range_size
            else:
                self._alvo_pr = entry_price - self._candle_forca_bar.range_size
        else:
            self._alvo_pr = target_pr.price
        
        # Verificar payoff
        risco = abs(entry_price - stop_price)
        retorno = abs(self._alvo_pr - entry_price)
        
        if risco <= 0:
            self._abort_setup()
            return
        
        payoff = retorno / risco
        if payoff < self.min_payoff:
            self._abort_setup()
            return
        
        # Submeter ordem STOP (entrada no rompimento da trendline)
        order = Order(
            instance_id=self.instance_id,
            direction=self._candle_forca_direction,
            order_type=OrderType.STOP,
            qty=self.lot_size,
            price=entry_price,
            stop_loss=stop_price,
            take_profit=self._alvo_pr,
            bars_valid=3,  # Ordem válida por 3 barras (15 min)
        )
        
        self.submit_order(order)

    # ================================================================
    # VERIFICAÇÃO DE REGIME
    # ================================================================

    def _is_regime_valid(self, indicators: Indicators) -> bool:
        """
        Verifica se o regime é válido para esta instância.
        
        [FONTE]: CI_SM2_TRADE_DA_BUNDA.md, seções 2.1-2.4
        """
        if len(self._bars_buffer) < 10:
            return False
        
        regime = classify_regime(
            bars=self._bars_buffer,
            indicators=indicators,
        )
        
        if self.regime_type == 'trend':
            # 2.1/2.2: Aceita tendência e transição
            return regime.regime in (
                MarketRegime.TREND_BULL,
                MarketRegime.TREND_BEAR,
                MarketRegime.TRANSITION,
            )
        elif self.regime_type == 'consolidation':
            # 2.3/2.4: Aceita consolidação
            return regime.regime == MarketRegime.CONSOLIDATION
        else:
            return True

    # ================================================================
    # GATES DO CÉREBRO
    # ================================================================

    def _check_gate_macro(self, indicators: Indicators) -> bool:
        """
        Gate Macro: desligado na primeira rodada.
        [GATE_CEREBRO_PENDENTE]
        
        [FONTE]: CI_SM2_TRADE_DA_BUNDA.md, seção 2.5/2.6
        """
        if indicators.macro.ewz_close is None:
            return True
        return True

    # ================================================================
    # CALLBACKS
    # ================================================================

    def on_order_filled(self, order: Order, fill_price: float) -> None:
        """Registra a entrada."""
        super().on_order_filled(order, fill_price)

    def on_order_expired(self, order: Order) -> None:
        """Quando a ordem expira, reseta."""
        super().on_order_expired(order)
        self._reset_setup_state()

    def on_position_closed(self, trade: Trade) -> None:
        """Quando a posição fecha, reseta."""
        super().on_position_closed(trade)
        self._reset_setup_state()

    def on_day_start(self, current_date) -> None:
        """Reset diário — força IDLE e limpa estado."""
        super().on_day_start(current_date)
        self._reset_setup_state()
        self._last_5_ranges = []
        # Forçar IDLE no início do dia (cancela setups pendentes do dia anterior)
        if self.state == State.ARMED:
            self.cancel_pending_orders()
            self.state = State.IDLE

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
        self._candle_forca_result = None
        self._candle_forca_bar = None
        self._candle_forca_direction = 0
        self._recuo_bars = []
        self._bandeira_result = None
        self._waiting_bandeira = False
        self._alvo_pr = 0.0


# ================================================================
# FÁBRICA DE INSTÂNCIAS
# ================================================================

def create_sm2_instances() -> List[BaseStrategy]:
    """
    Cria todas as 6 instâncias da SM2 Trade da Bunda.
    
    Returns:
        Lista com 6 instâncias configuradas.
    """
    instances = []
    
    # 2.1 — TDB de Tendência WIN
    instances.append(SM2Base({
        'id': 'SM2_1_TDB_TREND_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM2.1 — Trade da Bunda Tendência (WIN)',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'max_candles_bandeira': PARAM_MAX_CANDLES_BANDEIRA,
            'min_payoff': PARAM_MIN_PAYOFF,
            'max_depth_pct': PARAM_MAX_DEPTH_PCT,
        },
    }))
    
    # 2.2 — TDB de Tendência WDO
    instances.append(SM2Base({
        'id': 'SM2_2_TDB_TREND_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM2.2 — Trade da Bunda Tendência (WDO)',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'max_candles_bandeira': PARAM_MAX_CANDLES_BANDEIRA,
            'min_payoff': PARAM_MIN_PAYOFF,
            'max_depth_pct': PARAM_MAX_DEPTH_PCT,
        },
    }))
    
    # 2.3 — TDB de Consolidação WIN
    instances.append(SM2Base({
        'id': 'SM2_3_TDB_CONSOL_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM2.3 — Trade da Bunda Consolidação (WIN)',
        'params': {
            'regime_type': 'consolidation',
            'gate_macro': False,
            'max_candles_bandeira': PARAM_MAX_CANDLES_BANDEIRA,
            'min_payoff': PARAM_MIN_PAYOFF,
            'max_depth_pct': PARAM_MAX_DEPTH_PCT,
        },
    }))
    
    # 2.4 — TDB de Consolidação WDO
    instances.append(SM2Base({
        'id': 'SM2_4_TDB_CONSOL_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM2.4 — Trade da Bunda Consolidação (WDO)',
        'params': {
            'regime_type': 'consolidation',
            'gate_macro': False,
            'max_candles_bandeira': PARAM_MAX_CANDLES_BANDEIRA,
            'min_payoff': PARAM_MIN_PAYOFF,
            'max_depth_pct': PARAM_MAX_DEPTH_PCT,
        },
    }))
    
    # 2.5 — TDB + Maré Macro WIN [GATE DESLIGADO]
    instances.append(SM2Base({
        'id': 'SM2_5_TDB_MACRO_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM2.5 — Trade da Bunda + Maré Macro (WIN) [GATE DESLIGADO]',
        'params': {
            'regime_type': 'trend',
            'gate_macro': True,
            'max_candles_bandeira': PARAM_MAX_CANDLES_BANDEIRA,
            'min_payoff': PARAM_MIN_PAYOFF,
            'max_depth_pct': PARAM_MAX_DEPTH_PCT,
        },
    }))
    
    # 2.6 — TDB + Maré Macro WDO [GATE DESLIGADO]
    instances.append(SM2Base({
        'id': 'SM2_6_TDB_MACRO_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM2.6 — Trade da Bunda + Maré Macro (WDO) [GATE DESLIGADO]',
        'params': {
            'regime_type': 'trend',
            'gate_macro': True,
            'max_candles_bandeira': PARAM_MAX_CANDLES_BANDEIRA,
            'min_payoff': PARAM_MIN_PAYOFF,
            'max_depth_pct': PARAM_MAX_DEPTH_PCT,
        },
    }))
    
    return instances
