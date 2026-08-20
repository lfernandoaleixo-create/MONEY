"""
Modelos de Dados do Framework de Backtest — Projeto MONEY
=========================================================
Conforme Blueprint V4 (Capítulo 2), auditado em 19/07/2026.

Todas as estruturas de dados fundamentais do engine estão aqui:
- Bar: Representação de uma barra M5 (21 campos do Parquet + derivados)
- Order: Intenção de negociação
- Position: Trade ativo no mercado
- Trade: Posição encerrada (resultado final)
"""

from dataclasses import dataclass, field
from datetime import date, time, datetime
from enum import Enum
from typing import Optional
import uuid


# ============================================================
# ENUMS
# ============================================================

class OrderType(Enum):
    """Tipos de ordem suportados pelo Execution Engine."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"  # Ativa no stop, preenche no limite


class OrderStatus(Enum):
    """Ciclo de vida de uma ordem."""
    PENDING = "PENDING"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class State(Enum):
    """Máquina de estados padrão da BaseStrategy."""
    IDLE = "IDLE"
    ARMED = "ARMED"
    POSITIONED = "POSITIONED"
    FINISHED = "FINISHED"
    # Estados estendidos (subclasses)
    COUNTING = "COUNTING"               # SM11: conta pushes
    SPIKE_DETECTED = "SPIKE_DETECTED"   # SM12: spike inicial
    CHANNEL_TIGHT = "CHANNEL_TIGHT"     # SM12: canal apertado
    CHANNEL_BROAD = "CHANNEL_BROAD"     # SM12: canal largo
    TREND_EXHAUSTED = "TREND_EXHAUSTED" # SM10: tendência exausta
    TL_BREAK_CONFIRMED = "TL_BREAK_CONFIRMED"  # SM10: trendline rompida
    TEST_IN_PROGRESS = "TEST_IN_PROGRESS"      # SM10: teste em andamento


class Asset(Enum):
    """Ativos suportados."""
    WIN = "WIN"
    WDO = "WDO"


class ExitReason(Enum):
    """Motivos de encerramento de posição."""
    STOP = "STOP"
    TARGET = "TARGET"
    TIME_STOP = "TIME_STOP"
    END_OF_DAY = "END_OF_DAY"
    REVERSAL = "REVERSAL"
    MANUAL = "MANUAL"
    HANDOFF = "HANDOFF"


# ============================================================
# CONSTANTES DE CONTRATO (B3)
# ============================================================

class ContractSpecs:
    """Especificações dos contratos futuros mini da B3."""

    WIN_TICK_SIZE = 5           # Pontos por tick
    WIN_TICK_VALUE = 1.00       # R$ por tick por contrato
    WIN_POINT_VALUE = 0.20      # R$ por ponto por contrato
    WIN_COST_RT = 0.50          # R$ round-trip (emolumentos + corretagem)
    WIN_SLIPPAGE_TICKS = 1      # Ticks de slippage pessimista

    WDO_TICK_SIZE = 0.5         # Pontos por tick
    WDO_TICK_VALUE = 5.00       # R$ por tick por contrato
    WDO_POINT_VALUE = 10.00     # R$ por ponto por contrato
    WDO_COST_RT = 2.40          # R$ round-trip (emolumentos + corretagem)
    WDO_SLIPPAGE_TICKS = 1      # Ticks de slippage pessimista

    @classmethod
    def get_specs(cls, asset: Asset) -> dict:
        """Retorna as especificações para o ativo dado."""
        if asset == Asset.WIN:
            return {
                'tick_size': cls.WIN_TICK_SIZE,
                'tick_value': cls.WIN_TICK_VALUE,
                'point_value': cls.WIN_POINT_VALUE,
                'cost_rt': cls.WIN_COST_RT,
                'slippage_ticks': cls.WIN_SLIPPAGE_TICKS,
                'slippage_points': cls.WIN_TICK_SIZE * cls.WIN_SLIPPAGE_TICKS,
            }
        elif asset == Asset.WDO:
            return {
                'tick_size': cls.WDO_TICK_SIZE,
                'tick_value': cls.WDO_TICK_VALUE,
                'point_value': cls.WDO_POINT_VALUE,
                'cost_rt': cls.WDO_COST_RT,
                'slippage_ticks': cls.WDO_SLIPPAGE_TICKS,
                'slippage_points': cls.WDO_TICK_SIZE * cls.WDO_SLIPPAGE_TICKS,
            }
        else:
            raise ValueError(f"Ativo desconhecido: {asset}")


# ============================================================
# DATACLASSES PRINCIPAIS
# ============================================================

@dataclass
class Bar:
    """
    Representação de uma barra M5.
    Contém os 21 campos exatos do Parquet + propriedades derivadas.
    """
    # Campos do Parquet (21 campos)
    bar_date: date
    time_start: time
    time_end: time
    open: float
    high: float
    low: float
    close: float
    volume: int
    trades_count: int
    financial_vol: float
    aggressor_buy_qty: int
    aggressor_sell_qty: int
    delta: int
    rlp_qty: int
    auction_qty: int
    vwap_bar: float
    vwap_cumulative: float
    max_single_trade: int
    cum_delta: int
    bar_number: int
    empty_bar: bool

    # Propriedades derivadas
    @property
    def is_first_bar(self) -> bool:
        """True se é a primeira barra do dia."""
        return self.bar_number == 1

    @property
    def is_last_bar(self) -> bool:
        """True se é a última barra do dia (17:55 ou posterior)."""
        return self.time_start >= time(17, 55)

    @property
    def body_size(self) -> float:
        """Tamanho do corpo da barra (absoluto)."""
        return abs(self.close - self.open)

    @property
    def range_size(self) -> float:
        """Amplitude total da barra (High - Low)."""
        return self.high - self.low

    @property
    def is_bullish(self) -> bool:
        """True se a barra é de alta (close > open)."""
        return self.close > self.open

    @property
    def is_bearish(self) -> bool:
        """True se a barra é de baixa (close < open)."""
        return self.close < self.open

    @property
    def upper_wick(self) -> float:
        """Tamanho do pavio superior."""
        return self.high - max(self.open, self.close)

    @property
    def lower_wick(self) -> float:
        """Tamanho do pavio inferior."""
        return min(self.open, self.close) - self.low

    @property
    def timestamp(self) -> datetime:
        """Datetime combinado para ordenação."""
        return datetime.combine(self.bar_date, self.time_start)


@dataclass
class Order:
    """
    Representa uma intenção de negociação.
    Criada pela Strategy, aprovada pelo Portfolio Manager, executada pelo Execution Engine.
    """
    instance_id: str
    direction: int              # 1 (Compra) ou -1 (Venda)
    order_type: OrderType
    qty: int
    price: float                # Gatilho (para LIMIT/STOP). 0.0 para MARKET.
    limit_price: float = 0.0    # Preço limite (usado apenas se tipo for STOP_LIMIT)
    stop_loss: float = 0.0
    take_profit: float = 0.0
    bars_valid: int = 0         # 0 = GTC (Good Till Cancel)
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    status: OrderStatus = OrderStatus.PENDING
    oco_link_id: Optional[str] = None
    created_bar: int = 0        # bar_number em que a ordem foi criada
    bars_elapsed: int = 0       # Contador de barras desde criação

    def is_active(self) -> bool:
        """Retorna True se a ordem ainda pode ser preenchida."""
        return self.status == OrderStatus.PENDING


@dataclass
class Position:
    """
    Representa um trade ativo no mercado (posição aberta).
    Criada quando uma Order é preenchida. Encerrada quando stop/alvo/time_stop é atingido.
    """
    instance_id: str
    direction: int
    qty: int
    entry_price: float
    entry_time: datetime
    stop_loss: float
    take_profit: float
    asset: Asset
    order_id: str               # ID da ordem que gerou esta posição
    unrealized_pnl: float = 0.0
    max_favorable_excursion: float = 0.0   # MFE
    max_adverse_excursion: float = 0.0     # MAE
    bars_held: int = 0          # Barras desde a entrada
    original_stop_loss: float = 0.0  # Stop original (para cálculo de trailing 1R)

    def update_excursions(self, current_price: float):
        """Atualiza MFE e MAE com base no preço atual."""
        pnl_points = (current_price - self.entry_price) * self.direction
        if pnl_points > self.max_favorable_excursion:
            self.max_favorable_excursion = pnl_points
        if pnl_points < self.max_adverse_excursion:
            self.max_adverse_excursion = pnl_points


@dataclass
class Trade:
    """
    Representa uma posição executada e encerrada.
    É o resultado final — o que vai para o Metrics Engine e para o CSV de saída.
    """
    trade_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    instance_id: str = ""
    asset: Asset = Asset.WIN
    direction: int = 0
    entry_time: Optional[datetime] = None
    entry_price: float = 0.0
    exit_time: Optional[datetime] = None
    exit_price: float = 0.0
    qty: int = 0
    gross_pnl: float = 0.0
    net_pnl: float = 0.0
    exit_reason: ExitReason = ExitReason.STOP
    max_favorable_excursion: float = 0.0
    max_adverse_excursion: float = 0.0
    bars_held: int = 0
    commission: float = 0.0
    slippage_cost: float = 0.0


# ============================================================
# ESTRUTURAS AUXILIARES
# ============================================================

@dataclass
class MacroContext:
    """Dados macroeconômicos externos injetados diariamente."""
    ewz_close: Optional[float] = None
    dxy_close: Optional[float] = None
    di1f_close: Optional[float] = None
    sp500_close: Optional[float] = None
    date: Optional[date] = None


@dataclass
class DailyReference:
    """Pontos de Referência calculados no início de cada dia."""
    prev_close: float = 0.0         # Ajuste do dia anterior
    prev_high: float = 0.0          # Máxima do dia anterior
    prev_low: float = 0.0           # Mínima do dia anterior
    pivot: float = 0.0              # (H + L + C) / 3
    vwap_weekly: float = 0.0        # VWAP dos últimos 5 pregões
    vwap_monthly: float = 0.0       # VWAP dos últimos 22 pregões
    open_day: float = 0.0           # Open da 1a barra do dia (Gap Abertura = open_day - prev_close)


@dataclass
class Indicators:
    """Indicadores técnicos calculados pelo Data Engine a cada barra."""
    ema_9: float = 0.0
    ema_20: float = 0.0
    ema_21: float = 0.0
    ema_220: float = 0.0
    sma_200: float = 0.0            # SMA 200 períodos (PR de longo prazo)
    atr_14: float = 0.0
    atr_10: float = 0.0  # ATR período 10 (para stop adaptativo)
    bollinger_upper: float = 0.0
    bollinger_middle: float = 0.0
    bollinger_lower: float = 0.0
    poc: float = 0.0                # Point of Control (Volume Profile)
    value_area_high: float = 0.0
    value_area_low: float = 0.0
    is_trading_range: bool = False
    range_high: float = 0.0
    range_low: float = 0.0
    terco_superior: float = 0.0
    terco_inferior: float = 0.0
    daily_ref: DailyReference = field(default_factory=DailyReference)
    macro: MacroContext = field(default_factory=MacroContext)
    warmup_complete: bool = False   # True quando EMA(220) está válida
