"""
SM4 — Pedala Robinho (4 instâncias)
=====================================
Tradução fiel do CI_SM4_PEDALA_ROBINHO.md para código Python.

Instâncias:
  4.1  Pedala Robinho em Range — WIN
  4.2  Pedala Robinho em Range — WDO
  4.3  Pedala Robinho + Absorção F1 — WIN  [GATE_CEREBRO_PENDENTE]
  4.4  Pedala Robinho + Absorção F1 — WDO  [GATE_CEREBRO_PENDENTE]

Decisões de Design:
- O Pedala é um setup de REVERSÃO: opera contra a barra 10Q (a "isca").
- A barra 10Q é um candle de força extremo que rompe um PR mas falha.
- O descredenciamento (engolfo) confirma que a força era falsa.
- Stop = extremo do falso rompimento + 1 tick.
- Alvo = próximo PR na direção do trade (extremo oposto do range).
- Trava disciplinar: se já tomou stop na Clássica E no Pedala hoje, desliga.
- Instâncias 4.3/4.4 dependem de absorção (book) — gate desligado.

[FONTE]: CI_SM4_PEDALA_ROBINHO.md — Todas as regras rastreáveis.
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
from helpers.pattern_detection import is_candle_forca, is_failed_breakout, CandleForceResult
from helpers.regime_classifier import classify_regime, RegimeResult, MarketRegime
from helpers.pr_calculator import (
    build_pr_list, find_target_pr, get_pr_prices, PRLevel
)


# ================================================================
# CONSTANTES DA SM4
# ================================================================

# Barra 10Q (Isca) — critérios mais exigentes que candle de força normal
WIN_MIN_RANGE_10Q = 200     # pontos (maior que SM1 — precisa ser "extrema")
WDO_MIN_RANGE_10Q = 10.0   # pontos
BODY_RATIO_10Q = 0.75       # Corpo ≥ 75% (mais exigente — "cheia")
RANGE_MULTIPLIER_10Q = 2.5  # 2.5× a média (assimetria extrema)

# Descredenciamento
MAX_CANDLES_FALHA = 3  # 1 a 3 candles após a 10Q para confirmar falha

# Payoff
PARAM_MIN_PAYOFF = 1.0
PARAM_TARGET_PAYOFF = 2.0

# Risco máximo financeiro (stop curto permite alavancagem)
WIN_MAX_RISCO_PTS = 300  # pontos WIN
WDO_MAX_RISCO_PTS = 15.0  # pontos WDO

# Horários vetados (abertura do mercado)
VETO_HORARIOS = [
    (time(9, 0), time(9, 15)),
]

# Time stop
DEFAULT_TIME_STOP = 12  # 12 barras = 60 minutos (setup rápido)

# Buffer
REGIME_BUFFER_SIZE = 20


# ================================================================
# CLASSE BASE SM4
# ================================================================

class SM4Base(BaseStrategy):
    """
    Classe base para todas as instâncias da SM4 Pedala Robinho.
    
    Lógica:
    1. Detectar barra 10Q (isca) — candle de força EXTREMO no extremo do range.
    2. Aguardar descredenciamento (engolfo — mercado reverte e perde o open da 10Q).
    3. Confirmar falso rompimento (a 10Q rompeu um PR mas o mercado devolveu).
    4. Entrar MARKET na direção CONTRÁRIA à 10Q.
    5. Stop = extremo do falso rompimento + 1 tick.
    6. Alvo = próximo PR na direção do trade.
    
    [FONTE]: CI_SM4_PEDALA_ROBINHO.md
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros específicos SM4 ===
        self.gate_absorcao_enabled: bool = config.get('params', {}).get('gate_absorcao', False)
        self.limiar_assimetria: float = config.get('params', {}).get(
            'limiar_assimetria', RANGE_MULTIPLIER_10Q
        )
        self.max_candles_falha: int = config.get('params', {}).get(
            'max_candles_falha', MAX_CANDLES_FALHA
        )
        
        # Parâmetros por ativo
        if self.asset == Asset.WIN:
            self.min_range_10q = WIN_MIN_RANGE_10Q
            self.max_risco_pts = WIN_MAX_RISCO_PTS
            self.tick_size = 5
        else:
            self.min_range_10q = WDO_MIN_RANGE_10Q
            self.max_risco_pts = WDO_MAX_RISCO_PTS
            self.tick_size = 0.5
        
        # === Estado interno SM4 ===
        self._barra_10q: Optional[Bar] = None
        self._barra_10q_direction: int = 0  # Direção da 10Q (o trade será CONTRA)
        self._candles_pos_10q: List[Bar] = []  # Barras após a 10Q
        self._pr_rompido: float = 0.0  # PR que a 10Q rompeu
        self._extremo_falha: float = 0.0  # Extremo do falso rompimento
        
        # === Trava disciplinar ===
        self._stop_classica_hoje: bool = False
        self._stop_pedala_hoje: bool = False
        
        # === Buffers ===
        self._last_10_ranges: List[float] = []
        self._bars_buffer: List[Bar] = []
        self._prs_list: List[PRLevel] = []
        self._pr_prices: List[float] = []

    # ================================================================
    # ON_BAR — LÓGICA PRINCIPAL
    # ================================================================

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Lógica principal da SM4 Pedala Robinho.
        
        Fluxo:
        1. Atualizar buffers.
        2. Se IDLE: Detectar barra 10Q no extremo do range → armar.
        3. Se ARMED: Aguardar descredenciamento (1-3 barras) → entrar.
        4. Se POSITIONED: Gestão (stop fixo, alvo fixo, sem breakeven precoce).
        
        [FONTE]: CI_SM4_PEDALA_ROBINHO.md, seção MÁQUINA DE ESTADOS
        """
        # Atualizar buffers
        self._last_10_ranges.append(bar.range_size)
        if len(self._last_10_ranges) > 10:
            self._last_10_ranges.pop(0)
        
        self._bars_buffer.append(bar)
        if len(self._bars_buffer) > REGIME_BUFFER_SIZE:
            self._bars_buffer.pop(0)
        
        # Construir PRs
        self._prs_list = build_pr_list(bar, indicators)
        self._pr_prices = get_pr_prices(self._prs_list)
        
        # === ESTADO IDLE: Procurar barra 10Q ===
        if self.state == State.IDLE and self.can_trade():
            self._check_barra_10q(bar, indicators)
        
        # === ESTADO ARMED: Aguardar descredenciamento ===
        elif self.state == State.ARMED:
            self._process_armed(bar, indicators)
        
        # === ESTADO POSITIONED: Sem gestão ativa (stop/alvo fixos) ===
        elif self.state == State.POSITIONED:
            pass  # Execution Engine gerencia

    # ================================================================
    # DETECÇÃO DA BARRA 10Q (ISCA)
    # ================================================================

    def _check_barra_10q(self, bar: Bar, indicators: Indicators) -> None:
        """
        Detecta barra 10Q (isca extrema) no extremo do range.
        
        Critérios:
        1. É candle de força com assimetria ≥ 2.5× a média das últimas 10.
        2. Corpo ≥ 75% (cheia, sem pavios grandes).
        3. Está no extremo do range (perto de um PR).
        4. Rompeu um PR (falso rompimento potencial).
        
        [FONTE]: CI_SM4_PEDALA_ROBINHO.md, seção DICIONÁRIO (is_barra_10Q)
        """
        # Gate Absorção: instâncias 4.3/4.4 estão BLOQUEADAS até implementação
        # [GATE_CEREBRO_PENDENTE] — não gerar trades sem confirmação de fluxo
        # [FONTE]: CI_SM4_PEDALA_ROBINHO.md, seção 4.3/4.4
        if self.gate_absorcao_enabled:
            return  # Bloqueado até que detect_iceberg_order() seja implementado
        
        # Veto: regime inválido (abertura ou notícia)
        for start_h, end_h in VETO_HORARIOS:
            if start_h <= bar.time_start <= end_h:
                return
        
        # Verificar regime inválido (volatilidade extrema)
        if len(self._bars_buffer) >= 10:
            regime = classify_regime(
                bars=self._bars_buffer,
                indicators=indicators,
            )
            if regime.regime == MarketRegime.INVALID:
                return
        
        # Verificar se é barra 10Q
        recent_ranges = self._last_10_ranges[:-1] if len(self._last_10_ranges) > 1 else []
        
        if len(recent_ranges) < 5:
            return
        
        # Critério 1: É candle de força extremo
        result = is_candle_forca(
            bar=bar,
            recent_ranges=recent_ranges,
            prs_list=self._pr_prices,
            min_body_pct=BODY_RATIO_10Q,
            range_multiplier=self.limiar_assimetria,
            min_range_pts=self.min_range_10q,
        )
        
        if not result.is_valid:
            return
        
        # Critério 2: Verificar se rompeu um PR (falso rompimento potencial)
        pr_rompido = self._find_pr_rompido(bar, result.direction)
        if pr_rompido is None:
            return
        
        # Critério 3: Verificar se está no extremo do range
        # (a barra 10Q deve estar perto de um extremo — não no meio)
        if not self._is_extremo_de_range(bar, indicators):
            return
        
        # Trava disciplinar: se já tomou stop na Clássica E no Pedala hoje
        if self._stop_classica_hoje and self._stop_pedala_hoje:
            return
        
        # Armar
        self._barra_10q = bar
        self._barra_10q_direction = result.direction
        self._candles_pos_10q = []
        self._pr_rompido = pr_rompido
        self._extremo_falha = bar.high if result.direction == 1 else bar.low
        self.state = State.ARMED

    # ================================================================
    # PROCESSAMENTO ARMED (aguardando descredenciamento)
    # ================================================================

    def _process_armed(self, bar: Bar, indicators: Indicators) -> None:
        """
        Enquanto ARMED, aguarda o descredenciamento (1-3 barras):
        - O mercado deve reverter e fechar além do OPEN da 10Q.
        - Se não reverter em 3 barras, abortar.
        
        [FONTE]: CI_SM4_PEDALA_ROBINHO.md, seção GATILHO E VETOS
        """
        if self._barra_10q is None:
            return
        
        self._candles_pos_10q.append(bar)
        
        # Atualizar extremo da falha (pode expandir nas barras seguintes)
        if self._barra_10q_direction == 1:
            if bar.high > self._extremo_falha:
                self._extremo_falha = bar.high
        else:
            if bar.low < self._extremo_falha:
                self._extremo_falha = bar.low
        
        # Verificar descredenciamento (engolfo)
        descredenciado = self._is_descredenciamento(bar)
        
        if descredenciado:
            # Confirmar falso rompimento
            if not self._confirm_falso_rompimento():
                self._abort_setup()
                return
            
            # Calcular stop e alvo
            trade_direction = -self._barra_10q_direction  # CONTRA a 10Q
            
            # Stop = extremo do falso rompimento + 1 tick
            if trade_direction == 1:
                # Comprando (contra 10Q bearish) → stop abaixo do extremo
                stop_price = self._extremo_falha - self.tick_size
            else:
                # Vendendo (contra 10Q bullish) → stop acima do extremo
                stop_price = self._extremo_falha + self.tick_size
            
            # Verificar risco máximo
            entry_price = bar.close  # MARKET no fechamento
            risco_pts = abs(entry_price - stop_price)
            
            if risco_pts > self.max_risco_pts:
                self._abort_setup()
                return
            
            if risco_pts <= 0:
                self._abort_setup()
                return
            
            # Alvo = próximo PR na direção do trade
            target_pr = find_target_pr(
                self._prs_list, entry_price, trade_direction, min_distance=0
            )
            
            if target_pr is None:
                # Sem PR → usar 2× o risco como alvo
                if trade_direction == 1:
                    alvo = entry_price + (risco_pts * PARAM_TARGET_PAYOFF)
                else:
                    alvo = entry_price - (risco_pts * PARAM_TARGET_PAYOFF)
            else:
                alvo = target_pr.price
            
            # Verificar payoff mínimo
            retorno = abs(alvo - entry_price)
            payoff = retorno / risco_pts
            
            if payoff < PARAM_MIN_PAYOFF:
                self._abort_setup()
                return
            
            # Verificar direção permitida
            if trade_direction not in self.allowed_directions:
                self._abort_setup()
                return
            
            # Submeter ordem MARKET (entrada imediata)
            order = Order(
                instance_id=self.instance_id,
                direction=trade_direction,
                order_type=OrderType.MARKET,
                qty=self.lot_size,
                price=0.0,  # MARKET
                stop_loss=stop_price,
                take_profit=alvo,
                bars_valid=0,  # MARKET preenche na próxima barra (sem expiração)
            )
            
            self.submit_order(order)
        
        # Timeout: se passou 3 barras sem descredenciamento, abortar
        elif len(self._candles_pos_10q) >= self.max_candles_falha:
            self._abort_setup()

    # ================================================================
    # VERIFICAÇÕES AUXILIARES
    # ================================================================

    def _is_descredenciamento(self, bar: Bar) -> bool:
        """
        Verifica se houve descredenciamento (engolfo):
        - Se a 10Q era bullish: o close atual deve ser < open da 10Q.
        - Se a 10Q era bearish: o close atual deve ser > open da 10Q.
        
        [FONTE]: CI_SM4_PEDALA_ROBINHO.md, seção DICIONÁRIO (is_descredenciamento)
        """
        if self._barra_10q is None:
            return False
        
        if self._barra_10q_direction == 1:
            # 10Q era bullish → descredenciamento = close < open da 10Q
            return bar.close < self._barra_10q.open
        else:
            # 10Q era bearish → descredenciamento = close > open da 10Q
            return bar.close > self._barra_10q.open

    def _confirm_falso_rompimento(self) -> bool:
        """
        Confirma que a 10Q rompeu um PR e o mercado devolveu.
        
        [FONTE]: CI_SM4_PEDALA_ROBINHO.md, seção DICIONÁRIO (is_falso_rompimento)
        """
        if self._barra_10q is None:
            return False
        
        # A 10Q deve ter ultrapassado o PR
        if self._barra_10q_direction == 1:
            # 10Q bullish rompeu PR para cima → preço deve ter voltado abaixo
            return self._barra_10q.high > self._pr_rompido
        else:
            # 10Q bearish rompeu PR para baixo → preço deve ter voltado acima
            return self._barra_10q.low < self._pr_rompido

    def _find_pr_rompido(self, bar: Bar, direction: int) -> Optional[float]:
        """
        Encontra o PR que a barra 10Q rompeu.
        Retorna o preço do PR mais próximo que foi ultrapassado.
        """
        if not self._pr_prices:
            return None
        
        if direction == 1:
            # Bullish: procura PR abaixo do high que foi ultrapassado
            prs_below_high = [p for p in self._pr_prices if p < bar.high and p > bar.open]
            if prs_below_high:
                return max(prs_below_high)  # O PR mais alto que foi rompido
        else:
            # Bearish: procura PR acima do low que foi ultrapassado
            prs_above_low = [p for p in self._pr_prices if p > bar.low and p < bar.open]
            if prs_above_low:
                return min(prs_above_low)  # O PR mais baixo que foi rompido
        
        return None

    def _is_extremo_de_range(self, bar: Bar, indicators: Indicators) -> bool:
        """
        Verifica se a barra está no extremo do range (terço superior ou inferior).
        Usa Bollinger Bands como proxy.
        
        [FONTE]: CI_SM4_PEDALA_ROBINHO.md, seção MÁQUINA DE ESTADOS (is_extremo_de_range)
        """
        if indicators.bollinger_upper == 0 or indicators.bollinger_lower == 0:
            return True  # Se não tem Bollinger, aceita
        
        bb_range = indicators.bollinger_upper - indicators.bollinger_lower
        if bb_range <= 0:
            return True
        
        # Terço superior ou inferior
        terco = bb_range / 3.0
        
        if bar.close > (indicators.bollinger_upper - terco):
            return True  # Terço superior
        if bar.close < (indicators.bollinger_lower + terco):
            return True  # Terço inferior
        
        return False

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
        """Quando a posição fecha, registra para trava disciplinar."""
        super().on_position_closed(trade)
        
        # Trava disciplinar: registrar stop no Pedala
        if trade.exit_reason == ExitReason.STOP:
            self._stop_pedala_hoje = True
        
        self._reset_setup_state()

    def on_day_start(self, current_date) -> None:
        """Reset diário — limpa trava disciplinar."""
        super().on_day_start(current_date)
        self._reset_setup_state()
        self._last_10_ranges = []
        self._stop_classica_hoje = False
        self._stop_pedala_hoje = False

    # ================================================================
    # INTERFACE COM PORTFOLIO MANAGER (trava disciplinar)
    # ================================================================

    def notify_classica_stop(self) -> None:
        """
        Chamado pelo Portfolio Manager quando a SM1 toma stop.
        Ativa a trava disciplinar cruzada.
        
        [FONTE]: CI_SM4_PEDALA_ROBINHO.md, Veto 5
        """
        self._stop_classica_hoje = True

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
        self._barra_10q = None
        self._barra_10q_direction = 0
        self._candles_pos_10q = []
        self._pr_rompido = 0.0
        self._extremo_falha = 0.0


# ================================================================
# FÁBRICA DE INSTÂNCIAS
# ================================================================

def create_sm4_instances() -> List[BaseStrategy]:
    """
    Cria todas as 4 instâncias da SM4 Pedala Robinho.
    
    Returns:
        Lista com 4 instâncias configuradas.
    """
    instances = []
    
    # 4.1 — Pedala Robinho em Range WIN
    instances.append(SM4Base({
        'id': 'SM4_1_PEDALA_RANGE_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 1,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM4.1 — Pedala Robinho em Range (WIN)',
        'params': {
            'gate_absorcao': False,
            'limiar_assimetria': RANGE_MULTIPLIER_10Q,
        },
    }))
    
    # 4.2 — Pedala Robinho em Range WDO
    instances.append(SM4Base({
        'id': 'SM4_2_PEDALA_RANGE_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 1,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM4.2 — Pedala Robinho em Range (WDO)',
        'params': {
            'gate_absorcao': False,
            'limiar_assimetria': RANGE_MULTIPLIER_10Q,
        },
    }))
    
    # 4.3 — Pedala + Absorção F1 WIN [GATE DESLIGADO]
    instances.append(SM4Base({
        'id': 'SM4_3_PEDALA_ABSORCAO_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 1,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM4.3 — Pedala + Absorção F1 (WIN) [GATE DESLIGADO]',
        'params': {
            'gate_absorcao': True,
            'limiar_assimetria': RANGE_MULTIPLIER_10Q,
        },
    }))
    
    # 4.4 — Pedala + Absorção F1 WDO [GATE DESLIGADO]
    instances.append(SM4Base({
        'id': 'SM4_4_PEDALA_ABSORCAO_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 1,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM4.4 — Pedala + Absorção F1 (WDO) [GATE DESLIGADO]',
        'params': {
            'gate_absorcao': True,
            'limiar_assimetria': RANGE_MULTIPLIER_10Q,
        },
    }))
    
    return instances
