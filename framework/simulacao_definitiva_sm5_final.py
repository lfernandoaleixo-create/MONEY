"""
Simulação Definitiva SM5 — Versão FINAL
========================================
Configuração aprovada por Fernando:
- WIN: Opção C (10 minis base + 20 minis boost quando Sniper confirma)
- WDO: Lote fixo 10 minis (sem boost — filtro Sniper não é seletivo)

Capital base: R$ 20.000 por ativo
Custos: Emolumentos + Corretagem + Slippage (já inclusos no engine)
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm5_segunda_barra import SM5Base
from core.models import Asset
import json

# ============================================================
# CONFIGURAÇÃO FINAL
# ============================================================
CAPITAL = 20_000

# WIN — Opção C (Divisão de Lotes)
WIN_LOTES_BASE = 10
WIN_LOTES_BOOST = 20
PARAMS_WIN = {
    'tamanho_min_mult': 0.8,
    'body_ratio_min': 0.40,
    'stop_meia_barra_pct': 0.40,
    'min_payoff_ratio': 1.2,
    'max_amplitude_megabarra': 1000,
    'min_amplitude_absoluta': 100,
    # Sniper ATIVO para WIN
    'sniper_enabled': True,
    'sniper_body_ratio_min': 0.50,
    'sniper_stop_meia_barra_pct': 0.60,
    'sniper_min_payoff_ratio': 1.5,
    'sniper_min_amplitude': 200,
}

# WDO — Lote fixo (sem boost)
WDO_LOTES = 10
PARAMS_WDO = {
    'tamanho_min_mult': 0.8,
    'body_ratio_min': 0.30,
    'stop_meia_barra_pct': 0.60,
    'min_payoff_ratio': 1.5,
    'max_amplitude_megabarra': 50,
    'min_amplitude_absoluta': 5.0,
    # Sniper DESATIVADO para WDO
    'sniper_enabled': False,
}

# ============================================================
# EXECUÇÃO
# ============================================================

def run_sm5(asset, params, parquet_path, lot_size, lot_size_boost, label):
    config = {
        'id': f'SM5_{label}',
        'asset': asset,
        'lot_size': lot_size,
        'lot_size_boost': lot_size_boost,
        'max_daily_trades': 1,
        'time_stop_bars': 12,
        'allowed_directions': [1, -1],
        'description': f'SM5 {label} — Simulação Definitiva Final',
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


def analyze(trades, label, lot_base, lot_boost, has_boost):
    total = len(trades)
    if total == 0:
        print(f"\n  [{label}] Nenhum trade gerado.")
        return {}
    
    wins = sum(1 for t in trades if t.net_pnl > 0)
    pnl_total = sum(t.net_pnl for t in trades)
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
    
    # Divisão de lotes (se aplicável)
    if has_boost:
        trades_normal = [t for t in trades if t.qty == lot_base]
        trades_boost = [t for t in trades if t.qty == lot_boost]
    else:
        trades_normal = trades
        trades_boost = []
    
    print(f"\n{'='*70}")
    print(f"  SM5 {label} — SIMULAÇÃO DEFINITIVA FINAL")
    print(f"{'='*70}")
    print(f"  Trades totais:       {total}")
    if has_boost:
        print(f"    - Lote normal ({lot_base}):  {len(trades_normal)} trades")
        print(f"    - Lote boost ({lot_boost}):  {len(trades_boost)} trades")
    else:
        print(f"    - Lote fixo ({lot_base}):    {total} trades")
    print(f"  Win Rate:            {wins/total*100:.1f}%")
    print(f"  Profit Factor:       {pf:.2f}")
    print(f"  PnL Total (R$):     R$ {pnl_total:,.2f}")
    print(f"  MaxDD (R$):         R$ {max_dd:,.2f}")
    print(f"  MaxDD%:              {max_dd/CAPITAL*100:.1f}%")
    if max_dd > 0:
        print(f"  Retorno/DD:          {pnl_total/max_dd:.2f}x")
    print(f"  Capital base:        R$ {CAPITAL:,.2f}")
    print(f"  Retorno s/ capital:  {pnl_total/CAPITAL*100:.1f}%")
    
    # Gate de Qualidade
    print(f"\n  --- GATE DE QUALIDADE ---")
    gate_pf = pf >= 1.30
    gate_wr = (wins/total*100) >= 30.0
    gate_trades = total >= 15
    gate_dd = (max_dd/CAPITAL*100) <= 30.0
    
    print(f"  PF >= 1.30:     {pf:.2f} {'✅' if gate_pf else '❌'}")
    print(f"  WR >= 30%:      {wins/total*100:.1f}% {'✅' if gate_wr else '❌'}")
    print(f"  Trades >= 15:   {total} {'✅' if gate_trades else '❌'}")
    print(f"  MaxDD <= 30%:   {max_dd/CAPITAL*100:.1f}% {'✅' if gate_dd else '❌'}")
    
    aprovada = gate_pf and gate_wr and gate_trades and gate_dd
    print(f"\n  VEREDICTO: {'✅ APROVADA' if aprovada else '❌ REPROVADA'}")
    
    return {
        'label': label,
        'trades_total': total,
        'trades_normal': len(trades_normal),
        'trades_boost': len(trades_boost),
        'win_rate': round(wins / total * 100, 1),
        'profit_factor': round(pf, 2),
        'pnl_total_reais': round(pnl_total, 2),
        'max_drawdown_reais': round(max_dd, 2),
        'max_drawdown_pct': round(max_dd / CAPITAL * 100, 1),
        'retorno_dd': round(pnl_total / max_dd, 2) if max_dd > 0 else None,
        'retorno_capital_pct': round(pnl_total / CAPITAL * 100, 1),
        'aprovada_gate': aprovada,
        'lot_size_base': lot_base,
        'lot_size_boost': lot_boost if has_boost else None,
        'sniper_enabled': has_boost,
        'params': PARAMS_WIN if 'WIN' in label else PARAMS_WDO,
    }


def main():
    print("=" * 70)
    print("SIMULAÇÃO DEFINITIVA SM5 — VERSÃO FINAL")
    print("WIN: Opção C (10 base + 20 boost) | WDO: Fixo 10 minis")
    print(f"Capital: R$ {CAPITAL:,.2f} por ativo")
    print("=" * 70)
    
    results = {}
    
    # WIN — Opção C
    print("\n>>> Rodando SM5 WIN (Opção C — Divisão de Lotes)...")
    _, trades_win = run_sm5(
        Asset.WIN, PARAMS_WIN,
        '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        WIN_LOTES_BASE, WIN_LOTES_BOOST, 'WIN'
    )
    results['SM5_WIN'] = analyze(trades_win, 'WIN', WIN_LOTES_BASE, WIN_LOTES_BOOST, True)
    
    # WDO — Fixo
    print("\n>>> Rodando SM5 WDO (Lote Fixo 10 minis)...")
    _, trades_wdo = run_sm5(
        Asset.WDO, PARAMS_WDO,
        '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet',
        WDO_LOTES, WDO_LOTES, 'WDO'  # boost = base (sem boost)
    )
    results['SM5_WDO'] = analyze(trades_wdo, 'WDO', WDO_LOTES, WDO_LOTES, False)
    
    # Consolidado
    pnl_win = results['SM5_WIN'].get('pnl_total_reais', 0)
    pnl_wdo = results['SM5_WDO'].get('pnl_total_reais', 0)
    trades_total = results['SM5_WIN'].get('trades_total', 0) + results['SM5_WDO'].get('trades_total', 0)
    
    print(f"\n{'='*70}")
    print("  CONSOLIDADO FINAL SM5")
    print(f"{'='*70}")
    print(f"  PnL WIN:  R$ {pnl_win:,.2f}")
    print(f"  PnL WDO:  R$ {pnl_wdo:,.2f}")
    print(f"  PnL TOTAL: R$ {pnl_win + pnl_wdo:,.2f}")
    print(f"  Trades Total: {trades_total}")
    print(f"  Capital Total: R$ {CAPITAL*2:,.2f}")
    print(f"  Retorno Total: {(pnl_win + pnl_wdo)/(CAPITAL*2)*100:.1f}%")
    
    # Salvar
    output_path = '/home/ubuntu/projeto_trading/framework/simulacao_definitiva_sm5_final_resultados.json'
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n  Resultados salvos em: {output_path}")


if __name__ == '__main__':
    main()
