"""
Testes unitários para helpers/pattern_detection.py
===================================================
Cada função é testada com barras sintéticas que simulam cenários reais.
"""

import sys
import pytest

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Bar
from helpers.pattern_detection import (
    is_candle_forca,
    is_bandeira,
    is_trading_range,
    is_broad_channel,
    is_breakout_bar,
    is_three_pushes,
    is_tl_break,
    is_failed_breakout,
    CandleForceResult,
    BandeiraResult,
    FailedBreakoutResult,
)


# ============================================================
# HELPERS PARA CRIAR BARRAS SINTÉTICAS
# ============================================================

from datetime import date, time as dtime

def make_bar(open_=100, high=105, low=95, close=104, volume=1000):
    """Cria uma barra sintética com os campos essenciais."""
    return Bar(
        bar_date=date(2024, 1, 2),
        time_start=dtime(10, 0),
        time_end=dtime(10, 5),
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
        trades_count=50,
        financial_vol=1000000.0,
        aggressor_buy_qty=500,
        aggressor_sell_qty=500,
        delta=0,
        rlp_qty=0,
        auction_qty=0,
        vwap_bar=100.0,
        vwap_cumulative=100.0,
        max_single_trade=10,
        cum_delta=0,
        bar_number=5,
        empty_bar=False,
    )


# ============================================================
# TESTES: is_candle_forca
# ============================================================

class TestCandleForca:
    """Testes para detecção de candle de força."""
    
    def test_candle_forca_valido_bullish(self):
        """Barra bullish com corpo cheio, amplitude grande, cruza PR."""
        bar = make_bar(open_=120000, high=120300, low=119900, close=120250)
        # range = 400, body = 250, ratio = 62.5% — FALHA se min_body_pct=0.70
        # Vamos fazer uma barra com ratio melhor
        bar = make_bar(open_=120000, high=120350, low=119950, close=120300)
        # range = 400, body = 300, ratio = 75% ✓
        
        recent_ranges = [100, 120, 150, 130, 110]  # max = 150, 400 > 1.5*150=225 ✓
        prs = [120100]  # PR que a barra cruza (open=120000 < PR < close=120300) ✓
        
        result = is_candle_forca(bar, recent_ranges, prs, min_range_pts=150)
        
        assert result.is_valid is True
        assert result.direction == 1
        assert result.pr_crossed == 120100
        assert result.midpoint == 119950 + 200  # low + range/2
    
    def test_candle_forca_valido_bearish(self):
        """Barra bearish com corpo cheio, amplitude grande, cruza PR."""
        bar = make_bar(open_=120300, high=120350, low=119950, close=120000)
        # range = 400, body = 300, ratio = 75% ✓
        
        recent_ranges = [100, 120, 150, 130, 110]
        prs = [120200]  # PR: open=120300 > PR > close=120000 ✓
        
        result = is_candle_forca(bar, recent_ranges, prs, min_range_pts=150)
        
        assert result.is_valid is True
        assert result.direction == -1
        assert result.pr_crossed == 120200
    
    def test_candle_forca_corpo_insuficiente(self):
        """Barra com corpo pequeno (doji) — deve falhar."""
        bar = make_bar(open_=120100, high=120300, low=119900, close=120150)
        # range = 400, body = 50, ratio = 12.5% — FALHA
        
        recent_ranges = [100, 120, 150, 130, 110]
        prs = [120000]
        
        result = is_candle_forca(bar, recent_ranges, prs, min_range_pts=150)
        assert result.is_valid is False
    
    def test_candle_forca_range_insuficiente_absoluto(self):
        """Barra com range menor que o mínimo absoluto — deve falhar."""
        bar = make_bar(open_=120000, high=120100, low=119980, close=120090)
        # range = 120, body = 90, ratio = 75% ✓ mas range < 150 — FALHA
        
        recent_ranges = [50, 60, 70, 55, 65]
        prs = [120050]
        
        result = is_candle_forca(bar, recent_ranges, prs, min_range_pts=150)
        assert result.is_valid is False
    
    def test_candle_forca_range_insuficiente_relativo(self):
        """Barra com range menor que 1.5× das últimas 5 — deve falhar."""
        bar = make_bar(open_=120000, high=120200, low=119800, close=120180)
        # range = 400, body = 180, ratio = 45% — FALHA por corpo
        # Vamos ajustar para corpo OK mas range relativo falha
        bar = make_bar(open_=120000, high=120200, low=119900, close=120180)
        # range = 300, body = 180, ratio = 60% — FALHA por corpo (< 70%)
        
        # Ajustar novamente
        bar = make_bar(open_=120000, high=120250, low=119950, close=120220)
        # range = 300, body = 220, ratio = 73% ✓
        
        recent_ranges = [250, 280, 300, 270, 260]  # max = 300, 300 < 1.5*300=450 — FALHA
        prs = [120100]
        
        result = is_candle_forca(bar, recent_ranges, prs, min_range_pts=150)
        assert result.is_valid is False
    
    def test_candle_forca_sem_pr_cruzado(self):
        """Barra forte mas que não cruza nenhum PR — deve falhar."""
        bar = make_bar(open_=120000, high=120400, low=119900, close=120350)
        # range = 500, body = 350, ratio = 70% ✓
        
        recent_ranges = [100, 120, 150, 130, 110]
        prs = [119500, 121000]  # PRs longe — nenhum cruzado
        
        result = is_candle_forca(bar, recent_ranges, prs, min_range_pts=150)
        assert result.is_valid is False
    
    def test_candle_forca_wdo(self):
        """Barra de força no WDO (tick menor, range menor)."""
        bar = make_bar(open_=5000.0, high=5010.0, low=4998.0, close=5008.0)
        # range = 12, body = 8, ratio = 66.7% — FALHA com 70%
        
        bar = make_bar(open_=5000.0, high=5012.0, low=4998.0, close=5010.5)
        # range = 14, body = 10.5, ratio = 75% ✓
        
        recent_ranges = [4.0, 5.0, 6.0, 5.5, 4.5]  # max = 6, 14 > 1.5*6=9 ✓
        prs = [5005.0]  # open=5000 < PR=5005 < close=5010.5 ✓
        
        result = is_candle_forca(bar, recent_ranges, prs, min_range_pts=7.0)
        assert result.is_valid is True
        assert result.direction == 1


