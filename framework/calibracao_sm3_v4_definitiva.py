"""
Calibração SM3 v4 — DEFINITIVA (Esgotar Todas as Possibilidades)
=================================================================
OBJETIVO: Ter certeza absoluta se a SM3 pode ou não ser aprovada.

ABORDAGEM:
1. Mesmos 6 meses representativos (IS) — consistência com SM1/SM2/SM5
2. Grid de ENTRADA com limiares intermediários (2.0 a 4.0)
3. FILTROS NOVOS: regime de mercado + hora do dia
4. Stop adaptativo corrigido (bug price=0 resolvido)
5. Testar TODAS as combinações: Voltadinha WIN/WDO + Susto WDO

FILTROS TESTADOS:
- Regime: [None, TREND_only, NOT_CONSOLIDATION, NOT_INVALID]
- Hora: [None, skip_abertura (09:00-09:30), skip_fechamento (16:30+)]

Se NENHUMA combinação passar no Gate (PF>=1.30, WR>=30%, Trades>=15),
a SM3 será documentada como DEFINITIVAMENTE REPROVADA.
"""
import sys
import os
import json
import time as time_mod
from itertools import product
from multiprocessing import Pool
from datetime import datetime, time

sys.stdout.reconfigure(line_buffering=True)
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset, Order, OrderType, Bar, Indicators
from engines.backtest_runner import BacktestRunner
from strategies.sm3_momentum import SM3Base
from helpers.regime_classifier import classify_regime, MarketRegime

# ================================================================
# CONFIGURAÇÃO
# ================================================================
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

# ================================================================
# GRIDS — ENTRADA
# ================================================================
# Limiares intermediários para encontrar o sweet spot
GRID_LIMIAR = [2.0, 2.5, 3.0, 3.5, 4.0]

# Voltadinha PCT
GRID_VOLT_PCT = [0.15, 0.25, 0.40]

# Stop financeiro
GRID_STOP_WIN = [100, 200, 300]
GRID_STOP_WDO = [5.0, 10.0, 15.0]

# Time stop
GRID_TIME_STOP = [12, 25]

# Max daily trades
GRID_MAX_DAILY = [2, 3]

# ================================================================
# GRIDS — FILTROS (NOVIDADE v4)
# ================================================================
# Regime: None = sem filtro, 'trend' = só trend, 'not_consol' = exclui consolidação
GRID_REGIME_FILTER = [None, 'trend', 'not_consol']

# Hora: None = sem filtro, 'skip_open' = ignora 09:00-09:30, 'core' = só 09:30-16:00
GRID_HORA_FILTER = [None, 'skip_open', 'core']

# ================================================================
# GRIDS — SAÍDA (Stop Adaptativo)
# ================================================================
GRID_MULT_ATR = [0.5, 1.0, 1.5, 2.0]
GRID_MULT_RANGE = [0.3, 0.5, 0.7]
GRID_TRAIL = [0.8, 1.0, 1.5, 2.0]

# ================================================================
# INSTÂNCIAS
# ================================================================
INSTANCES = [
    {
        'id': 'SM3_VOLTADINHA_WIN',
        'asset': Asset.WIN,
        'parquet': PARQUET_WIN,
        'entry_type': 'voltadinha',
        'label': 'Voltadinha WIN',
        'grid_stop': GRID_STOP_WIN,
    },
    {
        'id': 'SM3_VOLTADINHA_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'entry_type': 'voltadinha',
        'label': 'Voltadinha WDO',
        'grid_stop': GRID_STOP_WDO,
    },
    {
        'id': 'SM3_SUSTO_WDO',
        'asset': Asset.WDO,
        'parquet': PARQUET_WDO,
        'entry_type': 'susto',
        'label': 'Susto WDO',
        'grid_stop': GRID_STOP_WDO,
    },
]

NUM_WORKERS = 6
MIN_TRADES = 10  # Exploramos a partir de 10, Gate formal = 15


