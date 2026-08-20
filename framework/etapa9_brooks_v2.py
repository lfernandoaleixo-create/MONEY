"""
Etapa 9 — Classificador de 6 Estados do Brooks V2 (Scoring Ponderado)
=======================================================================
VERSÃO 2: Usa scoring ponderado em vez de critérios binários.

LÓGICA DO AL BROOKS:
O Brooks não usa cortes binários. Ele avalia o "peso da evidência" —
múltiplos sinais apontando para o mesmo estado. Vamos replicar isso.

CALIBRAÇÃO:
Baseada na análise estatística de 80.960 janelas de 20 barras nos 18 meses.
Os percentis reais dos dados são:
- amplitude_atr: P25=3.62, P50=4.60, P75=5.41
- overlap_pct: P25=0.79, P50=0.84, P75=0.89
- distance_ema_atr: P25=0.36, P50=0.77, P75=1.35
- abs_slope: P25=0.68, P50=1.50, P75=2.62
- dominance: P25=0.55, P50=0.65, P75=0.70
- trend_bars_consecutive: P50=0, P75=1, P90=1, P95=2
- pullback_depth: P25=0.41, P50=0.67, P75=0.85
- ema_cross_rate: P25=0.05, P50=0.16, P75=0.26

INSIGHT CHAVE DA CALIBRAÇÃO:
- trend_bars_consecutive é quase sempre 0 ou 1 (P95 = 2!)
  → Isso significa que 2+ barras de tendência consecutivas já é RARO
  → O critério anterior de "3+ barras" era impossível de atingir
- overlap_pct é naturalmente alto (P50 = 0.84)
  → O mercado brasileiro de 5min tem overlap alto por natureza
  → Precisamos de thresholds mais altos para TIGHT_TR
- abs_slope varia muito (P50 = 1.50, P90 = 3.81)
  → O slope é o melhor discriminador entre tendência e lateralização
"""

import sys
import json
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict
from typing import List, Dict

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

WINDOW_SIZE = 20


# ============================================================
# CLASSIFICADOR V2: SCORING PONDERADO
# ============================================================

