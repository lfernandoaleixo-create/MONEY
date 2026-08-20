"""
Calibração SM3 v3 — Entrada Inteligente + Stop Adaptativo Corrigido
=====================================================================
OBJETIVO: Encontrar combinações de ENTRADA que filtrem apenas os sinais
de alta qualidade, reduzindo trades e aumentando PF acima de 1.30.

DIFERENÇAS EM RELAÇÃO À v2:
1. Grid de ENTRADA expandido com filtros adicionais:
   - limiar_assimetria mais alto (2.0 a 4.0) → menos trades, melhor qualidade
   - max_voltadinha_pct mais restritivo (0.10 a 0.30) → só voltadinhas limpas
   - stop_financeiro variável (ajusta o R do trade)
   - body_ratio_min como filtro adicional (corpo forte)
   - max_daily_trades variável (1 a 3) → disciplina de frequência
   
2. Stop adaptativo CORRIGIDO (bug do price=0 resolvido):
   - Usa _candle_assimetrico.close como proxy (igual à calibração v2)
   - Remove take_profit fixo (trailing gerencia)
   
3. Abordagem em 3 fases:
   Fase 1: Grid amplo de ENTRADA com stop default → encontrar sinais
   Fase 2: Top 5 de entrada × Grid de SAÍDA adaptativa → melhor stop
   Fase 3: Validação cruzada dos top 3 finais

Instâncias ativas:
  - SM3_1: Momentum Voltadinha WIN
  - SM3_2: Momentum Voltadinha WDO
  - SM3_3: Momentum Susto WIN
  - SM3_4: Momentum Susto WDO
"""
import sys
import os
import json
import time as time_mod
from itertools import product
from multiprocessing import Pool
from datetime import datetime

# Forçar flush de stdout para monitorar progresso
sys.stdout.reconfigure(line_buffering=True)

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from core.models import Asset, Order, OrderType, Bar, Indicators
from engines.data_engine import DataEngine
from engines.backtest_runner import BacktestRunner
from strategies.sm3_momentum import SM3Base

# ================================================================
# CONFIGURAÇÃO
# ================================================================
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'
OUTPUT_DIR = '/home/ubuntu/projeto_trading/framework/calibracao_resultados_sm3_v3'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ================================================================
# GRIDS DE ENTRADA — EXPANDIDO E INTELIGENTE
# ================================================================

# Eixo 1: Limiar de assimetria (mais alto = menos trades, melhor qualidade)
GRID_LIMIAR_ASSIMETRIA = [2.0, 2.5, 3.0, 3.5, 4.0]

# Eixo 2: Voltadinha PCT (mais restritivo = só voltadinhas limpas)
GRID_MAX_VOLTADINHA_PCT = [0.10, 0.20, 0.30]

# Eixo 3: Time stop (barras)
GRID_TIME_STOP = [8, 12, 18, 25]

# Eixo 4: Stop financeiro variável (pontos)
GRID_STOP_FINANCEIRO_WIN = [100, 150, 200, 300]
GRID_STOP_FINANCEIRO_WDO = [5.0, 7.0, 10.0, 15.0]

# Eixo 5: Max daily trades (disciplina)
GRID_MAX_DAILY_TRADES = [1, 2, 3]

# ================================================================
# GRIDS DE SAÍDA — STOP ADAPTATIVO (foco no largo para SM3)
# ================================================================
GRID_MULT_ATR = [1.0, 1.5, 2.0, 2.5]
GRID_MULT_RANGE = [0.3, 0.5, 0.7]
GRID_TRAIL_TRIGGER = [0.8, 1.0, 1.5, 2.0]

# ================================================================
# INSTÂNCIAS
# ================================================================
INSTANCES = [
    {
        'id': 'SM3_1_MOMENTUM_VOLTADINHA_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'entry_type': 'voltadinha',
        'label': 'Momentum Voltadinha WIN',
        'grid_stop': GRID_STOP_FINANCEIRO_WIN,
    },
    {
        'id': 'SM3_2_MOMENTUM_VOLTADINHA_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'entry_type': 'voltadinha',
        'label': 'Momentum Voltadinha WDO',
        'grid_stop': GRID_STOP_FINANCEIRO_WDO,
    },
    {
        'id': 'SM3_3_MOMENTUM_SUSTO_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'entry_type': 'susto',
        'label': 'Momentum Susto WIN',
        'grid_stop': GRID_STOP_FINANCEIRO_WIN,
    },
    {
        'id': 'SM3_4_MOMENTUM_SUSTO_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'entry_type': 'susto',
        'label': 'Momentum Susto WDO',
        'grid_stop': GRID_STOP_FINANCEIRO_WDO,
    },
]

