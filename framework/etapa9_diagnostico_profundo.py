"""
Etapa 9 — Diagnóstico Profundo: Por que o sistema gera R$ 53k quando deveria gerar R$ 600k+?
==============================================================================================

Análise completa de TODAS as instâncias para identificar:
1. Quantos trades cada instância gera (frequência)
2. Qual o RR real vs RR teórico (gap de execução)
3. Onde o valor está sendo destruído
4. Qual o potencial teórico se cada instância operasse no nível dos mestres
5. Gargalos do Portfolio Manager (trades vetados por exposição)
"""

import sys
import json
import numpy as np
import pandas as pd
from datetime import date, timedelta
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from strategies.cerebro_factory import create_cerebro_instances
from engines.dual_asset_runner import DualAssetRunner

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)


def run_diagnostic():
    """Diagnóstico profundo do sistema."""
    print("=" * 80)
    print("DIAGNÓSTICO PROFUNDO — POR QUE R$ 53k E NÃO R$ 600k?")
    print("=" * 80)
    print()
    
    # --- Carregar dados ---
    print("[1/5] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    df_win = df_win.sort_values(['date', 'bar_number']).reset_index(drop=True)
    df_wdo = df_wdo.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    tmp_win = '/tmp/win_diag.parquet'
    tmp_wdo = '/tmp/wdo_diag.parquet'
    df_win.to_parquet(tmp_win)
    df_wdo.to_parquet(tmp_wdo)
    
    # Contar dias úteis
    dates_win = pd.to_datetime(df_win['date']).dt.date.unique()
    total_days = len(dates_win)
    print(f"  WIN: {len(df_win)} barras, {total_days} dias úteis")
    print(f"  WDO: {len(df_wdo)} barras")
    
    # --- Rodar backtest SEM NENHUM FILTRO (nem PM, nem Matriz) ---
    print("\n[2/5] Rodando backtest SEM NENHUM FILTRO (capacidade bruta)...")
    
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if 'WIN' in s.instance_id]
    strategies_wdo = [s for s in instances if 'WDO' in s.instance_id]
    
    runner_config = {
        'parquet_win': tmp_win,
        'parquet_wdo': tmp_wdo,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 99,  # Sem limite
            'max_positions_wdo': 99,
            'max_total_positions': 99,
            'enable_precedence_rules': False,
            'enable_correlation_reduction': False,
            'enable_regime_gate': False,
        },
    }
    
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    trades_raw = result.get('trades', [])
    
    print(f"  Trades brutos (sem filtro): {len(trades_raw)}")
    
    # --- Rodar backtest COM PM normal (sem Matriz) ---
    print("\n[3/5] Rodando backtest COM PM normal (sem Matriz)...")
    
    instances2 = create_cerebro_instances()
    strategies_win2 = [s for s in instances2 if 'WIN' in s.instance_id]
    strategies_wdo2 = [s for s in instances2 if 'WDO' in s.instance_id]
    
    runner_config2 = {
        'parquet_win': tmp_win,
        'parquet_wdo': tmp_wdo,
        'strategies_win': strategies_win2,
        'strategies_wdo': strategies_wdo2,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_precedence_rules': True,
            'enable_correlation_reduction': True,
            'enable_regime_gate': False,
        },
    }
    
    runner2 = DualAssetRunner(runner_config2)
    result2 = runner2.run()
    trades_pm = result2.get('trades', [])
    
    print(f"  Trades com PM: {len(trades_pm)}")
    print(f"  Trades VETADOS pelo PM (exposição/precedência): {len(trades_raw) - len(trades_pm)}")
    
    # --- Análise por Instância ---
    print("\n\n[4/5] ANÁLISE POR INSTÂNCIA")
    print("=" * 80)
    
    # Agrupar trades brutos por instância
    by_inst_raw = defaultdict(list)
    for t in trades_raw:
        by_inst_raw[t.instance_id].append(t)
    
    by_inst_pm = defaultdict(list)
    for t in trades_pm:
        by_inst_pm[t.instance_id].append(t)
    
    print(f"\n{'ID':<38} {'Trades':>6} {'PnL Bruto':>12} {'WR':>6} {'Avg W':>8} {'Avg L':>8} {'RR':>5} {'PF':>5} {'$/dia':>8}")
    print("-" * 105)
    
    total_pnl_raw = 0
    total_trades_raw = 0
    inst_data = []
    
    for inst_id in sorted(by_inst_raw.keys()):
        trades_i = by_inst_raw[inst_id]
        n = len(trades_i)
        pnl = sum(t.net_pnl for t in trades_i)
        winners = [t for t in trades_i if t.net_pnl > 0]
        losers = [t for t in trades_i if t.net_pnl <= 0]
        wr = len(winners) / n if n > 0 else 0
        avg_win = np.mean([t.net_pnl for t in winners]) if winners else 0
        avg_loss = abs(np.mean([t.net_pnl for t in losers])) if losers else 1
        rr = avg_win / avg_loss if avg_loss > 0 else 0
        gross_w = sum(t.net_pnl for t in winners)
        gross_l = abs(sum(t.net_pnl for t in losers))
        pf = gross_w / gross_l if gross_l > 0 else 99
        pnl_per_day = pnl / total_days
        
        total_pnl_raw += pnl
        total_trades_raw += n
        
        ind = '🟢' if pnl > 5000 else ('🟡' if pnl > -1000 else '🔴')
        print(f"{ind} {inst_id:<35} {n:>6} {pnl:>12,.0f} {wr*100:>5.1f}% {avg_win:>8,.0f} {avg_loss:>8,.0f} {rr:>5.2f} {pf:>5.2f} {pnl_per_day:>8,.0f}")
        
        inst_data.append({
            'id': inst_id,
            'trades': n,
            'pnl': pnl,
            'wr': wr,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'rr': rr,
            'pf': pf,
            'pnl_per_day': pnl_per_day,
            'trades_per_day': n / total_days,
        })
    
    print(f"\n{'TOTAL':<38} {total_trades_raw:>6} {total_pnl_raw:>12,.0f}")
    print(f"{'Trades/dia':<38} {total_trades_raw/total_days:>6.1f}")
    print(f"{'PnL/dia':<38} {'':>6} {total_pnl_raw/total_days:>12,.0f}")
    
    # --- Análise de Gargalos ---
    print("\n\n[5/5] ANÁLISE DE GARGALOS")
    print("=" * 80)
    
    # 1. Frequência de trades
    print("\n--- GARGALO 1: FREQUÊNCIA DE TRADES ---")
    for d in sorted(inst_data, key=lambda x: x['trades_per_day'], reverse=True)[:10]:
        print(f"  {d['id']:<35} {d['trades_per_day']:.2f} trades/dia")
    
    # 2. Instâncias que DESTROEM valor (PnL negativo)
    print("\n--- GARGALO 2: INSTÂNCIAS QUE DESTROEM VALOR ---")
    destroyers = [d for d in inst_data if d['pnl'] < 0]
    total_destroyed = sum(d['pnl'] for d in destroyers)
    for d in sorted(destroyers, key=lambda x: x['pnl']):
        print(f"  🔴 {d['id']:<35} PnL: R$ {d['pnl']:>10,.0f} | WR: {d['wr']*100:.1f}% | RR: {d['rr']:.2f}")
    print(f"\n  TOTAL DESTRUÍDO: R$ {total_destroyed:,.0f}")
    
    # 3. Instâncias que GERAM valor
    print("\n--- GARGALO 3: INSTÂNCIAS QUE GERAM VALOR ---")
    creators = [d for d in inst_data if d['pnl'] > 0]
    total_created = sum(d['pnl'] for d in creators)
    for d in sorted(creators, key=lambda x: x['pnl'], reverse=True):
        print(f"  🟢 {d['id']:<35} PnL: R$ {d['pnl']:>10,.0f} | WR: {d['wr']*100:.1f}% | RR: {d['rr']:.2f}")
    print(f"\n  TOTAL GERADO: R$ {total_created:,.0f}")
    
    # 4. Gap entre bruto e PM
    print("\n--- GARGALO 4: IMPACTO DO PORTFOLIO MANAGER ---")
    pnl_pm = sum(t.net_pnl for t in trades_pm)
    print(f"  PnL Bruto (sem filtro): R$ {total_pnl_raw:,.0f}")
    print(f"  PnL com PM:             R$ {pnl_pm:,.0f}")
    print(f"  Diferença:              R$ {pnl_pm - total_pnl_raw:,.0f}")
    print(f"  Trades vetados pelo PM: {len(trades_raw) - len(trades_pm)}")
    
    # 5. Análise de RR: O que aconteceria se o RR fosse 2:1?
    print("\n--- GARGALO 5: POTENCIAL COM RR 2:1 (MÍNIMO DO BROOKS) ---")
    for d in inst_data:
        # Se mantivesse o WR atual mas com RR de 2:1
        theoretical_pnl_per_trade = d['wr'] * (d['avg_loss'] * 2) - (1 - d['wr']) * d['avg_loss']
        theoretical_total = theoretical_pnl_per_trade * d['trades']
        print(f"  {d['id']:<35} Atual: R$ {d['pnl']:>8,.0f} | Com RR 2:1: R$ {theoretical_total:>8,.0f}")
    
    # 6. Potencial teórico total
    print("\n\n--- POTENCIAL TEÓRICO ---")
    # Se todas as instâncias tivessem PF >= 1.5 (WR 40% + RR 2.25:1)
    # Cada trade com avg_loss de R$ 500 (WIN 10 minis) ou R$ 300 (WDO 10 minis)
    # PnL por trade = 0.40 * 1125 - 0.60 * 500 = 450 - 300 = R$ 150/trade
    # Com 7 trades/dia: R$ 1.050/dia = R$ 23.100/mês = R$ 415.800/18 meses
    
    total_trades_per_day = total_trades_raw / total_days
    print(f"  Trades/dia atuais (bruto): {total_trades_per_day:.1f}")
    print(f"  Dias úteis no período: {total_days}")
    
    # Cenário conservador: PF 1.5
    avg_loss_win = 500  # 10 minis * 250 pts stop = R$ 500
    avg_loss_wdo = 300  # 10 minis * 3 pts stop = R$ 300
    
    # Se cada trade tiver expectativa de R$ 150 (PF 1.5 com avg_loss R$ 500)
    scenarios = [
        (1.5, 0.35, 2.14),  # PF 1.5: WR 35% + RR 2.14
        (2.0, 0.40, 2.25),  # PF 2.0: WR 40% + RR 2.25
        (2.5, 0.45, 2.27),  # PF 2.5: WR 45% + RR 2.27
    ]
    
    print(f"\n  {'Cenário':<20} {'PF':>5} {'WR':>6} {'RR':>5} {'$/trade':>9} {'$/dia':>9} {'18 meses':>12}")
    print(f"  {'-'*20} {'-'*5} {'-'*6} {'-'*5} {'-'*9} {'-'*9} {'-'*12}")
    
    for pf, wr, rr in scenarios:
        avg_loss = 400  # Média entre WIN e WDO
        exp_per_trade = wr * (avg_loss * rr) - (1 - wr) * avg_loss
        daily_pnl = exp_per_trade * total_trades_per_day
        total_18m = daily_pnl * total_days
        print(f"  {'PF ' + str(pf):<20} {pf:>5.1f} {wr*100:>5.0f}% {rr:>5.2f} {exp_per_trade:>9,.0f} {daily_pnl:>9,.0f} {total_18m:>12,.0f}")
    
    # 7. Análise de saídas (onde o dinheiro está sendo deixado na mesa)
    print("\n\n--- GARGALO 6: ANÁLISE DE SAÍDAS (Exit Reasons) ---")
    exit_reasons = defaultdict(lambda: {'count': 0, 'pnl': 0})
    for t in trades_raw:
        reason = t.exit_reason.value if hasattr(t.exit_reason, 'value') else str(t.exit_reason)
        exit_reasons[reason]['count'] += 1
        exit_reasons[reason]['pnl'] += t.net_pnl
    
    for reason, data in sorted(exit_reasons.items(), key=lambda x: x[1]['count'], reverse=True):
        avg_pnl = data['pnl'] / data['count'] if data['count'] > 0 else 0
        print(f"  {reason:<25} Count: {data['count']:>5} | PnL: R$ {data['pnl']:>10,.0f} | Avg: R$ {avg_pnl:>8,.0f}")
    
    # 8. Análise de duração dos trades
    print("\n\n--- GARGALO 7: DURAÇÃO DOS TRADES (barras) ---")
    durations = defaultdict(list)
    for t in trades_raw:
        if hasattr(t, 'bars_held') and t.bars_held:
            durations[t.instance_id].append(t.bars_held)
        elif hasattr(t, 'entry_time') and hasattr(t, 'exit_time'):
            # Calcular duração em minutos
            try:
                delta = (t.exit_time - t.entry_time).total_seconds() / 60
                durations[t.instance_id].append(delta / 5)  # Converter para barras M5
            except:
                pass
    
    if durations:
        print(f"  {'ID':<35} {'Avg Barras':>10} {'Med Barras':>10} {'Max Barras':>10}")
        for inst_id in sorted(durations.keys()):
            d = durations[inst_id]
            print(f"  {inst_id:<35} {np.mean(d):>10.1f} {np.median(d):>10.1f} {max(d):>10.0f}")
    
    # Salvar resultado
    output = {
        'total_days': total_days,
        'trades_raw': len(trades_raw),
        'trades_pm': len(trades_pm),
        'pnl_raw': total_pnl_raw,
        'pnl_pm': pnl_pm,
        'trades_per_day': total_trades_per_day,
        'instances': inst_data,
    }
    
    with open('/home/ubuntu/projeto_trading/etapa9_diagnostico_profundo.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\n\nResultados salvos em: etapa9_diagnostico_profundo.json")
    print("\n" + "=" * 80)
    print("DIAGNÓSTICO CONCLUÍDO")
    print("=" * 80)


if __name__ == '__main__':
    run_diagnostic()