# ================================================================
# FASE 1: ENTRADA + FILTROS
# ================================================================
def _run_fase1(args):
    """Backtest com entrada + filtros de regime/hora."""
    (inst_id, asset, entry_type, parquet,
     limiar, volt_pct, stop_fin, ts, max_daily,
     regime_filter, hora_filter) = args

    params = {
        'entry_type': entry_type,
        'lotes_clonados': False,
        'limiar_assimetria': limiar,
        'stop_financeiro': stop_fin,
    }
    if entry_type == 'voltadinha':
        params['max_voltadinha_pct'] = volt_pct

    config = {
        'id': inst_id,
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': max_daily,
        'time_stop_bars': ts,
        'allowed_directions': [1, -1],
        'description': 'SM3 v4',
        'params': params,
    }
    strategy = SM3Base(config)

    # === PATCH: Filtro de regime ===
    if regime_filter is not None:
        original_check = strategy._check_momentum
        def patched_check(bar, indicators, _orig=original_check, _rf=regime_filter, _strat=strategy):
            # Verificar regime antes de prosseguir
            if len(_strat._bars_buffer) >= 10:
                regime_result = classify_regime(bars=_strat._bars_buffer, indicators=indicators)
                if regime_result.regime == MarketRegime.INVALID:
                    return  # Sempre vetar INVALID
                if _rf == 'trend':
                    if regime_result.regime not in (MarketRegime.TREND_BULL, MarketRegime.TREND_BEAR, MarketRegime.TRANSITION):
                        return
                elif _rf == 'not_consol':
                    if regime_result.regime == MarketRegime.CONSOLIDATION:
                        return
            _orig(bar, indicators)
        strategy._check_momentum = patched_check

    # === PATCH: Filtro de hora ===
    if hora_filter is not None:
        original_on_bar = strategy.on_bar
        def patched_on_bar(bar, indicators, _orig=original_on_bar, _hf=hora_filter, _strat=strategy):
            # Atualizar buffers sempre
            _strat._last_10_ranges.append(bar.range_size)
            if len(_strat._last_10_ranges) > 10:
                _strat._last_10_ranges.pop(0)
            _strat._bars_buffer.append(bar)
            if len(_strat._bars_buffer) > 15:
                _strat._bars_buffer.pop(0)
            from helpers.pr_calculator import build_pr_list, get_pr_prices
            _strat._prs_list = build_pr_list(bar, indicators)
            _strat._pr_prices = get_pr_prices(_strat._prs_list)

            # Filtro de hora (só afeta IDLE)
            if _strat.state == 0:  # IDLE
                bar_hour = bar.time_end
                if _hf == 'skip_open':
                    # Ignorar primeiros 30 min (09:00-09:30)
                    if bar_hour < time(9, 30):
                        return
                elif _hf == 'core':
                    # Só operar 09:30-16:00
                    if bar_hour < time(9, 30) or bar_hour > time(16, 0):
                        return
                # Verificar momentum
                if _strat.can_trade():
                    _strat._check_momentum(bar, indicators)
            elif _strat.state == 2:  # POSITIONED
                _strat._manage_position(bar, indicators)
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
        'limiar': limiar,
        'volt_pct': volt_pct,
        'stop_fin': stop_fin,
        'ts': ts,
        'max_daily': max_daily,
        'regime_filter': regime_filter,
        'hora_filter': hora_filter,
        'pf': result.get('profit_factor', 0),
        'trades': result.get('total_trades', 0),
        'wr': result.get('win_rate', 0),
        'pnl': result.get('equity_final', 0),
    }


