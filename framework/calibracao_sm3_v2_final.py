"""
Calibração SM3 v2 Final — Momentum com Stop Adaptativo + Trailing BE
=====================================================================
Abordagem em 2 fases:
  Fase 1: Calibrar ENTRADA (limiar_assimetria, max_voltadinha_pct, time_stop) com stop default
           → Encontrar as melhores combinações de sinal
  Fase 2: Top 3 de entrada × Grid de SAÍDA (mult_atr, mult_range, trail_trigger)
           → Encontrar o melhor stop adaptativo para cada sinal

Instâncias ativas:
  - SM3_1: Momentum Voltadinha WIN
  - SM3_2: Momentum Voltadinha WDO
  - SM3_3: Momentum Susto WIN
  - SM3_4: Momentum Susto WDO
  - SM3_5: Momentum Clonados WIN
"""
import sys
import os
import json
import time as time_mod
from itertools import product
from multiprocessing import Pool
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from core.models import Asset, Order, OrderType
from engines.data_engine import DataEngine
from engines.backtest_runner import BacktestRunner
from strategies.sm3_momentum import SM3Base

# ================================================================
# CONFIGURAÇÃO
# ================================================================
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'
OUTPUT_DIR = '/home/ubuntu/projeto_trading/framework/calibracao_resultados_sm3_v2'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Fase 1: Grid de ENTRADA
GRID_LIMIAR_ASSIMETRIA = [1.5, 2.0, 2.5, 3.0]
GRID_MAX_VOLTADINHA_PCT = [0.20, 0.30, 0.40, 0.50]  # Só para instâncias voltadinha
GRID_TIME_STOP = [8, 10, 14, 18]

# Fase 2: Grid de SAÍDA (stop adaptativo) — SM3 precisa de stop LARGO
GRID_MULT_ATR = [1.0, 1.2, 1.5, 2.0]
GRID_MULT_RANGE = [0.3, 0.5, 0.7]
GRID_TRAIL_TRIGGER = [1.0, 1.5, 2.0]

# Instâncias
INSTANCES = [
    {
        'id': 'SM3_1_MOMENTUM_VOLTADINHA_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'entry_type': 'voltadinha',
        'lotes_clonados': False,
        'label': 'Momentum Voltadinha WIN',
    },
    {
        'id': 'SM3_2_MOMENTUM_VOLTADINHA_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'entry_type': 'voltadinha',
        'lotes_clonados': False,
        'label': 'Momentum Voltadinha WDO',
    },
    {
        'id': 'SM3_3_MOMENTUM_SUSTO_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'entry_type': 'susto',
        'lotes_clonados': False,
        'label': 'Momentum Susto WIN',
    },
    {
        'id': 'SM3_4_MOMENTUM_SUSTO_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'entry_type': 'susto',
        'lotes_clonados': False,
        'label': 'Momentum Susto WDO',
    },
    {
        'id': 'SM3_5_MOMENTUM_CLONADOS_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'entry_type': 'susto',
        'lotes_clonados': True,
        'label': 'Momentum Clonados WIN',
    },
]

NUM_WORKERS = 2

# Stop financeiro default por ativo
WIN_STOP_DEFAULT = 150
WDO_STOP_DEFAULT = 7.0


