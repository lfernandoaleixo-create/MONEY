"""
Calibração SM2 v2 — Trade da Bunda com Stop Adaptativo + Trailing BE
=====================================================================

Abordagem em 2 fases:
  Fase 1: Calibrar ENTRADA (candles_band, depth, payoff, bars_valid) com stop default
           → Encontrar as melhores combinações de sinal
  Fase 2: Top 3 de entrada × Grid de SAÍDA (mult_atr, mult_range, trail_trigger)
           → Encontrar o melhor stop adaptativo para cada sinal

Instâncias ativas:
  - SM2_1: TDB Trend WIN
  - SM2_2: TDB Trend WDO
  - SM2_3: TDB Consol WIN
  - SM2_4: TDB Consol WDO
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
from strategies.sm2_trade_da_bunda import SM2Base

# ================================================================
# CONFIGURAÇÃO
# ================================================================

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'
OUTPUT_DIR = '/home/ubuntu/projeto_trading/framework/calibracao_resultados_sm2_v2'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Fase 1: Grid de ENTRADA
GRID_CANDLES_BANDEIRA = [4, 6, 8]
GRID_DEPTH_PCT = [0.50, 0.65, 0.75]
GRID_MIN_PAYOFF = [0.5, 0.8, 1.0]
GRID_BARS_VALID = [3, 5, 6]

# Fase 2: Grid de SAÍDA (stop adaptativo)
GRID_MULT_ATR = [0.6, 0.8, 1.0, 1.2]
GRID_MULT_RANGE = [0.3, 0.5, 0.7]
GRID_TRAIL_TRIGGER = [1.0, 1.5, 2.0]

# Instâncias
INSTANCES = [
    {
        'id': 'SM2_1_TDB_TREND_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'regime_type': 'trend',
        'label': 'TDB Trend WIN',
    },
    {
        'id': 'SM2_2_TDB_TREND_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'regime_type': 'trend',
        'label': 'TDB Trend WDO',
    },
    {
        'id': 'SM2_3_TDB_CONSOL_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'regime_type': 'consolidation',
        'label': 'TDB Consol WIN',
    },
    {
        'id': 'SM2_4_TDB_CONSOL_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'regime_type': 'consolidation',
        'label': 'TDB Consol WDO',
    },
]

# ================================================================
# FASE 1: CALIBRAR ENTRADA
# ================================================================

def _run_fase1(args):
    """Backtest com parâmetros de entrada variáveis, stop default."""
    (instance_id, asset, regime_type, parquet,
     candles_band, depth_pct, min_payoff, bars_valid) = args
    
    config = {
        'id': instance_id,
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': 16,
        'allowed_directions': [1, -1],
        'description': 'SM2 Fase1',
        'params': {
            'regime_type': regime_type,
            'gate_macro': False,
            'max_candles_bandeira': candles_band,
            'min_payoff': min_payoff,
            'max_depth_pct': depth_pct,
        },
    }
    
    strategy = SM2Base(config)
    
    # Patch bars_valid
    original_submit = strategy.submit_order
    def patched_submit(order):
        order.bars_valid = bars_valid
        original_submit(order)
    strategy.submit_order = patched_submit
    
    runner_config = {
        'parquet_path': parquet,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    
    runner = BacktestRunner(runner_config)
    result = runner.run()
    
    return {
        'candles_band': candles_band,
        'depth_pct': depth_pct,
        'min_payoff': min_payoff,
        'bars_valid': bars_valid,
        'total_trades': result.get('total_trades', 0),
        'profit_factor': result.get('profit_factor', 0),
        'win_rate': result.get('win_rate', 0),
        'pnl_total': result.get('pnl_total', 0),
        'avg_win': result.get('avg_win', 0),
        'avg_loss': result.get('avg_loss', 0),
    }


def run_fase1(instance):
    """Fase 1: Encontrar melhores combinações de entrada."""
    inst_id = instance['id']
    asset = instance['asset']
    regime_type = instance['regime_type']
    label = instance['label']
    parquet = instance['parquet']
    
    print(f"\n  FASE 1 — {label}")
    
    combos = list(product(
        GRID_CANDLES_BANDEIRA,
        GRID_DEPTH_PCT,
        GRID_MIN_PAYOFF,
        GRID_BARS_VALID,
    ))
    
    print(f"  Combinações: {len(combos)}")
    
    args_list = [
        (inst_id, asset, regime_type, parquet, cb, dp, mp, bv)
        for cb, dp, mp, bv in combos
    ]
    
    start = time_mod.time()
    
    with Pool(processes=2) as pool:
        results = pool.map(_run_fase1, args_list)
    
    elapsed = time_mod.time() - start
    
    # Filtrar e ordenar
    # Critério: priorizar trades >= 5, depois PF
    valid = [r for r in results if r['total_trades'] >= 5]
    valid.sort(key=lambda x: (x['profit_factor'] * min(x['total_trades'], 30)), reverse=True)
    
    print(f"  Tempo: {elapsed:.1f}s")
    print(f"  Resultados com >=5 trades: {len(valid)}")
    
    if valid:
        for i, r in enumerate(valid[:5]):
            print(f"    #{i+1}: PF={r['profit_factor']:.2f}, Trades={r['total_trades']}, "
                  f"WR={r['win_rate']*100:.1f}% | "
                  f"candles={r['candles_band']}, depth={r['depth_pct']}, "
                  f"payoff={r['min_payoff']}, bars={r['bars_valid']}")
    
    return valid[:5]  # Top 5 para Fase 2


# ================================================================
# FASE 2: CALIBRAR SAÍDA (STOP ADAPTATIVO)
# ================================================================

def _run_fase2(args):
    """Backtest com parâmetros de entrada fixos + stop adaptativo variável."""
    (instance_id, asset, regime_type, parquet,
     candles_band, depth_pct, min_payoff, bars_valid,
     mult_atr, mult_range, trail_trigger) = args
    
    config = {
        'id': instance_id,
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': 16,
        'allowed_directions': [1, -1],
        'description': 'SM2 Fase2',
        'params': {
            'regime_type': regime_type,
            'gate_macro': False,
            'max_candles_bandeira': candles_band,
            'min_payoff': min_payoff,
            'max_depth_pct': depth_pct,
            'trailing_trigger_r': trail_trigger,
        },
    }
    
    strategy = SM2Base(config)
    
    # Guardar parâmetros v2
    strategy._v2_mult_atr = mult_atr
    strategy._v2_mult_range = mult_range
    strategy._v2_bars_valid = bars_valid
    
    # Patch submit_order para stop adaptativo
    original_submit = strategy.submit_order
    def patched_submit(order):
        # Aplicar stop adaptativo baseado na barra de força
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
        
        order.bars_valid = strategy._v2_bars_valid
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
        'candles_band': candles_band,
        'depth_pct': depth_pct,
        'min_payoff': min_payoff,
        'bars_valid': bars_valid,
        'mult_atr': mult_atr,
        'mult_range': mult_range,
        'trail_trigger': trail_trigger,
        'total_trades': result.get('total_trades', 0),
        'profit_factor': result.get('profit_factor', 0),
        'win_rate': result.get('win_rate', 0),
        'pnl_total': result.get('pnl_total', 0),
        'avg_win': result.get('avg_win', 0),
        'avg_loss': result.get('avg_loss', 0),
        'max_drawdown': result.get('max_drawdown', 0),
    }


def run_fase2(instance, top_entrada):
    """Fase 2: Encontrar melhor stop adaptativo para os top sinais."""
    inst_id = instance['id']
    asset = instance['asset']
    regime_type = instance['regime_type']
    label = instance['label']
    parquet = instance['parquet']
    
    print(f"\n  FASE 2 — {label}")
    
    if not top_entrada:
        print(f"  Sem resultados da Fase 1. Pulando.")
        return []
    
    # Grid de saída
    saida_combos = list(product(GRID_MULT_ATR, GRID_MULT_RANGE, GRID_TRAIL_TRIGGER))
    
    # Combinar top entrada × grid saída
    args_list = []
    for entrada in top_entrada[:3]:  # Top 3 de entrada
        for ma, mr, tt in saida_combos:
            args_list.append((
                inst_id, asset, regime_type, parquet,
                entrada['candles_band'], entrada['depth_pct'],
                entrada['min_payoff'], entrada['bars_valid'],
                ma, mr, tt
            ))
    
    print(f"  Combinações: {len(args_list)} (top {min(3, len(top_entrada))} entrada × {len(saida_combos)} saída)")
    
    start = time_mod.time()
    
    with Pool(processes=2) as pool:
        results = pool.map(_run_fase2, args_list)
    
    elapsed = time_mod.time() - start
    
    # Filtrar e ordenar
    valid = [r for r in results if r['total_trades'] >= 5]
    valid.sort(key=lambda x: x['profit_factor'], reverse=True)
    
    print(f"  Tempo: {elapsed:.1f}s")
    print(f"  Resultados com >=5 trades: {len(valid)}")
    
    if valid:
        for i, r in enumerate(valid[:5]):
            print(f"    #{i+1}: PF={r['profit_factor']:.2f}, Trades={r['total_trades']}, "
                  f"WR={r['win_rate']*100:.1f}%")
            print(f"         Entrada: candles={r['candles_band']}, depth={r['depth_pct']}, "
                  f"payoff={r['min_payoff']}, bars={r['bars_valid']}")
            print(f"         Saída:   mult_atr={r['mult_atr']}, mult_range={r['mult_range']}, "
                  f"trail={r['trail_trigger']}")
    
    return valid


# ================================================================
# MAIN
# ================================================================

def main():
    print("=" * 80)
    print("  CALIBRAÇÃO SM2 v2 — Trade da Bunda + Stop Adaptativo + Trailing BE")
    print(f"  Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    total_start = time_mod.time()
    all_final_results = {}
    
    for instance in INSTANCES:
        print(f"\n{'─'*80}")
        print(f"  {instance['label']} ({instance['id']})")
        print(f"{'─'*80}")
        
        # Fase 1
        top_entrada = run_fase1(instance)
        
        # Fase 2
        final_results = run_fase2(instance, top_entrada)
        
        # Salvar
        output = {
            'instance_id': instance['id'],
            'label': instance['label'],
            'asset': instance['asset'].value,
            'regime_type': instance['regime_type'],
            'fase1_top5': top_entrada[:5],
            'fase2_top10': final_results[:10],
            'timestamp': datetime.now().isoformat(),
        }
        
        output_path = os.path.join(OUTPUT_DIR, f"{instance['id']}_v2.json")
        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2, default=str)
        
        all_final_results[instance['id']] = output
    
    total_elapsed = time_mod.time() - total_start
    
    # Resumo final
    print(f"\n{'='*80}")
    print(f"  CALIBRAÇÃO SM2 v2 CONCLUÍDA — {total_elapsed/60:.1f} minutos")
    print(f"{'='*80}")
    
    # Salvar resumo consolidado
    summary = {
        'total_elapsed_minutes': total_elapsed / 60,
        'timestamp': datetime.now().isoformat(),
        'instances': {},
    }
    
    for inst_id, data in all_final_results.items():
        best_f1 = data['fase1_top5'][0] if data['fase1_top5'] else None
        best_f2 = data['fase2_top10'][0] if data['fase2_top10'] else None
        summary['instances'][inst_id] = {
            'label': data['label'],
            'best_entrada': best_f1,
            'best_final': best_f2,
        }
        
        if best_f2:
            print(f"\n  {data['label']}:")
            print(f"    MELHOR: PF={best_f2['profit_factor']:.2f}, "
                  f"Trades={best_f2['total_trades']}, WR={best_f2['win_rate']*100:.1f}%")
    
    with open(os.path.join(OUTPUT_DIR, 'RESUMO_SM2_V2.json'), 'w') as f:
        json.dump(summary, f, indent=2, default=str)
    
    print(f"\n  Resultados salvos em: {OUTPUT_DIR}")


if __name__ == '__main__':
    main()