# ============================================================
# TESTES: is_bandeira
# ============================================================

class TestBandeira:
    """Testes para detecção de bandeira (SM2)."""
    
    def test_bandeira_valida_bullish(self):
        """Bandeira de alta: recuo ordenado após candle de força bullish."""
        force_bar = make_bar(open_=120000, high=120400, low=119900, close=120350)
        # range = 500, depth_limit = 119900 + 500*0.5 = 120150
        # Barras de recuo devem ter low >= 120150
        
        bars_after = [
            make_bar(open_=120300, high=120320, low=120220, close=120240),  # Recuo 1
            make_bar(open_=120240, high=120260, low=120180, close=120200),  # Recuo 2
            make_bar(open_=120200, high=120210, low=120160, close=120170),  # Recuo 3 (low=120160 > 120150)
        ]
        
        result = is_bandeira(bars_after, force_bar, force_direction=1)
        
        assert result.is_valid is True
        assert result.num_candles >= 2
        assert result.base_level > 0
    
    def test_bandeira_valida_bearish(self):
        """Bandeira de baixa: recuo para cima após candle de força bearish."""
        force_bar = make_bar(open_=120400, high=120450, low=119900, close=119950)
        # range = 550
        
        # Barras de recuo (highs ascendentes, dentro do limite)
        bars_after = [
            make_bar(open_=119980, high=120100, low=119950, close=120080),  # Recuo 1
            make_bar(open_=120080, high=120150, low=120050, close=120130),  # Recuo 2
        ]
        
        result = is_bandeira(bars_after, force_bar, force_direction=-1)
        
        assert result.is_valid is True
        assert result.num_candles >= 2
    
    def test_bandeira_insuficiente_1_barra(self):
        """Apenas 1 barra de recuo — não forma bandeira (mínimo 2)."""
        force_bar = make_bar(open_=120000, high=120400, low=119900, close=120350)
        
        bars_after = [
            make_bar(open_=120300, high=120320, low=120200, close=120220),
        ]
        
        result = is_bandeira(bars_after, force_bar, force_direction=1)
        assert result.is_valid is False
    
    def test_bandeira_recuo_profundo_demais(self):
        """Recuo viola 50% do candle de força — não é bandeira."""
        force_bar = make_bar(open_=120000, high=120400, low=119900, close=120350)
        # midpoint = 120150, depth_limit (50%) = 119900 + 500*0.5 = 120150
        
        # Barras que recuam demais (low < 120150)
        bars_after = [
            make_bar(open_=120200, high=120220, low=120100, close=120120),
            make_bar(open_=120100, high=120120, low=119800, close=119850),  # Viola!
        ]
        
        result = is_bandeira(bars_after, force_bar, force_direction=1, max_depth_pct=0.50)
        assert result.is_valid is False


