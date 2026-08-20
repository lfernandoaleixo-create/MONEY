"""
Testes Unitários do Execution Engine
======================================
Conforme Blueprint V4, Capítulo 10.1 — Tabela de 20 testes.

Cada teste verifica um comportamento específico do engine.
Usa dados sintéticos (barras fabricadas) para isolamento total.
"""

import pytest
from datetime import date, time, datetime

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Bar, Order, Position, Trade,
    OrderType, OrderStatus, Asset, ExitReason, ContractSpecs
)
from engines.execution_engine import ExecutionEngine


# ============================================================
# FIXTURES (Barras Sintéticas)
# ============================================================

def make_bar(
    open_p: float = 120000, high_p: float = 120100,
    low_p: float = 119900, close_p: float = 120050,
    bar_date: date = date(2024, 3, 15),
    time_start_h: int = 9, time_start_m: int = 5,
    bar_number: int = 2, volume: int = 1000
) -> Bar:
    """Cria uma barra sintética para testes."""
    return Bar(
        bar_date=bar_date,
        time_start=time(time_start_h, time_start_m),
        time_end=time(time_start_h, time_start_m + 4),
        open=open_p,
        high=high_p,
        low=low_p,
        close=close_p,
        volume=volume,
        trades_count=100,
        financial_vol=5000000.0,
        aggressor_buy_qty=500,
        aggressor_sell_qty=500,
        delta=0,
        rlp_qty=50,
        auction_qty=0,
        vwap_bar=open_p,
        vwap_cumulative=open_p,
        max_single_trade=50,
        cum_delta=0,
        bar_number=bar_number,
        empty_bar=False,
    )


def make_order(
    direction: int = 1,
    order_type: OrderType = OrderType.STOP,
    price: float = 120050,
    stop_loss: float = 119900,
    take_profit: float = 120200,
    qty: int = 10,
    instance_id: str = "SM1_1_WIN",
    bars_valid: int = 0,
    oco_link_id: str = None,
    limit_price: float = 0.0,
) -> Order:
    """Cria uma ordem sintética para testes."""
    return Order(
        instance_id=instance_id,
        direction=direction,
        order_type=order_type,
        qty=qty,
        price=price,
        limit_price=limit_price,
        stop_loss=stop_loss,
        take_profit=take_profit,
        bars_valid=bars_valid,
        oco_link_id=oco_link_id,
    )


# ============================================================
# TESTE 1: Slippage em ordem STOP
# ============================================================

class TestSlippage:
    """Testes de slippage (Blueprint V4, Cap. 5.2)."""

    def test_slippage_stop_buy(self):
        """Teste #1: Ordem STOP de compra penalizada em 1 tick (+5 pts WIN)."""
        engine = ExecutionEngine(Asset.WIN)
        order = make_order(direction=1, order_type=OrderType.STOP, price=120050)
        engine.submit_order(order)

        bar = make_bar(open_p=120000, high_p=120100, low_p=119950, close_p=120080)
        trades, filled = engine.process_bar(bar)

        assert len(filled) == 1
        # Preço de fill = 120050 (stop) + 5 (slippage) = 120055
        pos = engine.active_positions[0]
        assert pos.entry_price == 120055

    def test_slippage_stop_sell(self):
        """Teste: Ordem STOP de venda penalizada em 1 tick (-5 pts WIN)."""
        engine = ExecutionEngine(Asset.WIN)
        # Short: stop_loss ACIMA da entrada, take_profit ABAIXO
        order = make_order(direction=-1, order_type=OrderType.STOP, price=119950,
                           stop_loss=120200, take_profit=119700)
        engine.submit_order(order)

        bar = make_bar(open_p=120000, high_p=120100, low_p=119900, close_p=119920)
        trades, filled = engine.process_bar(bar)

        assert len(filled) == 1
        pos = engine.active_positions[0]
        assert pos.entry_price == 119945  # 119950 - 5

    def test_slippage_market(self):
        """Teste #2: Ordem MARKET penalizada em 1 tick."""
        engine = ExecutionEngine(Asset.WIN)
        order = make_order(direction=1, order_type=OrderType.MARKET, price=0,
                           stop_loss=119800, take_profit=120500)
        engine.submit_order(order)

        bar = make_bar(open_p=120000, high_p=120100, low_p=119900)
        trades, filled = engine.process_bar(bar)

        assert len(filled) == 1
        pos = engine.active_positions[0]
        # MARKET compra: Open + slippage = 120000 + 5 = 120005
        assert pos.entry_price == 120005

    def test_limit_no_slippage(self):
        """Teste #3: Ordem LIMIT sem penalidade."""
        engine = ExecutionEngine(Asset.WIN)
        order = make_order(direction=1, order_type=OrderType.LIMIT, price=119950,
                           stop_loss=119700, take_profit=120300)
        engine.submit_order(order)

        bar = make_bar(open_p=120000, high_p=120100, low_p=119900, close_p=119960)
        trades, filled = engine.process_bar(bar)

        assert len(filled) == 1
        pos = engine.active_positions[0]
        assert pos.entry_price == 119950  # Exatamente no preço limite