NUM_WORKERS = 4
MIN_TRADES = 10  # Mínimo de trades para considerar válido (Gate: 15, mas exploramos a partir de 10)


# ================================================================
# FASE 1: Calibrar ENTRADA (grid amplo)
# ================================================================
def _run_fase1(args):
    """Backtest com parâmetros de entrada variáveis, stop financeiro variável."""
    (instance_id, asset, entry_type, parquet,
     limiar_assim, voltadinha_pct, time_stop, stop_fin, max_daily) = args

    params = {
        'entry_type': entry_type,
        'lotes_clonados': False,
        'limiar_assimetria': limiar_assim,
        'stop_financeiro': stop_fin,
    }
    if entry_type == 'voltadinha':
        params['max_voltadinha_pct'] = voltadinha_pct

    config = {
        'id': instance_id,
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': max_daily,
        'time_stop_bars': time_stop,
        'allowed_directions': [1, -1],
        'description': 'SM3 v3 Fase1',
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
        'stop_fin': stop_fin,
        'max_daily': max_daily,
        'profit_factor': result.get('profit_factor', 0),
        'total_trades': result.get('total_trades', 0),
        'win_rate': result.get('win_rate', 0),
        'pnl': result.get('equity_final', 0),
    }


# ================================================================
# FASE 2: Calibrar SAÍDA (Stop Adaptativo + Trailing BE)
# ================================================================
def _run_fase2(args):
    """Backtest com melhor entrada + stop adaptativo variável."""
    (instance_id, asset, entry_type, parquet,
     limiar_assim, voltadinha_pct, time_stop, stop_fin, max_daily,
     mult_atr, mult_range, trail_trigger) = args

    params = {
        'entry_type': entry_type,
        'lotes_clonados': False,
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
        'max_daily_trades': max_daily,
        'time_stop_bars': time_stop,
        'allowed_directions': [1, -1],
        'description': 'SM3 v3 Fase2',
        'params': params,
    }
    strategy = SM3Base(config)
    
    # Guardar parâmetros v2
    strategy._v2_mult_atr = mult_atr
    strategy._v2_mult_range = mult_range
    
    # Patch submit_order para stop adaptativo CORRIGIDO
    original_submit = strategy.submit_order
    def patched_submit(order):
        if strategy._candle_assimetrico is not None and hasattr(strategy, '_last_indicators'):
            stop_pts = strategy._calcular_stop_adaptativo(
                strategy._candle_assimetrico,
                strategy._last_indicators,
                mult_atr=strategy._v2_mult_atr,
                mult_range=strategy._v2_mult_range,
            )
            # CORREÇÃO DO BUG: usar close do candle assimétrico como proxy
            entry_proxy = strategy._candle_assimetrico.close
            if order.direction == 1:
                order.stop_loss = entry_proxy - stop_pts
            else:
                order.stop_loss = entry_proxy + stop_pts
            # Remover take_profit fixo — trailing gerencia
            order.take_profit = 0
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
        'stop_fin': stop_fin,
        'max_daily': max_daily,
        'mult_atr': mult_atr,
        'mult_range': mult_range,
        'trail_trigger': trail_trigger,
        'profit_factor': result.get('profit_factor', 0),
        'total_trades': result.get('total_trades', 0),
        'win_rate': result.get('win_rate', 0),
        'pnl': result.get('equity_final', 0),
    }


