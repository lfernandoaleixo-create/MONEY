"""
Testes Smoke + Diagnóstico de Volume — SM8 e SM9 (Onda 3)
===========================================================
Segue rigorosamente o processo das Ondas 1 e 2:
1. Testes de instanciação e atributos
2. Backtest rápido com parâmetros default para medir volume de sinais
3. Se volume < 30 trades em 6 meses → ALERTA (precisa ajustar)
"""

import sys
import json
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.sm8_range_fader import SM8Base, create_sm8_instances
from strategies.sm9_breakout_mode import SM9Base, create_sm9_instances
from core.models import Asset, State
from engines.backtest_runner import BacktestRunner


def test_sm8_instanciation():
    """Testa instanciação e atributos da SM8."""
    instances = create_sm8_instances()
    assert len(instances) == 4, f"Esperado 4 instâncias, obteve {len(instances)}"
    
    # Verificar assets
    win_count = sum(1 for i in instances if i.asset == Asset.WIN)
    wdo_count = sum(1 for i in instances if i.asset == Asset.WDO)
    assert win_count == 2, f"Esperado 2 WIN, obteve {win_count}"
    assert wdo_count == 2, f"Esperado 2 WDO, obteve {wdo_count}"
    
    # Verificar gates
    active = [i for i in instances if not i.gate_absorcao]
    gated = [i for i in instances if i.gate_absorcao]
    assert len(active) == 2, f"Esperado 2 ativas, obteve {len(active)}"
    assert len(gated) == 2, f"Esperado 2 com gate, obteve {len(gated)}"
    
    # Verificar estado inicial
    for inst in instances:
        assert inst.state == State.IDLE, f"{inst.instance_id} não está IDLE"
    
    print("✓ SM8 instanciação OK (4 instâncias, 2 WIN, 2 WDO, 2 ativas, 2 gated)")


def test_sm9_instanciation():
    """Testa instanciação e atributos da SM9."""
    instances = create_sm9_instances()
    assert len(instances) == 4, f"Esperado 4 instâncias, obteve {len(instances)}"
    
    # Verificar assets
    win_count = sum(1 for i in instances if i.asset == Asset.WIN)
    wdo_count = sum(1 for i in instances if i.asset == Asset.WDO)
    assert win_count == 2, f"Esperado 2 WIN, obteve {win_count}"
    assert wdo_count == 2, f"Esperado 2 WDO, obteve {wdo_count}"
    
    # Verificar gates
    active = [i for i in instances if not i.gate_macro]
    gated = [i for i in instances if i.gate_macro]
    assert len(active) == 2, f"Esperado 2 ativas, obteve {len(active)}"
    assert len(gated) == 2, f"Esperado 2 com gate, obteve {len(gated)}"
    
    # Verificar estado inicial
    for inst in instances:
        assert inst.state == State.IDLE, f"{inst.instance_id} não está IDLE"
    
    print("✓ SM9 instanciação OK (4 instâncias, 2 WIN, 2 WDO, 2 ativas, 2 gated)")