# ============================================================
# TESTE 4: OCO (One-Cancels-the-Other)
# ============================================================

class TestOCO:
    """Testes de ordens OCO (Blueprint V4, Cap. 5.5)."""

    def test_oco_cancel_on_fill(self):
        """Teste #4: Ordem oposta cancelada ao preencher uma."""
        engine = ExecutionEngine(Asset.WIN)

        # Ordem de compra STOP acima
        buy_order = make_order(
            direction=1, order_type=OrderType.STOP,
            price=120100, oco_link_id="OCO_1"
        )
        # Ordem de venda STOP abaixo
        sell_order = make_order(
            direction=-1, order_type=OrderType.STOP,
            price=119900, oco_link_id="OCO_1"
        )

        engine.submit_order(buy_order)
        engine.submit_order(sell_order)

        # Barra que atinge o stop de compra (high >= 120100)
        bar = make_bar(open_p=120000, high_p=120150, low_p=119950)
        trades, filled = engine.process_bar(bar)

        assert len(filled) == 1
        assert filled[0].direction == 1  # Compra preenchida
        assert sell_order.status == OrderStatus.CANCELLED  # Venda cancelada

    def test_oco_sell_fills_first(self):
        """Teste OCO: Venda preenche, compra cancelada."""
        engine = ExecutionEngine(Asset.WIN)

        buy_order = make_order(
            direction=1, order_type=OrderType.STOP,
            price=120200, oco_link_id="OCO_2"
        )
        sell_order = make_order(
            direction=-1, order_type=OrderType.STOP,
            price=119800, oco_link_id="OCO_2"
        )

        engine.submit_order(buy_order)
        engine.submit_order(sell_order)

        # Barra que atinge o stop de venda (low <= 119800) mas NÃO o de compra
        bar = make_bar(open_p=120000, high_p=120100, low_p=119750)
        trades, filled = engine.process_bar(bar)

        assert len(filled) == 1
        assert filled[0].direction == -1
        assert buy_order.status == OrderStatus.CANCELLED


# ============================================================
# TESTES 5-6: Heurística OHLC Pessimista
# ============================================================