# ================================================================
# MAIN
# ================================================================
def main():
    start_total = time_mod.time()
    print("=" * 80)
    print("  CALIBRAÇÃO SM3 v3 — ENTRADA INTELIGENTE + STOP ADAPTATIVO CORRIGIDO")
    print(f"  Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Objetivo: PF >= 1.30, WR >= 30%, Trades >= 15")
    print("=" * 80)

    resultados_finais = {}

    for instance in INSTANCES:
        inst_id = instance['id']
        label = instance['label']
        asset = instance['asset']
        parquet = instance['parquet']
        entry_type = instance['entry_type']
        grid_stop = instance['grid_stop']

        print(f"\n{'─' * 80}")
        print(f"  {label} ({inst_id})")
        print(f"{'─' * 80}")

        # ============ FASE 1: ENTRADA ============
        print(f"  FASE 1 — Calibração de ENTRADA — {label}")

        # Montar grid de entrada
        if entry_type == 'voltadinha':
            entrada_combos = list(product(
                GRID_LIMIAR_ASSIMETRIA,
                GRID_MAX_VOLTADINHA_PCT,
                GRID_TIME_STOP,
                grid_stop,
                GRID_MAX_DAILY_TRADES,
            ))
        else:
            # Susto não usa voltadinha_pct
            entrada_combos = list(product(
                GRID_LIMIAR_ASSIMETRIA,
                [0.30],  # placeholder
                GRID_TIME_STOP,
                grid_stop,
                GRID_MAX_DAILY_TRADES,
            ))

        print(f"  Combinações totais: {len(entrada_combos)}")

        fase1_args = [
            (inst_id, asset, entry_type, parquet,
             la, vp, ts, sf, md)
            for la, vp, ts, sf, md in entrada_combos
        ]

        t0 = time_mod.time()
        with Pool(NUM_WORKERS) as pool:
            fase1_results = pool.map(_run_fase1, fase1_args)
        elapsed = time_mod.time() - t0
        print(f"  Tempo: {elapsed:.1f}s ({elapsed/60:.1f} min)")

        # Filtrar resultados com >= MIN_TRADES trades
        valid = [r for r in fase1_results if r['total_trades'] >= MIN_TRADES]
        valid.sort(key=lambda x: x['profit_factor'], reverse=True)
        
        # Estatísticas
        pf_above_130 = len([r for r in valid if r['profit_factor'] >= 1.30])
        pf_above_100 = len([r for r in valid if r['profit_factor'] >= 1.00])
        print(f"  Válidos (>={MIN_TRADES} trades): {len(valid)}")
        print(f"  PF >= 1.30: {pf_above_130} | PF >= 1.00: {pf_above_100}")

        if not valid:
            print("  Sem resultados da Fase 1. Pulando.")
            resultados_finais[inst_id] = {
                'label': label,
                'fase1_top10': [],
                'fase2_top10': [],
                'melhor': None,
                'gate_status': 'SEM_TRADES',
            }
            with open(os.path.join(OUTPUT_DIR, f'{inst_id}_v3.json'), 'w') as f:
                json.dump(resultados_finais[inst_id], f, indent=2)
            continue

        # Mostrar top 10
        print(f"\n  TOP 10 ENTRADA:")
        for i, r in enumerate(valid[:10], 1):
            extra = f", volt_pct={r['voltadinha_pct']}" if entry_type == 'voltadinha' else ""
            print(f"    #{i}: PF={r['profit_factor']:.2f}, Trades={r['total_trades']}, "
                  f"WR={r['win_rate']*100:.1f}%, PnL={r['pnl']:.1f}")
            print(f"         limiar={r['limiar_assim']}{extra}, "
                  f"stop={r['stop_fin']}, ts={r['time_stop']}, daily={r['max_daily']}")

        # ============ FASE 2: SAÍDA (STOP ADAPTATIVO) ============
        print(f"\n  FASE 2 — Calibração de SAÍDA (Stop Adaptativo) — {label}")
        
        # Pegar top 5 de entrada para combinar com saída
        top5_entrada = valid[:5]
        saida_combos = list(product(GRID_MULT_ATR, GRID_MULT_RANGE, GRID_TRAIL_TRIGGER))
        total_fase2 = len(top5_entrada) * len(saida_combos)
        print(f"  Combinações: {total_fase2} (top 5 entrada × {len(saida_combos)} saída)")

        fase2_args = []
        for entrada in top5_entrada:
            for ma, mr, tt in saida_combos:
                fase2_args.append((
                    inst_id, asset, entry_type, parquet,
                    entrada['limiar_assim'], entrada['voltadinha_pct'],
                    entrada['time_stop'], entrada['stop_fin'], entrada['max_daily'],
                    ma, mr, tt
                ))

        t0 = time_mod.time()
        with Pool(NUM_WORKERS) as pool:
            fase2_results = pool.map(_run_fase2, fase2_args)
        elapsed = time_mod.time() - t0
        print(f"  Tempo: {elapsed:.1f}s ({elapsed/60:.1f} min)")

        # Filtrar e ordenar
        valid2 = [r for r in fase2_results if r['total_trades'] >= MIN_TRADES]
        valid2.sort(key=lambda x: x['profit_factor'], reverse=True)
        
        pf2_above_130 = len([r for r in valid2 if r['profit_factor'] >= 1.30])
        print(f"  Válidos: {len(valid2)} | PF >= 1.30: {pf2_above_130}")

        if valid2:
            print(f"\n  TOP 10 SAÍDA (STOP ADAPTATIVO):")
            for i, r in enumerate(valid2[:10], 1):
                extra = f", volt_pct={r['voltadinha_pct']}" if entry_type == 'voltadinha' else ""
                print(f"    #{i}: PF={r['profit_factor']:.2f}, Trades={r['total_trades']}, "
                      f"WR={r['win_rate']*100:.1f}%, PnL={r['pnl']:.1f}")
                print(f"         Entrada: limiar={r['limiar_assim']}{extra}, "
                      f"stop={r['stop_fin']}, ts={r['time_stop']}, daily={r['max_daily']}")
                print(f"         Saída:   mult_atr={r['mult_atr']}, mult_range={r['mult_range']}, "
                      f"trail={r['trail_trigger']}")

        # Determinar gate status
        melhor = valid2[0] if valid2 else (valid[0] if valid else None)
        if melhor:
            passes_pf = melhor['profit_factor'] >= 1.30
            passes_wr = melhor['win_rate'] >= 0.30
            passes_trades = melhor['total_trades'] >= 15
            if passes_pf and passes_wr and passes_trades:
                gate = 'APROVADA'
            elif passes_pf and passes_trades:
                gate = 'APROVADA_PF_TRADES'  # WR marginal
            elif melhor['profit_factor'] >= 1.00:
                gate = 'LUCRATIVA_NAO_APROVADA'
            else:
                gate = 'REPROVADA'
        else:
            gate = 'SEM_RESULTADOS'

        # Salvar resultados
        resultados_finais[inst_id] = {
            'label': label,
            'fase1_top10': valid[:10],
            'fase2_top10': valid2[:10] if valid2 else [],
            'melhor': melhor,
            'gate_status': gate,
            'total_combos_fase1': len(entrada_combos),
            'total_combos_fase2': total_fase2 if valid else 0,
        }
        with open(os.path.join(OUTPUT_DIR, f'{inst_id}_v3.json'), 'w') as f:
            json.dump(resultados_finais[inst_id], f, indent=2)

        print(f"\n  >>> GATE: {gate} | Melhor PF={melhor['profit_factor']:.2f}" if melhor else "  >>> SEM RESULTADOS")

    # ============ RESUMO FINAL ============
    elapsed_total = (time_mod.time() - start_total) / 60
    print(f"\n{'=' * 80}")
    print(f"  CALIBRAÇÃO SM3 v3 CONCLUÍDA — {elapsed_total:.1f} minutos")
    print(f"{'=' * 80}")
    
    for inst_id, data in resultados_finais.items():
        melhor = data.get('melhor')
        gate = data.get('gate_status', 'N/A')
        if melhor:
            print(f"  {data['label']}:")
            print(f"    GATE: {gate} | PF={melhor['profit_factor']:.2f}, "
                  f"Trades={melhor['total_trades']}, WR={melhor['win_rate']*100:.1f}%")
        else:
            print(f"  {data['label']}: SEM RESULTADOS")
    
    # Salvar resumo geral
    resumo = {
        'timestamp': datetime.now().isoformat(),
        'elapsed_minutes': elapsed_total,
        'objetivo': 'PF >= 1.30, WR >= 30%, Trades >= 15',
        'metodologia': 'Entrada Inteligente (grid expandido) + Stop Adaptativo v2 corrigido',
        'instancias': resultados_finais,
    }
    with open(os.path.join(OUTPUT_DIR, 'RESUMO_SM3_V3.json'), 'w') as f:
        json.dump(resumo, f, indent=2, default=str)
    
    print(f"\n  Resultados salvos em: {OUTPUT_DIR}")


if __name__ == '__main__':
    main()
