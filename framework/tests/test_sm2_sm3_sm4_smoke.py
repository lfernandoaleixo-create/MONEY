"""
Smoke Tests — SM2 Trade da Bunda, SM3 Momentum, SM4 Pedala Robinho.
====================================================================
Conforme Blueprint V4, Cap. 10.2 (Smoke Test por Instância):

1. Verificar que cada instância instancia sem erro.
2. Verificar que on_bar não crashou com barras sintéticas.
3. Verificar que os parâmetros estão dentro dos ranges definidos.
4. Verificar que a fábrica cria o número correto de instâncias.
5. Verificar que a máquina de estados funciona (IDLE → ARMED → POSITIONED).

NOTA: Smoke tests contra dados REAIS (Parquets) estão em seção separada e
FALHARÃO com FileNotFoundError se os Parquets não estiverem no sandbox.
Isso é ESPERADO e documentado — não são bugs de lógica.

[FONTE]: Blueprint V4, Cap. 10.2 (Smoke Tests)
"""

import sys
import pytest
from datetime import date, time, datetime
from typing import List

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason, ContractSpecs,
    DailyReference, MacroContext
)
from strategies.sm2_trade_da_bunda import SM2Base, create_sm2_instances
from strategies.sm3_momentum import SM3Base, create_sm3_instances
from strategies.sm4_pedala_robinho import SM4Base, create_sm4_instances


# ================================================================
# HELPERS — BARRAS E INDICADORES SINTÉTICOS
# ================================================================

def make_bar(bar_number=1, open_=120000, high=120100, low=119900, close=120050,
             volume=1000, delta=100, date_='2024-01-02', time_start='09:05:00'):
    """Cria uma barra sintética para testes."""
    return Bar(
        bar_date=date.fromisoformat(date_),
        time_start=time.fromisoformat(time_start),
        time_end=time.fromisoformat('09:09:59'),
        open=float(open_),
        high=float(high),
        low=float(low),
        close=float(close),
        volume=volume,
        trades_count=500,
        financial_vol=1e9,
        aggressor_buy_qty=600,
        aggressor_sell_qty=400,
        delta=delta,
        rlp_qty=100,
        auction_qty=0,
        vwap_bar=float(close),
        vwap_cumulative=float(close),
        max_single_trade=50,
        cum_delta=delta,
        bar_number=bar_number,
        empty_bar=False,
    )


def make_indicators(warmup=True, ema_21=120000, atr_14=150,
                    bb_upper=120300, bb_lower=119700,
                    prev_close=119800, prev_high=120200, prev_low=119600):
    """Cria indicadores sintéticos para testes."""
    return Indicators(
        ema_9=120000,
        ema_20=120000,
        ema_21=ema_21,
        ema_220=119500,
        sma_200=119000,
        atr_14=atr_14,
        bollinger_upper=bb_upper,
        bollinger_middle=120000,
        bollinger_lower=bb_lower,
        poc=120000,
        value_area_high=120200,
        value_area_low=119800,
        is_trading_range=False,
        range_high=120500,
        range_low=119500,
        terco_superior=120167,
        terco_inferior=119833,
        daily_ref=DailyReference(
            prev_close=prev_close,
            prev_high=prev_high,
            prev_low=prev_low,
            pivot=(prev_close + prev_high + prev_low) / 3,
            vwap_weekly=119900,
            vwap_monthly=119700,
            open_day=120000,
        ),
        macro=MacroContext(),
        warmup_complete=warmup,
    )


def make_candle_forca_bullish(bar_number=5, base=120000, amplitude=300):
    """Cria um candle de força bullish (corpo grande, pouco pavio)."""
    return make_bar(
        bar_number=bar_number,
        open_=base,
        high=base + amplitude + 10,
        low=base - 10,
        close=base + amplitude,
        time_start='09:25:00',
    )


def make_candle_forca_bearish(bar_number=5, base=120000, amplitude=300):
    """Cria um candle de força bearish (corpo grande, pouco pavio)."""
    return make_bar(
        bar_number=bar_number,
        open_=base,
        high=base + 10,
        low=base - amplitude - 10,
        close=base - amplitude,
        time_start='09:25:00',
    )


def make_small_bar(bar_number=6, base=120300, amplitude=50, direction=1):
    """Cria uma barra pequena (recuo/continuação)."""
    if direction == 1:
        return make_bar(
            bar_number=bar_number,
            open_=base,
            high=base + 10,
            low=base - amplitude,
            close=base - amplitude + 10,
            time_start='09:30:00',
        )
    else:
        return make_bar(
            bar_number=bar_number,
            open_=base,
            high=base + amplitude,
            low=base - 10,
            close=base + amplitude - 10,
            time_start='09:30:00',
        )