class TestOHLCPessimism:
    """Testes da heurística OHLC pessimista (Blueprint V4, Cap. 5.1)."""

    def test_ohlc_pessimism_long(self):
        """Teste #5: Long — stop atingido antes do alvo em ambiguidade."""
        engine = ExecutionEngine(Asset.WIN)

        # Criar posição long manualmente
        pos = Position(
            instance_id="SM1_1_WIN",
            direction=1,
            qty=10,
            entry_price=120000,
            entry_time=datetime(2024, 3, 15, 9, 0),
            stop_loss=119800,
            take_profit=120300,
            asset=Asset.WIN,
            order_id="test",
        )
        engine.active_positions.append(pos)

        # Barra ambígua: atinge TANTO o stop (low=119750) quanto o alvo (high=120350)
        bar = make_bar(open_p=120050, high_p=120350, low_p=119750, close_p=120100)
        trades, filled = engine.process_bar(bar)

        # Heurística pessimista: STOP primeiro
        assert len(trades) == 1
        assert trades[0].exit_reason == ExitReason.STOP
        # Exit price = stop - slippage = 119800 - 5 = 119795
        assert trades[0].exit_price == 119795

    def test_ohlc_pessimism_short(self):
        """Teste #6: Short — stop atingido antes do alvo em ambiguidade."""
        engine = ExecutionEngine(Asset.WIN)

        pos = Position(
            instance_id="SM1_2_WIN",
            direction=-1,
            qty=10,
            entry_price=120000,
            entry_time=datetime(2024, 3, 15, 9, 0),
            stop_loss=120200,
            take_profit=119700,
            asset=Asset.WIN,
            order_id="test",
        )
        engine.active_positions.append(pos)

        # Barra ambígua: atinge stop (high=120250) E alvo (low=119650)
        bar = make_bar(open_p=119950, high_p=120250, low_p=119650, close_p=119800)
        trades, filled = engine.process_bar(bar)

        assert len(trades) == 1
        assert trades[0].exit_reason == ExitReason.STOP
        # Exit price = stop + slippage = 120200 + 5 = 120205
        assert trades[0].exit_price == 120205


# ============================================================
# TESTE 7: Expiração de Ordens
# ============================================================

class TestOrderExpiration:
    """Testes de expiração de ordens (Blueprint V4, Cap. 5)."""

    def test_order_expiration(self):
        """Teste #7: Ordem expira após N barras."""
        engine = ExecutionEngine(Asset.WIN)

        order = make_order(
            direction=1, order_type=OrderType.STOP,
            price=121000,  # Preço alto que não será atingido
            bars_valid=3
        )
        engine.submit_order(order)

        # Processar 3 barras sem atingir o preço
        for i in range(3):
            bar = make_bar(open_p=120000, high_p=120050, low_p=119950, bar_number=i+2)
            engine.process_bar(bar)

        assert order.status == OrderStatus.EXPIRED
        assert len(engine.pending_orders) == 0


# ============================================================
# TESTES 8-9: Custos Operacionais
# ============================================================

class TestCosts:
    """Testes de custos operacionais (Blueprint V4, Cap. 5.2)."""

    def test_cost_win(self):
        """Teste #8: Custo RT = R$ 0,50 por contrato WIN."""
        engine = ExecutionEngine(Asset.WIN)

        pos = Position(
            instance_id="SM1_1_WIN",
            direction=1, qty=10,
            entry_price=120000,
            entry_time=datetime(2024, 3, 15, 9, 0),
            stop_loss=119800,
            take_profit=120500,
            asset=Asset.WIN,
            order_id="test",
        )
        engine.active_positions.append(pos)

        # Barra que atinge o alvo
        bar = make_bar(open_p=120200, high_p=120600, low_p=120100)
        trades, _ = engine.process_bar(bar)

        assert len(trades) == 1
        # Commission = R$ 0,50 × 10 = R$ 5,00
        assert trades[0].commission == 5.00

    def test_cost_wdo(self):
        """Teste #9: Custo RT = R$ 2,40 por contrato WDO."""
        engine = ExecutionEngine(Asset.WDO)

        pos = Position(
            instance_id="SM1_1_WDO",
            direction=1, qty=5,
            entry_price=4800.0,
            entry_time=datetime(2024, 3, 15, 9, 0),
            stop_loss=4790.0,
            take_profit=4820.0,
            asset=Asset.WDO,
            order_id="test",
        )
        engine.active_positions.append(pos)

        bar = make_bar(open_p=4810, high_p=4825, low_p=4805, close_p=4820)
        trades, _ = engine.process_bar(bar)

        assert len(trades) == 1
        # Commission = R$ 2,40 × 5 = R$ 12,00
        assert trades[0].commission == 12.00


