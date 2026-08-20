"""
Simulação Financeira — R$20.000 por estratégia — 5 CONTRATOS MINI
Roda cada estratégia com os parâmetros calibrados finais (stop adaptativo + trailing BE)
e extrai trades individuais com datas e PnL em reais.

Contratos Mini (B3) — 5 lotes:
- WIN: 5 minis = R$1,00 por ponto (5 × R$0,20)
- WDO: 5 minis = R$50,00 por ponto (5 × R$10,00)

Capital por estratégia: R$20.000
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import json
from collections import defaultdict

from engines.backtest_runner import BacktestRunner
from strategies.sm1_a_classica import SM1Base
from strategies.sm2_trade_da_bunda import SM2Base
from strategies.sm3_momentum import SM3Base
from core.models import Asset, ContractSpecs

# ============================================================
# CONFIGURAÇÃO: 5 CONTRATOS MINI
# ============================================================
LOTES = 5
CAPITAL = 20000

STRATEGIES = [
    # --- SM1: A Clássica ---
    {
        "label": "SM1 Trend WIN",
        "class": SM1Base,
        "asset": Asset.WIN,
        "parquet": "calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet",
        "config": {
            "id": "SM1_1_CLASSICA_TREND_WIN",
            "asset": Asset.WIN,
            "lot_size": LOTES,
            "max_daily_trades": 2,
            "time_stop_bars": 12,
            "allowed_directions": [1, -1],
            "description": "SM1 Classica Trend WIN",
            "params": {
                "regime_type": "TREND",
                "gate_macro": False,
                "gate_fluxo": False,
                "emendada": False,
                "body_ratio_min": 0.65,
                "range_multiplier": 2.0,
                "trailing_trigger_r": 1.0,
            },
        },
        "v2_saida": {"mult_atr": 0.3, "mult_range": 0.3},
    },
    {
        "label": "SM1 Trend WDO",
        "class": SM1Base,
        "asset": Asset.WDO,
        "parquet": "calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet",
        "config": {
            "id": "SM1_2_CLASSICA_TREND_WDO",
            "asset": Asset.WDO,
            "lot_size": LOTES,
            "max_daily_trades": 2,
            "time_stop_bars": 12,
            "allowed_directions": [1, -1],
            "description": "SM1 Classica Trend WDO",
            "params": {
                "regime_type": "TREND",
                "gate_macro": False,
                "gate_fluxo": False,
                "emendada": False,
                "body_ratio_min": 0.70,
                "range_multiplier": 2.0,
                "trailing_trigger_r": 1.0,
            },
        },
        "v2_saida": {"mult_atr": 0.3, "mult_range": 0.3},
    },
    # --- SM2: Trade da Bunda ---
    {
        "label": "SM2 Trend WIN",
        "class": SM2Base,
        "asset": Asset.WIN,
        "parquet": "calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet",
        "config": {
            "id": "SM2_1_TDB_TREND_WIN",
            "asset": Asset.WIN,
            "lot_size": LOTES,
            "max_daily_trades": 2,
            "time_stop_bars": 20,
            "allowed_directions": [1, -1],
            "description": "SM2 TDB Trend WIN",
            "params": {
                "regime_type": "TREND",
                "gate_macro": False,
                "gate_fluxo": False,
                "max_candles_bandeira": 8,
                "max_depth_pct": 0.65,
                "trailing_trigger_r": 1.5,
            },
        },
        "v2_saida": {"mult_atr": 1.0, "mult_range": 0.5},
    },
    {
        "label": "SM2 Trend WDO",
        "class": SM2Base,
        "asset": Asset.WDO,
        "parquet": "calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet",
        "config": {
            "id": "SM2_2_TDB_TREND_WDO",
            "asset": Asset.WDO,
            "lot_size": LOTES,
            "max_daily_trades": 2,
            "time_stop_bars": 20,
            "allowed_directions": [1, -1],
            "description": "SM2 TDB Trend WDO",
            "params": {
                "regime_type": "TREND",
                "gate_macro": False,
                "gate_fluxo": False,
                "max_candles_bandeira": 4,
                "max_depth_pct": 0.75,
                "trailing_trigger_r": 1.0,
            },
        },
        "v2_saida": {"mult_atr": 0.6, "mult_range": 0.7},
    },
    # --- SM3: Momentum ---
    {
        "label": "SM3 Voltadinha WIN",
        "class": SM3Base,
        "asset": Asset.WIN,
        "parquet": "calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet",
        "config": {
            "id": "SM3_1_MOMENTUM_VOLTADINHA_WIN",
            "asset": Asset.WIN,
            "lot_size": LOTES,
            "max_daily_trades": 3,
            "time_stop_bars": 18,
            "allowed_directions": [1, -1],
            "description": "SM3 Momentum Voltadinha WIN",
            "params": {
                "regime_type": "TREND",
                "gate_macro": False,
                "gate_fluxo": False,
                "entry_type": "voltadinha",
                "limiar_assimetria": 1.5,
                "voltadinha_pct": 0.3,
                "trailing_trigger_r": 1.0,
            },
        },
        "v2_saida": {"mult_atr": 1.5, "mult_range": 0.3},
    },
    {
        "label": "SM3 Susto WIN",
        "class": SM3Base,
        "asset": Asset.WIN,
        "parquet": "calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet",
        "config": {
            "id": "SM3_3_MOMENTUM_SUSTO_WIN",
            "asset": Asset.WIN,
            "lot_size": LOTES,
            "max_daily_trades": 3,
            "time_stop_bars": 18,
            "allowed_directions": [1, -1],
            "description": "SM3 Momentum Susto WIN",
            "params": {
                "regime_type": "TREND",
                "gate_macro": False,
                "gate_fluxo": False,
                "entry_type": "susto",
                "limiar_assimetria": 1.5,
                "voltadinha_pct": 0.3,
                "trailing_trigger_r": 1.0,
            },
        },
        "v2_saida": {"mult_atr": 1.0, "mult_range": 0.7},
    },
]

# ============================================================
# FUNÇÕES
# ============================================================

def run_backtest_v2(strat_config):
    """Roda backtest com stop adaptativo v2 e retorna trades individuais."""
    StratClass = strat_config["class"]
    config = strat_config["config"]
    mult_atr = strat_config["v2_saida"]["mult_atr"]
    mult_range = strat_config["v2_saida"]["mult_range"]
    
    strategy = StratClass(config)
    
    # Monkey-patch para stop adaptativo
    original_submit = strategy.submit_order
    def patched_submit(order):
        range_barra = 0
        if hasattr(strategy, '_candle_forca_bar') and strategy._candle_forca_bar:
            range_barra = strategy._candle_forca_bar.high - strategy._candle_forca_bar.low
        elif hasattr(strategy, '_candle_assimetrico') and strategy._candle_assimetrico:
            range_barra = strategy._candle_assimetrico.high - strategy._candle_assimetrico.low
        
        atr = getattr(strategy, '_last_atr_10', 0) or 0
        
        if atr > 0 and range_barra > 0:
            stop_adapt = max(atr * mult_atr, range_barra * mult_range)
            ref_price = order.price if order.price > 0 else 0
            if stop_adapt > 0 and ref_price > 0:
                if order.direction == 1:  # BUY
                    order.stop_loss = ref_price - stop_adapt
                else:  # SELL
                    order.stop_loss = ref_price + stop_adapt
        
        return original_submit(order)
    strategy.submit_order = patched_submit
    
    # Guardar ATR a cada barra
    original_on_bar = strategy.on_bar
    def patched_on_bar(bar, indicators):
        strategy._last_atr_10 = getattr(indicators, 'atr_10', 0)
        return original_on_bar(bar, indicators)
    strategy.on_bar = patched_on_bar
    
    # Runner
    runner = BacktestRunner({
        'parquet_path': strat_config["parquet"],
        'asset': strat_config["asset"],
        'strategies': [strategy],
        'verbose': False,
    })
    
    result = runner.run()
    return result.get('trades', []), result


def analyze_trades(trades, capital=CAPITAL):
    """
    Analisa trades e retorna PnL mensal em reais.
    NOTA: gross_pnl do framework JÁ está em reais (pontos × point_value × qty).
    """
    monthly = defaultdict(lambda: {
        'trades': 0, 'wins': 0, 'losses': 0,
        'pnl_reais': 0.0, 'maior_gain': 0.0, 'maior_loss': 0.0,
    })
    
    # Para calcular drawdown
    equity_curve = [capital]
    
    for t in trades:
        exit_time = t.exit_time
        month_key = exit_time.strftime('%Y-%m')
        
        # gross_pnl JÁ está em reais (framework calcula: pontos × point_value × qty)
        pnl_reais = t.net_pnl  # net_pnl = gross_pnl - commission - slippage
        
        monthly[month_key]['trades'] += 1
        monthly[month_key]['pnl_reais'] += pnl_reais
        
        if pnl_reais > 0:
            monthly[month_key]['wins'] += 1
            if pnl_reais > monthly[month_key]['maior_gain']:
                monthly[month_key]['maior_gain'] = pnl_reais
        else:
            monthly[month_key]['losses'] += 1
            if pnl_reais < monthly[month_key]['maior_loss']:
                monthly[month_key]['maior_loss'] = pnl_reais
        
        # Equity curve para drawdown
        equity_curve.append(equity_curve[-1] + pnl_reais)
    
    # Calcular max drawdown
    peak = capital
    max_dd = 0
    max_dd_pct = 0
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        dd = peak - eq
        dd_pct = dd / peak * 100 if peak > 0 else 0
        if dd > max_dd:
            max_dd = dd
            max_dd_pct = dd_pct
    
    return dict(monthly), max_dd, max_dd_pct, equity_curve


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    print("=" * 80)
    print(f"  SIMULAÇÃO FINANCEIRA — R${CAPITAL:,.0f} por Estratégia | {LOTES} contratos mini")
    print(f"  WIN: R${0.20*LOTES:.2f}/ponto | WDO: R${10*LOTES:.2f}/ponto")
    print(f"  Período: 6 Meses Representativos | Stop Adaptativo v2 + Trailing BE")
    print("=" * 80)
    
    all_results = {}
    
    for strat_config in STRATEGIES:
        label = strat_config["label"]
        print(f"\n{'─' * 70}")
        print(f"  {label}")
        print(f"{'─' * 70}")
        
        try:
            trades, result = run_backtest_v2(strat_config)
            monthly, max_dd, max_dd_pct, equity_curve = analyze_trades(trades)
            
            total_trades = len(trades)
            total_pnl = sum(m['pnl_reais'] for m in monthly.values())
            total_wins = sum(m['wins'] for m in monthly.values())
            wr = total_wins / total_trades * 100 if total_trades > 0 else 0
            
            print(f"  Trades: {total_trades} | Wins: {total_wins} | WR: {wr:.1f}%")
            print(f"  PnL Total: R$ {total_pnl:,.2f} | Retorno: {total_pnl/CAPITAL*100:.1f}%")
            print(f"  Max Drawdown: R$ {max_dd:,.2f} ({max_dd_pct:.1f}%)")
            print(f"  Saldo Final: R$ {CAPITAL + total_pnl:,.2f}")
            print()
            print(f"  {'Mês':<10} {'Trades':>6} {'W':>3} {'L':>3} {'WR%':>6} {'PnL Mês (R$)':>14} {'Ret%':>7} {'Saldo':>14} {'Maior Gain':>12} {'Maior Loss':>12}")
            print(f"  {'─'*10} {'─'*6} {'─'*3} {'─'*3} {'─'*6} {'─'*14} {'─'*7} {'─'*14} {'─'*12} {'─'*12}")
            
            saldo = CAPITAL
            for month in sorted(monthly.keys()):
                m = monthly[month]
                wr_m = m['wins'] / m['trades'] * 100 if m['trades'] > 0 else 0
                ret = m['pnl_reais'] / CAPITAL * 100
                saldo += m['pnl_reais']
                print(f"  {month:<10} {m['trades']:>6} {m['wins']:>3} {m['losses']:>3} {wr_m:>5.1f}% {m['pnl_reais']:>14,.2f} {ret:>6.1f}% {saldo:>14,.2f} {m['maior_gain']:>12,.2f} {m['maior_loss']:>12,.2f}")
            
            all_results[label] = {
                "total_trades": total_trades,
                "total_pnl_reais": round(total_pnl, 2),
                "retorno_pct": round(total_pnl / CAPITAL * 100, 2),
                "win_rate": round(wr, 1),
                "max_drawdown_reais": round(max_dd, 2),
                "max_drawdown_pct": round(max_dd_pct, 1),
                "saldo_final": round(CAPITAL + total_pnl, 2),
                "monthly": {k: {kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in monthly.items()},
            }
            
        except Exception as e:
            print(f"  ERRO: {e}")
            import traceback
            traceback.print_exc()
            all_results[label] = {"error": str(e)}
    
    # ============================================================
    # RESUMO GERAL
    # ============================================================
    print(f"\n{'=' * 80}")
    print(f"  RESUMO GERAL — PORTFÓLIO COMPLETO ({LOTES} minis por operação)")
    print(f"{'=' * 80}")
    
    strats_ok = {k: v for k, v in all_results.items() if 'error' not in v}
    n_strats = len(strats_ok)
    capital_total = CAPITAL * n_strats
    pnl_total = sum(v['total_pnl_reais'] for v in strats_ok.values())
    max_dd_total = max(v['max_drawdown_reais'] for v in strats_ok.values()) if strats_ok else 0
    
    print(f"\n  Capital total alocado: R$ {capital_total:,.2f} ({n_strats} estratégias × R${CAPITAL:,.2f})")
    print(f"  PnL Total do portfólio: R$ {pnl_total:,.2f}")
    print(f"  Retorno sobre capital total: {pnl_total/capital_total*100:.1f}%")
    print(f"  Maior Drawdown individual: R$ {max_dd_total:,.2f}")
    print(f"  Saldo final total: R$ {capital_total + pnl_total:,.2f}")
    print()
    
    # Tabela comparativa
    print(f"  {'Estratégia':<22} {'Trades':>6} {'WR%':>6} {'PnL (R$)':>14} {'Ret%':>7} {'MaxDD (R$)':>12} {'DD%':>6} {'Saldo':>14}")
    print(f"  {'─'*22} {'─'*6} {'─'*6} {'─'*14} {'─'*7} {'─'*12} {'─'*6} {'─'*14}")
    for label, data in strats_ok.items():
        print(f"  {label:<22} {data['total_trades']:>6} {data['win_rate']:>5.1f}% {data['total_pnl_reais']:>14,.2f} {data['retorno_pct']:>6.1f}% {data['max_drawdown_reais']:>12,.2f} {data['max_drawdown_pct']:>5.1f}% {data['saldo_final']:>14,.2f}")
    
    # PnL mensal consolidado (todas as estratégias somadas)
    print(f"\n  {'─' * 70}")
    print(f"  PnL MENSAL CONSOLIDADO (todas as estratégias somadas)")
    print(f"  {'─' * 70}")
    
    all_months = set()
    for data in strats_ok.values():
        all_months.update(data['monthly'].keys())
    
    print(f"  {'Mês':<10} ", end="")
    for label in strats_ok.keys():
        short = label.split()[0] + " " + label.split()[-1]
        print(f"{'':>2}{short:>12}", end="")
    print(f"{'TOTAL':>14}")
    
    print(f"  {'─'*10} ", end="")
    for _ in strats_ok:
        print(f"{'─'*14}", end="")
    print(f"{'─'*14}")
    
    for month in sorted(all_months):
        print(f"  {month:<10} ", end="")
        month_total = 0
        for label, data in strats_ok.items():
            m_pnl = data['monthly'].get(month, {}).get('pnl_reais', 0)
            month_total += m_pnl
            print(f"{m_pnl:>14,.2f}", end="")
        print(f"{month_total:>14,.2f}")
    
    # Salvar JSON
    output_path = "simulacao_financeira_5lotes_resultados.json"
    with open(output_path, 'w') as f:
        json.dump(all_results, f, indent=2, default=str, ensure_ascii=False)
    
    print(f"\n  Resultados salvos em: {output_path}")