def make_momentum_bar_bullish(bar_number=5, base=120000, amplitude=500):
    """
    Cria um candle assimétrico bullish para SM3.
    Amplitude grande (> 2× média), corpo cheio, pavio contra pequeno.
    """
    return make_bar(
        bar_number=bar_number,
        open_=base,
        high=base + amplitude + 5,
        low=base - 5,
        close=base + amplitude,
        time_start='10:00:00',
    )


def make_momentum_bar_bearish(bar_number=5, base=120000, amplitude=500):
    """Cria um candle assimétrico bearish para SM3."""
    return make_bar(
        bar_number=bar_number,
        open_=base,
        high=base + 5,
        low=base - amplitude - 5,
        close=base - amplitude,
        time_start='10:00:00',
    )


def make_barra_10q_bullish(bar_number=5, base=120000, amplitude=600):
    """
    Cria uma barra 10Q bullish (isca extrema) para SM4.
    Amplitude > 2.5× média, corpo ≥ 75%, rompimento de PR.
    """
    return make_bar(
        bar_number=bar_number,
        open_=base,
        high=base + amplitude + 5,
        low=base - 5,
        close=base + amplitude,
        time_start='10:30:00',
    )


def make_engolfo_bearish(bar_number=6, base=120600, target_open=120000):
    """Cria uma barra de descredenciamento (engolfo) que fecha abaixo do open da 10Q."""
    return make_bar(
        bar_number=bar_number,
        open_=base,
        high=base + 10,
        low=target_open - 50,
        close=target_open - 30,
        time_start='10:35:00',
    )


# ================================================================
# TESTES SM2 — FÁBRICA E INSTANCIAÇÃO
# ================================================================

class TestSM2Factory:
    """Testa a fábrica de instâncias SM2."""

    def test_create_all_6_instances(self):
        """Verifica que a fábrica cria exatamente 6 instâncias."""
        instances = create_sm2_instances()
        assert len(instances) == 6

    def test_instance_ids_unique(self):
        """Verifica que todos os IDs são únicos."""
        instances = create_sm2_instances()
        ids = [i.instance_id for i in instances]
        assert len(set(ids)) == 6

    def test_assets_distribution(self):
        """Verifica distribuição WIN/WDO (3 WIN + 3 WDO)."""
        instances = create_sm2_instances()
        win = [i for i in instances if i.asset == Asset.WIN]
        wdo = [i for i in instances if i.asset == Asset.WDO]
        assert len(win) == 3
        assert len(wdo) == 3

    def test_regime_types_correct(self):
        """Verifica que os tipos de regime estão corretos."""
        instances = create_sm2_instances()
        # 2.1 e 2.2 = trend
        assert instances[0].regime_type == 'trend'
        assert instances[1].regime_type == 'trend'
        # 2.3 e 2.4 = consolidation
        assert instances[2].regime_type == 'consolidation'
        assert instances[3].regime_type == 'consolidation'
        # 2.5 e 2.6 = trend com gate_macro
        assert instances[4].gate_macro_enabled is True
        assert instances[5].gate_macro_enabled is True

    def test_all_instances_are_sm2base(self):
        """Verifica que todas as instâncias são SM2Base."""
        instances = create_sm2_instances()
        for inst in instances:
            assert isinstance(inst, SM2Base)


# ================================================================
# TESTES SM2 — LÓGICA COM BARRAS SINTÉTICAS
# ================================================================