# ============================================================
# TESTES: is_trading_range
# ============================================================

class TestTradingRange:
    """Testes para classificação de Trading Range."""
    
    def test_trading_range_verdadeiro(self):
        """Barras com amplitude pequena e alto overlap — é TR."""
        # 12 barras oscilando dentro de um range apertado com alto overlap
        bars = []
        for i in range(12):
            # Oscilação mínima: todas as barras entre 120000 e 120080
            base = 120020 + (i % 3) * 10  # 120020, 120030, 120040
            bars.append(make_bar(
                open_=base,
                high=base + 40,  # high = 120060-120080
                low=base - 20,   # low = 120000-120020
                close=base + 20, # close = 120040-120060
            ))
        
        atr = 80.0  # Amplitude total ~80 < 2*80=160 ✓
        
        result = is_trading_range(bars, atr, min_bars=10)
        assert result is True
    
    def test_trading_range_falso_tendencia(self):
        """Barras com amplitude grande (tendência) — NÃO é TR."""
        bars = []
        for i in range(12):
            base = 120000 + i * 50  # Sobe 50pts por barra
            bars.append(make_bar(
                open_=base,
                high=base + 30,
                low=base - 10,
                close=base + 25,
            ))
        
        atr = 80.0  # Amplitude total = 550+30 > 2*80=160 — NÃO é TR
        
        result = is_trading_range(bars, atr, min_bars=10)
        assert result is False
    
    def test_trading_range_poucas_barras(self):
        """Menos de min_bars — retorna False (não pode confirmar)."""
        bars = [make_bar() for _ in range(5)]
        result = is_trading_range(bars, atr=80.0, min_bars=10)
        assert result is False


# ============================================================
# TESTES: is_broad_channel
# ============================================================

class TestBroadChannel:
    """Testes para detecção de Broad Channel."""
    
    def test_broad_channel_bullish(self):
        """Tendência de alta com preço acima da EMA20 — é broad channel."""
        bars = []
        for i in range(22):
            base = 120000 + i * 30  # Sobe 30 por barra
            bars.append(make_bar(
                open_=base,
                high=base + 50,
                low=base - 20,
                close=base + 40,
            ))
        # Última barra: close = 120000 + 21*30 + 40 = 120670
        # EMA20 deve estar ABAIXO do preço para tendência de alta
        # E a distância não pode ser > 3*ATR
        ema20 = 120500  # Preço (120670) está acima da EMA, distância = 170 < 3*100=300
        atr = 100.0
        # Amplitude total = (120000+21*30+50) - (120000-20) = 120680-119980 = 700 > 2*100=200 ✓
        
        result = is_broad_channel(bars, ema20, atr, min_bars=20)
        assert result is True
    
    def test_broad_channel_falso_range(self):
        """Mercado lateral (amplitude < 2×ATR) — NÃO é broad channel."""
        bars = []
        for i in range(22):
            offset = (i % 4) * 15
            bars.append(make_bar(
                open_=120000 + offset,
                high=120030 + offset,
                low=119990 + offset,
                close=120020 + offset,
            ))
        
        ema20 = 120030
        atr = 100.0  # Amplitude ~60 < 2*100=200 — NÃO é broad channel
        
        result = is_broad_channel(bars, ema20, atr, min_bars=20)
        assert result is False


# ============================================================
# TESTES: is_breakout_bar
# ============================================================