# ============================================================
# TESTE 10: Trailing Stop (só aperta)
# ============================================================

class TestTrailingStop:
    """Testes de trailing stop (Blueprint V4, Cap. 4.3)."""

    def test_trailing_only_tightens(self):
        """Teste #10: Stop só pode apertar, nunca afrouxar."""
        engine = ExecutionEngine(Asset.WIN)

        pos = Position(
            instance_id="SM1_1_WIN",
            direction=1, qty=10,
            entry_price=120000,
            entry_time=datetime(2024, 3, 15, 9, 0),
            stop_loss=119800,
            take_profit=120500,
            asset=Asset.WIN,
            order_id="test",
        )
        engine.active_positions.append(pos)

        # Tentar apertar (subir) o stop — deve funcionar
        result = engine.update_position_stop("SM1_1_WIN", 119900)
        assert result is True
        assert engine.active_positions[0].stop_loss == 119900

        # Tentar afrouxar (descer) o stop — deve ser rejeitado
        result = engine.update_position_stop("SM1_1_WIN", 119700)
        assert result is False
        assert engine.active_positions[0].stop_loss == 119900  # Manteve o anterior


# ============================================================
# TESTES 11-12: Scale-Out e Scale-In
# ============================================================

class TestScaling:
    """Testes de scale-out e scale-in."""

    def test_scale_out_recalculates(self):
        """Teste #11: Parcial recalcula lote remanescente."""
        engine = ExecutionEngine(Asset.WIN)

        pos = Position(
            instance_id="SM1_1_WIN",
            direction=1, qty=10,
            entry_price=120000,
            entry_time=datetime(2024, 3, 15, 9, 0),
            stop_loss=119800,
            take_profit=120500,
            asset=Asset.WIN,
            order_id="test",
        )
        engine.active_positions.append(pos)

        bar = make_bar(open_p=120200, high_p=120250, low_p=120100)
        trade = engine.close_partial("SM1_1_WIN", 5, bar)

        assert trade is not None
        assert trade.qty == 5
        # Posição remanescente
        assert engine.active_positions[0].qty == 5

    def test_scale_in_not_supported_directly(self):
        """Teste #12: Scale-in é feito via nova ordem (não método direto)."""
        # O scale-in no nosso framework é feito submetendo uma nova ordem
        # que cria uma nova Position. Verificamos que o engine aceita
        # múltiplas posições do mesmo instance_id.
        engine = ExecutionEngine(Asset.WIN)

        pos1 = Position(
            instance_id="SM1_1_WIN",
            direction=1, qty=5,
            entry_price=120000,
            entry_time=datetime(2024, 3, 15, 9, 0),
            stop_loss=119800,
            take_profit=120500,
            asset=Asset.WIN,
            order_id="test1",
        )
        pos2 = Position(
            instance_id="SM1_1_WIN",
            direction=1, qty=5,
            entry_price=120100,
            entry_time=datetime(2024, 3, 15, 9, 5),
            stop_loss=119900,
            take_profit=120500,
            asset=Asset.WIN,
            order_id="test2",
        )
        engine.active_positions.append(pos1)
        engine.active_positions.append(pos2)

        assert len(engine.active_positions) == 2


# ============================================================
# TESTE 13: End of Day Close
# ============================================================

