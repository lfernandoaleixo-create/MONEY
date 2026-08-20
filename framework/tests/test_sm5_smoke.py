"""
Smoke Tests — SM5 Segunda Barra.
====================================================================
Valida:
1. Instanciação correta
2. Detecção de Barra 1 válida (grande + corpo + não megabarra)
3. Entrada na Barra 2
4. Vetos (barra vazia, megabarra, espinha de peixe)
5. Regra 0x0 (breakeven após tocar alvo)
"""
import sys
from datetime import date, time, datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason, ContractSpecs,
    DailyReference, MacroContext
)
from strategies.sm5_segunda_barra import SM5Base, create_sm5_instances


# ================================================================
# HELPERS
# ================================================================

def make_bar(bar_number=1, open_=130000, high=130400, low=130000, close=130300,
             volume=5000, delta=100, date_='2024-01-02', time_start='09:00:00'):
    """Cria uma barra sintética para testes SM5."""
    return Bar(
        bar_date=date.fromisoformat(date_),
        time_start=time.fromisoformat(time_start),
        time_end=time.fromisoformat('09:04:59'),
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


def make_indicators(warmup=True, prev_close=129500, prev_high=131000, prev_low=129000):
    """Cria indicadores sintéticos para testes SM5.
    PRs são configurados para que o alvo (prev_high=131000) fique distante
    o suficiente da entrada (~130300) para gerar payoff >= 1.5:1.
    """
    return Indicators(
        ema_9=130000,
        ema_20=130000,
        ema_21=130000,
        ema_220=129500,
        sma_200=129000,
        atr_14=200,
        atr_10=200,
        bollinger_upper=131000,
        bollinger_middle=130000,
        bollinger_lower=129000,
        poc=130000,
        value_area_high=130800,
        value_area_low=129200,
        is_trading_range=False,
        range_high=131500,
        range_low=129000,
        terco_superior=130667,
        terco_inferior=129667,
        daily_ref=DailyReference(
            prev_close=prev_close,
            prev_high=prev_high,
            prev_low=prev_low,
            pivot=(prev_close + prev_high + prev_low) / 3,
            vwap_weekly=129900,
            vwap_monthly=129800,
            open_day=130000,
        ),
        macro=MacroContext(),
        warmup_complete=warmup,
    )


def create_test_instance(asset=Asset.WIN):
    """Cria uma instância SM5 para testes com parâmetros padrão."""
    config = {
        'id': f'SM5_TEST_{asset.name}',
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 1,
        'time_stop_bars': 12,
        'allowed_directions': [1, -1],
        'description': f'SM5 Test ({asset.name})',
        'params': {
            'macro_gate_enabled': False,
            'tamanho_min_mult': 1.5,
            'body_ratio_min': 0.50,
            'stop_meia_barra_pct': 0.50,
            'min_payoff_ratio': 1.5,
            'max_amplitude_megabarra': 800 if asset == Asset.WIN else 40.0,
            'min_amplitude_absoluta': 200 if asset == Asset.WIN else 8.0,
        },
    }
    instance = SM5Base(config)
    instance._warmup_complete = True
    return instance


# ================================================================
# TESTES
# ================================================================

def test_instanciacao():
    """Teste 1: Instanciação correta."""
    instances = create_sm5_instances()
    assert len(instances) == 4
    assert instances[0].instance_id == 'SM5_1_SEGUNDA_BARRA_WIN'
    assert instances[1].instance_id == 'SM5_2_SEGUNDA_BARRA_WDO'
    assert instances[2].instance_id == 'SM5_3_SEGUNDA_BARRA_MACRO_WIN'
    assert instances[3].instance_id == 'SM5_4_SEGUNDA_BARRA_MACRO_WDO'
    assert instances[0].asset == Asset.WIN
    assert instances[1].asset == Asset.WDO
    print("✅ test_instanciacao PASSED")


def test_barra_1_valida_bullish():
    """Teste 2: Barra 1 bullish grande com corpo → arma o setup."""
    sm5 = create_test_instance(Asset.WIN)
    
    # Barra 1: 09:00, bullish, amplitude=400 pts, corpo=300 pts (75%)
    barra_1 = make_bar(
        bar_number=1, open_=130000, high=130400, low=130000, close=130300,
        time_start='09:00:00'
    )
    indicators = make_indicators()
    
    sm5.on_bar(barra_1, indicators)
    
    assert sm5._is_armed == True, f"Expected armed, got {sm5._is_armed}"
    assert sm5._barra_1_direction == 1, f"Expected direction=1, got {sm5._barra_1_direction}"
    print("✅ test_barra_1_valida_bullish PASSED")


def test_barra_1_valida_bearish():
    """Teste 3: Barra 1 bearish grande com corpo → arma o setup."""
    sm5 = create_test_instance(Asset.WIN)
    
    # Barra 1: bearish, amplitude=400 pts, corpo=300 pts (75%)
    # Close=130100, stop_distance=200, precisa PR abaixo de 130100-300=129800
    # prev_low=129000 é um PR válido (distância=1100, payoff=1100/200=5.5)
    barra_1 = make_bar(
        bar_number=1, open_=130400, high=130400, low=130000, close=130100,
        time_start='09:00:00'
    )
    indicators = make_indicators()
    
    sm5.on_bar(barra_1, indicators)
    
    assert sm5._is_armed == True, f"Expected armed, got {sm5._is_armed}"
    assert sm5._barra_1_direction == -1
    print("✅ test_barra_1_valida_bearish PASSED")


def test_veto_barra_vazia():
    """Teste 4: Barra 1 com corpo pequeno (vazia) → NÃO arma."""
    sm5 = create_test_instance(Asset.WIN)
    
    # Barra 1: amplitude=400 pts, mas corpo=80 pts (20%) — barra vazia
    barra_1 = make_bar(
        bar_number=1, open_=130200, high=130400, low=130000, close=130280,
        time_start='09:00:00'
    )
    indicators = make_indicators()
    
    sm5.on_bar(barra_1, indicators)
    
    assert sm5._is_armed == False, "Barra vazia não deveria armar"
    print("✅ test_veto_barra_vazia PASSED")


def test_veto_megabarra():
    """Teste 5: Barra 1 gigante (megabarra) → NÃO arma."""
    sm5 = create_test_instance(Asset.WIN)
    
    # Barra 1: amplitude=900 pts (> 800 = megabarra)
    barra_1 = make_bar(
        bar_number=1, open_=130000, high=130900, low=130000, close=130800,
        time_start='09:00:00'
    )
    indicators = make_indicators()
    
    sm5.on_bar(barra_1, indicators)
    
    assert sm5._is_armed == False, "Megabarra não deveria armar"
    print("✅ test_veto_megabarra PASSED")


def test_veto_barra_pequena():
    """Teste 6: Barra 1 pequena (< min_amplitude_absoluta) → NÃO arma."""
    sm5 = create_test_instance(Asset.WIN)
    
    # Barra 1: amplitude=100 pts (< 200 = piso)
    barra_1 = make_bar(
        bar_number=1, open_=130000, high=130100, low=130000, close=130080,
        time_start='09:00:00'
    )
    indicators = make_indicators()
    
    sm5.on_bar(barra_1, indicators)
    
    assert sm5._is_armed == False, "Barra pequena não deveria armar"
    print("✅ test_veto_barra_pequena PASSED")


def test_entrada_barra_2():
    """Teste 7: Barra 1 válida + Barra 2 → submete ordem MARKET."""
    sm5 = create_test_instance(Asset.WIN)
    
    # Barra 1: bullish, amplitude=400, corpo=300
    barra_1 = make_bar(
        bar_number=1, open_=130000, high=130400, low=130000, close=130300,
        time_start='09:00:00'
    )
    indicators = make_indicators()
    sm5.on_bar(barra_1, indicators)
    assert sm5._is_armed == True
    
    # Barra 2: 09:05 (qualquer barra normal, não espinha de peixe)
    barra_2 = make_bar(
        bar_number=2, open_=130300, high=130500, low=130250, close=130450,
        time_start='09:05:00'
    )
    sm5.on_bar(barra_2, indicators)
    
    # Deve ter submetido ordem
    assert len(sm5._pending_orders) == 1, f"Expected 1 order, got {len(sm5._pending_orders)}"
    order = sm5._pending_orders[0]
    assert order.direction == 1, f"Expected direction=1, got {order.direction}"
    assert order.stop_loss < 130300  # Stop abaixo da entrada
    assert sm5.state == State.ARMED
    print("✅ test_entrada_barra_2 PASSED")


def test_veto_espinha_de_peixe():
    """Teste 8: Barra 1 + Barra 2 com espinha de peixe → NÃO entra."""
    sm5 = create_test_instance(Asset.WIN)
    
    # Barra 1: bullish com rabo grande em cima (pavio sup = 200/500 = 40%)
    barra_1 = make_bar(
        bar_number=1, open_=130000, high=130500, low=130000, close=130300,
        time_start='09:00:00'
    )
    indicators = make_indicators()
    sm5.on_bar(barra_1, indicators)
    assert sm5._is_armed == True
    
    # Barra 2: com rabo grande embaixo (pavio inf = 250/350 = 71%)
    barra_2 = make_bar(
        bar_number=2, open_=130350, high=130400, low=130050, close=130350,
        time_start='09:05:00'
    )
    sm5.on_bar(barra_2, indicators)
    
    # Espinha de peixe: Barra 1 rabo em cima (200/500=40% >= 30%) + Barra 2 rabo embaixo (300/350=86% >= 30%)
    assert len(sm5._pending_orders) == 0, "Espinha de peixe deveria vetar entrada"
    print("✅ test_veto_espinha_de_peixe PASSED")


def test_max_daily_trades():
    """Teste 9: Após 1 trade, não arma mais no mesmo dia."""
    sm5 = create_test_instance(Asset.WIN)
    sm5._daily_trades = 1  # Já fez 1 trade hoje
    
    barra_1 = make_bar(
        bar_number=1, open_=130000, high=130400, low=130000, close=130300,
        time_start='09:00:00'
    )
    indicators = make_indicators()
    sm5.on_bar(barra_1, indicators)
    
    # Não deveria armar (já atingiu max_daily_trades=1)
    assert sm5._is_armed == False, "Não deveria armar após atingir max_daily_trades"
    print("✅ test_max_daily_trades PASSED")


def test_regra_0x0():
    """Teste 10: Regra 0x0 — tocou alvo → move stop para breakeven."""
    sm5 = create_test_instance(Asset.WIN)
    
    # Simular posição aberta
    sm5.state = State.POSITIONED
    sm5._entry_price = 130300
    sm5._target_price = 130700
    sm5._barra_1_direction = 1
    sm5._barra_count_today = 3
    sm5._current_date = date(2024, 1, 2)
    
    # Criar posição mock
    sm5.position = Position(
        instance_id=sm5.instance_id,
        direction=1,
        entry_price=130300,
        qty=1,
        stop_loss=130100,
        take_profit=130700,
        entry_time=datetime(2024, 1, 2, 9, 5),
        asset=Asset.WIN,
        order_id='TEST_ORDER_001',
    )
    
    # Barra que toca o alvo (high >= target)
    bar_toca_alvo = make_bar(
        bar_number=3, open_=130500, high=130720, low=130450, close=130600,
        time_start='09:10:00'
    )
    indicators = make_indicators()
    sm5.on_bar(bar_toca_alvo, indicators)
    
    assert sm5._tocou_alvo == True, "Deveria marcar que tocou o alvo"
    assert sm5._regra_0x0_ativa == True, "Regra 0x0 deveria estar ativa"
    # O stop deveria ter sido movido para breakeven (entry_price)
    assert sm5.position.stop_loss == 130300, f"Stop deveria ser breakeven (130300), got {sm5.position.stop_loss}"
    print("✅ test_regra_0x0 PASSED")


def test_new_day_reset():
    """Teste 11: Novo dia reseta o estado."""
    sm5 = create_test_instance(Asset.WIN)
    sm5._current_date = date(2024, 1, 2)
    sm5._is_armed = True
    sm5._barra_1_direction = 1
    sm5._barra_count_today = 5
    
    # Nova barra de outro dia — Barra 1 válida
    barra_novo_dia = make_bar(
        bar_number=1, open_=131000, high=131400, low=131000, close=131300,
        date_='2024-01-03', time_start='09:00:00'
    )
    indicators = make_indicators()
    sm5.on_bar(barra_novo_dia, indicators)
    
    # Deve ter resetado e avaliado como nova Barra 1
    assert sm5._current_date == date(2024, 1, 3)
    assert sm5._barra_count_today == 1
    # E como a barra é válida, deve ter armado
    assert sm5._is_armed == True
    print("✅ test_new_day_reset PASSED")


# ================================================================
# RUNNER
# ================================================================

if __name__ == '__main__':
    print("=" * 60)
    print("  SMOKE TESTS — SM5 Segunda Barra")
    print("=" * 60)
    
    test_instanciacao()
    test_barra_1_valida_bullish()
    test_barra_1_valida_bearish()
    test_veto_barra_vazia()
    test_veto_megabarra()
    test_veto_barra_pequena()
    test_entrada_barra_2()
    test_veto_espinha_de_peixe()
    test_max_daily_trades()
    test_regra_0x0()
    test_new_day_reset()
    
    print("\n" + "=" * 60)
    print("  TODOS OS 11 TESTES PASSARAM ✅")
    print("=" * 60)