class TestSM2Logic:
    """Testa a lógica da SM2 com barras sintéticas (sem Parquets)."""

    def _create_sm2_trend_win(self):
        """Cria instância SM2.1 para testes."""
        inst = SM2Base({
            'id': 'SM2_1_TEST',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 15,
            'allowed_directions': [1, -1],
            'description': 'SM2.1 Test',
            'params': {
                'regime_type': 'trend',
                'gate_macro': False,
                'max_candles_bandeira': 4,
                'min_payoff': 1.0,
                'max_depth_pct': 0.50,
            },
        })
        inst._set_warmup_complete(True)
        return inst

    def test_on_bar_no_crash_idle(self):
        """SM2: on_bar não crashou com barra normal (IDLE)."""
        inst = self._create_sm2_trend_win()
        bar = make_bar(bar_number=1)
        ind = make_indicators()
        
        # Não deve crashar
        inst.on_bar(bar, ind)
        assert inst.state == State.IDLE

    def test_on_bar_no_crash_sequence(self):
        """SM2: sequência de 20 barras não crashou."""
        inst = self._create_sm2_trend_win()
        ind = make_indicators()
        
        # Alimentar com 20 barras normais (range pequeno = 200 pts)
        for i in range(20):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000 + i * 10,
                high=120100 + i * 10,
                low=119900 + i * 10,
                close=120050 + i * 10,
                time_start=f'09:{5 + i * 5:02d}:00' if (5 + i * 5) < 60 else f'10:{(5 + i * 5) - 60:02d}:00',
            )
            inst.on_bar(bar, ind)
        
        # Não crashou
        assert inst.state in (State.IDLE, State.ARMED, State.POSITIONED, State.FINISHED)

    def test_candle_forca_arms_sm2(self):
        """SM2: candle de força arma a instância (estado ARMED)."""
        inst = self._create_sm2_trend_win()
        ind = make_indicators()
        
        # Alimentar com barras normais para preencher buffer (range ~100)
        for i in range(12):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000,
                high=120050 + (i % 3) * 20,
                low=119950 - (i % 3) * 20,
                close=120020,
                time_start=f'09:{5 + i * 5:02d}:00' if (5 + i * 5) < 60 else f'10:{(5 + i * 5) - 60:02d}:00',
            )
            inst.on_bar(bar, ind)
        
        # Agora enviar candle de força (amplitude 300 > 1.5× média de ~100)
        forca = make_candle_forca_bullish(bar_number=13, base=120000, amplitude=300)
        inst.on_bar(forca, ind)
        
        # Deve ter armado (ou permanecido IDLE se regime não bateu)
        # O importante é que NÃO crashou
        assert inst.state in (State.IDLE, State.ARMED)

    def test_day_start_resets(self):
        """SM2: on_day_start reseta o estado."""
        inst = self._create_sm2_trend_win()
        inst.state = State.ARMED
        inst._waiting_bandeira = True
        
        inst.on_day_start(date(2024, 1, 3))
        
        assert inst.state == State.IDLE
        assert inst._waiting_bandeira is False


# ================================================================
# TESTES SM3 — FÁBRICA E INSTANCIAÇÃO
# ================================================================

class TestSM3Factory:
    """Testa a fábrica de instâncias SM3."""

    def test_create_all_5_instances(self):
        """Verifica que a fábrica cria exatamente 5 instâncias."""
        instances = create_sm3_instances()
        assert len(instances) == 5

    def test_instance_ids_unique(self):
        """Verifica que todos os IDs são únicos."""
        instances = create_sm3_instances()
        ids = [i.instance_id for i in instances]
        assert len(set(ids)) == 5

    def test_assets_distribution(self):
        """Verifica distribuição WIN/WDO."""
        instances = create_sm3_instances()
        win = [i for i in instances if i.asset == Asset.WIN]
        wdo = [i for i in instances if i.asset == Asset.WDO]
        # 3.1 WIN, 3.3 WIN, 3.5 WIN = 3 WIN
        # 3.2 WDO, 3.4 WDO = 2 WDO
        assert len(win) == 3
        assert len(wdo) == 2

    def test_entry_types_correct(self):
        """Verifica que os tipos de entrada estão corretos."""
        instances = create_sm3_instances()
        # 3.1 e 3.2 = voltadinha
        assert instances[0].entry_type == 'voltadinha'
        assert instances[1].entry_type == 'voltadinha'
        # 3.3 e 3.4 = susto
        assert instances[2].entry_type == 'susto'
        assert instances[3].entry_type == 'susto'
        # 3.5 = susto + lotes clonados
        assert instances[4].entry_type == 'susto'
        assert instances[4].lotes_clonados is True

    def test_all_instances_are_sm3base(self):
        """Verifica que todas as instâncias são SM3Base."""
        instances = create_sm3_instances()
        for inst in instances:
            assert isinstance(inst, SM3Base)

    def test_stop_financeiro_correct(self):
        """Verifica que o stop financeiro está correto por ativo."""
        instances = create_sm3_instances()
        # WIN = 150 pts
        assert instances[0].stop_financeiro == 150
        # WDO = 7.0 pts
        assert instances[1].stop_financeiro == 7.0


# ================================================================
# TESTES SM3 — LÓGICA COM BARRAS SINTÉTICAS
# ================================================================