def classify_brooks_v2(bars_window: List[dict], atr: float, ema20: float) -> str:
    """
    Classificador de 6 estados usando scoring ponderado.
    
    Cada estado recebe um score baseado em múltiplas evidências.
    O estado com maior score vence.
    
    Scores são normalizados entre 0 e 1 para cada evidência,
    depois ponderados pela importância da evidência para aquele estado.
    """
    n = len(bars_window)
    if n < 10 or atr <= 0 or ema20 <= 0:
        return 'BROAD_CHANNEL'
    
    # === CALCULAR MÉTRICAS ===
    
    # Amplitude total (em ATRs)
    max_high = max(b['high'] for b in bars_window)
    min_low = min(b['low'] for b in bars_window)
    amplitude = max_high - min_low
    amplitude_atr = amplitude / atr
    
    # Overlap entre barras
    overlap_count = 0
    total_pairs = n - 1
    for i in range(1, n):
        prev = bars_window[i-1]
        curr = bars_window[i]
        overlap_high = min(prev['high'], curr['high'])
        overlap_low = max(prev['low'], curr['low'])
        overlap = max(0, overlap_high - overlap_low)
        prev_range = prev['high'] - prev['low']
        curr_range = curr['high'] - curr['low']
        min_range = min(prev_range, curr_range)
        if min_range > 0 and overlap / min_range >= 0.50:
            overlap_count += 1
    overlap_pct = overlap_count / total_pairs if total_pairs > 0 else 0
    
    # Distância à EMA20
    last_close = bars_window[-1]['close']
    distance_ema_atr = abs(last_close - ema20) / atr
    
    # Slope
    closes = [b['close'] for b in bars_window]
    avg_recent = np.mean(closes[-5:])
    avg_old = np.mean(closes[:5])
    slope = (avg_recent - avg_old) / atr
    abs_slope = abs(slope)
    
    # Dominância
    bars_above = sum(1 for b in bars_window if b['close'] > ema20)
    dominance = max(bars_above, n - bars_above) / n
    
    # Barras de tendência consecutivas
    trend_bars = 0
    last_dir = 0
    for b in reversed(bars_window):
        body = abs(b['close'] - b['open'])
        bar_range = b['high'] - b['low']
        if bar_range > 0 and body / bar_range >= 0.55:
            direction = 1 if b['close'] > b['open'] else -1
            if last_dir == 0:
                last_dir = direction
                trend_bars = 1
            elif direction == last_dir:
                trend_bars += 1
            else:
                break
        else:
            break
    
    # Pullback depth
    if amplitude > 0:
        if bars_above >= (n - bars_above):
            pullback_depth = (max_high - last_close) / amplitude
        else:
            pullback_depth = (last_close - min_low) / amplitude
    else:
        pullback_depth = 0.5
    
    # EMA cross rate
    ema_crosses = 0
    for i in range(1, n):
        prev_side = 1 if bars_window[i-1]['close'] > ema20 else -1
        curr_side = 1 if bars_window[i]['close'] > ema20 else -1
        if prev_side != curr_side:
            ema_crosses += 1
    ema_cross_rate = ema_crosses / (n - 1) if n > 1 else 0
    
    # Trend bar percentage
    trend_bar_pct = sum(1 for b in bars_window 
                        if (b['high'] - b['low']) > 0 and 
                        abs(b['close'] - b['open']) / (b['high'] - b['low']) >= 0.60) / n
    
    # Maior barra (em ATRs) e se é a última
    bar_ranges = [b['high'] - b['low'] for b in bars_window]
    max_bar_atr = max(bar_ranges) / atr
    last_bar_range = bars_window[-1]['high'] - bars_window[-1]['low']
    is_last_bar_largest = (last_bar_range >= max(bar_ranges) * 0.85)
    last_bar_atr = last_bar_range / atr
    
    # === SCORING POR ESTADO ===
    scores = {}
    
    # --- SPIKE ---
    # Evidências: slope forte, preço longe da EMA, barras de tendência, trend bar %
    spike_score = 0
    spike_score += min(1.0, abs_slope / 4.0) * 0.30        # Slope forte (normalizado por P90=3.8)
    spike_score += min(1.0, distance_ema_atr / 2.0) * 0.25  # Preço longe da EMA (P90=1.96)
    spike_score += min(1.0, trend_bars / 2.0) * 0.20        # Barras de tendência (P95=2)
    spike_score += min(1.0, trend_bar_pct / 0.50) * 0.15    # % barras de tendência (P95=0.50)
    spike_score += (1.0 - overlap_pct) * 0.10               # Overlap baixo = tendência
    scores['SPIKE'] = spike_score
    
    # --- SMALL_PULLBACK ---
    # Evidências: dominância alta, slope forte, preço PERTO da EMA, pullback raso
    sp_score = 0
    sp_score += min(1.0, (dominance - 0.50) / 0.30) * 0.25  # Dominância (0.50→0 a 0.80→1)
    sp_score += min(1.0, abs_slope / 3.0) * 0.25            # Slope forte
    sp_score += max(0, 1.0 - distance_ema_atr / 1.5) * 0.25 # Perto da EMA (quanto mais perto, melhor)
    sp_score += max(0, 1.0 - pullback_depth / 0.50) * 0.25  # Pullback raso (quanto mais raso, melhor)
    scores['SMALL_PULLBACK'] = sp_score
    
    # --- BROAD_CHANNEL ---
    # Evidências: dominância moderada, slope moderado, pullbacks profundos
    bc_score = 0
    bc_score += min(1.0, (dominance - 0.50) / 0.25) * 0.20  # Dominância moderada
    bc_score += min(1.0, abs_slope / 2.5) * 0.20            # Slope moderado
    bc_score += min(1.0, pullback_depth / 0.80) * 0.20      # Pullbacks profundos
    bc_score += min(1.0, amplitude_atr / 5.0) * 0.20        # Amplitude moderada
    bc_score += max(0, 1.0 - ema_cross_rate / 0.30) * 0.20  # Poucos cruzamentos da EMA
    scores['BROAD_CHANNEL'] = bc_score
    
    # --- TIGHT_TR ---
    # Evidências: overlap alto, amplitude baixa, slope flat, muitos cruzamentos EMA, dojis
    ttr_score = 0
    ttr_score += min(1.0, (overlap_pct - 0.70) / 0.25) * 0.25  # Overlap alto (0.70→0 a 0.95→1)
    ttr_score += max(0, 1.0 - amplitude_atr / 4.0) * 0.20      # Amplitude baixa
    ttr_score += max(0, 1.0 - abs_slope / 1.5) * 0.25          # Slope flat
    ttr_score += min(1.0, ema_cross_rate / 0.30) * 0.15        # Muitos cruzamentos
    ttr_score += max(0, 1.0 - trend_bar_pct / 0.35) * 0.15    # Poucas barras de tendência (dojis)
    scores['TIGHT_TR'] = ttr_score
    
    # --- BROAD_TR ---
    # Evidências: amplitude grande, slope flat, dominância baixa, pullback profundo
    btr_score = 0
    btr_score += min(1.0, amplitude_atr / 6.0) * 0.25       # Amplitude grande
    btr_score += max(0, 1.0 - abs_slope / 2.0) * 0.25       # Slope flat
    btr_score += max(0, 1.0 - (dominance - 0.50) / 0.20) * 0.25  # Dominância baixa
    btr_score += min(1.0, pullback_depth / 0.80) * 0.15     # Pullbacks profundos
    btr_score += min(1.0, ema_cross_rate / 0.25) * 0.10     # Cruzamentos moderados
    scores['BROAD_TR'] = btr_score
    
    # --- CLIMAX ---
    # Evidências: barra gigante no final, tendência prévia, preço esticado
    climax_score = 0
    if is_last_bar_largest:
        climax_score += min(1.0, last_bar_atr / 3.0) * 0.40  # Barra gigante
        climax_score += min(1.0, abs_slope / 3.0) * 0.20     # Tendência prévia
        climax_score += min(1.0, distance_ema_atr / 2.0) * 0.20  # Preço esticado
        climax_score += min(1.0, trend_bars / 2.0) * 0.20    # Barras de tendência antes
    scores['CLIMAX'] = climax_score
    
    # === DECISÃO: Estado com maior score ===
    # Mas com thresholds mínimos para evitar classificações fracas
    
    # Threshold mínimo: se nenhum score passa de 0.40, é BROAD_CHANNEL
    max_state = max(scores, key=scores.get)
    max_score = scores[max_state]
    
    # Regras de desempate e validação
    if max_score < 0.35:
        return 'BROAD_CHANNEL'
    
    # CLIMAX precisa de score alto (é raro e perigoso classificar errado)
    if max_state == 'CLIMAX' and max_score < 0.55:
        # Se não é clímax forte, ver o segundo melhor
        scores_sorted = sorted(scores.items(), key=lambda x: -x[1])
        return scores_sorted[1][0] if scores_sorted[1][1] >= 0.35 else 'BROAD_CHANNEL'
    
    # SPIKE precisa de score alto também
    if max_state == 'SPIKE' and max_score < 0.50:
        scores_sorted = sorted(scores.items(), key=lambda x: -x[1])
        return scores_sorted[1][0] if scores_sorted[1][1] >= 0.35 else 'BROAD_CHANNEL'
    
    return max_state


