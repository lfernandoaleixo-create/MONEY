"""
Calibração SM1 v2 Final — A Clássica com Stop Adaptativo + Trailing BE
=======================================================================
Abordagem em 2 fases:
  Fase 1: Calibrar ENTRADA (body_ratio, range_multiplier, min_range, time_stop) com stop default
           → Encontrar as melhores combinações de sinal
  Fase 2: Top 3 de entrada × Grid de SAÍDA (mult_atr, mult_range, trail_trigger)
           → Encontrar o melhor stop adaptativo para cada sinal

Instâncias ativas:
  - SM1_1: Clássica Trend WIN
  - SM1_2: Clássica Trend WDO
  - SM1_3: Clássica Consol WIN
  - SM1_4: Clássica Consol WDO
  - SM1_9: Clássica Emendada WIN
  - SM1_10: Clássica Emendada WDO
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
from strategies.sm1_a_classica import SM1Base

# ================================================================
# CONFIGURAÇÃO
# ================================================================
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'
OUTPUT_DIR = '/home/ubuntu/projeto_trading/framework/calibracao_resultados_sm1_v2'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Fase 1: Grid de ENTRADA
GRID_BODY_RATIO = [0.55, 0.65, 0.70, 0.80]
GRID_RANGE_MULTIPLIER = [1.2, 1.5, 1.8, 2.0]
GRID_TIME_STOP = [12, 16, 20, 25]

# Fase 2: Grid de SAÍDA (stop adaptativo) — SM1 precisa de stop CURTO
GRID_MULT_ATR = [0.3, 0.4, 0.5, 0.6]
GRID_MULT_RANGE = [0.3, 0.5, 0.7]
GRID_TRAIL_TRIGGER = [1.0, 1.5, 2.0]

# Instâncias
INSTANCES = [
    {
        'id': 'SM1_1_CLASSICA_TREND_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'regime_type': 'trend',
        'emendada': False,
        'label': 'Clássica Trend WIN',
    },
    {
        'id': 'SM1_2_CLASSICA_TREND_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'regime_type': 'trend',
        'emendada': False,
        'label': 'Clássica Trend WDO',
    },
    {
        'id': 'SM1_3_CLASSICA_CONSOL_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'regime_type': 'consolidation',
        'emendada': False,
        'label': 'Clássica Consol WIN',
    },
    {
        'id': 'SM1_4_CLASSICA_CONSOL_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'regime_type': 'consolidation',
        'emendada': False,
        'label': 'Clássica Consol WDO',
    },
    {
        'id': 'SM1_9_CLASSICA_EMENDADA_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'regime_type': 'trend',
        'emendada': True,
        'label': 'Clássica Emendada WIN',
    },
    {
        'id': 'SM1_10_CLASSICA_EMENDADA_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'regime_type': 'trend',
        'emendada': True,
        'label': 'Clássica Emendada WDO',
    },
]

NUM_WORKERS = 2

# ================================================================
# FASE 1: Calibrar ENTRADA
# ================================================================
def _run_fase1(args):
    """Backtest com parâmetros de entrada variáveis, stop default (meio da barra)."""
    (instance_id, asset, regime_type, emendada, parquet,
     body_ratio, range_mult, time_stop) = args
    config = {
        'id': instance_id,
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': time_stop,
        'allowed_directions': [1, -1],
        'description': 'SM1 Fase1',
        'params': {
            'regime_type': regime_type,
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': emendada,
            'body_ratio_min': body_ratio,
            'range_multiplier': range_mult,
        },
    }
    strategy = SM1Base(config)
    runner_config = {
        'parquet_path': parquet,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    result = runner.run()
    return {
        'body_ratio': body_ratio,
        'range_mult': range_mult,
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
    (instance_id, asset, regime_type, emendada, parquet,
     body_ratio, range_mult, time_stop,
     mult_atr, mult_range, trail_trigger) = args
    config = {
        'id': instance_id,
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 2,
        'time_stop_bars': time_stop,
        'allowed_directions': [1, -1],
        'description': 'SM1 Fase2',
        'params': {
            'regime_type': regime_type,
            'gate_macro': False,
            'gate_fluxo': False,
            'emendada': emendada,
            'body_ratio_min': body_ratio,
            'range_multiplier': range_mult,
            'trailing_trigger_r': trail_trigger,
        },
    }
    strategy = SM1Base(config)
    # Guardar parâmetros v2
    strategy._v2_mult_atr = mult_atr
    strategy._v2_mult_range = mult_range
    # Patch submit_order para stop adaptativo
    original_submit = strategy.submit_order
    def patched_submit(order):
        # Aplicar stop adaptativo baseado no candle de força
        if strategy._candle_forca_bar is not None and hasattr(strategy, '_last_indicators'):
            stop_pts = strategy._calcular_stop_adaptativo(
                strategy._candle_forca_bar,
                strategy._last_indicators,
                mult_atr=strategy._v2_mult_atr,
                mult_range=strategy._v2_mult_range,
            )
            if order.direction == 1:
                order.stop_loss = order.price - stop_pts
            else:
                order.stop_loss = order.price + stop_pts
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
        'body_ratio': body_ratio,
        'range_mult': range_mult,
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
    print("  CALIBRAÇÃO SM1 v2 FINAL — A Clássica + Stop Adaptativo + Trailing BE")
    print(f"  Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    resultados_finais = {}

    for instance in INSTANCES:
        inst_id = instance['id']
        label = instance['label']
        asset = instance['asset']
        parquet = instance['parquet']
        regime_type = instance['regime_type']
        emendada = instance['emendada']

        print(f"\n{'─' * 80}")
        print(f"  {label} ({inst_id})")
        print(f"{'─' * 80}")

        # ============ FASE 1 ============
        print(f"  FASE 1 — {label}")
        entrada_combos = list(product(
            GRID_BODY_RATIO,
            GRID_RANGE_MULTIPLIER,
            GRID_TIME_STOP,
        ))
        print(f"  Combinações: {len(entrada_combos)}")

        fase1_args = [
            (inst_id, asset, regime_type, emendada, parquet,
             br, rm, ts)
            for br, rm, ts in entrada_combos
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
            # Salvar JSON
            with open(os.path.join(OUTPUT_DIR, f'{inst_id}_v2.json'), 'w') as f:
                json.dump(resultados_finais[inst_id], f, indent=2)
            continue

        # Mostrar top 5
        for i, r in enumerate(valid[:5], 1):
            print(f"    #{i}: PF={r['profit_factor']:.2f}, Trades={r['total_trades']}, "
                  f"WR={r['win_rate']*100:.1f}% | body={r['body_ratio']}, "
                  f"range_mult={r['range_mult']}, time_stop={r['time_stop']}")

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
                    inst_id, asset, regime_type, emendada, parquet,
                    entrada['body_ratio'], entrada['range_mult'], entrada['time_stop'],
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
                print(f"    #{i}: PF={r['profit_factor']:.2f}, Trades={r['total_trades']}, "
                      f"WR={r['win_rate']*100:.1f}%")
                print(f"         Entrada: body={r['body_ratio']}, range_mult={r['range_mult']}, "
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
    print(f"  CALIBRAÇÃO SM1 v2 CONCLUÍDA — {elapsed_total:.1f} minutos")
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
