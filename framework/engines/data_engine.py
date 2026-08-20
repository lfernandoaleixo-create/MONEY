"""
Data Engine — Módulo de Leitura e Indicadores
=============================================
Conforme Blueprint V4, Capítulo 7.

Responsabilidades:
1. Ler os Parquets M5 e instanciar objetos Bar.
2. Calcular indicadores dinâmicos (EMA, ATR, Bollinger, Volume Profile, PRs).
3. Gerenciar warm-up (só libera trading após 220 barras).
4. Detectar início/fim de dia (inclusive horário reduzido).
5. Calcular VWAP semanal/mensal com buffers rolling.
"""

import pandas as pd
import numpy as np
from datetime import date, time, datetime
from typing import List, Optional, Generator, Tuple
from collections import deque

try:
    from ..core.models import (
        Bar, Indicators, DailyReference, MacroContext, Asset
    )
except ImportError:
    from core.models import (
        Bar, Indicators, DailyReference, MacroContext, Asset
    )


class DataEngine:
    """
    Motor de dados do Framework de Backtest.
    Itera barra a barra sobre o Parquet e fornece indicadores atualizados.
    """

    # Períodos dos indicadores (conforme Blueprint V4, Cap. 7.2)
    EMA_PERIODS = [9, 20, 21, 220]
    ATR_PERIOD = 14
    BOLLINGER_PERIOD = 20
    BOLLINGER_STD = 2.0
    RANGE_LOOKBACK = 20  # Barras para detectar Trading Range
    WARMUP_BARS = 220    # Mínimo para EMA(220) ser válida

    def __init__(self, parquet_path: str, asset: Asset):
        """
        Inicializa o Data Engine.
        
        Args:
            parquet_path: Caminho para o arquivo Parquet M5.
            asset: Ativo (WIN ou WDO).
        """
        self.parquet_path = parquet_path
        self.asset = asset
        self.df: Optional[pd.DataFrame] = None
        self.bars_processed: int = 0
        self.current_date: Optional[date] = None

        # Buffers de indicadores
        self._ema_values = {p: 0.0 for p in self.EMA_PERIODS}
        self._ema_initialized = {p: False for p in self.EMA_PERIODS}
        self._ema_buffer = {p: [] for p in self.EMA_PERIODS}

        # ATR (período 14 - padrão)
        self._atr_value: float = 0.0
        self._atr_buffer: List[float] = []
        # ATR período 10 (para stop adaptativo)
        self._atr_10_value: float = 0.0
        self._atr_10_buffer: List[float] = []
        self._prev_close: Optional[float] = None

        # Bollinger
        self._bollinger_buffer: deque = deque(maxlen=self.BOLLINGER_PERIOD)

        # Volume Profile (reset diário)
        self._volume_profile: dict = {}  # {price_level: volume}

        # Range detection
        self._range_buffer: deque = deque(maxlen=self.RANGE_LOOKBACK)

        # Daily References (PRs)
        self._daily_highs: List[float] = []
        self._daily_lows: List[float] = []
        self._daily_closes: List[float] = []
        self._daily_volumes: List[float] = []
        self._daily_vwap_num: List[float] = []  # Σ(price × volume) por dia

        # VWAP semanal/mensal buffers
        self._vwap_weekly_buffer: deque = deque(maxlen=5)   # (sum_pv, sum_v)
        self._vwap_monthly_buffer: deque = deque(maxlen=22) # (sum_pv, sum_v)

        # Estado do dia atual
        self._day_high: float = 0.0
        self._day_low: float = float('inf')
        self._day_close: float = 0.0
        self._day_pv_sum: float = 0.0  # Σ(price × volume) do dia
        self._day_v_sum: float = 0.0   # Σ(volume) do dia

    def load(self) -> int:
        """
        Carrega o Parquet em memória.
        Se o DataFrame já estiver carregado (e.g., via monkey-patch), pula a leitura.
        
        Returns:
            Número total de barras carregadas.
        """
        if self.df is not None and len(self.df) > 0:
            return len(self.df)
        self.df = pd.read_parquet(self.parquet_path)
        # Garantir ordenação cronológica
        self.df = self.df.sort_values(['date', 'time_start']).reset_index(drop=True)
        return len(self.df)

    def iterate_bars(self) -> Generator[Tuple[Bar, Indicators, bool, bool], None, None]:
        """
        Iterador principal. Yield (bar, indicators, is_day_start, is_day_end) a cada barra.
        
        Yields:
            bar: Objeto Bar com os 21 campos.
            indicators: Objeto Indicators atualizado.
            is_day_start: True se é a primeira barra do dia.
            is_day_end: True se é a última barra do dia.
        """
        if self.df is None:
            raise RuntimeError("Parquet não carregado. Chame load() primeiro.")

        total_bars = len(self.df)

        for idx in range(total_bars):
            row = self.df.iloc[idx]
            bar = self._row_to_bar(row)

            # Detectar início de dia
            is_day_start = False
            if self.current_date is None or bar.bar_date != self.current_date:
                is_day_start = True
                self._on_new_day(bar.bar_date)
                self.current_date = bar.bar_date

            # Atualizar indicadores com a barra atual
            self._update_indicators(bar)

            # Detectar fim de dia (olhar próxima barra)
            is_day_end = False
            if bar.is_last_bar:
                is_day_end = True
            elif idx + 1 < total_bars:
                next_row = self.df.iloc[idx + 1]
                next_date = next_row['date'] if isinstance(next_row['date'], date) else pd.Timestamp(next_row['date']).date()
                if next_date != bar.bar_date:
                    is_day_end = True
            else:
                # Última barra do Parquet
                is_day_end = True

            # Atualizar estado do dia
            self._update_day_state(bar)

            # Se fim de dia, salvar referências para o próximo dia
            if is_day_end:
                self._on_day_end()

            # Incrementar contador ANTES de montar indicadores
            self.bars_processed += 1

            # Montar indicadores
            indicators = self._build_indicators()

            yield bar, indicators, is_day_start, is_day_end

    def _row_to_bar(self, row) -> Bar:
        """Converte uma linha do DataFrame em objeto Bar."""
        # Tratar tipos de data/hora
        bar_date = row['date'] if isinstance(row['date'], date) else pd.Timestamp(row['date']).date()
        time_start = row['time_start'] if isinstance(row['time_start'], time) else pd.Timestamp(row['time_start']).time()
        time_end = row['time_end'] if isinstance(row['time_end'], time) else pd.Timestamp(row['time_end']).time()

        return Bar(
            bar_date=bar_date,
            time_start=time_start,
            time_end=time_end,
            open=float(row['open']),
            high=float(row['high']),
            low=float(row['low']),
            close=float(row['close']),
            volume=int(row['volume']),
            trades_count=int(row['trades_count']),
            financial_vol=float(row['financial_vol']),
            aggressor_buy_qty=int(row['aggressor_buy_qty']),
            aggressor_sell_qty=int(row['aggressor_sell_qty']),
            delta=int(row['delta']),
            rlp_qty=int(row['rlp_qty']),
            auction_qty=int(row['auction_qty']),
            vwap_bar=float(row['vwap_bar']),
            vwap_cumulative=float(row['vwap_cumulative']),
            max_single_trade=int(row['max_single_trade']),
            cum_delta=int(row['cum_delta']),
            bar_number=int(row['bar_number']),
            empty_bar=bool(row['empty_bar']),
        )

    def _update_indicators(self, bar: Bar):
        """Atualiza todos os indicadores com os dados da barra atual."""
        close = bar.close

        # === EMAs ===
        for period in self.EMA_PERIODS:
            if not self._ema_initialized[period]:
                self._ema_buffer[period].append(close)
                if len(self._ema_buffer[period]) >= period:
                    # Inicializar com SMA
                    self._ema_values[period] = sum(self._ema_buffer[period]) / period
                    self._ema_initialized[period] = True
                    self._ema_buffer[period] = []  # Liberar memória
            else:
                k = 2.0 / (period + 1)
                self._ema_values[period] = close * k + self._ema_values[period] * (1 - k)

        # === ATR (Wilder's Smoothing) ===
        if self._prev_close is not None:
            true_range = max(
                bar.high - bar.low,
                abs(bar.high - self._prev_close),
                abs(bar.low - self._prev_close)
            )
        else:
            true_range = bar.high - bar.low

        if len(self._atr_buffer) < self.ATR_PERIOD:
            self._atr_buffer.append(true_range)
            if len(self._atr_buffer) == self.ATR_PERIOD:
                self._atr_value = sum(self._atr_buffer) / self.ATR_PERIOD
        else:
            # Wilder's smoothing: ATR = ATR_prev * (N-1)/N + TR * 1/N
            self._atr_value = (self._atr_value * (self.ATR_PERIOD - 1) + true_range) / self.ATR_PERIOD

        # ATR período 10 (para stop adaptativo)
        ATR_10_PERIOD = 10
        if len(self._atr_10_buffer) < ATR_10_PERIOD:
            self._atr_10_buffer.append(true_range)
            if len(self._atr_10_buffer) == ATR_10_PERIOD:
                self._atr_10_value = sum(self._atr_10_buffer) / ATR_10_PERIOD
        else:
            self._atr_10_value = (self._atr_10_value * (ATR_10_PERIOD - 1) + true_range) / ATR_10_PERIOD

        self._prev_close = close

        # === Bollinger Bands ===
        self._bollinger_buffer.append(close)

        # === Volume Profile (acumulativo no dia) ===
        if bar.volume > 0 and not bar.empty_bar:
            # Discretizar preço em buckets de tick
            tick_size = 5 if self.asset == Asset.WIN else 0.5
            price_level = round(bar.vwap_bar / tick_size) * tick_size
            self._volume_profile[price_level] = self._volume_profile.get(price_level, 0) + bar.volume

        # === Range Detection Buffer ===
        self._range_buffer.append((bar.high, bar.low, close))

    def _build_indicators(self) -> Indicators:
        """Constrói o objeto Indicators com os valores atuais."""
        indicators = Indicators()

        # EMAs
        indicators.ema_9 = self._ema_values[9] if self._ema_initialized[9] else 0.0
        indicators.ema_20 = self._ema_values[20] if self._ema_initialized[20] else 0.0
        indicators.ema_21 = self._ema_values[21] if self._ema_initialized[21] else 0.0
        indicators.ema_220 = self._ema_values[220] if self._ema_initialized[220] else 0.0

        # ATR
        indicators.atr_14 = self._atr_value
        indicators.atr_10 = self._atr_10_value

        # Bollinger
        if len(self._bollinger_buffer) >= self.BOLLINGER_PERIOD:
            data = list(self._bollinger_buffer)
            sma = sum(data) / len(data)
            std = (sum((x - sma) ** 2 for x in data) / len(data)) ** 0.5
            indicators.bollinger_middle = sma
            indicators.bollinger_upper = sma + self.BOLLINGER_STD * std
            indicators.bollinger_lower = sma - self.BOLLINGER_STD * std

        # Volume Profile (POC e Value Area)
        if self._volume_profile:
            poc_price = max(self._volume_profile, key=self._volume_profile.get)
            indicators.poc = poc_price
            total_vol = sum(self._volume_profile.values())
            # Value Area: 70% do volume
            sorted_levels = sorted(self._volume_profile.items(), key=lambda x: x[1], reverse=True)
            cumulative = 0
            va_prices = []
            for price, vol in sorted_levels:
                cumulative += vol
                va_prices.append(price)
                if cumulative >= total_vol * 0.70:
                    break
            if va_prices:
                indicators.value_area_high = max(va_prices)
                indicators.value_area_low = min(va_prices)

        # Trading Range Detection
        if len(self._range_buffer) >= self.RANGE_LOOKBACK and self._atr_value > 0:
            highs = [h for h, l, c in self._range_buffer]
            lows = [l for h, l, c in self._range_buffer]
            closes = [c for h, l, c in self._range_buffer]
            range_high = max(highs)
            range_low = min(lows)
            amplitude = range_high - range_low
            ema20 = indicators.ema_20

            # Critério 1: Amplitude < 2 × ATR
            crit1 = amplitude < 2 * self._atr_value
            # Critério 2: Nenhum close fora de 1.5 × ATR da EMA20
            crit2 = all(abs(c - ema20) < 1.5 * self._atr_value for c in closes) if ema20 > 0 else False

            indicators.is_trading_range = crit1 and crit2
            indicators.range_high = range_high
            indicators.range_low = range_low

            if indicators.is_trading_range:
                range_size = range_high - range_low
                indicators.terco_superior = range_high - range_size / 3
                indicators.terco_inferior = range_low + range_size / 3

        # Warm-up status
        indicators.warmup_complete = self.bars_processed >= self.WARMUP_BARS

        # Daily References
        indicators.daily_ref = self._current_daily_ref

        return indicators

    def _on_new_day(self, new_date: date):
        """Chamado na primeira barra de um novo dia. Reset de contadores diários."""
        # Reset Volume Profile
        self._volume_profile = {}

        # Reset estado do dia
        self._day_high = 0.0
        self._day_low = float('inf')
        self._day_close = 0.0
        self._day_pv_sum = 0.0
        self._day_v_sum = 0.0

    def _update_day_state(self, bar: Bar):
        """Atualiza os acumuladores do dia com a barra atual."""
        if bar.high > self._day_high:
            self._day_high = bar.high
        if bar.low < self._day_low:
            self._day_low = bar.low
        self._day_close = bar.close

        # Acumular para VWAP semanal/mensal
        if bar.volume > 0:
            self._day_pv_sum += bar.vwap_bar * bar.volume
            self._day_v_sum += bar.volume

    def _on_day_end(self):
        """Chamado na última barra do dia. Salva referências para o próximo dia."""
        # Salvar dados do dia para PRs do dia seguinte
        self._daily_highs.append(self._day_high)
        self._daily_lows.append(self._day_low)
        self._daily_closes.append(self._day_close)

        # Salvar para VWAP semanal/mensal
        if self._day_v_sum > 0:
            self._vwap_weekly_buffer.append((self._day_pv_sum, self._day_v_sum))
            self._vwap_monthly_buffer.append((self._day_pv_sum, self._day_v_sum))

    @property
    def _current_daily_ref(self) -> DailyReference:
        """Calcula os Pontos de Referência com base nos dias anteriores."""
        ref = DailyReference()

        if len(self._daily_closes) >= 1:
            ref.prev_close = self._daily_closes[-1]
            ref.prev_high = self._daily_highs[-1]
            ref.prev_low = self._daily_lows[-1]
            ref.pivot = (ref.prev_high + ref.prev_low + ref.prev_close) / 3

        # VWAP Semanal (últimos 5 pregões)
        if len(self._vwap_weekly_buffer) > 0:
            total_pv = sum(pv for pv, v in self._vwap_weekly_buffer)
            total_v = sum(v for pv, v in self._vwap_weekly_buffer)
            ref.vwap_weekly = total_pv / total_v if total_v > 0 else 0.0

        # VWAP Mensal (últimos 22 pregões)
        if len(self._vwap_monthly_buffer) > 0:
            total_pv = sum(pv for pv, v in self._vwap_monthly_buffer)
            total_v = sum(v for pv, v in self._vwap_monthly_buffer)
            ref.vwap_monthly = total_pv / total_v if total_v > 0 else 0.0

        return ref