# ============================================================
# FUNÇÕES AUXILIARES (mesmas da V1)
# ============================================================

def get_sm_family(instance_id):
    parts = instance_id.split('_')
    return parts[0]


def build_bars_lookup(df, asset_name):
    """Constrói lookup de barras com indicadores pré-calculados."""
    print(f"  Construindo lookup para {asset_name}...")
    
    df = df.copy().sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    # Converter date
    if hasattr(df['date'].iloc[0], 'strftime'):
        df['_date_str'] = df['date'].apply(lambda x: x.strftime('%Y-%m-%d') if hasattr(x, 'strftime') else str(x))
    else:
        df['_date_str'] = df['date'].astype(str)
    
    # ATR14 e EMA20
    df['prev_close'] = df['close'].shift(1)
    df['tr'] = df.apply(lambda r: max(
        r['high'] - r['low'],
        abs(r['high'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low'],
        abs(r['low'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low']
    ), axis=1)
    df['atr_14'] = df['tr'].ewm(span=14, adjust=False).mean()
    df['ema_20'] = df['close'].ewm(span=20, adjust=False).mean()
    
    records = df.to_dict('records')
    
    bar_windows = {}
    for i in range(WINDOW_SIZE, len(records)):
        row = records[i]
        key = (row['_date_str'], row['time_start'])
        window = records[max(0, i - WINDOW_SIZE):i]
        bar_windows[key] = {
            'window': window,
            'atr_14': row['atr_14'],
            'ema_20': row['ema_20'],
        }
    
    print(f"    {len(bar_windows)} barras indexadas")
    return bar_windows


def classify_trade(trade, bar_windows_win, bar_windows_wdo):
    """Classifica um trade no estado Brooks V2."""
    instance_id = trade.instance_id
    asset = 'WIN' if 'WIN' in instance_id else 'WDO'
    
    entry_time = trade.entry_time
    if hasattr(entry_time, 'date'):
        t_date = entry_time.date()
        t_time_str = entry_time.strftime('%H:%M:%S')
    else:
        t_date = entry_time
        t_time_str = '09:00:00'
    
    date_str = t_date.strftime('%Y-%m-%d') if hasattr(t_date, 'strftime') else str(t_date)
    
    bar_windows = bar_windows_win if asset == 'WIN' else bar_windows_wdo
    
    key = (date_str, t_time_str)
    if key not in bar_windows:
        try:
            parts = t_time_str.split(':')
            h, m = int(parts[0]), int(parts[1])
            m_rounded = (m // 5) * 5
            t_time_rounded = f"{h:02d}:{m_rounded:02d}:00"
            key = (date_str, t_time_rounded)
        except:
            pass
    
    if key not in bar_windows:
        return 'BROAD_CHANNEL', {}
    
    data = bar_windows[key]
    window = data['window']
    atr = data['atr_14']
    ema20 = data['ema_20']
    
    state = classify_brooks_v2(window, atr, ema20)
    return state, {}


# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 70)
    print("ANÁLISE CRUZADA V2: SCORING PONDERADO (AL BROOKS)")
    print("=" * 70)
    print()
    
    # --- PASSO 1: Carregar dados e rodar backtest ---
    print("[1/5] Carregando dados e rodando backtest base...")
    
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    
    tmp_win = '/tmp/win_18m_v2.parquet'
    tmp_wdo = '/tmp/wdo_18m_v2.parquet'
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
    print(f"   Trades obtidos: {len(trades)}")
    
    # --- PASSO 2: Construir lookup ---
    print("\n[2/5] Construindo lookup de barras...")
    bar_windows_win = build_bars_lookup(df_win, 'WIN')
    bar_windows_wdo = build_bars_lookup(df_wdo, 'WDO')
    
    # --- PASSO 3: Classificar cada trade ---
    print("\n[3/5] Classificando trades com scoring ponderado...")
    
    trade_classifications = []
    state_counts = defaultdict(int)
    
    for trade in trades:
        state, _ = classify_trade(trade, bar_windows_win, bar_windows_wdo)
        state_counts[state] += 1
        
        trade_classifications.append({
            'instance_id': trade.instance_id,
            'sm_family': get_sm_family(trade.instance_id),
            'asset': 'WIN' if 'WIN' in trade.instance_id else 'WDO',
            'entry_date': str(trade.entry_time.date() if hasattr(trade.entry_time, 'date') else trade.entry_time),
            'entry_time': str(trade.entry_time),
            'net_pnl': trade.net_pnl,
            'gross_pnl': trade.gross_pnl,
            'brooks_state': state,
            'direction': trade.direction,
        })
    
    print(f"\n   Distribuição dos estados:")
    total_trades = len(trades)
    for state in ['SPIKE', 'SMALL_PULLBACK', 'BROAD_CHANNEL', 'TIGHT_TR', 'BROAD_TR', 'CLIMAX']:
        count = state_counts.get(state, 0)
        pct = count / total_trades * 100
        print(f"     {state:<18}: {count:>5} trades ({pct:.1f}%)")
    
    # --- PASSO 4: Análise cruzada ---
    print("\n[4/5] Análise cruzada SM × Estado...")
    
    df_trades = pd.DataFrame(trade_classifications)
    
    # PnL total por SM × Estado
    pivot_pnl = df_trades.pivot_table(
        values='net_pnl', index='sm_family', columns='brooks_state',
        aggfunc='sum', fill_value=0
    )
    
    # Contagem
    pivot_count = df_trades.pivot_table(
        values='net_pnl', index='sm_family', columns='brooks_state',
        aggfunc='count', fill_value=0
    )
    
    # PnL médio
    pivot_avg = df_trades.pivot_table(
        values='net_pnl', index='sm_family', columns='brooks_state',
        aggfunc='mean', fill_value=0
    )
    
    # Win rate por SM × Estado
    df_trades['is_winner'] = df_trades['net_pnl'] > 0
    pivot_wr = df_trades.pivot_table(
        values='is_winner', index='sm_family', columns='brooks_state',
        aggfunc='mean', fill_value=0
    )
    
    print("\n=== PnL TOTAL POR SM × ESTADO (R$) ===")
    print(pivot_pnl.round(0).to_string())
    
    print("\n=== TRADES POR SM × ESTADO ===")
    print(pivot_count.astype(int).to_string())
    
    print("\n=== PnL MÉDIO POR TRADE (R$) ===")
    print(pivot_avg.round(2).to_string())
    
    print("\n=== WIN RATE POR SM × ESTADO (%) ===")
    print((pivot_wr * 100).round(1).to_string())
    
    # --- PASSO 5: Matriz de Permissão e Simulação ---
    print("\n[5/5] Construindo Matriz de Permissão e simulando...")
    
    # Critério refinado: VETAR se:
    # (a) PnL médio negativo E win rate < 45% E >= 15 trades (evidência forte)
    # (b) PnL médio muito negativo (< -100) E >= 10 trades
    permission_matrix = {}
    
    for sm in pivot_avg.index:
        permission_matrix[sm] = {}
        for state in pivot_avg.columns:
            avg_pnl = pivot_avg.loc[sm, state]
            count = int(pivot_count.loc[sm, state]) if state in pivot_count.columns else 0
            wr = pivot_wr.loc[sm, state] if state in pivot_wr.columns else 0.5
            
            if count >= 15 and avg_pnl < 0 and wr < 0.45:
                permission_matrix[sm][state] = 'VETAR'
            elif count >= 10 and avg_pnl < -100:
                permission_matrix[sm][state] = 'VETAR'
            elif count < 8:
                permission_matrix[sm][state] = 'AMOSTRA_INSUF'
            else:
                permission_matrix[sm][state] = 'PERMITIR'
    
    # Imprimir matriz
    states_order = ['SPIKE', 'SMALL_PULLBACK', 'BROAD_CHANNEL', 'TIGHT_TR', 'BROAD_TR', 'CLIMAX']
    print("\n=== MATRIZ DE PERMISSÃO (V2) ===")
    header = f"{'SM':<6}" + "".join(f"{s:<16}" for s in states_order)
    print(header)
    print("-" * len(header))
    for sm in sorted(permission_matrix.keys()):
        row = f"{sm:<6}"
        for state in states_order:
            val = permission_matrix[sm].get(state, 'N/A')
            row += f"{val:<16}"
        print(row)
    
    # Simular resultado
    trades_permitidos = []
    trades_vetados = []
    
    for tc in trade_classifications:
        sm = tc['sm_family']
        state = tc['brooks_state']
        permission = permission_matrix.get(sm, {}).get(state, 'PERMITIR')
        
        if permission == 'VETAR':
            trades_vetados.append(tc)
        else:
            trades_permitidos.append(tc)
    
    pnl_baseline = sum(tc['net_pnl'] for tc in trade_classifications)
    pnl_com_matriz = sum(tc['net_pnl'] for tc in trades_permitidos)
    pnl_vetados = sum(tc['net_pnl'] for tc in trades_vetados)
    
    # Métricas
    winners_base = sum(tc['net_pnl'] for tc in trade_classifications if tc['net_pnl'] > 0)
    losers_base = abs(sum(tc['net_pnl'] for tc in trade_classifications if tc['net_pnl'] <= 0))
    pf_base = winners_base / losers_base if losers_base > 0 else 99
    
    winners_matriz = sum(tc['net_pnl'] for tc in trades_permitidos if tc['net_pnl'] > 0)
    losers_matriz = abs(sum(tc['net_pnl'] for tc in trades_permitidos if tc['net_pnl'] <= 0))
    pf_matriz = winners_matriz / losers_matriz if losers_matriz > 0 else 99
    
    wr_base = sum(1 for tc in trade_classifications if tc['net_pnl'] > 0) / len(trade_classifications)
    wr_matriz = sum(1 for tc in trades_permitidos if tc['net_pnl'] > 0) / len(trades_permitidos) if trades_permitidos else 0
    
    # Max DD
    equity = 0
    peak = 0
    max_dd = 0
    for tc in sorted(trades_permitidos, key=lambda x: x['entry_time']):
        equity += tc['net_pnl']
        if equity > peak:
            peak = equity
        dd = peak - equity
        if dd > max_dd:
            max_dd = dd
    
    # Meses
    monthly_pnl = defaultdict(float)
    for tc in trades_permitidos:
        month_key = tc['entry_date'][:7]
        monthly_pnl[month_key] += tc['net_pnl']
    
    months_positive = sum(1 for v in monthly_pnl.values() if v > 0)
    months_total = len(monthly_pnl)
    
    print("\n" + "=" * 70)
    print("RESULTADO DA SIMULAÇÃO V2")
    print("=" * 70)
    
    print(f"\n  {'Métrica':<30} {'Baseline':<18} {'Com Matriz Brooks':<18}")
    print(f"  {'-'*30} {'-'*18} {'-'*18}")
    print(f"  {'Trades':<30} {len(trade_classifications):<18} {len(trades_permitidos):<18}")
    print(f"  {'Trades Vetados':<30} {'—':<18} {len(trades_vetados):<18}")
    print(f"  {'PnL Total (R$)':<30} {pnl_baseline:>14,.2f}   {pnl_com_matriz:>14,.2f}")
    print(f"  {'PnL Vetados (R$)':<30} {'—':<18} {pnl_vetados:>14,.2f}")
    print(f"  {'Profit Factor':<30} {pf_base:>14.3f}   {pf_matriz:>14.3f}")
    print(f"  {'Win Rate':<30} {wr_base*100:>13.1f}%   {wr_matriz*100:>13.1f}%")
    print(f"  {'Max Drawdown (R$)':<30} {'—':<18} {max_dd:>14,.2f}")
    print(f"  {'Meses Positivos':<30} {'—':<18} {months_positive}/{months_total}")
    
    # PnL mensal detalhado
    print(f"\n  === PnL MENSAL COM MATRIZ ===")
    monthly_base = defaultdict(float)
    for tc in trade_classifications:
        monthly_base[tc['entry_date'][:7]] += tc['net_pnl']
    
    print(f"  {'Mês':<10} {'Baseline':>12} {'Com Matriz':>12} {'Delta':>12}")
    print(f"  {'-'*10} {'-'*12} {'-'*12} {'-'*12}")
    for month in sorted(monthly_pnl.keys()):
        base_val = monthly_base.get(month, 0)
        matriz_val = monthly_pnl.get(month, 0)
        delta = matriz_val - base_val
        print(f"  {month:<10} {base_val:>12,.2f} {matriz_val:>12,.2f} {delta:>12,.2f}")
    
    # --- SALVAR RESULTADOS ---
    results = {
        'versao': 'V2_SCORING_PONDERADO',
        'distribuicao_estados': dict(state_counts),
        'pnl_por_sm_estado': pivot_pnl.to_dict(),
        'trades_por_sm_estado': pivot_count.to_dict(),
        'avg_pnl_por_sm_estado': pivot_avg.to_dict(),
        'winrate_por_sm_estado': (pivot_wr * 100).to_dict(),
        'matriz_permissao': permission_matrix,
        'resultado_simulacao': {
            'trades_total': len(trade_classifications),
            'trades_permitidos': len(trades_permitidos),
            'trades_vetados': len(trades_vetados),
            'pnl_baseline': pnl_baseline,
            'pnl_com_matriz': pnl_com_matriz,
            'pnl_vetados': pnl_vetados,
            'pf_baseline': pf_base,
            'pf_com_matriz': pf_matriz,
            'wr_baseline': wr_base,
            'wr_com_matriz': wr_matriz,
            'max_dd_com_matriz': max_dd,
            'meses_positivos': months_positive,
            'meses_total': months_total,
        },
        'pnl_mensal_com_matriz': dict(monthly_pnl),
        'pnl_mensal_baseline': dict(monthly_base),
        'trades_classificados': trade_classifications,
    }
    
    output_path = '/home/ubuntu/projeto_trading/etapa9_brooks_v2_resultado.json'
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n  Resultados salvos em: {output_path}")
    print("\n" + "=" * 70)
    print("ANÁLISE V2 CONCLUÍDA")
    print("=" * 70)


if __name__ == '__main__':
    main()