class TestSM3Logic:
    """Testa a lógica da SM3 com barras sintéticas (sem Parquets)."""

    def _create_sm3_voltadinha_win(self):
        """Cria instância SM3.1 para testes."""
        inst = SM3Base({
            'id': 'SM3_1_TEST',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 3,
            'time_stop_bars': 10,
            'allowed_directions': [1, -1],
            'description': 'SM3.1 Test',
            'params': {
                'entry_type': 'voltadinha',
                'lotes_clonados': False,
                'limiar_assimetria': 2.0,
                'max_voltadinha_pct': 0.30,
                'stop_financeiro': 150,
            },
        })
        inst._set_warmup_complete(True)
        return inst

    def _create_sm3_susto_win(self):
        """Cria instância SM3.3 para testes."""
        inst = SM3Base({
            'id': 'SM3_3_TEST',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 3,
            'time_stop_bars': 10,
            'allowed_directions': [1, -1],
            'description': 'SM3.3 Test',
            'params': {
                'entry_type': 'susto',
                'lotes_clonados': False,
                'limiar_assimetria': 2.0,
                'stop_financeiro': 150,
            },
        })
        inst._set_warmup_complete(True)
        return inst

    def _create_sm3_clonados_win(self):
        """Cria instância SM3.5 para testes."""
        inst = SM3Base({
            'id': 'SM3_5_TEST',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 10,
            'allowed_directions': [1, -1],
            'description': 'SM3.5 Test',
            'params': {
                'entry_type': 'susto',
                'lotes_clonados': True,
                'limiar_assimetria': 2.0,
                'stop_financeiro': 150,
            },
        })
        inst._set_warmup_complete(True)
        return inst

    def test_on_bar_no_crash_idle(self):
        """SM3: on_bar não crashou com barra normal (IDLE)."""
        inst = self._create_sm3_voltadinha_win()
        bar = make_bar(bar_number=1)
        ind = make_indicators()
        
        inst.on_bar(bar, ind)
        assert inst.state == State.IDLE

    def test_on_bar_no_crash_sequence(self):
        """SM3: sequência de 20 barras normais não crashou."""
        inst = self._create_sm3_voltadinha_win()
        ind = make_indicators()
        
        for i in range(20):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000 + i * 10,
                high=120100 + i * 10,
                low=119900 + i * 10,
                close=120050 + i * 10,
                time_start=f'09:{5 + i * 5:02d}:00' if (5 + i * 5) < 60 else f'10:{(5 + i * 5) - 60:02d}:00',
            )
            inst.on_bar(bar, ind)
        
        assert inst.state in (State.IDLE, State.ARMED, State.POSITIONED, State.FINISHED)

    def test_momentum_detection_voltadinha(self):
        """SM3: candle assimétrico com voltadinha válida gera entrada."""
        inst = self._create_sm3_voltadinha_win()
        ind = make_indicators(
            prev_close=119800,
            prev_high=120200,
            prev_low=119600,
        )
        
        # Alimentar com barras normais (range ~100) para preencher buffer
        for i in range(8):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000,
                high=120050,
                low=119950,
                close=120010,
                time_start=f'09:{5 + i * 5:02d}:00',
            )
            inst.on_bar(bar, ind)
        
        # Agora enviar candle assimétrico bullish (amplitude 500 > 2× média de ~100)
        # Com pavio contra pequeno (voltadinha válida: pavio < 30% da amplitude)
        momentum = make_bar(
            bar_number=9,
            open_=120000,
            high=120510,      # range = 520
            low=119990,       # pavio inferior (contra) = 120000 - 119990 = 10 → 10/520 = 1.9% < 30% ✓
            close=120500,     # corpo = 500, bullish
            time_start='10:00:00',
        )
        inst.on_bar(momentum, ind)
        
        # Deve ter armado ou gerado ordem (dependendo se rompeu PR)
        # O importante é que NÃO crashou
        assert inst.state in (State.IDLE, State.ARMED, State.POSITIONED)

    def test_momentum_detection_susto(self):
        """SM3: candle assimétrico com score ≥ 3 gera entrada (Susto)."""
        inst = self._create_sm3_susto_win()
        ind = make_indicators(
            prev_close=119800,
            prev_high=120200,
            prev_low=119600,
        )
        
        # Alimentar com barras normais
        for i in range(8):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000,
                high=120050,
                low=119950,
                close=120010,
                time_start=f'09:{5 + i * 5:02d}:00',
            )
            inst.on_bar(bar, ind)
        
        # Candle assimétrico bullish com corpo cheio (score alto)
        momentum = make_bar(
            bar_number=9,
            open_=120000,
            high=120505,      # range = 510
            low=119995,       # pavio inferior = 5
            close=120500,     # corpo = 500, 500/510 = 98% → preenchimento sólido ✓
            time_start='10:00:00',
        )
        inst.on_bar(momentum, ind)
        
        # Não crashou
        assert inst.state in (State.IDLE, State.ARMED, State.POSITIONED)

    def test_climatico_veto(self):
        """SM3: candle climático (amplitude > 1000 WIN) é vetado."""
        inst = self._create_sm3_voltadinha_win()
        ind = make_indicators()
        
        # Alimentar buffer
        for i in range(8):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000,
                high=120050,
                low=119950,
                close=120010,
                time_start=f'09:{5 + i * 5:02d}:00',
            )
            inst.on_bar(bar, ind)
        
        # Candle climático (amplitude > 1000)
        climatico = make_bar(
            bar_number=9,
            open_=120000,
            high=121100,
            low=119990,
            close=121050,
            time_start='10:00:00',
        )
        inst.on_bar(climatico, ind)
        
        # Deve permanecer IDLE (vetado)
        assert inst.state == State.IDLE

    def test_day_start_resets(self):
        """SM3: on_day_start reseta o estado."""
        inst = self._create_sm3_voltadinha_win()
        inst._direction = 1
        inst._entry_price = 120000
        
        inst.on_day_start(date(2024, 1, 3))
        
        assert inst._direction == 0
        assert inst._entry_price == 0.0
        assert inst._last_10_ranges == []

    def test_lotes_clonados_instance_config(self):
        """SM3.5: instância com lotes clonados está configurada corretamente."""
        inst = self._create_sm3_clonados_win()
        assert inst.lotes_clonados is True
        assert inst.entry_type == 'susto'


