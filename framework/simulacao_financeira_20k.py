"""
Simulação Financeira — R$20.000 por estratégia
Roda cada estratégia com os parâmetros calibrados finais (stop adaptativo + trailing BE)
e extrai trades individuais com datas e PnL em reais para calcular retorno mensal.

Contratos Mini (B3):
- WIN: 1 mini = R$0,20 por ponto (tick_size=5, tick_value=R$1,00)
- WDO: 1 mini = R$10,00 por ponto (tick_size=0.5, tick_value=R$5,00)

Capital por estratégia: R$20.000
Lotes: 1 mini por operação (conservador)
"""
import sys
import os
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import json
import pandas as pd
from datetime import datetime
from collections import defaultdict

from engines.backtest_runner import BacktestRunner
from strategies.sm1_a_classica import SM1Base
from strategies.sm2_trade_da_bunda import SM2Base
from strategies.sm3_momentum import SM3Base
from core.models import Asset, ContractSpecs

# ============================================================
# PARÂMETROS CALIBRADOS FINAIS (v2 — Stop Adaptativo)
# ============================================================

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
            "lot_size": 1,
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
        "point_value": ContractSpecs.WIN_POINT_VALUE,
        "cost_rt": ContractSpecs.WIN_COST_RT,
    },
    {
        "label": "SM1 Trend WDO",
        "class": SM1Base,
        "asset": Asset.WDO,
        "parquet": "calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet",
        "config": {
            "id": "SM1_2_CLASSICA_TREND_WDO",
            "asset": Asset.WDO,
            "lot_size": 1,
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
        "point_value": ContractSpecs.WDO_POINT_VALUE,
        "cost_rt": ContractSpecs.WDO_COST_RT,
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
            "lot_size": 1,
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
        "point_value": ContractSpecs.WIN_POINT_VALUE,
        "cost_rt": ContractSpecs.WIN_COST_RT,
    },
    {
        "label": "SM2 Trend WDO",
        "class": SM2Base,
        "asset": Asset.WDO,
        "parquet": "calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet",
        "config": {
            "id": "SM2_2_TDB_TREND_WDO",
            "asset": Asset.WDO,
            "lot_size": 1,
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
        "point_value": ContractSpecs.WDO_POINT_VALUE,
        "cost_rt": ContractSpecs.WDO_COST_RT,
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
            "lot_size": 1,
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
        "point_value": ContractSpecs.WIN_POINT_VALUE,
        "cost_rt": ContractSpecs.WIN_COST_RT,
    },
    {
        "label": "SM3 Susto WIN",
        "class": SM3Base,
        "asset": Asset.WIN,
        "parquet": "calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet",
        "config": {
            "id": "SM3_3_MOMENTUM_SUSTO_WIN",
            "asset": Asset.WIN,
            "lot_size": 1,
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
        "point_value": ContractSpecs.WIN_POINT_VALUE,
        "cost_rt": ContractSpecs.WIN_COST_RT,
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
        # Obter barra gatilho
        range_barra = 0
        if hasattr(strategy, '_candle_forca_bar') and strategy._candle_forca_bar:
            range_barra = strategy._candle_forca_bar.high - strategy._candle_forca_bar.low
        elif hasattr(strategy, '_candle_assimetrico') and strategy._candle_assimetrico:
            range_barra = strategy._candle_assimetrico.high - strategy._candle_assimetrico.low
        
        # Obter ATR
        atr = getattr(strategy, '_last_atr_10', 0) or 0
        
        if atr > 0 and range_barra > 0:
            stop_adapt = max(atr * mult_atr, range_barra * mult_range)
            # Order usa 'price' como campo de preço gatilho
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


def analyze_trades(trades, point_value, cost_rt, capital=20000):
    """Analisa trades e retorna PnL mensal em reais."""
    monthly = defaultdict(lambda: {
        'trades': 0, 'wins': 0, 'losses': 0,
        'pnl_pontos': 0.0, 'pnl_reais': 0.0,
        'maior_gain': 0.0, 'maior_loss': 0.0,
    })
    
    all_trades_detail = []
    
    for t in trades:
        exit_time = t.exit_time
        month_key = exit_time.strftime('%Y-%m')
        
        # PnL em pontos (gross_pnl é em pontos no nosso framework)
        pnl_pts = t.gross_pnl
        # PnL em reais = pontos × point_value - custos
        pnl_reais = pnl_pts * point_value - cost_rt
        
        monthly[month_key]['trades'] += 1
        monthly[month_key]['pnl_pontos'] += pnl_pts
        monthly[month_key]['pnl_reais'] += pnl_reais
        
        if pnl_reais > 0:
            monthly[month_key]['wins'] += 1
            if pnl_reais > monthly[month_key]['maior_gain']:
                monthly[month_key]['maior_gain'] = pnl_reais
        else:
            monthly[month_key]['losses'] += 1
            if pnl_reais < monthly[month_key]['maior_loss']:
                monthly[month_key]['maior_loss'] = pnl_reais
        
        all_trades_detail.append({
            'date': exit_time.strftime('%Y-%m-%d %H:%M'),
            'direction': 'C' if t.direction == 1 else 'V',
            'entry': t.entry_price,
            'exit': t.exit_price,
            'pnl_pts': pnl_pts,
            'pnl_reais': pnl_reais,
            'exit_reason': t.exit_reason.value if hasattr(t.exit_reason, 'value') else str(t.exit_reason),
            'mfe': t.max_favorable_excursion,
            'mae': t.max_adverse_excursion,
        })
    
    return dict(monthly), all_trades_detail


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    CAPITAL = 20000
    
    print("=" * 80)
    print("  SIMULAÇÃO FINANCEIRA — R$20.000 por Estratégia (1 mini)")
    print("  Período: 6 Meses Representativos | Stop Adaptativo v2 + Trailing BE")
    print("=" * 80)
    
    all_results = {}
    
    for strat_config in STRATEGIES:
        label = strat_config["label"]
        print(f"\n{'─' * 60}")
        print(f"  {label}")
        print(f"{'─' * 60}")
        
        try:
            trades, result = run_backtest_v2(strat_config)
            monthly, trades_detail = analyze_trades(
                trades, 
                strat_config["point_value"],
                strat_config["cost_rt"],
                CAPITAL
            )
            
            total_trades = len(trades)
            total_pnl = sum(m['pnl_reais'] for m in monthly.values())
            total_wins = sum(m['wins'] for m in monthly.values())
            wr = total_wins / total_trades * 100 if total_trades > 0 else 0
            
            print(f"  Total trades: {total_trades} | Wins: {total_wins} | WR: {wr:.1f}%")
            print(f"  PnL Total: R$ {total_pnl:,.2f} | Retorno: {total_pnl/CAPITAL*100:.1f}%")
            print()
            print(f"  {'Mês':<10} {'Trades':>6} {'W':>3} {'L':>3} {'WR%':>6} {'PnL (R$)':>12} {'Ret%':>7} {'Saldo':>12}")
            print(f"  {'─'*10} {'─'*6} {'─'*3} {'─'*3} {'─'*6} {'─'*12} {'─'*7} {'─'*12}")
            
            saldo = CAPITAL
            for month in sorted(monthly.keys()):
                m = monthly[month]
                wr_m = m['wins'] / m['trades'] * 100 if m['trades'] > 0 else 0
                ret = m['pnl_reais'] / CAPITAL * 100
                saldo += m['pnl_reais']
                print(f"  {month:<10} {m['trades']:>6} {m['wins']:>3} {m['losses']:>3} {wr_m:>5.1f}% {m['pnl_reais']:>12,.2f} {ret:>6.1f}% {saldo:>12,.2f}")
            
            all_results[label] = {
                "total_trades": total_trades,
                "total_pnl_reais": round(total_pnl, 2),
                "retorno_pct": round(total_pnl / CAPITAL * 100, 2),
                "win_rate": round(wr, 1),
                "monthly": {k: {kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in monthly.items()},
                "trades_detail": trades_detail,
                "saldo_final": round(CAPITAL + total_pnl, 2),
            }
            
        except Exception as e:
            print(f"  ERRO: {e}")
            import traceback
            traceback.print_exc()
            all_results[label] = {"error": str(e)}
    
    # Resumo geral
    print(f"\n{'=' * 80}")
    print(f"  RESUMO GERAL — PORTFÓLIO COMPLETO")
    print(f"{'=' * 80}")
    
    strats_ok = {k: v for k, v in all_results.items() if 'error' not in v}
    n_strats = len(strats_ok)
    capital_total = CAPITAL * n_strats
    pnl_total = sum(v['total_pnl_reais'] for v in strats_ok.values())
    
    print(f"  Capital total alocado: R$ {capital_total:,.2f} ({n_strats} estratégias × R${CAPITAL:,.2f})")
    print(f"  PnL Total do portfólio: R$ {pnl_total:,.2f}")
    print(f"  Retorno sobre capital total: {pnl_total/capital_total*100:.1f}%")
    print(f"  Saldo final: R$ {capital_total + pnl_total:,.2f}")
    print()
    
    # Tabela comparativa
    print(f"  {'Estratégia':<22} {'Trades':>6} {'WR%':>6} {'PnL (R$)':>12} {'Ret%':>7} {'Saldo Final':>12}")
    print(f"  {'─'*22} {'─'*6} {'─'*6} {'─'*12} {'─'*7} {'─'*12}")
    for label, data in strats_ok.items():
        print(f"  {label:<22} {data['total_trades']:>6} {data['win_rate']:>5.1f}% {data['total_pnl_reais']:>12,.2f} {data['retorno_pct']:>6.1f}% {data['saldo_final']:>12,.2f}")
    
    # Salvar JSON
    output_path = "simulacao_financeira_resultados.json"
    with open(output_path, 'w') as f:
        json.dump(all_results, f, indent=2, default=str, ensure_ascii=False)
    
    print(f"\n  Resultados detalhados salvos em: {output_path}")