def test_sm8_volume():
    """Roda backtest SM8 WIN com parâmetros default para medir volume."""
    print("\n--- Diagnóstico SM8 WIN (default params) ---")
    
    strategy = SM8Base({
        'id': 'SM8_DIAG_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': 8,
        'allowed_directions': [1, -1],
        'description': 'SM8 Diagnóstico WIN',
        'params': {
            'tr_min_bars': 10,
            'tr_max_amplitude_atr': 2.5,
            'max_bars_to_fail': 3,
            'min_breakout_pct': 0.3,
            'min_body_pct': 0.50,
            'stop_buffer_atr': 0.2,
            'target_mode': 'middle',
            'target_rr': 1.5,
            'max_rr': 2.5,
            'time_stop_bars': 8,
            'trail_be_trigger': 1.0,
            'expiracao_barras': 2,
            'gate_absorcao': False,
        },
    })
    
    runner_config = {
        'parquet_path': '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'asset': Asset.WIN,
        'strategies': [strategy],
    }
    
    runner = BacktestRunner(runner_config)
    result = runner.run()
    
    trades = result.get('total_trades', 0)
    pf = result.get('profit_factor', 0)
    wr = result.get('win_rate', 0)
    net = result.get('net_result', 0)
    
    print(f"  Trades: {trades}")
    print(f"  PF: {pf:.2f}")
    print(f"  WR: {wr:.1f}%")
    print(f"  Net: R$ {net:.0f}")
    
    if trades < 30:
        print(f"  ⚠️ ALERTA: Volume baixo ({trades} < 30). Pode precisar de ajuste.")
    else:
        print(f"  ✓ Volume adequado ({trades} trades em 6 meses)")
    
    return {'trades': trades, 'pf': pf, 'wr': wr, 'net': net}


def test_sm9_volume():
    """Roda backtest SM9 WIN com parâmetros default para medir volume."""
    print("\n--- Diagnóstico SM9 WIN (default params) ---")
    
    strategy = SM9Base({
        'id': 'SM9_DIAG_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': 5,
        'allowed_directions': [1, -1],
        'description': 'SM9 Diagnóstico WIN',
        'params': {
            'compression_min_bars': 5,
            'compression_max_bars': 20,
            'compression_max_range_atr': 1.0,
            'compression_min_overlap': 0.60,
            'entry_mode': 'bilateral_oco',
            'entry_buffer_ticks': 1,
            'expiracao_barras': 5,
            'stop_mode': 'estrutural',
            'stop_buffer_atr': 0.1,
            'target_mode': 'measured_move',
            'target_mm_mult': 1.0,
            'target_rr': 2.0,
            'time_stop_bars': 5,
            'trail_be_trigger': 1.0,
            'gate_macro': False,
        },
    })
    
    runner_config = {
        'parquet_path': '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'asset': Asset.WIN,
        'strategies': [strategy],
    }
    
    runner = BacktestRunner(runner_config)
    result = runner.run()
    
    trades = result.get('total_trades', 0)
    pf = result.get('profit_factor', 0)
    wr = result.get('win_rate', 0)
    net = result.get('net_result', 0)
    
    print(f"  Trades: {trades}")
    print(f"  PF: {pf:.2f}")
    print(f"  WR: {wr:.1f}%")
    print(f"  Net: R$ {net:.0f}")
    
    if trades < 30:
        print(f"  ⚠️ ALERTA: Volume baixo ({trades} < 30). Pode precisar de ajuste.")
    else:
        print(f"  ✓ Volume adequado ({trades} trades em 6 meses)")
    
    return {'trades': trades, 'pf': pf, 'wr': wr, 'net': net}


if __name__ == '__main__':
    print("=" * 60)
    print("TESTES SMOKE + DIAGNÓSTICO DE VOLUME — ONDA 3 (SM8 + SM9)")
    print("=" * 60)
    
    # Testes de instanciação
    test_sm8_instanciation()
    test_sm9_instanciation()
    
    # Diagnóstico de volume
    sm8_result = test_sm8_volume()
    sm9_result = test_sm9_volume()
    
    # Resumo
    print("\n" + "=" * 60)
    print("RESUMO DIAGNÓSTICO:")
    print(f"  SM8 WIN: {sm8_result['trades']} trades, PF={sm8_result['pf']:.2f}")
    print(f"  SM9 WIN: {sm9_result['trades']} trades, PF={sm9_result['pf']:.2f}")
    print("=" * 60)
    
    # Salvar resultado
    resultado = {
        'sm8_win_default': sm8_result,
        'sm9_win_default': sm9_result,
    }
    with open('diagnostico_onda3_resultado.json', 'w') as f:
        json.dump(resultado, f, indent=2)
    print("\nResultados salvos em diagnostico_onda3_resultado.json")