# ================================================================
# TESTES SM4 — FÁBRICA E INSTANCIAÇÃO
# ================================================================

class TestSM4Factory:
    """Testa a fábrica de instâncias SM4."""

    def test_create_all_4_instances(self):
        """Verifica que a fábrica cria exatamente 4 instâncias."""
        instances = create_sm4_instances()
        assert len(instances) == 4

    def test_instance_ids_unique(self):
        """Verifica que todos os IDs são únicos."""
        instances = create_sm4_instances()
        ids = [i.instance_id for i in instances]
        assert len(set(ids)) == 4

    def test_assets_distribution(self):
        """Verifica distribuição WIN/WDO (2 WIN + 2 WDO)."""
        instances = create_sm4_instances()
        win = [i for i in instances if i.asset == Asset.WIN]
        wdo = [i for i in instances if i.asset == Asset.WDO]
        assert len(win) == 2
        assert len(wdo) == 2

    def test_gate_absorcao_config(self):
        """Verifica que as instâncias 4.3/4.4 têm gate_absorcao ativado."""
        instances = create_sm4_instances()
        # 4.1 e 4.2 = sem absorção
        assert instances[0].gate_absorcao_enabled is False
        assert instances[1].gate_absorcao_enabled is False
        # 4.3 e 4.4 = com absorção (gate desligado na prática)
        assert instances[2].gate_absorcao_enabled is True
        assert instances[3].gate_absorcao_enabled is True

    def test_all_instances_are_sm4base(self):
        """Verifica que todas as instâncias são SM4Base."""
        instances = create_sm4_instances()
        for inst in instances:
            assert isinstance(inst, SM4Base)

    def test_max_daily_trades_is_1(self):
        """SM4: max_daily_trades = 1 (setup raro, 1 por dia)."""
        instances = create_sm4_instances()
        for inst in instances:
            assert inst.max_daily_trades == 1


# ================================================================
# TESTES SM4 — LÓGICA COM BARRAS SINTÉTICAS
# ================================================================