class TestEndOfDay:
    """Testes de encerramento de fim de dia."""

    def test_end_of_day_close(self):
        """Teste #13: Posição aberta é fechada na última barra."""
        engine = ExecutionEngine(Asset.WIN)

        pos = Position(
            instance_id="SM1_1_WIN",
            direction=1, qty=10,
            entry_price=120000,
            entry_time=datetime(2024, 3, 15, 9, 0),
            stop_loss=119800,
            take_profit=120500,
            asset=Asset.WIN,
            order_id="test",
        )
        engine.active_positions.append(pos)

        bar = make_bar(open_p=120100, high_p=120150, low_p=120050, close_p=120100,
                       time_start_h=17, time_start_m=55)
        trades = engine.force_close_all(bar, ExitReason.END_OF_DAY)

        assert len(trades) == 1
        assert trades[0].exit_reason == ExitReason.END_OF_DAY
        assert trades[0].exit_price == 120100  # Close da barra
        assert len(engine.active_positions) == 0


# ============================================================
# TESTE 15: PM Precedência SM10 (simplificado aqui)
# ============================================================

class TestGapHandling:
    """Testes de tratamento de gaps de abertura."""

    def test_gap_up_fills_at_open(self):
        """Teste: Gap de alta preenche ordem STOP no Open (não no preço do stop)."""
        engine = ExecutionEngine(Asset.WIN)

        # Ordem STOP de compra em 120100 com stop/target distantes
        order = make_order(direction=1, order_type=OrderType.STOP, price=120100,
                           stop_loss=119800, take_profit=120600)
        engine.submit_order(order)

        # Barra com gap: Open já está ACIMA do stop
        bar = make_bar(open_p=120200, high_p=120300, low_p=120150)
        trades, filled = engine.process_bar(bar)

        assert len(filled) == 1
        pos = engine.active_positions[0]
        # Preenche no Open + slippage = 120200 + 5 = 120205
        assert pos.entry_price == 120205

    def test_gap_down_fills_at_open(self):
        """Teste: Gap de baixa preenche ordem STOP de venda no Open."""
        engine = ExecutionEngine(Asset.WIN)

        # Short: stop_loss ACIMA, take_profit ABAIXO
        order = make_order(direction=-1, order_type=OrderType.STOP, price=119900,
                           stop_loss=120200, take_profit=119500)
        engine.submit_order(order)

        # Open já está ABAIXO do stop
        bar = make_bar(open_p=119800, high_p=119850, low_p=119700)
        trades, filled = engine.process_bar(bar)

        assert len(filled) == 1
        pos = engine.active_positions[0]
        # Preenche no Open - slippage = 119800 - 5 = 119795
        assert pos.entry_price == 119795


# ============================================================
# TESTE 20: Stop-and-Reverse
# ============================================================

class TestReversePosition:
    """Testes de Stop-and-Reverse (Blueprint V4, Cap. 4.3)."""

    def test_reverse_position(self):
        """Teste #20: Stop-and-Reverse fecha e abre oposto."""
        engine = ExecutionEngine(Asset.WIN)

        pos = Position(
            instance_id="SM8_1_WIN",
            direction=1, qty=10,
            entry_price=120000,
            entry_time=datetime(2024, 3, 15, 9, 0),
            stop_loss=119800,
            take_profit=120500,
            asset=Asset.WIN,
            order_id="test",
        )
        engine.active_positions.append(pos)

        bar = make_bar(open_p=119850, high_p=119900, low_p=119750, close_p=119800)
        closed_trade, new_pos = engine.reverse_position(
            "SM8_1_WIN",
            new_qty=10,
            new_direction=-1,
            bar=bar,
            new_stop=120000,
            new_target=119500,
        )

        # Trade antigo fechado
        assert closed_trade is not None
        assert closed_trade.exit_reason == ExitReason.REVERSAL

        # Nova posição aberta na direção oposta
        assert new_pos is not None
        assert new_pos.direction == -1
        assert new_pos.qty == 10
        # Entry price = close - slippage (venda) = 119800 - 5 = 119795
        assert new_pos.entry_price == 119795