class TestBreakoutBar:
    """Testes para detecção de barra de rompimento."""
    
    def test_breakout_bullish_valido(self):
        """Barra bullish que fecha acima do nível — é breakout."""
        # body=180, range=200, ratio=90%, tail_contra=20/200=10% < 15%
        bar = make_bar(open_=120000, high=120200, low=119980, close=120180)
        
        result = is_breakout_bar(bar, level=120100, direction=1)
        assert result is True
    
    def test_breakout_bearish_valido(self):
        """Barra bearish que fecha abaixo do nível — é breakout."""
        # body=180, range=210, ratio=85.7%, tail_contra=30/210=14.3% < 15%
        bar = make_bar(open_=120180, high=120210, low=120000, close=120000)
        
        result = is_breakout_bar(bar, level=120100, direction=-1)
        assert result is True
    
    def test_breakout_doji_invalido(self):
        """Doji (corpo pequeno) — NÃO é breakout."""
        bar = make_bar(open_=120100, high=120200, low=119950, close=120120)
        # body = 20, range = 250, ratio = 8% — FALHA
        
        result = is_breakout_bar(bar, level=120050, direction=1)
        assert result is False
    
    def test_breakout_nao_fecha_alem(self):
        """Barra toca o nível mas não fecha além — NÃO é breakout."""
        bar = make_bar(open_=120000, high=120200, low=119950, close=120050)
        # Fecha em 120050, nível é 120100 — não fechou acima
        
        result = is_breakout_bar(bar, level=120100, direction=1)
        assert result is False


# ============================================================
# TESTES: is_three_pushes
# ============================================================

class TestThreePushes:
    """Testes para detecção de 3 pushes (wedge)."""
    
    def test_three_pushes_bullish(self):
        """3 swing highs progressivos com momentum decrescente."""
        # Precisa de pivots claros: high[i] > high[i-1] AND high[i] >= high[i+1]
        bars = [
            # Subida até push 1
            make_bar(open_=120000, high=120100, low=119950, close=120080),  # 0
            make_bar(open_=120080, high=120200, low=120050, close=120150),  # 1: PIVOT (200>100, 200>160)
            # Recuo
            make_bar(open_=120150, high=120160, low=120050, close=120070),  # 2
            make_bar(open_=120070, high=120100, low=120020, close=120080),  # 3
            # Push 2
            make_bar(open_=120080, high=120250, low=120050, close=120230),  # 4
            make_bar(open_=120230, high=120300, low=120200, close=120280),  # 5: PIVOT (300>250, 300>290)
            # Recuo
            make_bar(open_=120280, high=120290, low=120180, close=120200),  # 6
            make_bar(open_=120200, high=120220, low=120150, close=120180),  # 7
            # Push 3
            make_bar(open_=120180, high=120320, low=120160, close=120300),  # 8
            make_bar(open_=120300, high=120340, low=120270, close=120320),  # 9: PIVOT (340>320, 340>...)
            # Barra final (para que 9 seja pivot)
            make_bar(open_=120320, high=120330, low=120280, close=120300),  # 10
        ]
        # Pivots: bar1(200), bar5(300), bar9(340)
        # Push sizes: 300-200=100, 340-300=40 (decrescente ✓)
        
        result = is_three_pushes(bars, direction=1)
        assert result is True
    
    def test_three_pushes_insuficiente(self):
        """Apenas 2 pushes — não é suficiente."""
        bars = [
            make_bar(open_=120000, high=120200, low=119950, close=120150),
            make_bar(open_=120150, high=120160, low=120050, close=120070),
            make_bar(open_=120070, high=120300, low=120050, close=120280),
        ]
        
        result = is_three_pushes(bars, direction=1)
        assert result is False
    
    def test_three_pushes_poucas_barras(self):
        """Menos de 6 barras — retorna False."""
        bars = [make_bar() for _ in range(4)]
        result = is_three_pushes(bars, direction=1)
        assert result is False


# ============================================================
# TESTES: is_tl_break
# ============================================================