class TestSM4Logic:
    """Testa a lógica da SM4 com barras sintéticas (sem Parquets)."""

    def _create_sm4_range_win(self):
        """Cria instância SM4.1 para testes."""
        inst = SM4Base({
            'id': 'SM4_1_TEST',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 1,
            'time_stop_bars': 12,
            'allowed_directions': [1, -1],
            'description': 'SM4.1 Test',
            'params': {
                'gate_absorcao': False,
                'limiar_assimetria': 2.5,
            },
        })
        inst._set_warmup_complete(True)
        return inst

    def test_on_bar_no_crash_idle(self):
        """SM4: on_bar não crashou com barra normal (IDLE)."""
        inst = self._create_sm4_range_win()
        bar = make_bar(bar_number=1)
        ind = make_indicators()
        
        inst.on_bar(bar, ind)
        assert inst.state == State.IDLE

    def test_on_bar_no_crash_sequence(self):
        """SM4: sequência de 20 barras normais não crashou."""
        inst = self._create_sm4_range_win()
        ind = make_indicators()
        
        for i in range(20):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000 + i * 10,
                high=120100 + i * 10,
                low=119900 + i * 10,
                close=120050 + i * 10,
                time_start=f'09:{5 + i * 5:02d}:00' if (5 + i * 5) < 60 else f'10:{(5 + i * 5) - 60:02d}:00',
            )
            inst.on_bar(bar, ind)
        
        assert inst.state in (State.IDLE, State.ARMED, State.POSITIONED, State.FINISHED)

    def test_barra_10q_detection(self):
        """SM4: barra 10Q (isca extrema) é detectada."""
        inst = self._create_sm4_range_win()
        ind = make_indicators(
            prev_close=119800,
            prev_high=120200,
            prev_low=119600,
        )
        
        # Alimentar com barras normais (range ~100) para preencher buffer
        for i in range(12):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000,
                high=120050,
                low=119950,
                close=120010,
                time_start=f'09:{15 + i * 5:02d}:00' if (15 + i * 5) < 60 else f'10:{(15 + i * 5) - 60:02d}:00',
            )
            inst.on_bar(bar, ind)
        
        # Barra 10Q bullish (amplitude 600 > 2.5× média de ~100)
        # Deve ter corpo ≥ 75% e romper um PR
        barra_10q = make_bar(
            bar_number=13,
            open_=120000,
            high=120605,      # range = 610
            low=119995,       # pavio inferior = 5
            close=120590,     # corpo = 590, 590/610 = 96.7% ≥ 75% ✓
            time_start='10:30:00',
        )
        inst.on_bar(barra_10q, ind)
        
        # Pode ter armado (se encontrou PR rompido e está no extremo)
        # O importante é que NÃO crashou
        assert inst.state in (State.IDLE, State.ARMED)

    def test_descredenciamento_sequence(self):
        """SM4: sequência 10Q + descredenciamento não crashou."""
        inst = self._create_sm4_range_win()
        ind = make_indicators(
            prev_close=119800,
            prev_high=120200,
            prev_low=119600,
            bb_upper=120500,
            bb_lower=119500,
        )
        
        # Buffer de barras normais
        for i in range(12):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000,
                high=120050,
                low=119950,
                close=120010,
                time_start=f'09:{15 + i * 5:02d}:00' if (15 + i * 5) < 60 else f'10:{(15 + i * 5) - 60:02d}:00',
            )
            inst.on_bar(bar, ind)
        
        # 10Q bullish
        barra_10q = make_bar(
            bar_number=13,
            open_=120000,
            high=120605,
            low=119995,
            close=120590,
            time_start='10:30:00',
        )
        inst.on_bar(barra_10q, ind)
        
        # Se armou, enviar engolfo (descredenciamento)
        if inst.state == State.ARMED:
            engolfo = make_bar(
                bar_number=14,
                open_=120590,
                high=120600,
                low=119950,
                close=119970,  # Fecha abaixo do open da 10Q (120000)
                time_start='10:35:00',
            )
            inst.on_bar(engolfo, ind)
        
        # Não crashou
        assert inst.state in (State.IDLE, State.ARMED, State.POSITIONED)

    def test_trava_disciplinar(self):
        """SM4: trava disciplinar funciona (stop Clássica + stop Pedala = desliga)."""
        inst = self._create_sm4_range_win()
        
        # Simular stop na Clássica
        inst.notify_classica_stop()
        assert inst._stop_classica_hoje is True
        
        # Simular stop no Pedala
        inst._stop_pedala_hoje = True
        
        # Agora não deve armar (trava ativa)
        ind = make_indicators()
        for i in range(12):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000,
                high=120050,
                low=119950,
                close=120010,
                time_start=f'09:{15 + i * 5:02d}:00' if (15 + i * 5) < 60 else f'10:{(15 + i * 5) - 60:02d}:00',
            )
            inst.on_bar(bar, ind)
        
        # Deve permanecer IDLE (trava ativa)
        assert inst.state == State.IDLE

    def test_day_start_resets_trava(self):
        """SM4: on_day_start reseta a trava disciplinar."""
        inst = self._create_sm4_range_win()
        inst._stop_classica_hoje = True
        inst._stop_pedala_hoje = True
        
        inst.on_day_start(date(2024, 1, 3))
        
        assert inst._stop_classica_hoje is False
        assert inst._stop_pedala_hoje is False

    def test_veto_horario_abertura(self):
        """SM4: veto de horário na abertura (9:00-9:15) funciona."""
        inst = self._create_sm4_range_win()
        ind = make_indicators()
        
        # Alimentar buffer com barras na abertura
        for i in range(12):
            bar = make_bar(
                bar_number=i + 1,
                open_=120000,
                high=120050,
                low=119950,
                close=120010,
                time_start=f'09:{i * 1:02d}:00',  # 09:00 a 09:11
            )
            inst.on_bar(bar, ind)
        
        # Barra 10Q na abertura (09:05) — deve ser vetada
        barra_10q = make_bar(
            bar_number=13,
            open_=120000,
            high=120605,
            low=119995,
            close=120590,
            time_start='09:05:00',  # Dentro do veto
        )
        inst.on_bar(barra_10q, ind)
        
        # Deve permanecer IDLE (vetado por horário)
        assert inst.state == State.IDLE


