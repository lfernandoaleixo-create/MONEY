"""
SM3 — Momentum (5 instâncias)
=====================================
Tradução fiel do CI_SM3_MOMENTUM.md para código Python.

Instâncias:
  3.1  Momentum Reteste (Voltadinha) — WIN
  3.2  Momentum Reteste (Voltadinha) — WDO
  3.3  Momentum Fechamento (Susto) — WIN
  3.4  Momentum Fechamento (Susto) — WDO
  3.5  Momentum + Lotes Clonados — WIN/WDO

Decisões de Design:
- O Momentum é um setup de CONTINUAÇÃO: opera a favor do candle assimétrico.
- Instâncias 3.1/3.2 (Voltadinha) operam INTRA-BARRA. Como temos dados M5,
  usamos um PROXY: se a barra tem pavio contra ≤ 30% E rompeu PR, consideramos
  que a voltadinha ocorreu. Isso é uma LIMITAÇÃO declarada no Blueprint V4.
- Instâncias 3.3/3.4 (Susto) operam no FECHAMENTO da barra — sem limitação.
- Instância 3.5 (Lotes Clonados) adiciona posição se a barra seguinte continua.
- Stop = FINANCEIRO FIXO (não técnico). Calculado em pontos.
- Alvo = 2:1 do stop (matemático, não técnico).
- Parcial em 1:1 (50% da posição).

LIMITAÇÃO DECLARADA: As instâncias 3.1/3.2 usam proxy M5 para a voltadinha.
O resultado será pessimista (perde trades que só seriam visíveis em M1/tick).
Isso é ESPERADO e documentado no Blueprint V4, Cap. 8.

[FONTE]: CI_SM3_MOMENTUM.md — Todas as regras rastreáveis.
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
from helpers.regime_classifier import classify_regime, MarketRegime
from helpers.pr_calculator import build_pr_list, get_pr_prices, PRLevel


# ================================================================
# CONSTANTES DA SM3
# ================================================================

# Assimetria (quebra de padrão de tamanho)
PARAM_LIMIAR_ASSIMETRIA = 2.0  # 2× a média das últimas 10

# Stop financeiro fixo (em pontos)
WIN_STOP_FINANCEIRO = 150  # 150 pontos WIN = R$ 30,00 por lote
WDO_STOP_FINANCEIRO = 7.0  # 7 pontos WDO = R$ 70,00 por lote

# Voltadinha (proxy M5)
PARAM_MAX_VOLTADINHA_PCT = 0.30  # Pavio contra ≤ 30% da amplitude

# Movimento climático (filtro de notícia)
WIN_MAX_AMPLITUDE_CLIMATICA = 1000  # pontos
WDO_MAX_AMPLITUDE_CLIMATICA = 50.0  # pontos

# Score 4 Tiques (mínimo para Susto)
MIN_SCORE_4_TIQUES = 3

# Alvo
PAYOFF_RATIO = 2.0  # Alvo = 2× o stop
PARCIAL_1_1_PCT = 0.50  # 50% no 1:1

# Time stop
DEFAULT_TIME_STOP = 10  # 10 barras = 50 minutos (setup rápido)

# Buffer
REGIME_BUFFER_SIZE = 15


# ================================================================
# CLASSE BASE SM3
# ================================================================

class SM3Base(BaseStrategy):
    """
    Classe base para todas as instâncias da SM3 Momentum.
    
    Lógica:
    1. Detectar candle assimétrico (amplitude > 2× a média).
    2. Verificar que não é climático (notícia).
    3. Verificar rompimento de PR.
    4. Entrar na direção do momentum.
    5. Stop = financeiro fixo (não técnico).
    6. Alvo = 2:1 do stop.
    
    [FONTE]: CI_SM3_MOMENTUM.md
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros específicos SM3 ===
        self.entry_type: str = config.get('params', {}).get('entry_type', 'voltadinha')
        self.lotes_clonados: bool = config.get('params', {}).get('lotes_clonados', False)
        self.limiar_assimetria: float = config.get('params', {}).get(
            'limiar_assimetria', PARAM_LIMIAR_ASSIMETRIA
        )
        self.max_voltadinha_pct: float = config.get('params', {}).get(
            'max_voltadinha_pct', PARAM_MAX_VOLTADINHA_PCT
        )
        
        # Parâmetros por ativo
        if self.asset == Asset.WIN:
            self.stop_financeiro = config.get('params', {}).get(
                'stop_financeiro', WIN_STOP_FINANCEIRO
            )
            self.max_amplitude_climatica = WIN_MAX_AMPLITUDE_CLIMATICA
            self.tick_size = 5
        else:
            self.stop_financeiro = config.get('params', {}).get(
                'stop_financeiro', WDO_STOP_FINANCEIRO
            )
            self.max_amplitude_climatica = WDO_MAX_AMPLITUDE_CLIMATICA
            self.tick_size = 0.5
        
        # === Estado interno SM3 ===
        self._candle_assimetrico: Optional[Bar] = None
        self._direction: int = 0
        self._entry_price: float = 0.0
        self._parcial_executada: bool = False
        self._lote_clonado_adicionado: bool = False
        self._bars_since_entry: int = 0  # Contador de barras desde a entrada
        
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
        Lógica principal da SM3 Momentum.
        
        Fluxo:
        1. Atualizar buffers.
        2. Se IDLE: Detectar candle assimétrico → entrar (ou armar).
        3. Se POSITIONED: Gestão de parcial e lotes clonados.
        
        [FONTE]: CI_SM3_MOMENTUM.md, seção MÁQUINA DE ESTADOS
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
        
        # === ESTADO IDLE: Procurar candle assimétrico ===
        if self.state == State.IDLE and self.can_trade():
            self._check_momentum(bar, indicators)
        
        # === ESTADO POSITIONED: Gestão (parcial + lotes clonados) ===
        elif self.state == State.POSITIONED:
            self._manage_position(bar, indicators)

    # ================================================================
    # DETECÇÃO DE MOMENTUM
    # ================================================================

    def _check_momentum(self, bar: Bar, indicators: Indicators) -> None:
        """
        Detecta candle assimétrico e verifica condições de entrada.
        
        [FONTE]: CI_SM3_MOMENTUM.md, seção GATILHO E VETOS
        """
        # Precisa de histórico suficiente
        if len(self._last_10_ranges) < 5:
            return
        
        recent_ranges = self._last_10_ranges[:-1]
        
        # 1. Verificar assimetria (amplitude > limiar × média)
        avg_range = sum(recent_ranges) / len(recent_ranges) if recent_ranges else 0
        if avg_range <= 0:
            return
        
        assimetria = bar.range_size / avg_range
        if assimetria < self.limiar_assimetria:
            return
        
        # 2. Verificar que NÃO é climático (notícia)
        if bar.range_size > self.max_amplitude_climatica:
            return
        
        # 3. Determinar direção do momentum
        if bar.close > bar.open:
            direction = 1  # Bullish
        elif bar.close < bar.open:
            direction = -1  # Bearish
        else:
            return  # Doji — sem momentum
        
        # 4. Verificar direção permitida
        if direction not in self.allowed_directions:
            return
        
        # 5. Verificar rompimento de PR
        rompeu_pr = self._check_rompimento_pr(bar, direction)
        if not rompeu_pr:
            return
        
        # 6. Aplicar lógica específica por tipo de entrada
        if self.entry_type == 'voltadinha':
            self._try_entry_voltadinha(bar, direction)
        elif self.entry_type == 'susto':
            self._try_entry_susto(bar, direction)

    def _try_entry_voltadinha(self, bar: Bar, direction: int) -> None:
        """
        Entrada tipo Voltadinha (proxy M5):
        - A barra deve ter pavio CONTRA ≤ 30% da amplitude.
        - Isso indica que houve reteste (voltadinha) e retomada.
        
        LIMITAÇÃO: Proxy M5. O CI original opera intra-barra (tick-by-tick).
        
        [FONTE]: CI_SM3_MOMENTUM.md, seção 3.1/3.2 (Gatilho 1: A Voltadinha)
        """
        # Calcular pavio contra
        if direction == 1:
            # Bullish: pavio contra = bottom wick
            pavio_contra = bar.open - bar.low if bar.open > bar.low else 0
        else:
            # Bearish: pavio contra = top wick
            pavio_contra = bar.high - bar.open if bar.high > bar.open else 0
        
        # Verificar se o pavio contra é pequeno (voltadinha válida)
        if bar.range_size <= 0:
            return
        
        pavio_pct = pavio_contra / bar.range_size
        if pavio_pct > self.max_voltadinha_pct:
            return  # Voltadinha muito profunda — veto
        
        # Entrada MARKET (proxy: no close da barra)
        self._submit_momentum_entry(bar, direction)

    def _try_entry_susto(self, bar: Bar, direction: int) -> None:
        """
        Entrada tipo Susto (fechamento):
        - A barra já fechou e é assimétrica.
        - Exige score ≥ 3 dos 4 Tiques.
        
        [FONTE]: CI_SM3_MOMENTUM.md, seção 3.3/3.4
        """
        # Calcular Score 4 Tiques
        score = self._score_4_tiques(bar, direction)
        
        if score < MIN_SCORE_4_TIQUES:
            return
        
        # Entrada MARKET no fechamento
        self._submit_momentum_entry(bar, direction)

    def _submit_momentum_entry(self, bar: Bar, direction: int) -> None:
        """Submete a ordem de entrada do Momentum."""
        entry_price = bar.close
        
        # Stop financeiro fixo
        if direction == 1:
            stop_price = entry_price - self.stop_financeiro
            alvo = entry_price + (self.stop_financeiro * PAYOFF_RATIO)
        else:
            stop_price = entry_price + self.stop_financeiro
            alvo = entry_price - (self.stop_financeiro * PAYOFF_RATIO)
        
        # Submeter ordem MARKET
        order = Order(
            instance_id=self.instance_id,
            direction=direction,
            order_type=OrderType.MARKET,
            qty=self.lot_size,
            price=0.0,  # MARKET
            stop_loss=stop_price,
            take_profit=alvo,
            bars_valid=0,  # MARKET preenche na próxima barra (sem expiração)
        )
        
        self._direction = direction
        self._candle_assimetrico = bar
        self._parcial_executada = False
        self._lote_clonado_adicionado = False
        self.submit_order(order)

    # ================================================================
    # GESTÃO DE POSIÇÃO
    # ================================================================

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """
        Gestão da posição:
        1. Parcial em 1:1 (50%).
        2. Lotes clonados (se habilitado e barra seguinte continua forte).
        
        [FONTE]: CI_SM3_MOMENTUM.md, seção GESTÃO E SIZING
        """
        if self._entry_price <= 0:
            return
        
        # Incrementar contador de barras desde a entrada
        self._bars_since_entry += 1
        
        # Parcial 1:1 (50%) — mover stop para breakeven após atingir 1:1
        # [FONTE]: CI_SM3_MOMENTUM.md, linhas 108-112
        if not self._parcial_executada:
            alvo_parcial = self._entry_price + (self.stop_financeiro * self._direction)
            if self._direction == 1 and bar.high >= alvo_parcial:
                # Atingiu 1:1 — mover stop para breakeven (simula parcial)
                self.update_stop(self._entry_price)
                self._parcial_executada = True
            elif self._direction == -1 and bar.low <= alvo_parcial:
                self.update_stop(self._entry_price)
                self._parcial_executada = True
        
        # Lotes clonados (instância 3.5) — APENAS na primeira barra após entrada
        # [FONTE]: CI_SM3_MOMENTUM.md, linhas 144-149
        if self.lotes_clonados and not self._lote_clonado_adicionado:
            if self._bars_since_entry == 1:
                self._check_lotes_clonados(bar)
            elif self._bars_since_entry > 1:
                # Passou a janela — não pode mais clonar
                self._lote_clonado_adicionado = True  # Marca como "oportunidade perdida"

    def _check_lotes_clonados(self, bar: Bar) -> None:
        """
        Verifica se a barra seguinte continua forte para adicionar lote clonado.
        
        [FONTE]: CI_SM3_MOMENTUM.md, seção 3.5 (Lotes Clonados)
        """
        if self._candle_assimetrico is None:
            return
        
        # A barra atual deve ser a PRÓXIMA após a entrada
        # Verificar se continua na mesma direção com força
        if self._direction == 1:
            continua_forte = (bar.close > bar.open) and (bar.body_size > bar.range_size * 0.60)
        else:
            continua_forte = (bar.close < bar.open) and (bar.body_size > bar.range_size * 0.60)
        
        if continua_forte:
            # Adicionar lote clonado (mesma direção, stop ajustado)
            clone_order = Order(
                instance_id=self.instance_id,
                direction=self._direction,
                order_type=OrderType.MARKET,
                qty=self.lot_size,
                price=0.0,
                stop_loss=self._entry_price,  # Stop do clone = entrada original (breakeven)
                take_profit=0.0,  # Sem alvo fixo — sai com o lote principal
                bars_valid=0,  # MARKET preenche na próxima barra (sem expiração)
            )
            self.submit_order(clone_order)
            self._lote_clonado_adicionado = True

    # ================================================================
    # SCORE 4 TIQUES
    # ================================================================

    def _score_4_tiques(self, bar: Bar, direction: int) -> int:
        """
        Calcula o Score 4 Tiques do candle:
        1. Assimétrico (já verificado antes de chamar)
        2. Rompimento de PR
        3. Fechamento forte (close no terço extremo)
        4. Preenchimento sólido (corpo ≥ 70%)
        
        [FONTE]: CI_SM3_MOMENTUM.md, seção DICIONÁRIO (score_4_tiques)
        """
        score = 1  # Tique 1: Assimétrico (já confirmado)
        
        # Tique 2: Rompimento de PR
        if self._check_rompimento_pr(bar, direction):
            score += 1
        
        # Tique 3: Fechamento forte (close no terço extremo da barra)
        if bar.range_size > 0:
            if direction == 1:
                # Bullish: close deve estar no terço superior
                pct_from_low = (bar.close - bar.low) / bar.range_size
                if pct_from_low >= 0.67:
                    score += 1
            else:
                # Bearish: close deve estar no terço inferior
                pct_from_high = (bar.high - bar.close) / bar.range_size
                if pct_from_high >= 0.67:
                    score += 1
        
        # Tique 4: Preenchimento sólido (corpo ≥ 70%)
        if bar.range_size > 0:
            body_pct = bar.body_size / bar.range_size
            if body_pct >= 0.70:
                score += 1
        
        return score

    # ================================================================
    # VERIFICAÇÃO DE ROMPIMENTO DE PR
    # ================================================================

    def _check_rompimento_pr(self, bar: Bar, direction: int) -> bool:
        """
        Verifica se a barra rompeu algum PR na direção do trade.
        
        [FONTE]: CI_SM3_MOMENTUM.md, seção DICIONÁRIO (rompimento_de_PR)
        """
        if not self._pr_prices:
            return False
        
        if direction == 1:
            # Bullish: high deve ter ultrapassado algum PR
            for pr in self._pr_prices:
                if bar.open < pr <= bar.high:
                    return True
        else:
            # Bearish: low deve ter ultrapassado algum PR
            for pr in self._pr_prices:
                if bar.low <= pr < bar.open:
                    return True
        
        return False

    # ================================================================
    # CALLBACKS
    # ================================================================

    def on_order_filled(self, order: Order, fill_price: float) -> None:
        """Registra a entrada."""
        super().on_order_filled(order, fill_price)
        if self._entry_price == 0.0:
            self._entry_price = fill_price

    def on_order_expired(self, order: Order) -> None:
        """Quando a ordem expira, reseta."""
        super().on_order_expired(order)
        self._reset_setup_state()

    def on_position_closed(self, trade: Trade) -> None:
        """Quando a posição fecha, reseta."""
        super().on_position_closed(trade)
        self._reset_setup_state()

    def on_day_start(self, current_date) -> None:
        """Reset diário."""
        super().on_day_start(current_date)
        self._reset_setup_state()
        self._last_10_ranges = []

    # ================================================================
    # HELPERS
    # ================================================================

    def _reset_setup_state(self) -> None:
        """Reseta o estado interno do setup."""
        self._candle_assimetrico = None
        self._direction = 0
        self._entry_price = 0.0
        self._parcial_executada = False
        self._lote_clonado_adicionado = False
        self._bars_since_entry = 0