# ================================================================
# FASE 2: SAÍDA (Stop Adaptativo) — Top entradas
# ================================================================
def _run_fase2(args):
    """Backtest com melhor entrada + stop adaptativo."""
    (inst_id, asset, entry_type, parquet,
     limiar, volt_pct, stop_fin, ts, max_daily,
     regime_filter, hora_filter,
     mult_atr, mult_range, trail) = args

    params = {
        'entry_type': entry_type,
        'lotes_clonados': False,
        'limiar_assimetria': limiar,
        'stop_financeiro': stop_fin,
        'trailing_trigger_r': trail,
    }
    if entry_type == 'voltadinha':
        params['max_voltadinha_pct'] = volt_pct

    config = {
        'id': inst_id,
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': max_daily,
        'time_stop_bars': ts,
        'allowed_directions': [1, -1],
        'description': 'SM3 v4 Fase2',
        'params': params,
    }
    strategy = SM3Base(config)

    # Aplicar mesmos patches de regime/hora
    if regime_filter is not None:
        original_check = strategy._check_momentum
        def patched_check(bar, indicators, _orig=original_check, _rf=regime_filter, _strat=strategy):
            if len(_strat._bars_buffer) >= 10:
                regime_result = classify_regime(bars=_strat._bars_buffer, indicators=indicators)
                if regime_result.regime == MarketRegime.INVALID:
                    return
                if _rf == 'trend':
                    if regime_result.regime not in (MarketRegime.TREND_BULL, MarketRegime.TREND_BEAR, MarketRegime.TRANSITION):
                        return
                elif _rf == 'not_consol':
                    if regime_result.regime == MarketRegime.CONSOLIDATION:
                        return
            _orig(bar, indicators)
        strategy._check_momentum = patched_check

    if hora_filter is not None:
        original_on_bar = strategy.on_bar
        def patched_on_bar(bar, indicators, _orig=original_on_bar, _hf=hora_filter, _strat=strategy):
            _strat._last_10_ranges.append(bar.range_size)
            if len(_strat._last_10_ranges) > 10:
                _strat._last_10_ranges.pop(0)
            _strat._bars_buffer.append(bar)
            if len(_strat._bars_buffer) > 15:
                _strat._bars_buffer.pop(0)
            from helpers.pr_calculator import build_pr_list, get_pr_prices
            _strat._prs_list = build_pr_list(bar, indicators)
            _strat._pr_prices = get_pr_prices(_strat._prs_list)
            if _strat.state == 0:
                bar_hour = bar.time_end
                if _hf == 'skip_open':
                    if bar_hour < time(9, 30):
                        return
                elif _hf == 'core':
                    if bar_hour < time(9, 30) or bar_hour > time(16, 0):
                        return
                if _strat.can_trade():
                    _strat._check_momentum(bar, indicators)
            elif _strat.state == 2:
                _strat._manage_position(bar, indicators)
        strategy.on_bar = patched_on_bar

    # Patch stop adaptativo
    strategy._v4_mult_atr = mult_atr
    strategy._v4_mult_range = mult_range
    original_submit = strategy.submit_order
    def patched_submit(order, _strat=strategy, _orig=original_submit):
        if _strat._candle_assimetrico is not None and hasattr(_strat, '_last_indicators'):
            stop_pts = _strat._calcular_stop_adaptativo(
                _strat._candle_assimetrico,
                _strat._last_indicators,
                mult_atr=_strat._v4_mult_atr,
                mult_range=_strat._v4_mult_range,
            )
            entry_proxy = _strat._candle_assimetrico.close
            if order.direction == 1:
                order.stop_loss = entry_proxy - stop_pts
            else:
                order.stop_loss = entry_proxy + stop_pts
            order.take_profit = 0  # Trailing gerencia
        _orig(order)
    strategy.submit_order = patched_submit

    # Patch on_bar para guardar indicators
    if hora_filter is None:
        original_on_bar2 = strategy.on_bar
        def patched_on_bar2(bar, indicators, _orig=original_on_bar2, _strat=strategy):
            _strat._last_indicators = indicators
            _orig(bar, indicators)
        strategy.on_bar = patched_on_bar2
    else:
        # Já temos patch de hora, adicionar _last_indicators nele
        prev_patched = strategy.on_bar
        def add_indicators(bar, indicators, _prev=prev_patched, _strat=strategy):
            _strat._last_indicators = indicators
            _prev(bar, indicators)
        strategy.on_bar = add_indicators

    runner_config = {
        'parquet_path': parquet,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    result = runner.run()
    return {
        'limiar': limiar, 'volt_pct': volt_pct, 'stop_fin': stop_fin,
        'ts': ts, 'max_daily': max_daily,
        'regime_filter': regime_filter, 'hora_filter': hora_filter,
        'mult_atr': mult_atr, 'mult_range': mult_range, 'trail': trail,
        'pf': result.get('profit_factor', 0),
        'trades': result.get('total_trades', 0),
        'wr': result.get('win_rate', 0),
        'pnl': result.get('equity_final', 0),
    }


# ================================================================
# MAIN
# ================================================================
def main():
    start_total = time_mod.time()
    print("=" * 70)
    print("  CALIBRAÇÃO SM3 v4 — DEFINITIVA (ESGOTAR TODAS AS POSSIBILIDADES)")
    print(f"  Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Gate: PF >= 1.30, WR >= 30%, Trades >= 15")
    print("=" * 70)

    all_results = {}

    for instance in INSTANCES:
        inst_id = instance['id']
        label = instance['label']
        asset = instance['asset']
        parquet = instance['parquet']
        entry_type = instance['entry_type']
        grid_stop = instance['grid_stop']

        print(f"\n{'━' * 70}")
        print(f"  {label} ({inst_id})")
        print(f"{'━' * 70}")

        # ============ FASE 1: ENTRADA + FILTROS ============
        if entry_type == 'voltadinha':
            volt_grid = GRID_VOLT_PCT
        else:
            volt_grid = [0.30]  # placeholder para susto

        entrada_combos = list(product(
            GRID_LIMIAR, volt_grid, grid_stop, GRID_TIME_STOP,
            GRID_MAX_DAILY, GRID_REGIME_FILTER, GRID_HORA_FILTER,
        ))
        total_combos = len(entrada_combos)
        print(f"  FASE 1 — {total_combos} combinações (entrada + filtros)")

        fase1_args = [
            (inst_id, asset, entry_type, parquet,
             lim, vp, sf, ts, md, rf, hf)
            for lim, vp, sf, ts, md, rf, hf in entrada_combos
        ]

        t0 = time_mod.time()
        with Pool(NUM_WORKERS) as pool:
            fase1_results = pool.map(_run_fase1, fase1_args)
        elapsed = time_mod.time() - t0
        print(f"  Tempo: {elapsed:.0f}s ({elapsed/60:.1f} min)")

        # Filtrar e ordenar
        valid = [r for r in fase1_results if r['trades'] >= MIN_TRADES]
        valid.sort(key=lambda x: x['pf'], reverse=True)

        # Estatísticas
        gate_pass = [r for r in valid if r['pf'] >= 1.30 and r['wr'] >= 0.30 and r['trades'] >= 15]
        pf_above_100 = [r for r in valid if r['pf'] >= 1.00]
        print(f"  Válidos (>={MIN_TRADES} trades): {len(valid)}")
        print(f"  PF >= 1.30 & WR >= 30% & T >= 15: {len(gate_pass)}")
        print(f"  PF >= 1.00: {len(pf_above_100)}")

        # Top 15 por PF
        print(f"\n  TOP 15 ENTRADA (por PF):")
        for i, r in enumerate(valid[:15], 1):
            gate = "✅" if (r['pf'] >= 1.30 and r['wr'] >= 0.30 and r['trades'] >= 15) else "❌"
            print(f"    #{i}: PF={r['pf']:.2f}, T={r['trades']}, WR={r['wr']*100:.1f}%, "
                  f"PnL={r['pnl']:.0f} {gate}")
            print(f"         lim={r['limiar']}, vp={r['volt_pct']}, sf={r['stop_fin']}, "
                  f"ts={r['ts']}, md={r['max_daily']}, regime={r['regime_filter']}, hora={r['hora_filter']}")

        # Top 10 por trades (com PF > 1.0)
        valid_pf_pos = [r for r in valid if r['pf'] >= 1.0]
        valid_pf_pos.sort(key=lambda x: x['trades'], reverse=True)
        print(f"\n  TOP 10 ENTRADA (por TRADES, PF > 1.0):")
        for i, r in enumerate(valid_pf_pos[:10], 1):
            gate = "✅" if (r['pf'] >= 1.30 and r['wr'] >= 0.30 and r['trades'] >= 15) else "❌"
            print(f"    #{i}: T={r['trades']}, PF={r['pf']:.2f}, WR={r['wr']*100:.1f}%, "
                  f"PnL={r['pnl']:.0f} {gate}")
            print(f"         lim={r['limiar']}, vp={r['volt_pct']}, sf={r['stop_fin']}, "
                  f"ts={r['ts']}, md={r['max_daily']}, regime={r['regime_filter']}, hora={r['hora_filter']}")

        # ============ FASE 2: SAÍDA (top 5 entradas) ============
        if not gate_pass and not valid:
            print(f"\n  >>> RESULTADO: REPROVADA — Nenhuma combinação viável")
            all_results[inst_id] = {
                'label': label, 'gate_status': 'REPROVADA',
                'fase1_total': total_combos, 'fase1_valid': 0,
                'fase1_gate_pass': 0, 'best': None,
            }
            continue

        # Selecionar top 5 para Fase 2 (priorizar gate_pass, senão top valid)
        top5_entrada = gate_pass[:5] if gate_pass else valid[:5]

        fase2_combos = list(product(
            range(len(top5_entrada)),
            GRID_MULT_ATR, GRID_MULT_RANGE, GRID_TRAIL,
        ))
        print(f"\n  FASE 2 — {len(fase2_combos)} combinações (top {len(top5_entrada)} entrada × {len(GRID_MULT_ATR)*len(GRID_MULT_RANGE)*len(GRID_TRAIL)} saída)")

        fase2_args = []
        for idx, ma, mr, tr in fase2_combos:
            e = top5_entrada[idx]
            fase2_args.append((
                inst_id, asset, entry_type, parquet,
                e['limiar'], e['volt_pct'], e['stop_fin'], e['ts'], e['max_daily'],
                e['regime_filter'], e['hora_filter'],
                ma, mr, tr,
            ))

        t0 = time_mod.time()
        with Pool(NUM_WORKERS) as pool:
            fase2_results = pool.map(_run_fase2, fase2_args)
        elapsed = time_mod.time() - t0
        print(f"  Tempo Fase 2: {elapsed:.0f}s ({elapsed/60:.1f} min)")

        # Filtrar e ordenar Fase 2
        valid2 = [r for r in fase2_results if r['trades'] >= MIN_TRADES]
        valid2.sort(key=lambda x: x['pf'], reverse=True)
        gate_pass2 = [r for r in valid2 if r['pf'] >= 1.30 and r['wr'] >= 0.30 and r['trades'] >= 15]

        print(f"  Fase 2 válidos: {len(valid2)} | Gate pass: {len(gate_pass2)}")
        print(f"\n  TOP 10 SAÍDA:")
        for i, r in enumerate(valid2[:10], 1):
            gate = "✅" if (r['pf'] >= 1.30 and r['wr'] >= 0.30 and r['trades'] >= 15) else "❌"
            print(f"    #{i}: PF={r['pf']:.2f}, T={r['trades']}, WR={r['wr']*100:.1f}%, "
                  f"PnL={r['pnl']:.0f} {gate}")
            print(f"         lim={r['limiar']}, vp={r['volt_pct']}, sf={r['stop_fin']}, "
                  f"regime={r['regime_filter']}, hora={r['hora_filter']}")
            print(f"         atr={r['mult_atr']}, range={r['mult_range']}, trail={r['trail']}")

        # Determinar status final
        best = valid2[0] if valid2 else (valid[0] if valid else None)
        if gate_pass2:
            status = 'APROVADA'
            best = gate_pass2[0]
        elif gate_pass:
            status = 'APROVADA_FASE1'
            best = gate_pass[0]
        elif valid2 and valid2[0]['pf'] >= 1.00:
            status = 'LUCRATIVA_NAO_APROVADA'
        else:
            status = 'REPROVADA'

        print(f"\n  >>> RESULTADO: {status}")
        if best:
            print(f"      Melhor: PF={best['pf']:.2f}, T={best['trades']}, WR={best['wr']*100:.1f}%")

        all_results[inst_id] = {
            'label': label,
            'gate_status': status,
            'fase1_total': total_combos,
            'fase1_valid': len(valid),
            'fase1_gate_pass': len(gate_pass),
            'fase2_gate_pass': len(gate_pass2),
            'best': best,
            'top5_fase1': [dict(r) for r in (gate_pass[:5] if gate_pass else valid[:5])],
            'top5_fase2': [dict(r) for r in valid2[:5]] if valid2 else [],
        }

    # ================================================================
    # RESUMO FINAL
    # ================================================================
    elapsed_total = time_mod.time() - start_total
    print(f"\n\n{'═' * 70}")
    print(f"  RESUMO FINAL — SM3 v4 DEFINITIVA")
    print(f"  Tempo total: {elapsed_total:.0f}s ({elapsed_total/60:.1f} min)")
    print(f"{'═' * 70}")

    any_approved = False
    for inst_id, res in all_results.items():
        status = res['gate_status']
        best = res.get('best')
        if status in ('APROVADA', 'APROVADA_FASE1'):
            any_approved = True
        if best:
            print(f"  {res['label']}: {status} | PF={best['pf']:.2f}, T={best['trades']}, WR={best['wr']*100:.1f}%")
        else:
            print(f"  {res['label']}: {status}")

    if any_approved:
        print(f"\n  >>> VEREDICTO: SM3 TEM PELO MENOS UMA INSTÂNCIA APROVÁVEL")
    else:
        print(f"\n  >>> VEREDICTO: SM3 DEFINITIVAMENTE NÃO PASSA NO GATE")
        print(f"      Todas as possibilidades foram esgotadas.")

    # Salvar JSON
    output_path = '/home/ubuntu/projeto_trading/framework/calibracao_sm3_v4_resultados.json'
    with open(output_path, 'w') as f:
        json.dump(all_results, f, indent=2, default=str)
    print(f"\n  Resultados salvos: {output_path}")
    print(f"  Fim: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)


if __name__ == '__main__':
    main()
