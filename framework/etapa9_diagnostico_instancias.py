"""
Etapa 9 — Diagnóstico Individual de Cada Instância
====================================================
Para cada SM/instância, analisar:
1. PnL total e por estado Brooks
2. Win Rate geral e por estado
3. Avg Win vs Avg Loss (RR real)
4. Distribuição de como os trades terminam (stop, alvo, tempo)
5. Duração média dos trades (barras)
6. Comparação WIN vs WDO dentro da mesma família

OBJETIVO: Separar problemas de CONTEXTO vs problemas de LÓGICA INTERNA.
Se uma instância perde em TODOS os estados → problema interno.
Se perde apenas em estados específicos → problema de contexto (Matriz resolve).
"""

import sys
import json
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from strategies.cerebro_factory import create_cerebro_instances
from engines.dual_asset_runner import DualAssetRunner
from etapa9_brooks_v4_fiel import classify_brooks_v4, compute_ema

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)

STATES_ORDER = ['SPIKE', 'TTR', 'TIGHT_CHANNEL', 'PULLBACK', 'BROAD_CHANNEL', 'BROAD_TR', 'TRANSICAO']


def main():
    print("=" * 80)
    print("DIAGNÓSTICO INDIVIDUAL DE INSTÂNCIAS")
    print("=" * 80)
    
    # --- Carregar dados ---
    print("\n[1/5] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    df_win = df_win.sort_values(['date', 'bar_number']).reset_index(drop=True)
    df_wdo = df_wdo.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    # --- Calcular EMA20 e ATR14 ---
    print("[2/5] Calculando indicadores...")
    lookups = {}
    
    for df, asset in [(df_win, 'WIN'), (df_wdo, 'WDO')]:
        closes = df['close'].values
        highs = df['high'].values
        lows = df['low'].values
        opens = df['open'].values
        
        ema20 = compute_ema(closes, 20)
        prev_close = np.roll(closes, 1); prev_close[0] = closes[0]
        tr = np.maximum(highs - lows, np.maximum(np.abs(highs - prev_close), np.abs(lows - prev_close)))
        atr14 = np.zeros(len(tr))
        atr14[0] = tr[0]
        k_atr = 2.0 / 15
        for i in range(1, len(tr)):
            atr14[i] = tr[i] * k_atr + atr14[i-1] * (1 - k_atr)
        
        # Classificar todas as barras
        lookup = {}
        dates_col = df['date'].values
        times_col = df['time_start'].values
        
        for i in range(len(df)):
            state = classify_brooks_v4(highs, lows, opens, closes, ema20, atr14, i, asset)
            d = str(dates_col[i])[:10]
            t = str(times_col[i])
            if len(t) > 8:
                t = t[11:19] if 'T' in t or ' ' in t else t[:8]
            lookup[(d, t)] = state
        
        lookups[asset] = lookup
    
    # --- Rodar backtest ---
    print("[3/5] Rodando backtest...")
    
    tmp_win = '/tmp/win_diag.parquet'
    tmp_wdo = '/tmp/wdo_diag.parquet'
    df_win.to_parquet(tmp_win)
    df_wdo.to_parquet(tmp_wdo)
    
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if 'WIN' in s.instance_id]
    strategies_wdo = [s for s in instances if 'WDO' in s.instance_id]
    
    runner_config = {
        'parquet_win': tmp_win,
        'parquet_wdo': tmp_wdo,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_precedence_rules': True,
            'enable_correlation_reduction': True,
            'regime_gate_min_confidence': 0.99,
        },
    }
    
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    trades = result.get('trades', [])
    print(f"  Trades obtidos: {len(trades)}")
    
    # --- Classificar cada trade e extrair dados detalhados ---
    print("[4/5] Analisando trades detalhadamente...")
    
    trade_details = []
    
    for trade in trades:
        instance_id = trade.instance_id
        asset = 'WIN' if 'WIN' in instance_id else 'WDO'
        lookup = lookups[asset]
        
        entry_time = trade.entry_time
        if hasattr(entry_time, 'strftime'):
            date_str = entry_time.strftime('%Y-%m-%d')
            time_str = entry_time.strftime('%H:%M:%S')
        else:
            date_str = str(entry_time)[:10]
            time_str = str(entry_time)[11:19] if len(str(entry_time)) > 10 else '09:00:00'
        
        # Match estado
        state = lookup.get((date_str, time_str))
        if state is None:
            try:
                parts = time_str.split(':')
                h, m = int(parts[0]), int(parts[1])
                m_rounded = (m // 5) * 5
                state = lookup.get((date_str, f"{h:02d}:{m_rounded:02d}:00"))
            except:
                pass
        if state is None:
            state = 'TRANSICAO'
        
        # Extrair detalhes do trade
        sm_parts = instance_id.split('_')
        sm_family = sm_parts[0]
        
        # Calcular RR real
        net_pnl = trade.net_pnl
        gross_pnl = trade.gross_pnl
        
        # Duração em barras (se disponível)
        duration_bars = 0
        if hasattr(trade, 'exit_time') and hasattr(trade, 'entry_time'):
            try:
                if hasattr(trade.exit_time, 'timestamp') and hasattr(trade.entry_time, 'timestamp'):
                    duration_secs = (trade.exit_time - trade.entry_time).total_seconds()
                    duration_bars = max(1, int(duration_secs / 300))  # 5 min bars
            except:
                pass
        
        # Tipo de saída (se disponível)
        exit_type = 'unknown'
        if hasattr(trade, 'exit_reason'):
            exit_type = str(trade.exit_reason)
        elif hasattr(trade, 'exit_type'):
            exit_type = str(trade.exit_type)
        
        # MAE e MFE (se disponível)
        mae = getattr(trade, 'mae', None)
        mfe = getattr(trade, 'mfe', None)
        
        trade_details.append({
            'instance_id': instance_id,
            'sm_family': sm_family,
            'asset': asset,
            'entry_date': date_str,
            'entry_time': time_str,
            'direction': trade.direction if hasattr(trade, 'direction') else 'unknown',
            'net_pnl': net_pnl,
            'gross_pnl': gross_pnl,
            'brooks_state': state,
            'duration_bars': duration_bars,
            'exit_type': exit_type,
            'mae': mae,
            'mfe': mfe,
            'is_winner': net_pnl > 0,
        })
    
    df_trades = pd.DataFrame(trade_details)
    
    # --- DIAGNÓSTICO POR INSTÂNCIA ---
    print("\n[5/5] Gerando diagnóstico por instância...")
    print("\n" + "=" * 80)
    
    diagnostics = {}
    
    # Agrupar por instance_id (não por família)
    for instance_id in sorted(df_trades['instance_id'].unique()):
        inst_trades = df_trades[df_trades['instance_id'] == instance_id]
        n_trades = len(inst_trades)
        
        if n_trades < 5:
            continue
        
        sm_family = inst_trades.iloc[0]['sm_family']
        asset = inst_trades.iloc[0]['asset']
        
        # Métricas gerais
        total_pnl = inst_trades['net_pnl'].sum()
        winners = inst_trades[inst_trades['is_winner']]
        losers = inst_trades[~inst_trades['is_winner']]
        
        win_rate = len(winners) / n_trades
        avg_win = winners['net_pnl'].mean() if len(winners) > 0 else 0
        avg_loss = losers['net_pnl'].mean() if len(losers) > 0 else 0
        rr_real = abs(avg_win / avg_loss) if avg_loss != 0 else 99
        
        # Profit Factor
        gross_wins = winners['net_pnl'].sum() if len(winners) > 0 else 0
        gross_losses = abs(losers['net_pnl'].sum()) if len(losers) > 0 else 0.01
        pf = gross_wins / gross_losses if gross_losses > 0 else 99
        
        # Duração média
        avg_duration = inst_trades['duration_bars'].mean()
        
        # PnL por estado
        state_analysis = {}
        for state in STATES_ORDER:
            state_trades = inst_trades[inst_trades['brooks_state'] == state]
            if len(state_trades) == 0:
                continue
            
            s_pnl = state_trades['net_pnl'].sum()
            s_wr = state_trades['is_winner'].mean()
            s_count = len(state_trades)
            s_avg = state_trades['net_pnl'].mean()
            
            state_analysis[state] = {
                'count': s_count,
                'pnl': s_pnl,
                'win_rate': s_wr,
                'avg_pnl': s_avg,
            }
        
        # Diagnóstico: contexto vs interno
        states_positive = sum(1 for s in state_analysis.values() if s['pnl'] > 0 and s['count'] >= 5)
        states_negative = sum(1 for s in state_analysis.values() if s['pnl'] < 0 and s['count'] >= 5)
        states_with_data = sum(1 for s in state_analysis.values() if s['count'] >= 5)
        
        if states_with_data == 0:
            diagnosis = 'AMOSTRA_INSUFICIENTE'
        elif states_positive == 0 and total_pnl < 0:
            diagnosis = 'PROBLEMA_INTERNO (perde em todos os estados)'
        elif states_negative == 0 and total_pnl > 0:
            diagnosis = 'SAUDAVEL (ganha em todos os estados)'
        elif states_positive > 0 and states_negative > 0:
            diagnosis = 'PROBLEMA_CONTEXTO (ganha em alguns, perde em outros)'
        elif total_pnl > 0:
            diagnosis = 'SAUDAVEL_PARCIAL'
        else:
            diagnosis = 'INVESTIGAR'
        
        diagnostics[instance_id] = {
            'sm_family': sm_family,
            'asset': asset,
            'n_trades': n_trades,
            'total_pnl': total_pnl,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'rr_real': rr_real,
            'profit_factor': pf,
            'avg_duration_bars': avg_duration,
            'state_analysis': state_analysis,
            'diagnosis': diagnosis,
            'states_positive': states_positive,
            'states_negative': states_negative,
        }
    
    # --- IMPRIMIR RESULTADOS ---
    
    # Resumo por família SM
    print("\n" + "=" * 80)
    print("RESUMO POR FAMÍLIA SM")
    print("=" * 80)
    
    sm_families = sorted(set(d['sm_family'] for d in diagnostics.values()))
    
    for sm in sm_families:
        family_instances = {k: v for k, v in diagnostics.items() if v['sm_family'] == sm}
        family_pnl = sum(v['total_pnl'] for v in family_instances.values())
        family_trades = sum(v['n_trades'] for v in family_instances.values())
        
        print(f"\n{'─'*80}")
        print(f"  {sm} | Instâncias: {len(family_instances)} | Trades: {family_trades} | PnL: R$ {family_pnl:,.2f}")
        print(f"{'─'*80}")
        
        for inst_id, data in sorted(family_instances.items(), key=lambda x: x[1]['total_pnl']):
            emoji = '🔴' if data['total_pnl'] < -1000 else ('🟡' if data['total_pnl'] < 1000 else '🟢')
            print(f"\n  {inst_id}")
            print(f"    Trades: {data['n_trades']} | PnL: R$ {data['total_pnl']:,.2f} | WR: {data['win_rate']*100:.1f}%")
            print(f"    Avg Win: R$ {data['avg_win']:,.2f} | Avg Loss: R$ {data['avg_loss']:,.2f} | RR: {data['rr_real']:.2f}")
            print(f"    PF: {data['profit_factor']:.3f} | Duração média: {data['avg_duration_bars']:.1f} barras")
            print(f"    DIAGNÓSTICO: {data['diagnosis']}")
            
            # PnL por estado
            if data['state_analysis']:
                print(f"    {'Estado':<16} {'Trades':>6} {'PnL':>12} {'WR':>6} {'Avg PnL':>10}")
                for state in STATES_ORDER:
                    if state in data['state_analysis']:
                        sa = data['state_analysis'][state]
                        indicator = '+' if sa['pnl'] > 0 else '-'
                        print(f"    {state:<16} {sa['count']:>6} {sa['pnl']:>12,.2f} {sa['win_rate']*100:>5.1f}% {sa['avg_pnl']:>10,.2f} {indicator}")
    
    # --- TABELA DE DIAGNÓSTICO CONSOLIDADA ---
    print("\n\n" + "=" * 80)
    print("TABELA DE DIAGNÓSTICO CONSOLIDADA")
    print("=" * 80)
    
    print(f"\n{'Instância':<25} {'Trades':>6} {'PnL (R$)':>12} {'WR':>6} {'RR':>5} {'PF':>6} {'Diagnóstico':<40}")
    print(f"{'-'*25} {'-'*6} {'-'*12} {'-'*6} {'-'*5} {'-'*6} {'-'*40}")
    
    for inst_id in sorted(diagnostics.keys(), key=lambda x: diagnostics[x]['total_pnl']):
        d = diagnostics[inst_id]
        print(f"{inst_id:<25} {d['n_trades']:>6} {d['total_pnl']:>12,.2f} {d['win_rate']*100:>5.1f}% {d['rr_real']:>4.2f} {d['profit_factor']:>5.3f} {d['diagnosis']:<40}")
    
    # --- ANÁLISE: QUEM ESTÁ DESTRUINDO VALOR ---
    print("\n\n" + "=" * 80)
    print("INSTÂNCIAS QUE MAIS DESTROEM VALOR (Top 10 piores)")
    print("=" * 80)
    
    worst = sorted(diagnostics.items(), key=lambda x: x[1]['total_pnl'])[:10]
    for inst_id, data in worst:
        print(f"\n  {inst_id}: R$ {data['total_pnl']:,.2f}")
        print(f"    WR={data['win_rate']*100:.1f}% | RR={data['rr_real']:.2f} | PF={data['profit_factor']:.3f}")
        print(f"    Diagnóstico: {data['diagnosis']}")
        if data['state_analysis']:
            best_state = max(data['state_analysis'].items(), key=lambda x: x[1]['pnl']) if data['state_analysis'] else None
            worst_state = min(data['state_analysis'].items(), key=lambda x: x[1]['pnl']) if data['state_analysis'] else None
            if best_state:
                print(f"    Melhor estado: {best_state[0]} (R$ {best_state[1]['pnl']:,.2f}, WR {best_state[1]['win_rate']*100:.0f}%)")
            if worst_state:
                print(f"    Pior estado:   {worst_state[0]} (R$ {worst_state[1]['pnl']:,.2f}, WR {worst_state[1]['win_rate']*100:.0f}%)")
    
    # --- ANÁLISE: QUEM ESTÁ GERANDO VALOR ---
    print("\n\n" + "=" * 80)
    print("INSTÂNCIAS QUE MAIS GERAM VALOR (Top 10 melhores)")
    print("=" * 80)
    
    best = sorted(diagnostics.items(), key=lambda x: x[1]['total_pnl'], reverse=True)[:10]
    for inst_id, data in best:
        print(f"\n  {inst_id}: R$ {data['total_pnl']:,.2f}")
        print(f"    WR={data['win_rate']*100:.1f}% | RR={data['rr_real']:.2f} | PF={data['profit_factor']:.3f}")
        print(f"    Diagnóstico: {data['diagnosis']}")
    
    # --- SALVAR ---
    output = {
        'diagnostics': {},
        'summary': {
            'total_instances': len(diagnostics),
            'problema_interno': sum(1 for d in diagnostics.values() if 'INTERNO' in d['diagnosis']),
            'problema_contexto': sum(1 for d in diagnostics.values() if 'CONTEXTO' in d['diagnosis']),
            'saudavel': sum(1 for d in diagnostics.values() if 'SAUDAVEL' in d['diagnosis']),
            'investigar': sum(1 for d in diagnostics.values() if d['diagnosis'] in ['INVESTIGAR', 'AMOSTRA_INSUFICIENTE']),
        }
    }
    
    for inst_id, data in diagnostics.items():
        output['diagnostics'][inst_id] = {
            'sm_family': data['sm_family'],
            'asset': data['asset'],
            'n_trades': data['n_trades'],
            'total_pnl': data['total_pnl'],
            'win_rate': data['win_rate'],
            'avg_win': data['avg_win'],
            'avg_loss': data['avg_loss'],
            'rr_real': data['rr_real'],
            'profit_factor': data['profit_factor'],
            'diagnosis': data['diagnosis'],
            'state_analysis': data['state_analysis'],
        }
    
    with open('/home/ubuntu/projeto_trading/etapa9_diagnostico_instancias.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\n\nResultados salvos em: /home/ubuntu/projeto_trading/etapa9_diagnostico_instancias.json")
    
    # Resumo final
    print("\n" + "=" * 80)
    print("RESUMO DO DIAGNÓSTICO")
    print("=" * 80)
    print(f"  Total de instâncias analisadas: {len(diagnostics)}")
    print(f"  PROBLEMA INTERNO (perde em todos os estados): {output['summary']['problema_interno']}")
    print(f"  PROBLEMA DE CONTEXTO (ganha em alguns, perde em outros): {output['summary']['problema_contexto']}")
    print(f"  SAUDÁVEL: {output['summary']['saudavel']}")
    print(f"  INVESTIGAR/AMOSTRA INSUF: {output['summary']['investigar']}")
    print("=" * 80)


if __name__ == '__main__':
    main()