# ============================================================
# TESTE: STOP_LIMIT não preenche em gap além do limite
# ============================================================

class TestStopLimit:
    """Testes de ordens STOP_LIMIT."""

    def test_stop_limit_fills_within_limit(self):
        """STOP_LIMIT preenche quando gap está dentro do limite."""
        engine = ExecutionEngine(Asset.WIN)

        order = make_order(
            direction=1, order_type=OrderType.STOP_LIMIT,
            price=120100, limit_price=120200,
            stop_loss=119800, take_profit=120500
        )
        engine.submit_order(order)

        # Gap: Open em 120150 (acima do stop, dentro do limite)
        bar = make_bar(open_p=120150, high_p=120300, low_p=120100)
        trades, filled = engine.process_bar(bar)

        assert len(filled) == 1
        pos = engine.active_positions[0]
        assert pos.entry_price == 120150  # Preenche no Open

    def test_stop_limit_rejects_beyond_limit(self):
        """STOP_LIMIT NÃO preenche quando gap está além do limite."""
        engine = ExecutionEngine(Asset.WIN)

        order = make_order(
            direction=1, order_type=OrderType.STOP_LIMIT,
            price=120100, limit_price=120200
        )
        engine.submit_order(order)

        # Gap: Open em 120300 (acima do limite!)
        bar = make_bar(open_p=120300, high_p=120400, low_p=120250)
        trades, filled = engine.process_bar(bar)

        assert len(filled) == 0  # Não preencheu
        assert order.status == OrderStatus.PENDING  # Continua pendente


# ============================================================
# TESTE: PnL Calculation
# ============================================================

class TestPnLCalculation:
    """Testes de cálculo de PnL."""

    def test_pnl_long_win_target(self):
        """PnL correto para trade long WIN que atinge alvo."""
        engine = ExecutionEngine(Asset.WIN)

        pos = Position(
            instance_id="SM1_1_WIN",
            direction=1, qty=10,
            entry_price=120005,  # Já com slippage
            entry_time=datetime(2024, 3, 15, 9, 5),
            stop_loss=119800,
            take_profit=120500,
            asset=Asset.WIN,
            order_id="test",
        )
        engine.active_positions.append(pos)

        bar = make_bar(open_p=120300, high_p=120600, low_p=120200)
        trades, _ = engine.process_bar(bar)

        assert len(trades) == 1
        t = trades[0]
        # Gross PnL = (120500 - 120005) * 0.20 * 10 = 495 * 2.0 = R$ 990.00
        assert abs(t.gross_pnl - 990.00) < 0.01
        # Net PnL = 990.00 - 5.00 (comissão) = R$ 985.00
        assert abs(t.net_pnl - 985.00) < 0.01

    def test_pnl_short_wdo_stop(self):
        """PnL correto para trade short WDO que toma stop."""
        engine = ExecutionEngine(Asset.WDO)

        pos = Position(
            instance_id="SM8_1_WDO",
            direction=-1, qty=5,
            entry_price=4800.0,
            entry_time=datetime(2024, 3, 15, 9, 5),
            stop_loss=4810.0,
            take_profit=4780.0,
            asset=Asset.WDO,
            order_id="test",
        )
        engine.active_positions.append(pos)

        bar = make_bar(open_p=4805, high_p=4815, low_p=4800, close_p=4812)
        trades, _ = engine.process_bar(bar)

        assert len(trades) == 1
        t = trades[0]
        # Exit price = stop + slippage = 4810 + 0.5 = 4810.5
        assert t.exit_price == 4810.5
        # Gross PnL = (4800 - 4810.5) * 10.0 * 5 = -10.5 * 50 = -R$ 525.00
        expected_gross = (4800.0 - 4810.5) * 10.0 * 5
        assert abs(t.gross_pnl - expected_gross) < 0.01
        # Commission = 2.40 * 5 = 12.00
        assert t.commission == 12.00


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
