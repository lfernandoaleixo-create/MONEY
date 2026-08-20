"""
Calibração SM12 Bloco B — FAST (grid reduzido + 2 fases)
Fase 1: Grid coarse para encontrar região promissora
Fase 2: Fine-tune ao redor dos melhores
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import json
import itertools
import gc
import pandas as pd
from engines.backtest_runner import BacktestRunner
from strategies.sm12_spike_channel import SM12_MicroCanal, SM12_DuelingLines, SM12_FadeOvershoot
from core.models import Asset

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

GATE_PF = 1.30
GATE_TRADES = 15

# Pré-carregar dados
print("Carregando dados...")
df_win = pd.read_parquet(PARQUET_WIN)
df_wdo = pd.read_parquet(PARQUET_WDO)
print(f"  WIN: {len(df_win)} barras, WDO: {len(df_wdo)} barras")
sys.stdout.flush()


def run_bt(strategy_class, config, asset_enum, df, parquet_path):
    """Roda backtest sequencial."""
    try:
        inst = strategy_class(config)
        runner = BacktestRunner({
            'parquet_path': parquet_path,
            'asset': asset_enum,
            'strategies': [inst],
        })
        runner.data_engine.df = df
        result = runner.run()
        return {
            'params': config['params'],
            'trades': result.get('total_trades', 0),
            'pf': result.get('profit_factor', 0),
            'wr': result.get('win_rate', 0),
            'equity': result.get('equity_final', 0),
        }
    except Exception as e:
        return {'params': config['params'], 'trades': 0, 'pf': 0, 'wr': 0, 'equity': 0, 'error': str(e)}


def calibrate(strategy_class, grid, asset_enum, df, parquet_path, instance_name, extra_params=None, max_daily=3):
    """Calibra com grid search."""
    print(f"\n{'='*60}")
    print(f"  {instance_name}")
    print(f"{'='*60}")
    
    keys = list(grid.keys())
    combos = list(itertools.product(*[grid[k] for k in keys]))
    print(f"  Combinações: {len(combos)}")
    sys.stdout.flush()
    
    approved = []
    for i, combo in enumerate(combos):
        params = dict(zip(keys, combo))
        if extra_params:
            params.update(extra_params)
        config = {
            'id': f'{instance_name}_CAL',
            'asset': asset_enum,
            'description': f'Cal',
            'params': params,
            'max_daily_trades': max_daily,
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        result = run_bt(strategy_class, config, asset_enum, df, parquet_path)
        if result['pf'] >= GATE_PF and result['trades'] >= GATE_TRADES:
            approved.append(result)
        if (i + 1) % 50 == 0:
            print(f"    {i+1}/{len(combos)} ({len(approved)} aprovados)")
            sys.stdout.flush()
    
    approved.sort(key=lambda x: x['equity'], reverse=True)
    print(f"  Aprovados: {len(approved)}/{len(combos)}")
    if approved:
        print(f"  TOP: PF={approved[0]['pf']:.2f}, trades={approved[0]['trades']}, Eq=R${approved[0]['equity']:.2f}")
        print(f"  Params: {approved[0]['params']}")
    sys.stdout.flush()
    return {'instance': instance_name, 'total': len(combos), 'approved': len(approved),
            'best': approved[0] if approved else None, 'top5': approved[:5]}


# ============================================================
# SM12.2 MICRO CANAL — Grid reduzido (3*3*2*3*3*2 = 324 combos)
# ============================================================
grid_mc = {
    'micro_min_bars': [3, 4, 5],
    'micro_max_bars': [8, 10, 12],
    'micro_max_range_atr': [1.5, 2.5],
    'stop_atr_mult': [0.8, 1.0, 1.2],
    'target_rr': [1.5, 2.0, 2.5],
    'use_micro_range_stop': [True, False],
}
extra_mc = {'trail_trigger_mult': 1.0, 'expiracao_barras': 2, 'time_stop_bars': 20}

print("\n" + "="*60)
print("  FASE 1: SM12.2 MICRO CANAL")
print("="*60)
mc_win = calibrate(SM12_MicroCanal, grid_mc, Asset.WIN, df_win, PARQUET_WIN, 'SM12_2_MC_WIN', extra_mc, max_daily=2)
mc_wdo = calibrate(SM12_MicroCanal, grid_mc, Asset.WDO, df_wdo, PARQUET_WDO, 'SM12_2_MC_WDO', extra_mc, max_daily=2)

# Fine-tune MC se aprovado
if mc_win['best']:
    bp = mc_win['best']['params']
    grid_mc_fine = {
        'micro_min_bars': [max(2, bp['micro_min_bars']-1), bp['micro_min_bars'], bp['micro_min_bars']+1],
        'micro_max_bars': [bp['micro_max_bars']-1, bp['micro_max_bars'], bp['micro_max_bars']+1],
        'micro_max_range_atr': [bp['micro_max_range_atr']-0.3, bp['micro_max_range_atr'], bp['micro_max_range_atr']+0.3],
        'stop_atr_mult': [bp['stop_atr_mult']-0.1, bp['stop_atr_mult'], bp['stop_atr_mult']+0.1],
        'target_rr': [bp['target_rr']-0.3, bp['target_rr'], bp['target_rr']+0.3],
        'use_micro_range_stop': [bp['use_micro_range_stop']],
        'time_stop_bars': [15, 20, 25],
    }
    mc_win_fine = calibrate(SM12_MicroCanal, grid_mc_fine, Asset.WIN, df_win, PARQUET_WIN, 'SM12_2_MC_WIN_FINE', extra_mc, max_daily=2)
    if mc_win_fine['best'] and mc_win_fine['best']['equity'] > mc_win['best']['equity']:
        mc_win = mc_win_fine
        mc_win['instance'] = 'SM12_2_MC_WIN'

gc.collect()

# ============================================================
# SM12.4 DUELING LINES — Grid reduzido (3*3*3*2*2*3*3 = 972 combos)
# ============================================================
grid_dl = {
    'trend_min_bars': [8, 10, 12],
    'trend_ema_side_pct': [0.60, 0.65, 0.70],
    'wedge_min_bars': [4, 5, 6],
    'wedge_max_bars': [10, 15],
    'wedge_convergence_min': [0.2, 0.35],
    'stop_atr_mult': [0.8, 1.0, 1.2],
    'target_rr': [1.5, 2.0, 2.5],
}
extra_dl = {'trail_trigger_mult': 1.0, 'time_stop_bars': 20, 'expiracao_barras': 2, 'use_wedge_range_stop': True}

print("\n" + "="*60)
print("  FASE 2: SM12.4 DUELING LINES")
print("="*60)
dl_win = calibrate(SM12_DuelingLines, grid_dl, Asset.WIN, df_win, PARQUET_WIN, 'SM12_4_DL_WIN', extra_dl, max_daily=2)
dl_wdo = calibrate(SM12_DuelingLines, grid_dl, Asset.WDO, df_wdo, PARQUET_WDO, 'SM12_4_DL_WDO', extra_dl, max_daily=2)

# Testar também com use_wedge_range_stop=False
extra_dl2 = {'trail_trigger_mult': 1.0, 'time_stop_bars': 20, 'expiracao_barras': 2, 'use_wedge_range_stop': False}
dl_win2 = calibrate(SM12_DuelingLines, grid_dl, Asset.WIN, df_win, PARQUET_WIN, 'SM12_4_DL_WIN_v2', extra_dl2, max_daily=2)
dl_wdo2 = calibrate(SM12_DuelingLines, grid_dl, Asset.WDO, df_wdo, PARQUET_WDO, 'SM12_4_DL_WDO_v2', extra_dl2, max_daily=2)

if dl_win2['best'] and (not dl_win['best'] or dl_win2['best']['equity'] > dl_win['best']['equity']):
    dl_win = dl_win2
    dl_win['instance'] = 'SM12_4_DL_WIN'
if dl_wdo2['best'] and (not dl_wdo['best'] or dl_wdo2['best']['equity'] > dl_wdo['best']['equity']):
    dl_wdo = dl_wdo2
    dl_wdo['instance'] = 'SM12_4_DL_WDO'

gc.collect()

# ============================================================
# SM12.5 FADE OVERSHOOT — Grid reduzido (3*3*3*3*3*3*3*2 = 2916 -> reduzir)
# ============================================================
grid_fo = {
    'channel_min_bars': [8, 10, 12],
    'channel_ema_side_pct': [0.55, 0.60, 0.65],
    'overshoot_min_range_atr': [0.8, 1.0, 1.2],
    'overshoot_body_pct': [0.40, 0.50],
    'overshoot_exceed_atr': [0.1, 0.2, 0.3],
    'stop_atr_mult': [0.8, 1.0, 1.2],
    'target_rr': [1.5, 2.0, 2.5],
    'use_ema_target': [True, False],
}
extra_fo = {'time_stop_bars': 10, 'expiracao_barras': 2}

print("\n" + "="*60)
print("  FASE 3: SM12.5 FADE OVERSHOOT")
print("="*60)
fo_win = calibrate(SM12_FadeOvershoot, grid_fo, Asset.WIN, df_win, PARQUET_WIN, 'SM12_5_FO_WIN', extra_fo, max_daily=3)
fo_wdo = calibrate(SM12_FadeOvershoot, grid_fo, Asset.WDO, df_wdo, PARQUET_WDO, 'SM12_5_FO_WDO', extra_fo, max_daily=3)
gc.collect()

# ============================================================
# RESUMO FINAL
# ============================================================
all_results = {
    'MC_WIN': mc_win, 'MC_WDO': mc_wdo,
    'DL_WIN': dl_win, 'DL_WDO': dl_wdo,
    'FO_WIN': fo_win, 'FO_WDO': fo_wdo,
}

print(f"\n\n{'='*60}")
print("  RESUMO FINAL — CALIBRAÇÃO BLOCO B")
print(f"{'='*60}\n")

for key, res in all_results.items():
    status = "APROVADO" if res['approved'] > 0 else "REPROVADO"
    best_str = ""
    if res['best']:
        best_str = f"PF={res['best']['pf']:.2f}, trades={res['best']['trades']}, WR={res['best']['wr']:.1f}%, Eq=R${res['best']['equity']:.2f}"
    print(f"  {res['instance']}: {status} ({res['approved']}/{res['total']}) — {best_str}")

# Salvar JSON
output_path = '/home/ubuntu/projeto_trading/framework/calibracao_sm12_bloco_b_resultado.json'
with open(output_path, 'w') as f:
    json.dump(all_results, f, indent=2, default=str)

print(f"\n  Resultados salvos em: {output_path}")
print("=" * 60)
print("  CALIBRAÇÃO COMPLETA")
print("=" * 60)
sys.stdout.flush()
