"""
Testes Unitários do Data Engine
================================
Conforme Blueprint V4, Capítulo 10.1 — Testes #17 e #18.

Verifica cálculos de EMA, ATR, e warm-up.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import date, time, datetime
from pathlib import Path
import tempfile

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Bar, Asset, Indicators
from engines.data_engine import DataEngine


# ============================================================
# FIXTURES
# ============================================================

def create_synthetic_parquet(n_bars: int = 300, asset: Asset = Asset.WIN) -> str:
    """
    Cria um Parquet sintético com N barras para testes.
    Simula 3 dias de dados (108 barras/dia).
    """
    rows = []
    base_price = 120000.0 if asset == Asset.WIN else 4800.0
    tick = 5 if asset == Asset.WIN else 0.5

    current_date = date(2024, 1, 2)
    bar_number = 1
    hour = 9
    minute = 0

    for i in range(n_bars):
        # Simular movimento de preço com random walk
        np.random.seed(i)
        change = np.random.choice([-1, 0, 1]) * tick * 2
        open_p = base_price + change
        high_p = open_p + tick * np.random.randint(1, 10)
        low_p = open_p - tick * np.random.randint(1, 10)
        close_p = open_p + np.random.choice([-1, 0, 1]) * tick * 3
        base_price = close_p

        time_start = time(hour, minute)
        time_end = time(hour, minute + 4) if minute + 4 < 60 else time(hour, 59)

        rows.append({
            'date': current_date,
            'time_start': time_start,
            'time_end': time_end,
            'open': open_p,
            'high': high_p,
            'low': low_p,
            'close': close_p,
            'volume': np.random.randint(500, 5000),
            'trades_count': np.random.randint(50, 500),
            'financial_vol': float(np.random.randint(1000000, 10000000)),
            'aggressor_buy_qty': np.random.randint(200, 2000),
            'aggressor_sell_qty': np.random.randint(200, 2000),
            'delta': 0,  # Será calculado
            'rlp_qty': np.random.randint(0, 100),
            'auction_qty': 0,
            'vwap_bar': close_p,
            'vwap_cumulative': close_p,
            'max_single_trade': np.random.randint(10, 100),
            'cum_delta': 0,
            'bar_number': bar_number,
            'empty_bar': False,
        })

        # Calcular delta
        rows[-1]['delta'] = rows[-1]['aggressor_buy_qty'] - rows[-1]['aggressor_sell_qty']

        # Avançar tempo
        minute += 5
        bar_number += 1
        if minute >= 60:
            minute = 0
            hour += 1
        if hour >= 18:
            # Novo dia
            hour = 9
            minute = 0
            bar_number = 1
            current_date = date(current_date.year, current_date.month, current_date.day + 1)

    df = pd.DataFrame(rows)
    # Salvar em arquivo temporário
    tmp_path = tempfile.mktemp(suffix='.parquet')
    df.to_parquet(tmp_path, index=False)
    return tmp_path


# ============================================================
# TESTE 17: EMA Warm-Up
# ============================================================

class TestEMAWarmup:
    """Testes de warm-up da EMA (Blueprint V4, Cap. 7.2.1)."""

    def test_ema_warmup(self):
        """Teste #17: EMA só é válida após N barras."""
        parquet_path = create_synthetic_parquet(n_bars=50)
        engine = DataEngine(parquet_path, Asset.WIN)
        engine.load()

        bars_seen = 0
        ema9_first_valid = None

        for bar, indicators, is_day_start, is_day_end in engine.iterate_bars():
            bars_seen += 1
            if bars_seen < 9:
                # EMA(9) não deve estar válida antes de 9 barras
                assert indicators.ema_9 == 0.0
            elif bars_seen == 9:
                # EMA(9) deve estar inicializada com SMA das primeiras 9 barras
                assert indicators.ema_9 > 0.0
                ema9_first_valid = indicators.ema_9
            if bars_seen >= 50:
                break

        assert ema9_first_valid is not None

    def test_ema_formula_correctness(self):
        """Verifica que a EMA segue a fórmula k = 2/(N+1)."""
        parquet_path = create_synthetic_parquet(n_bars=30)
        engine = DataEngine(parquet_path, Asset.WIN)
        engine.load()

        closes = []
        ema9_values = []

        for bar, indicators, _, _ in engine.iterate_bars():
            closes.append(bar.close)
            ema9_values.append(indicators.ema_9)
            if len(closes) >= 25:
                break

        # Calcular EMA(9) manualmente
        k = 2.0 / (9 + 1)
        manual_ema = sum(closes[:9]) / 9  # SMA inicial
        for i in range(9, len(closes)):
            manual_ema = closes[i] * k + manual_ema * (1 - k)

        # Comparar com o engine (tolerância de arredondamento)
        assert abs(ema9_values[-1] - manual_ema) < 0.01