class TestTLBreak:
    """Testes para detecção de rompimento de trendline."""
    
    def test_tl_break_bullish(self):
        """Close acima da trendline — rompimento confirmado."""
        bar = make_bar(open_=120000, high=120200, low=119950, close=120150)
        result = is_tl_break(bar, trendline_level=120100, direction=1)
        assert result is True
    
    def test_tl_break_bearish(self):
        """Close abaixo da trendline — rompimento confirmado."""
        bar = make_bar(open_=120100, high=120150, low=119900, close=119950)
        result = is_tl_break(bar, trendline_level=120000, direction=-1)
        assert result is True
    
    def test_tl_break_falso(self):
        """Close não ultrapassa a trendline — sem rompimento."""
        bar = make_bar(open_=120000, high=120200, low=119950, close=120050)
        result = is_tl_break(bar, trendline_level=120100, direction=1)
        assert result is False
    
    def test_tl_break_com_margem(self):
        """Close ultrapassa trendline mas não a margem mínima."""
        bar = make_bar(open_=120000, high=120200, low=119950, close=120110)
        # Close = 120110, TL = 120100, margem = 0.10 * ATR(50) = 5
        # 120110 > 120100 + 5 = 120105 → True
        result = is_tl_break(bar, trendline_level=120100, direction=1,
                            min_close_beyond_pct=0.10, atr=50.0)
        assert result is True
        
        # Mas se a margem for maior...
        # margem = 0.50 * 50 = 25, precisa > 120125
        result = is_tl_break(bar, trendline_level=120100, direction=1,
                            min_close_beyond_pct=0.50, atr=50.0)
        assert result is False


# ============================================================
# TESTES: is_failed_breakout
# ============================================================

class TestFailedBreakout:
    """Testes para detecção de falso rompimento (SM4 Pedala)."""
    
    def test_failed_breakout_bullish(self):
        """Rompeu para cima e devolveu (descredenciamento) — Pedala short."""
        breakout_bar = make_bar(open_=120000, high=120300, low=119950, close=120250)
        # Rompeu para cima, open = 120000
        
        # Barras após: mercado devolve e fecha abaixo do open da breakout
        bars_after = [
            make_bar(open_=120200, high=120220, low=120050, close=120100),  # Ainda acima
            make_bar(open_=120100, high=120120, low=119900, close=119950),  # Fecha < 120000 ✓
        ]
        
        result = is_failed_breakout(
            bars_after, breakout_bar, 
            breakout_level=120200, breakout_direction=1
        )
        
        assert result.is_valid is True
        assert result.trap_direction == 1  # Falso rompimento para cima
        assert result.trap_extreme == 120300  # High da breakout_bar
        assert result.num_bars_to_fail == 2
    
    def test_failed_breakout_bearish(self):
        """Rompeu para baixo e devolveu — Pedala long."""
        breakout_bar = make_bar(open_=120200, high=120250, low=119800, close=119850)
        # Rompeu para baixo, open = 120200
        
        bars_after = [
            make_bar(open_=119900, high=120100, low=119850, close=120050),  # Parcial
            make_bar(open_=120050, high=120300, low=120000, close=120250),  # Fecha > 120200 ✓
        ]
        
        result = is_failed_breakout(
            bars_after, breakout_bar,
            breakout_level=119900, breakout_direction=-1
        )
        
        assert result.is_valid is True
        assert result.trap_direction == -1  # Falso rompimento para baixo
        assert result.num_bars_to_fail == 2
    
    def test_failed_breakout_sem_descredenciamento(self):
        """Rompeu e seguiu em frente — NÃO é falso rompimento."""
        breakout_bar = make_bar(open_=120000, high=120300, low=119950, close=120250)
        
        # Barras após: mercado continua subindo
        bars_after = [
            make_bar(open_=120250, high=120400, low=120200, close=120380),
            make_bar(open_=120380, high=120500, low=120350, close=120480),
        ]
        
        result = is_failed_breakout(
            bars_after, breakout_bar,
            breakout_level=120200, breakout_direction=1
        )
        
        assert result.is_valid is False
    
    def test_failed_breakout_alem_do_max_barras(self):
        """Descredenciamento ocorre após max_bars_to_fail — não conta."""
        breakout_bar = make_bar(open_=120000, high=120300, low=119950, close=120250)
        
        # 4 barras, mas max_bars_to_fail=2 — só olha as 2 primeiras
        bars_after = [
            make_bar(open_=120200, high=120250, low=120100, close=120150),  # Acima
            make_bar(open_=120150, high=120180, low=120050, close=120080),  # Acima
            make_bar(open_=120080, high=120100, low=119800, close=119850),  # Abaixo — mas é a 3ª!
        ]
        
        result = is_failed_breakout(
            bars_after, breakout_bar,
            breakout_level=120200, breakout_direction=1,
            max_bars_to_fail=2,
        )
        
        assert result.is_valid is False  # Não contou a 3ª barra


# ============================================================
# EXECUÇÃO
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
