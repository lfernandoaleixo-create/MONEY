"""
Simulação Definitiva SM5 — Opção C (Divisão de Lotes)
=====================================================
Parâmetros calibrados:
- Platô (base): tam=0.8, body=0.4, stop=0.4, payoff=1.2 → 10 minis
- Sniper (boost): body>=0.5, amplitude>=200, payoff>=1.5 → 20 minis

Padrão: 10 mini contratos (normal) / 20 mini contratos (Sniper confirma)
Capital base: R$ 20.000
Custos: Emolumentos + Corretagem + Slippage (já inclusos no engine)
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm5_segunda_barra import SM5Base
from core.models import Asset
import json

# ============================================================
# CONFIGURAÇÃO
# ============================================================
LOTES_BASE = 10       # Lote normal (sinal básico)
LOTES_BOOST = 20      # Lote boost (Sniper confirma)
CAPITAL = 20_000      # Capital base

# Parâmetros calibrados (Platô = base de entrada)
PARAMS_WIN = {
    'tamanho_min_mult': 0.8,
    'body_ratio_min': 0.40,
    'stop_meia_barra_pct': 0.40,
    'min_payoff_ratio': 1.2,
    'max_amplitude_megabarra': 1000,
    'min_amplitude_absoluta': 100,
    # Sniper (filtro de confirmação para boost)
    'sniper_enabled': True,
    'sniper_body_ratio_min': 0.50,
    'sniper_stop_meia_barra_pct': 0.60,
    'sniper_min_payoff_ratio': 1.5,
    'sniper_min_amplitude': 200,
}

PARAMS_WDO = {
    'tamanho_min_mult': 0.8,
    'body_ratio_min': 0.30,
    'stop_meia_barra_pct': 0.60,
    'min_payoff_ratio': 1.5,
    'max_amplitude_megabarra': 50,
    'min_amplitude_absoluta': 5.0,
    # Sniper (filtro de confirmação para boost)
    'sniper_enabled': True,
    'sniper_body_ratio_min': 0.50,
    'sniper_stop_meia_barra_pct': 0.60,
    'sniper_min_payoff_ratio': 1.5,
    'sniper_min_amplitude': 8.0,
}

# ============================================================
# EXECUÇÃO
# ============================================================

def run_sm5(asset, params, parquet_path, label):
    """Roda a SM5 com divisão de lotes e retorna resultados + trades."""
    config = {
        'id': f'SM5_{label}',
        'asset': asset,
        'lot_size': LOTES_BASE,
        'lot_size_boost': LOTES_BOOST,
        'max_daily_trades': 1,
        'time_stop_bars': 12,
        'allowed_directions': [1, -1],
        'description': f'SM5 {label} — Opção C (Divisão de Lotes)',
        'params': params,
    }
    
    strategy = SM5Base(config)
    runner = BacktestRunner({
        'parquet_path': parquet_path,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    })
    
    results = runner.run()
    trades = runner._all_trades
    
    return results, trades


def analyze_trades(trades, label):
    """Analisa trades individuais para mostrar divisão de lotes."""
    total = len(trades)
    if total == 0:
        print(f"\n  [{label}] Nenhum trade gerado.")
        return {}
    
    # Separar trades normais e boost
    trades_normal = [t for t in trades if t.qty == LOTES_BASE]
    trades_boost = [t for t in trades if t.qty == LOTES_BOOST]
    
    wins = sum(1 for t in trades if t.net_pnl > 0)
    wins_normal = sum(1 for t in trades_normal if t.net_pnl > 0)
    wins_boost = sum(1 for t in trades_boost if t.net_pnl > 0)
    
    pnl_total = sum(t.net_pnl for t in trades)
    pnl_normal = sum(t.net_pnl for t in trades_normal)
    pnl_boost = sum(t.net_pnl for t in trades_boost)
    
    gross_profit = sum(t.net_pnl for t in trades if t.net_pnl > 0)
    gross_loss = abs(sum(t.net_pnl for t in trades if t.net_pnl <= 0))
    pf = gross_profit / gross_loss if gross_loss > 0 else float('inf')
    
    # MaxDD
    equity = 0
    max_eq = 0
    max_dd = 0
    for t in trades:
        equity += t.net_pnl
        if equity > max_eq:
            max_eq = equity
        dd = max_eq - equity
        if dd > max_dd:
            max_dd = dd
    
    print(f"\n{'='*70}")
    print(f"  SM5 {label} — OPÇÃO C (DIVISÃO DE LOTES)")
    print(f"{'='*70}")
    print(f"  Trades totais:       {total}")
    print(f"    - Lote normal ({LOTES_BASE}):  {len(trades_normal)} trades ({wins_normal} wins)")
    print(f"    - Lote boost ({LOTES_BOOST}):  {len(trades_boost)} trades ({wins_boost} wins)")
    print(f"  Win Rate:            {wins/total*100:.1f}%")
    print(f"  Profit Factor:       {pf:.2f}")
    print(f"  PnL Total (R$):     R$ {pnl_total:,.2f}")
    print(f"    - PnL normal:     R$ {pnl_normal:,.2f}")
    print(f"    - PnL boost:      R$ {pnl_boost:,.2f}")
    print(f"  MaxDD (R$):         R$ {max_dd:,.2f}")
    print(f"  MaxDD%:              {max_dd/CAPITAL*100:.1f}%")
    print(f"  Retorno/DD:          {pnl_total/max_dd:.2f}x" if max_dd > 0 else "  Retorno/DD:          ∞")
    print(f"  Capital base:        R$ {CAPITAL:,.2f}")
    print(f"  Retorno s/ capital:  {pnl_total/CAPITAL*100:.1f}%")
    
    return {
        'label': label,
        'trades_total': total,
        'trades_normal': len(trades_normal),
        'trades_boost': len(trades_boost),
        'win_rate': wins / total * 100,
        'profit_factor': round(pf, 2),
        'pnl_total': round(pnl_total, 2),
        'pnl_normal': round(pnl_normal, 2),
        'pnl_boost': round(pnl_boost, 2),
        'max_drawdown': round(max_dd, 2),
        'max_drawdown_pct': round(max_dd / CAPITAL * 100, 1),
        'retorno_dd': round(pnl_total / max_dd, 2) if max_dd > 0 else None,
        'retorno_capital_pct': round(pnl_total / CAPITAL * 100, 1),
    }


def main():
    print("=" * 70)
    print("SIMULAÇÃO DEFINITIVA SM5 — OPÇÃO C (DIVISÃO DE LOTES)")
    print(f"Lote base: {LOTES_BASE} minis | Lote boost: {LOTES_BOOST} minis")
    print(f"Capital: R$ {CAPITAL:,.2f}")
    print("=" * 70)
    
    results = {}
    
    # WIN
    print("\n>>> Rodando SM5 WIN...")
    res_win, trades_win = run_sm5(
        Asset.WIN, PARAMS_WIN,
        '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'WIN'
    )
    results['WIN'] = analyze_trades(trades_win, 'WIN')
    
    # WDO
    print("\n>>> Rodando SM5 WDO...")
    res_wdo, trades_wdo = run_sm5(
        Asset.WDO, PARAMS_WDO,
        '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet',
        'WDO'
    )
    results['WDO'] = analyze_trades(trades_wdo, 'WDO')
    
    # Consolidado
    print(f"\n{'='*70}")
    print("  CONSOLIDADO SM5 OPÇÃO C")
    print(f"{'='*70}")
    pnl_total = results['WIN'].get('pnl_total', 0) + results['WDO'].get('pnl_total', 0)
    trades_total = results['WIN'].get('trades_total', 0) + results['WDO'].get('trades_total', 0)
    print(f"  PnL Total (WIN + WDO): R$ {pnl_total:,.2f}")
    print(f"  Trades Total: {trades_total}")
    print(f"  Retorno s/ capital (R$40k): {pnl_total/40000*100:.1f}%")
    
    # Salvar JSON
    output_path = '/home/ubuntu/projeto_trading/framework/simulacao_definitiva_sm5_opcao_c_resultados.json'
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n  Resultados salvos em: {output_path}")


if __name__ == '__main__':
    main()