# ================================================================
# FASE 1: Calibrar ENTRADA
# ================================================================
def _run_fase1(args):
    """Backtest com parâmetros de entrada variáveis, stop default."""
    (instance_id, asset, entry_type, lotes_clonados, parquet,
     limiar_assim, voltadinha_pct, time_stop) = args

    stop_fin = WIN_STOP_DEFAULT if asset == Asset.WIN else WDO_STOP_DEFAULT

    params = {
        'entry_type': entry_type,
        'lotes_clonados': lotes_clonados,
        'limiar_assimetria': limiar_assim,
        'stop_financeiro': stop_fin,
    }
    if entry_type == 'voltadinha':
        params['max_voltadinha_pct'] = voltadinha_pct

    config = {
        'id': instance_id,
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': time_stop,
        'allowed_directions': [1, -1],
        'description': 'SM3 Fase1',
        'params': params,
    }
    strategy = SM3Base(config)
    runner_config = {
        'parquet_path': parquet,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    result = runner.run()
    return {
        'limiar_assim': limiar_assim,
        'voltadinha_pct': voltadinha_pct,
        'time_stop': time_stop,
        'profit_factor': result.get('profit_factor', 0),
        'total_trades': result.get('total_trades', 0),
        'win_rate': result.get('win_rate', 0),
    }


# ================================================================
# FASE 2: Calibrar SAÍDA (Stop Adaptativo + Trailing BE)
# ================================================================
def _run_fase2(args):
    """Backtest com parâmetros de entrada fixos + stop adaptativo variável."""
    (instance_id, asset, entry_type, lotes_clonados, parquet,
     limiar_assim, voltadinha_pct, time_stop,
     mult_atr, mult_range, trail_trigger) = args

    stop_fin = WIN_STOP_DEFAULT if asset == Asset.WIN else WDO_STOP_DEFAULT

    params = {
        'entry_type': entry_type,
        'lotes_clonados': lotes_clonados,
        'limiar_assimetria': limiar_assim,
        'stop_financeiro': stop_fin,
        'trailing_trigger_r': trail_trigger,
    }
    if entry_type == 'voltadinha':
        params['max_voltadinha_pct'] = voltadinha_pct

    config = {
        'id': instance_id,
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': time_stop,
        'allowed_directions': [1, -1],
        'description': 'SM3 Fase2',
        'params': params,
    }
    strategy = SM3Base(config)
    # Guardar parâmetros v2
    strategy._v2_mult_atr = mult_atr
    strategy._v2_mult_range = mult_range
    # Patch submit_order para stop adaptativo
    original_submit = strategy.submit_order
    def patched_submit(order):
        # Aplicar stop adaptativo baseado no candle assimétrico
        if strategy._candle_assimetrico is not None and hasattr(strategy, '_last_indicators'):
            stop_pts = strategy._calcular_stop_adaptativo(
                strategy._candle_assimetrico,
                strategy._last_indicators,
                mult_atr=strategy._v2_mult_atr,
                mult_range=strategy._v2_mult_range,
            )
            # Para MARKET, price=0 no momento da submissão
            # O stop será calculado em relação ao fill price
            # Precisamos ajustar: usar o close da barra como proxy
            entry_proxy = strategy._candle_assimetrico.close
            if order.direction == 1:
                order.stop_loss = entry_proxy - stop_pts
            else:
                order.stop_loss = entry_proxy + stop_pts
            # Remover take_profit fixo — deixar o trailing gerenciar
            order.take_profit = 0  # Sem alvo fixo, trailing decide
        original_submit(order)
    strategy.submit_order = patched_submit
    # Patch on_bar para guardar indicators
    original_on_bar = strategy.on_bar
    def patched_on_bar(bar, indicators):
        strategy._last_indicators = indicators
        original_on_bar(bar, indicators)
    strategy.on_bar = patched_on_bar
    runner_config = {
        'parquet_path': parquet,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    result = runner.run()
    return {
        'limiar_assim': limiar_assim,
        'voltadinha_pct': voltadinha_pct,
        'time_stop': time_stop,
        'mult_atr': mult_atr,
        'mult_range': mult_range,
        'trail_trigger': trail_trigger,
        'profit_factor': result.get('profit_factor', 0),
        'total_trades': result.get('total_trades', 0),
        'win_rate': result.get('win_rate', 0),
    }


# ================================================================
# MAIN
# ================================================================
def main():
    start_total = time_mod.time()
    print("=" * 80)
    print("  CALIBRAÇÃO SM3 v2 FINAL — Momentum + Stop Adaptativo + Trailing BE")
    print(f"  Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    resultados_finais = {}

    for instance in INSTANCES:
        inst_id = instance['id']
        label = instance['label']
        asset = instance['asset']
        parquet = instance['parquet']
        entry_type = instance['entry_type']
        lotes_clonados = instance['lotes_clonados']

        print(f"\n{'─' * 80}")
        print(f"  {label} ({inst_id})")
        print(f"{'─' * 80}")

        # ============ FASE 1 ============
        print(f"  FASE 1 — {label}")

        # Para voltadinha: 4×4×4=64 combos. Para susto: 4×1×4=16 combos
        if entry_type == 'voltadinha':
            entrada_combos = list(product(
                GRID_LIMIAR_ASSIMETRIA,
                GRID_MAX_VOLTADINHA_PCT,
                GRID_TIME_STOP,
            ))
        else:
            # Susto não usa voltadinha_pct
            entrada_combos = list(product(
                GRID_LIMIAR_ASSIMETRIA,
                [0.30],  # placeholder, não usado
                GRID_TIME_STOP,
            ))

        print(f"  Combinações: {len(entrada_combos)}")

        fase1_args = [
            (inst_id, asset, entry_type, lotes_clonados, parquet,
             la, vp, ts)
            for la, vp, ts in entrada_combos
        ]

        t0 = time_mod.time()
        with Pool(NUM_WORKERS) as pool:
            fase1_results = pool.map(_run_fase1, fase1_args)
        elapsed = time_mod.time() - t0
        print(f"  Tempo: {elapsed:.1f}s")

        # Filtrar resultados com >= 5 trades
        valid = [r for r in fase1_results if r['total_trades'] >= 5]
        valid.sort(key=lambda x: x['profit_factor'], reverse=True)
        print(f"  Resultados com >=5 trades: {len(valid)}")

        if not valid:
            print("  Sem resultados da Fase 1. Pulando.")
            resultados_finais[inst_id] = {
                'label': label,
                'fase1_top5': [],
                'fase2_top10': [],
                'melhor': None,
            }
            with open(os.path.join(OUTPUT_DIR, f'{inst_id}_v2.json'), 'w') as f:
                json.dump(resultados_finais[inst_id], f, indent=2)
            continue

        # Mostrar top 5
        for i, r in enumerate(valid[:5], 1):
            extra = f", volt_pct={r['voltadinha_pct']}" if entry_type == 'voltadinha' else ""
            print(f"    #{i}: PF={r['profit_factor']:.2f}, Trades={r['total_trades']}, "
                  f"WR={r['win_rate']*100:.1f}% | limiar={r['limiar_assim']}{extra}, "
                  f"time_stop={r['time_stop']}")

        # ============ FASE 2 ============
        print(f"  FASE 2 — {label}")
        top3_entrada = valid[:3]
        saida_combos = list(product(GRID_MULT_ATR, GRID_MULT_RANGE, GRID_TRAIL_TRIGGER))
        total_fase2 = len(top3_entrada) * len(saida_combos)
        print(f"  Combinações: {total_fase2} (top {len(top3_entrada)} entrada × {len(saida_combos)} saída)")

        fase2_args = []
        for entrada in top3_entrada:
            for ma, mr, tt in saida_combos:
                fase2_args.append((
                    inst_id, asset, entry_type, lotes_clonados, parquet,
                    entrada['limiar_assim'], entrada['voltadinha_pct'], entrada['time_stop'],
                    ma, mr, tt
                ))

        t0 = time_mod.time()
        with Pool(NUM_WORKERS) as pool:
            fase2_results = pool.map(_run_fase2, fase2_args)
        elapsed = time_mod.time() - t0
        print(f"  Tempo: {elapsed:.1f}s")

        # Filtrar e ordenar
        valid2 = [r for r in fase2_results if r['total_trades'] >= 5]
        valid2.sort(key=lambda x: x['profit_factor'], reverse=True)
        print(f"  Resultados com >=5 trades: {len(valid2)}")

        if valid2:
            for i, r in enumerate(valid2[:5], 1):
                extra = f", volt_pct={r['voltadinha_pct']}" if entry_type == 'voltadinha' else ""
                print(f"    #{i}: PF={r['profit_factor']:.2f}, Trades={r['total_trades']}, "
                      f"WR={r['win_rate']*100:.1f}%")
                print(f"         Entrada: limiar={r['limiar_assim']}{extra}, "
                      f"time_stop={r['time_stop']}")
                print(f"         Saída:   mult_atr={r['mult_atr']}, mult_range={r['mult_range']}, "
                      f"trail={r['trail_trigger']}")

        # Salvar resultados
        resultados_finais[inst_id] = {
            'label': label,
            'fase1_top5': valid[:5],
            'fase2_top10': valid2[:10],
            'melhor': valid2[0] if valid2 else None,
        }
        with open(os.path.join(OUTPUT_DIR, f'{inst_id}_v2.json'), 'w') as f:
            json.dump(resultados_finais[inst_id], f, indent=2)

    # ============ RESUMO FINAL ============
    elapsed_total = (time_mod.time() - start_total) / 60
    print(f"\n{'=' * 80}")
    print(f"  CALIBRAÇÃO SM3 v2 CONCLUÍDA — {elapsed_total:.1f} minutos")
    print(f"{'=' * 80}")
    for inst_id, data in resultados_finais.items():
        melhor = data.get('melhor')
        if melhor:
            print(f"  {data['label']}:")
            print(f"    MELHOR: PF={melhor['profit_factor']:.2f}, "
                  f"Trades={melhor['total_trades']}, WR={melhor['win_rate']*100:.1f}%")
        else:
            print(f"  {data['label']}: SEM RESULTADOS")
    print(f"  Resultados salvos em: {OUTPUT_DIR}")


if __name__ == '__main__':
    main()