# ================================================================
# FÁBRICA DE INSTÂNCIAS
# ================================================================

def create_sm3_instances() -> List[BaseStrategy]:
    """
    Cria todas as 5 instâncias da SM3 Momentum.
    
    Returns:
        Lista com 5 instâncias configuradas.
    """
    instances = []
    
    # 3.1 — Momentum Reteste (Voltadinha) WIN
    instances.append(SM3Base({
        'id': 'SM3_1_MOMENTUM_VOLTADINHA_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM3.1 — Momentum Voltadinha (WIN) [PROXY M5]',
        'params': {
            'entry_type': 'voltadinha',
            'lotes_clonados': False,
            'limiar_assimetria': PARAM_LIMIAR_ASSIMETRIA,
            'max_voltadinha_pct': PARAM_MAX_VOLTADINHA_PCT,
            'stop_financeiro': WIN_STOP_FINANCEIRO,
        },
    }))
    
    # 3.2 — Momentum Reteste (Voltadinha) WDO
    instances.append(SM3Base({
        'id': 'SM3_2_MOMENTUM_VOLTADINHA_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM3.2 — Momentum Voltadinha (WDO) [PROXY M5]',
        'params': {
            'entry_type': 'voltadinha',
            'lotes_clonados': False,
            'limiar_assimetria': PARAM_LIMIAR_ASSIMETRIA,
            'max_voltadinha_pct': PARAM_MAX_VOLTADINHA_PCT,
            'stop_financeiro': WDO_STOP_FINANCEIRO,
        },
    }))
    
    # 3.3 — Momentum Fechamento (Susto) WIN
    instances.append(SM3Base({
        'id': 'SM3_3_MOMENTUM_SUSTO_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM3.3 — Momentum Susto (WIN)',
        'params': {
            'entry_type': 'susto',
            'lotes_clonados': False,
            'limiar_assimetria': PARAM_LIMIAR_ASSIMETRIA,
            'stop_financeiro': WIN_STOP_FINANCEIRO,
        },
    }))
    
    # 3.4 — Momentum Fechamento (Susto) WDO
    instances.append(SM3Base({
        'id': 'SM3_4_MOMENTUM_SUSTO_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM3.4 — Momentum Susto (WDO)',
        'params': {
            'entry_type': 'susto',
            'lotes_clonados': False,
            'limiar_assimetria': PARAM_LIMIAR_ASSIMETRIA,
            'stop_financeiro': WDO_STOP_FINANCEIRO,
        },
    }))
    
    # 3.5 — Momentum + Lotes Clonados WIN (instância avançada)
    instances.append(SM3Base({
        'id': 'SM3_5_MOMENTUM_CLONADOS_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM3.5 — Momentum + Lotes Clonados (WIN)',
        'params': {
            'entry_type': 'susto',
            'lotes_clonados': True,
            'limiar_assimetria': PARAM_LIMIAR_ASSIMETRIA,
            'stop_financeiro': WIN_STOP_FINANCEIRO,
        },
    }))
    
    return instances
