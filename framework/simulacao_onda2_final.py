"""Simulação definitiva Onda 2 — SM6 e SM7 com melhores parâmetros calibrados.
Roda WIN e WDO para ambas, 10 minis."""
import sys, time, json
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base
from strategies.sm7_momentum_breakout import SM7Base
from core.models import Asset

# ============================================================
# CONFIGURAÇÕES CALIBRADAS
# ============================================================

SM6_BEST_PARAMS = {
    'min_swings': 2,
    'min_trend_bars': 8,
    'macro_filter': True,
    'min_pullback_bars': 3,
    'max_pullback_bars': 20,
    'max_depth_pct': 0.80,
    'require_ema_touch': True,
    'ema_proximity_atr': 0.5,
    'signal_min_body_pct': 0.45,
    'signal_min_range_atr': 0.25,
    'stop_atr_mult': 1.0,
    'target_rr': 2.0,
    'use_measured_move': True,
    'trail_trigger_mult': 1.0,
    'expiracao_barras': 2,
}

SM7_BEST_PARAMS = {
    'min_consolidation_bars': 8,
    'max_consolidation_atr': 1.5,
    'min_overlap_pct': 0.45,
    'min_body_ratio': 0.55,
    'max_tail_contra': 0.22,
    'min_range_atr': 0.8,
    'must_break_range': True,
    'entry_mode': 'market',
    'stop_atr_mult': 1.0,
    'target_rr': 2.0,
    'use_measured_move': True,
    'trail_trigger_mult': 1.0,
    'rubber_band_mult': 3.0,
    'veto_climax': True,
}

# ============================================================
# SIMULAÇÕES
# ============================================================

results = {}

scenarios = [
    ('SM6_WIN', SM6Base, Asset.WIN, SM6_BEST_PARAMS, 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'),
    ('SM6_WDO', SM6Base, Asset.WDO, SM6_BEST_PARAMS, 'calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'),
    ('SM7_WIN', SM7Base, Asset.WIN, SM7_BEST_PARAMS, 'calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'),
    ('SM7_WDO', SM7Base, Asset.WDO, SM7_BEST_PARAMS, 'calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'),
]

print("=" * 80)
print("SIMULAÇÃO DEFINITIVA — ONDA 2 (SM6 + SM7)")
print("=" * 80)
print()

for name, strategy_cls, asset, params, parquet in scenarios:
    config = {
        'id': name,
        'asset': asset,
        'description': name,
        'params': params,
        'max_daily_trades': 4,
        'time_stop_bars': 20 if 'SM6' in name else 15,
        'allowed_directions': [1, -1],
        'lot_size': 10,  # 10 minis
    }
    
    try:
        strategy = strategy_cls(config)
        runner = BacktestRunner({
            'parquet_path': parquet,
            'asset': asset,
            'strategies': [strategy],
            'verbose': False,
        })
        t0 = time.time()
        result = runner.run()
        elapsed = time.time() - t0
        
        t = result.get('total_trades', 0)
        pf = result.get('profit_factor', 0)
        wr = result.get('win_rate', 0) * 100
        net = result.get('equity_final', 0)
        dd = result.get('max_drawdown', 0)
        avg_win = result.get('avg_win', 0)
        avg_loss = result.get('avg_loss', 0)
        
        # Gate de aprovação
        approved = pf >= 1.30 and t >= 20
        status = "APROVADO" if approved else "REPROVADO"
        
        results[name] = {
            'status': status,
            'trades': t,
            'profit_factor': round(pf, 2),
            'win_rate': round(wr, 1),
            'equity_final': round(net, 2),
            'max_drawdown': round(dd, 2),
            'avg_win': round(avg_win, 2),
            'avg_loss': round(avg_loss, 2),
            'params': params,
            'elapsed_s': round(elapsed, 1),
        }
        
        print(f"  {name:12s} | {status:9s} | T={t:4d} PF={pf:.2f} WR={wr:.1f}% "
              f"Net=R${net:,.0f} DD=R${dd:,.0f} ({elapsed:.1f}s)")
    
    except Exception as e:
        results[name] = {'status': 'ERRO', 'error': str(e)}
        print(f"  {name:12s} | ERRO: {e}")

# ============================================================
# RESUMO
# ============================================================

print()
print("=" * 80)
print("RESUMO EXECUTIVO")
print("=" * 80)

approved_list = [k for k, v in results.items() if v.get('status') == 'APROVADO']
total_equity = sum(results[k]['equity_final'] for k in approved_list)
total_trades = sum(results[k]['trades'] for k in approved_list)

print(f"\n  Instâncias aprovadas: {len(approved_list)} de {len(scenarios)}")
print(f"  Trades totais (aprovados): {total_trades}")
print(f"  Equity combinado (10 minis, 6m): R$ {total_equity:,.0f}")
print()

for k in approved_list:
    r = results[k]
    print(f"    {k}: PF={r['profit_factor']:.2f} WR={r['win_rate']:.1f}% "
          f"T={r['trades']} Net=R${r['equity_final']:,.0f}")

# Salvar JSON
with open('simulacao_onda2_final_resultado.json', 'w') as f:
    json.dump(results, f, indent=2, default=str)

print(f"\n  Resultado salvo em: simulacao_onda2_final_resultado.json")
