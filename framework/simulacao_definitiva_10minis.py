"""
SIMULAÇÃO DEFINITIVA — DOCUMENTO DE CONFERÊNCIA
================================================
Capital por estratégia: R$20.000,00
Contratos: 10 MINI CONTRATOS por operação (ambos os ativos)
- WIN (Mini Índice): 10 minis × R$0,20/ponto = R$2,00 por ponto
- WDO (Mini Dólar): 10 minis × R$10,00/ponto = R$100,00 por ponto

Período: 6 Meses Representativos (Mai/2024, Ago/2024, Out/2024, Dez/2024, Fev/2025, Jul/2025)
Metodologia: Stop Adaptativo v2 + Trailing Breakeven (BE)

Autores: Manus e Fernando
Data de geração: Julho/2025
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import json
from datetime import datetime
from collections import defaultdict

from engines.backtest_runner import BacktestRunner
from strategies.sm1_a_classica import SM1Base
from strategies.sm2_trade_da_bunda import SM2Base
from strategies.sm3_momentum import SM3Base
from core.models import Asset, ContractSpecs

# ============================================================
# CONFIGURAÇÃO FIXA: 10 CONTRATOS MINI
# ============================================================
LOTES = 10
CAPITAL = 20000

# Valor por ponto com 10 minis
# WIN: 10 × R$0,20 = R$2,00/ponto
# WDO: 10 × R$10,00 = R$100,00/ponto

STRATEGIES = [
    # --- SM1: A Clássica (nome fantasia: "Candle de Força") ---
    {
        "codigo": "SM1",
        "nome_fantasia": "A Clássica — Candle de Força",
        "label": "SM1 — A Clássica (WIN)",
        "ativo": "Mini Índice (WIN)",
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
        "descricao_setup": "Entrada na retração ao meio de um candle de força (corpo >= 65% do range, range >= 2× a média). Stop adaptativo curto. Trailing move para zero quando anda 1R a favor.",
    },
    {
        "codigo": "SM1",
        "nome_fantasia": "A Clássica — Candle de Força",
        "label": "SM1 — A Clássica (WDO)",
        "ativo": "Mini Dólar (WDO)",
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
        "descricao_setup": "Entrada na retração ao meio de um candle de força (corpo >= 70% do range, range >= 2× a média). Stop adaptativo curto. Trailing move para zero quando anda 1R a favor.",
    },
    # --- SM2: Trade da Bunda (nome fantasia: "Bandeira de Continuação") ---
    {
        "codigo": "SM2",
        "nome_fantasia": "Trade da Bunda — Bandeira de Continuação",
        "label": "SM2 — Trade da Bunda (WIN)",
        "ativo": "Mini Índice (WIN)",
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
        "descricao_setup": "Entrada no rompimento de uma bandeira de continuação (até 8 barras, recuo máximo 65%). Stop adaptativo médio. Trailing move para zero quando anda 1.5R a favor.",
    },
    {
        "codigo": "SM2",
        "nome_fantasia": "Trade da Bunda — Bandeira de Continuação",
        "label": "SM2 — Trade da Bunda (WDO)",
        "ativo": "Mini Dólar (WDO)",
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
        "descricao_setup": "Entrada no rompimento de uma bandeira de continuação (até 4 barras, recuo máximo 75%). Stop adaptativo baseado no candle de força. Trailing move para zero quando anda 1R a favor.",
    },
    # --- SM3: Momentum (nome fantasia: "Rompimento com Voltadinha") ---
    {
        "codigo": "SM3",
        "nome_fantasia": "Momentum — Rompimento com Voltadinha",
        "label": "SM3 — Momentum Voltadinha (WIN)",
        "ativo": "Mini Índice (WIN)",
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
        "descricao_setup": "Entrada após candle assimétrico (corpo >= 1.5× a média) quando o preço retorna 30% do range. Stop adaptativo largo (1.5× ATR). Trailing move para zero quando anda 1R a favor.",
    },
    {
        "codigo": "SM3",
        "nome_fantasia": "Momentum — Rompimento com Susto",
        "label": "SM3 — Momentum Susto (WIN)",
        "ativo": "Mini Índice (WIN)",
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
        "descricao_setup": "Entrada imediata após candle assimétrico de susto (corpo >= 1.5× a média). Stop adaptativo baseado no range do candle (0.7×). Trailing move para zero quando anda 1R a favor.",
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
    
    # Monkey-patch para capturar ATR a cada barra
    original_on_bar = strategy.on_bar
    def patched_on_bar(bar, indicators):
        strategy._last_atr_10 = getattr(indicators, 'atr_10', 0)
        return original_on_bar(bar, indicators)
    strategy.on_bar = patched_on_bar
    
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
                if order.direction == 1:  # Compra
                    order.stop_loss = ref_price - stop_adapt
                else:  # Venda
                    order.stop_loss = ref_price + stop_adapt
        
        return original_submit(order)
    strategy.submit_order = patched_submit
    
    # Runner
    runner = BacktestRunner({
        'parquet_path': strat_config["parquet"],
        'asset': strat_config["asset"],
        'strategies': [strategy],
        'verbose': False,
    })
    
    result = runner.run()
    return result.get('trades', []), result


def analyze_trades_detailed(trades, capital=CAPITAL):
    """
    Analisa trades e retorna dados detalhados para o relatório de conferência.
    NOTA: net_pnl do framework JÁ está em reais (pontos × point_value × qty).
    """
    monthly = defaultdict(lambda: {
        'trades': 0, 'wins': 0, 'losses': 0, 'breakeven': 0,
        'pnl_reais': 0.0, 'maior_gain': 0.0, 'maior_loss': 0.0,
        'trades_list': [],
    })
    
    equity_curve = [capital]
    all_trades_detail = []
    
    for i, t in enumerate(trades):
        exit_time = t.exit_time
        entry_time = t.entry_time
        month_key = exit_time.strftime('%Y-%m')
        
        pnl_reais = t.net_pnl
        
        trade_detail = {
            'num': i + 1,
            'data_entrada': entry_time.strftime('%d/%m/%Y %H:%M'),
            'data_saida': exit_time.strftime('%d/%m/%Y %H:%M'),
            'direcao': 'COMPRA' if t.direction == 1 else 'VENDA',
            'preco_entrada': t.entry_price,
            'preco_saida': t.exit_price,
            'pontos': t.exit_price - t.entry_price if t.direction == 1 else t.entry_price - t.exit_price,
            'pnl_reais': round(pnl_reais, 2),
            'resultado': 'GAIN' if pnl_reais > 0 else ('LOSS' if pnl_reais < 0 else 'BE'),
            'motivo_saida': str(t.exit_reason) if hasattr(t, 'exit_reason') else 'N/A',
        }
        all_trades_detail.append(trade_detail)
        
        monthly[month_key]['trades'] += 1
        monthly[month_key]['pnl_reais'] += pnl_reais
        monthly[month_key]['trades_list'].append(trade_detail)
        
        if pnl_reais > 0:
            monthly[month_key]['wins'] += 1
            if pnl_reais > monthly[month_key]['maior_gain']:
                monthly[month_key]['maior_gain'] = pnl_reais
        elif pnl_reais < 0:
            monthly[month_key]['losses'] += 1
            if pnl_reais < monthly[month_key]['maior_loss']:
                monthly[month_key]['maior_loss'] = pnl_reais
        else:
            monthly[month_key]['breakeven'] += 1
        
        equity_curve.append(equity_curve[-1] + pnl_reais)
    
    # Max drawdown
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
    
    return dict(monthly), max_dd, max_dd_pct, equity_curve, all_trades_detail


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    print("=" * 100)
    print(f"  SIMULAÇÃO DEFINITIVA — DOCUMENTO DE CONFERÊNCIA")
    print(f"  Capital: R${CAPITAL:,.2f} por estratégia | {LOTES} mini contratos por operação")
    print(f"  Mini Índice (WIN): {LOTES} minis × R$0,20 = R${0.20*LOTES:.2f}/ponto")
    print(f"  Mini Dólar (WDO): {LOTES} minis × R$10,00 = R${10*LOTES:.2f}/ponto")
    print(f"  Período: 6 Meses Representativos | Metodologia: Stop Adaptativo v2 + Trailing BE")
    print(f"  Data de geração: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    print("=" * 100)
    
    all_results = {}
    all_trades_export = {}
    
    for strat_config in STRATEGIES:
        label = strat_config["label"]
        nome_fantasia = strat_config["nome_fantasia"]
        ativo = strat_config["ativo"]
        codigo = strat_config["codigo"]
        
        print(f"\n{'═' * 100}")
        print(f"  {label}")
        print(f"  Nome Fantasia: {nome_fantasia}")
        print(f"  Ativo: {ativo}")
        print(f"  Descrição: {strat_config['descricao_setup']}")
        print(f"{'═' * 100}")
        
        try:
            trades, result = run_backtest_v2(strat_config)
            monthly, max_dd, max_dd_pct, equity_curve, trades_detail = analyze_trades_detailed(trades)
            
            total_trades = len(trades)
            total_pnl = sum(m['pnl_reais'] for m in monthly.values())
            total_wins = sum(m['wins'] for m in monthly.values())
            total_losses = sum(m['losses'] for m in monthly.values())
            total_be = sum(m['breakeven'] for m in monthly.values())
            wr = total_wins / total_trades * 100 if total_trades > 0 else 0
            
            # Calcular payoff ratio
            avg_win = sum(t['pnl_reais'] for t in trades_detail if t['pnl_reais'] > 0) / total_wins if total_wins > 0 else 0
            avg_loss = abs(sum(t['pnl_reais'] for t in trades_detail if t['pnl_reais'] < 0) / total_losses) if total_losses > 0 else 0
            payoff = avg_win / avg_loss if avg_loss > 0 else float('inf')
            
            # Profit Factor
            gross_profit = sum(t['pnl_reais'] for t in trades_detail if t['pnl_reais'] > 0)
            gross_loss = abs(sum(t['pnl_reais'] for t in trades_detail if t['pnl_reais'] < 0))
            pf = gross_profit / gross_loss if gross_loss > 0 else float('inf')
            
            print(f"\n  ┌─────────────────────────────────────────────────────────────┐")
            print(f"  │ MÉTRICAS GERAIS                                             │")
            print(f"  ├─────────────────────────────────────────────────────────────┤")
            print(f"  │ Total de Operações:     {total_trades:>6}                              │")
            print(f"  │ Operações Vencedoras:   {total_wins:>6}  ({wr:.1f}%)                     │")
            print(f"  │ Operações Perdedoras:   {total_losses:>6}  ({100-wr:.1f}%)                     │")
            print(f"  │ Breakeven (empate):     {total_be:>6}                              │")
            print(f"  │ Profit Factor (PF):     {pf:>6.2f}                              │")
            print(f"  │ Payoff Ratio:           {payoff:>6.2f}                              │")
            print(f"  │ Ganho Médio (R$):       {avg_win:>10,.2f}                          │")
            print(f"  │ Perda Média (R$):       {avg_loss:>10,.2f}                          │")
            print(f"  │ Lucro Bruto (R$):       {gross_profit:>10,.2f}                          │")
            print(f"  │ Perda Bruta (R$):       {gross_loss:>10,.2f}                          │")
            print(f"  │ Resultado Líquido (R$): {total_pnl:>10,.2f}                          │")
            print(f"  │ Retorno sobre Capital:  {total_pnl/CAPITAL*100:>6.1f}%                            │")
            print(f"  │ Max Drawdown (R$):      {max_dd:>10,.2f} ({max_dd_pct:.1f}%)               │")
            print(f"  │ Saldo Final (R$):       {CAPITAL + total_pnl:>10,.2f}                          │")
            print(f"  └─────────────────────────────────────────────────────────────┘")
            
            # Tabela mensal
            print(f"\n  DETALHAMENTO MENSAL:")
            print(f"  {'Mês':<10} {'Oper':>5} {'Gains':>5} {'Losses':>6} {'BE':>3} {'WR%':>6} {'PnL (R$)':>12} {'Ret%':>7} {'Saldo (R$)':>12} {'Maior Gain':>12} {'Maior Loss':>12}")
            print(f"  {'─'*10} {'─'*5} {'─'*5} {'─'*6} {'─'*3} {'─'*6} {'─'*12} {'─'*7} {'─'*12} {'─'*12} {'─'*12}")
            
            saldo = CAPITAL
            for month in sorted(monthly.keys()):
                m = monthly[month]
                wr_m = m['wins'] / m['trades'] * 100 if m['trades'] > 0 else 0
                ret = m['pnl_reais'] / CAPITAL * 100
                saldo += m['pnl_reais']
                print(f"  {month:<10} {m['trades']:>5} {m['wins']:>5} {m['losses']:>6} {m['breakeven']:>3} {wr_m:>5.1f}% {m['pnl_reais']:>12,.2f} {ret:>6.1f}% {saldo:>12,.2f} {m['maior_gain']:>12,.2f} {m['maior_loss']:>12,.2f}")
            
            # Lista de trades individuais
            print(f"\n  LISTA COMPLETA DE OPERAÇÕES:")
            print(f"  {'#':>3} {'Data Entrada':<16} {'Data Saída':<16} {'Dir':>6} {'Entrada':>10} {'Saída':>10} {'Pts':>8} {'PnL (R$)':>10} {'Result':>6} {'Motivo':>12}")
            print(f"  {'─'*3} {'─'*16} {'─'*16} {'─'*6} {'─'*10} {'─'*10} {'─'*8} {'─'*10} {'─'*6} {'─'*12}")
            
            for td in trades_detail:
                print(f"  {td['num']:>3} {td['data_entrada']:<16} {td['data_saida']:<16} {td['direcao']:>6} {td['preco_entrada']:>10,.2f} {td['preco_saida']:>10,.2f} {td['pontos']:>8,.1f} {td['pnl_reais']:>10,.2f} {td['resultado']:>6} {td['motivo_saida']:>12}")
            
            all_results[label] = {
                "codigo": codigo,
                "nome_fantasia": nome_fantasia,
                "ativo": ativo,
                "total_trades": total_trades,
                "wins": total_wins,
                "losses": total_losses,
                "breakeven": total_be,
                "win_rate": round(wr, 1),
                "profit_factor": round(pf, 2),
                "payoff_ratio": round(payoff, 2),
                "avg_win_reais": round(avg_win, 2),
                "avg_loss_reais": round(avg_loss, 2),
                "gross_profit": round(gross_profit, 2),
                "gross_loss": round(gross_loss, 2),
                "total_pnl_reais": round(total_pnl, 2),
                "retorno_pct": round(total_pnl / CAPITAL * 100, 2),
                "max_drawdown_reais": round(max_dd, 2),
                "max_drawdown_pct": round(max_dd_pct, 1),
                "saldo_final": round(CAPITAL + total_pnl, 2),
                "monthly": {k: {kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items() if kk != 'trades_list'} for k, v in monthly.items()},
            }
            all_trades_export[label] = trades_detail
            
        except Exception as e:
            print(f"  ERRO: {e}")
            import traceback
            traceback.print_exc()
            all_results[label] = {"error": str(e)}
    
    # ============================================================
    # RESUMO CONSOLIDADO DO PORTFÓLIO
    # ============================================================
    print(f"\n\n{'█' * 100}")
    print(f"  RESUMO CONSOLIDADO DO PORTFÓLIO")
    print(f"{'█' * 100}")
    
    strats_ok = {k: v for k, v in all_results.items() if 'error' not in v}
    n_strats = len(strats_ok)
    capital_total = CAPITAL * n_strats
    pnl_total = sum(v['total_pnl_reais'] for v in strats_ok.values())
    max_dd_total = max(v['max_drawdown_reais'] for v in strats_ok.values()) if strats_ok else 0
    
    print(f"\n  Capital Total Alocado: R$ {capital_total:,.2f} ({n_strats} estratégias × R${CAPITAL:,.2f})")
    print(f"  Resultado Líquido Total: R$ {pnl_total:,.2f}")
    print(f"  Retorno sobre Capital Total: {pnl_total/capital_total*100:.1f}%")
    print(f"  Maior Drawdown Individual: R$ {max_dd_total:,.2f}")
    print(f"  Saldo Final Total: R$ {capital_total + pnl_total:,.2f}")
    print()
    
    # Tabela comparativa
    print(f"  {'Estratégia':<35} {'Ativo':<18} {'Oper':>5} {'WR%':>6} {'PF':>5} {'PnL (R$)':>12} {'Ret%':>7} {'MaxDD (R$)':>12} {'DD%':>6}")
    print(f"  {'─'*35} {'─'*18} {'─'*5} {'─'*6} {'─'*5} {'─'*12} {'─'*7} {'─'*12} {'─'*6}")
    for label, data in strats_ok.items():
        print(f"  {label:<35} {data['ativo']:<18} {data['total_trades']:>5} {data['win_rate']:>5.1f}% {data['profit_factor']:>5.2f} {data['total_pnl_reais']:>12,.2f} {data['retorno_pct']:>6.1f}% {data['max_drawdown_reais']:>12,.2f} {data['max_drawdown_pct']:>5.1f}%")
    
    # PnL mensal consolidado
    print(f"\n  PnL MENSAL CONSOLIDADO (todas as estratégias somadas):")
    all_months = set()
    for data in strats_ok.values():
        all_months.update(data['monthly'].keys())
    
    labels_short = list(strats_ok.keys())
    header = f"  {'Mês':<10}"
    for lbl in labels_short:
        short = lbl.split('(')[1].replace(')', '') if '(' in lbl else lbl[-3:]
        code = lbl.split(' — ')[0]
        header += f" {code+' '+short:>14}"
    header += f" {'TOTAL':>14}"
    print(header)
    print(f"  {'─'*10}" + f" {'─'*14}" * (len(labels_short) + 1))
    
    for month in sorted(all_months):
        line = f"  {month:<10}"
        month_total = 0
        for label in labels_short:
            data = strats_ok[label]
            m_pnl = data['monthly'].get(month, {}).get('pnl_reais', 0)
            month_total += m_pnl
            line += f" {m_pnl:>14,.2f}"
        line += f" {month_total:>14,.2f}"
        print(line)
    
    # Totais
    line_total = f"  {'TOTAL':<10}"
    grand_total = 0
    for label in labels_short:
        data = strats_ok[label]
        line_total += f" {data['total_pnl_reais']:>14,.2f}"
        grand_total += data['total_pnl_reais']
    line_total += f" {grand_total:>14,.2f}"
    print(f"  {'─'*10}" + f" {'─'*14}" * (len(labels_short) + 1))
    print(line_total)
    
    # Salvar JSON completo
    output = {
        "metadata": {
            "data_geracao": datetime.now().strftime('%d/%m/%Y %H:%M'),
            "capital_por_estrategia": CAPITAL,
            "contratos_mini": LOTES,
            "valor_ponto_win": 0.20 * LOTES,
            "valor_ponto_wdo": 10.0 * LOTES,
            "periodo": "6 Meses Representativos (Mai/2024, Ago/2024, Out/2024, Dez/2024, Fev/2025, Jul/2025)",
            "metodologia": "Stop Adaptativo v2 + Trailing Breakeven",
        },
        "resultados": all_results,
        "trades_individuais": all_trades_export,
    }
    
    output_path = "simulacao_definitiva_10minis_resultados.json"
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2, default=str, ensure_ascii=False)
    
    print(f"\n  Dados completos salvos em: {output_path}")
    print(f"\n{'═' * 100}")
    print(f"  FIM DA SIMULAÇÃO DEFINITIVA")
    print(f"{'═' * 100}")