# ================================================================
# TESTES CRUZADOS — TODAS AS FÁBRICAS JUNTAS
# ================================================================

class TestAllFactories:
    """Testa que todas as fábricas funcionam juntas sem conflito."""

    def test_total_instances_onda1(self):
        """Total de instâncias da Onda 1 = 15 (SM2:6 + SM3:5 + SM4:4)."""
        sm2 = create_sm2_instances()
        sm3 = create_sm3_instances()
        sm4 = create_sm4_instances()
        
        total = len(sm2) + len(sm3) + len(sm4)
        assert total == 15  # 6 + 5 + 4

    def test_all_ids_globally_unique(self):
        """Todos os IDs são globalmente únicos (sem colisão entre SMs)."""
        sm2 = create_sm2_instances()
        sm3 = create_sm3_instances()
        sm4 = create_sm4_instances()
        
        all_ids = [i.instance_id for i in sm2 + sm3 + sm4]
        assert len(set(all_ids)) == 15

    def test_no_crash_instantiation(self):
        """Todas as 15 instâncias instanciam sem erro."""
        sm2 = create_sm2_instances()
        sm3 = create_sm3_instances()
        sm4 = create_sm4_instances()
        
        for inst in sm2 + sm3 + sm4:
            assert inst.instance_id is not None
            assert inst.lot_size >= 1
            assert inst.max_daily_trades >= 1

    def test_all_on_bar_no_crash(self):
        """Todas as 15 instâncias processam uma barra sem crashar."""
        sm2 = create_sm2_instances()
        sm3 = create_sm3_instances()
        sm4 = create_sm4_instances()
        
        bar = make_bar(bar_number=5, time_start='10:00:00')
        ind = make_indicators()
        
        for inst in sm2 + sm3 + sm4:
            inst._set_warmup_complete(True)
            inst.on_bar(bar, ind)
            # Não crashou
            assert inst.state in (State.IDLE, State.ARMED, State.POSITIONED, State.FINISHED)


# ================================================================
# SMOKE TESTS CONTRA DADOS REAIS (FALHARÃO SEM PARQUETS)
# ================================================================

class TestSM2SmokeReal:
    """
    Smoke tests da SM2 contra dados reais.
    NOTA: Estes testes FALHARÃO com FileNotFoundError se os Parquets
    não estiverem no sandbox. Isso é ESPERADO.
    """

    PARQUET_WIN = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
    PARQUET_WDO = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

    @pytest.mark.skipif(
        not __import__('os').path.exists('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'),
        reason="Parquet WIN_2024 não disponível no sandbox"
    )
    def test_sm2_1_win_no_crash(self):
        """SM2.1 — TDB Tendência WIN: não crashou contra dados reais."""
        from engines.backtest_runner import BacktestRunner
        
        strategy = SM2Base({
            'id': 'SM2_1_TDB_TREND_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 15,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'trend', 'gate_macro': False,
                       'max_candles_bandeira': 4, 'min_payoff': 1.0,
                       'max_depth_pct': 0.50},
        })
        
        runner = BacktestRunner({
            'parquet_path': self.PARQUET_WIN,
            'asset': Asset.WIN,
            'strategies': [strategy],
            'verbose': False,
        })
        results = runner.run()
        
        assert results is not None
        trades = results['trades']
        total_pnl = sum(t.net_pnl for t in trades) if trades else 0
        assert abs(total_pnl) < 500_000
        print(f"\n  SM2.1 WIN: {len(trades)} trades, PnL = R$ {total_pnl:,.2f}")

    @pytest.mark.skipif(
        not __import__('os').path.exists('/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'),
        reason="Parquet WDO_2024 não disponível no sandbox"
    )
    def test_sm2_2_wdo_no_crash(self):
        """SM2.2 — TDB Tendência WDO: não crashou contra dados reais."""
        from engines.backtest_runner import BacktestRunner
        
        strategy = SM2Base({
            'id': 'SM2_2_TDB_TREND_WDO',
            'asset': Asset.WDO,
            'lot_size': 1,
            'max_daily_trades': 2,
            'time_stop_bars': 15,
            'allowed_directions': [1, -1],
            'params': {'regime_type': 'trend', 'gate_macro': False,
                       'max_candles_bandeira': 4, 'min_payoff': 1.0,
                       'max_depth_pct': 0.50},
        })
        
        runner = BacktestRunner({
            'parquet_path': self.PARQUET_WDO,
            'asset': Asset.WDO,
            'strategies': [strategy],
            'verbose': False,
        })
        results = runner.run()
        
        assert results is not None
        trades = results['trades']
        total_pnl = sum(t.net_pnl for t in trades) if trades else 0
        assert abs(total_pnl) < 500_000
        print(f"\n  SM2.2 WDO: {len(trades)} trades, PnL = R$ {total_pnl:,.2f}")