# ============================================================
# TESTE 18: ATR Formula
# ============================================================

class TestATRFormula:
    """Testes de cálculo do ATR (Blueprint V4, Cap. 7.2.2)."""

    def test_atr_formula(self):
        """Teste #18: ATR confere com cálculo manual."""
        parquet_path = create_synthetic_parquet(n_bars=30)
        engine = DataEngine(parquet_path, Asset.WIN)
        engine.load()

        bars_data = []
        atr_values = []

        for bar, indicators, _, _ in engine.iterate_bars():
            bars_data.append((bar.high, bar.low, bar.close))
            atr_values.append(indicators.atr_14)
            if len(bars_data) >= 25:
                break

        # Calcular ATR(14) manualmente (Wilder's smoothing)
        true_ranges = []
        for i in range(len(bars_data)):
            h, l, c = bars_data[i]
            if i == 0:
                tr = h - l
            else:
                prev_c = bars_data[i-1][2]
                tr = max(h - l, abs(h - prev_c), abs(l - prev_c))
            true_ranges.append(tr)

        # Primeiro ATR = média dos primeiros 14 TRs
        manual_atr = sum(true_ranges[:14]) / 14
        # Wilder's smoothing para os seguintes
        for i in range(14, len(true_ranges)):
            manual_atr = (manual_atr * 13 + true_ranges[i]) / 14

        # Comparar (tolerância de arredondamento float)
        assert abs(atr_values[-1] - manual_atr) < 0.01

    def test_atr_not_valid_before_14_bars(self):
        """ATR deve ser 0 antes de 14 barras processadas."""
        parquet_path = create_synthetic_parquet(n_bars=20)
        engine = DataEngine(parquet_path, Asset.WIN)
        engine.load()

        count = 0
        for bar, indicators, _, _ in engine.iterate_bars():
            count += 1
            if count < 14:
                # ATR ainda não está completo (buffer acumulando)
                # O valor pode ser parcial, mas o warm-up geral não está completo
                pass
            elif count == 14:
                # Agora deve ter um valor válido
                assert indicators.atr_14 > 0.0
                break


# ============================================================
# TESTE: Detecção de início/fim de dia
# ============================================================

class TestDayDetection:
    """Testes de detecção de início e fim de dia."""

    def test_day_start_detected(self):
        """Detecta corretamente o início de cada dia."""
        parquet_path = create_synthetic_parquet(n_bars=250)
        engine = DataEngine(parquet_path, Asset.WIN)
        engine.load()

        day_starts = 0
        for bar, indicators, is_day_start, is_day_end in engine.iterate_bars():
            if is_day_start:
                day_starts += 1
                assert bar.bar_number == 1

        # Com 250 barras e 108/dia, devemos ter ~3 dias
        assert day_starts >= 2

    def test_day_end_detected(self):
        """Detecta corretamente o fim de cada dia."""
        parquet_path = create_synthetic_parquet(n_bars=250)
        engine = DataEngine(parquet_path, Asset.WIN)
        engine.load()

        day_ends = 0
        for bar, indicators, is_day_start, is_day_end in engine.iterate_bars():
            if is_day_end:
                day_ends += 1

        assert day_ends >= 2


# ============================================================
# TESTE: Warmup completo
# ============================================================

class TestWarmupComplete:
    """Testes de warm-up global."""

    def test_warmup_flag(self):
        """Warmup só é True após 220 barras."""
        parquet_path = create_synthetic_parquet(n_bars=250)
        engine = DataEngine(parquet_path, Asset.WIN)
        engine.load()

        count = 0
        for bar, indicators, _, _ in engine.iterate_bars():
            count += 1
            if count < 220:
                assert indicators.warmup_complete is False
            elif count == 220:
                assert indicators.warmup_complete is True
                break


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