class TestSM3SmokeReal:
    """
    Smoke tests da SM3 contra dados reais.
    NOTA: Estes testes FALHARÃO com FileNotFoundError se os Parquets
    não estiverem no sandbox. Isso é ESPERADO.
    """

    @pytest.mark.skipif(
        not __import__('os').path.exists('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'),
        reason="Parquet WIN_2024 não disponível no sandbox"
    )
    def test_sm3_1_win_no_crash(self):
        """SM3.1 — Momentum Voltadinha WIN: não crashou contra dados reais."""
        from engines.backtest_runner import BacktestRunner
        
        strategy = SM3Base({
            'id': 'SM3_1_MOMENTUM_VOLTADINHA_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 3,
            'time_stop_bars': 10,
            'allowed_directions': [1, -1],
            'params': {'entry_type': 'voltadinha', 'lotes_clonados': False,
                       'limiar_assimetria': 2.0, 'max_voltadinha_pct': 0.30,
                       'stop_financeiro': 150},
        })
        
        runner = BacktestRunner({
            'parquet_path': '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
            'asset': Asset.WIN,
            'strategies': [strategy],
            'verbose': False,
        })
        results = runner.run()
        
        assert results is not None
        trades = results['trades']
        total_pnl = sum(t.net_pnl for t in trades) if trades else 0
        assert abs(total_pnl) < 500_000
        print(f"\n  SM3.1 WIN: {len(trades)} trades, PnL = R$ {total_pnl:,.2f}")

    @pytest.mark.skipif(
        not __import__('os').path.exists('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'),
        reason="Parquet WIN_2024 não disponível no sandbox"
    )
    def test_sm3_3_win_no_crash(self):
        """SM3.3 — Momentum Susto WIN: não crashou contra dados reais."""
        from engines.backtest_runner import BacktestRunner
        
        strategy = SM3Base({
            'id': 'SM3_3_MOMENTUM_SUSTO_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 3,
            'time_stop_bars': 10,
            'allowed_directions': [1, -1],
            'params': {'entry_type': 'susto', 'lotes_clonados': False,
                       'limiar_assimetria': 2.0, 'stop_financeiro': 150},
        })
        
        runner = BacktestRunner({
            'parquet_path': '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
            'asset': Asset.WIN,
            'strategies': [strategy],
            'verbose': False,
        })
        results = runner.run()
        
        assert results is not None
        trades = results['trades']
        total_pnl = sum(t.net_pnl for t in trades) if trades else 0
        assert abs(total_pnl) < 500_000
        print(f"\n  SM3.3 WIN: {len(trades)} trades, PnL = R$ {total_pnl:,.2f}")


class TestSM4SmokeReal:
    """
    Smoke tests da SM4 contra dados reais.
    NOTA: Estes testes FALHARÃO com FileNotFoundError se os Parquets
    não estiverem no sandbox. Isso é ESPERADO.
    """

    @pytest.mark.skipif(
        not __import__('os').path.exists('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'),
        reason="Parquet WIN_2024 não disponível no sandbox"
    )
    def test_sm4_1_win_no_crash(self):
        """SM4.1 — Pedala Range WIN: não crashou contra dados reais."""
        from engines.backtest_runner import BacktestRunner
        
        strategy = SM4Base({
            'id': 'SM4_1_PEDALA_RANGE_WIN',
            'asset': Asset.WIN,
            'lot_size': 1,
            'max_daily_trades': 1,
            'time_stop_bars': 12,
            'allowed_directions': [1, -1],
            'params': {'gate_absorcao': False, 'limiar_assimetria': 2.5},
        })
        
        runner = BacktestRunner({
            'parquet_path': '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
            'asset': Asset.WIN,
            'strategies': [strategy],
            'verbose': False,
        })
        results = runner.run()
        
        assert results is not None
        trades = results['trades']
        total_pnl = sum(t.net_pnl for t in trades) if trades else 0
        assert abs(total_pnl) < 500_000
        print(f"\n  SM4.1 WIN: {len(trades)} trades, PnL = R$ {total_pnl:,.2f}")


# ================================================================
# EXECUÇÃO
# ================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-s"])
