"""
Etapa 9 — Classificador de Estados V3 (Janelas Adaptativas + Sem Default)
===========================================================================
VERSÃO 3: Reconstruído do zero com base nas descobertas da análise WIN vs WDO.

MUDANÇAS FUNDAMENTAIS vs V2:
1. Janela PRIMÁRIA de 5 barras (25 min) — captura o estado ATUAL
2. Janela SECUNDÁRIA de 15 barras (75 min) — dá CONTEXTO
3. Thresholds SEPARADOS para WIN e WDO
4. 7 estados (sem "default bucket"):
   - SPIKE: Rompimento forte, barras de tendência consecutivas
   - TENDENCIA_FORTE: Slope forte, estrutura HH/HL ou LH/LL
   - PULLBACK: Tendência com retração temporária (oportunidade)
   - TIGHT_TR: Arame farpado, consolidação apertada (PERIGO)
   - CONSOLIDACAO: Lateralização moderada com alguma amplitude
   - BROAD_TR: Lateralização ampla com extremos definidos
   - TRANSICAO: Mudança de estado em curso (incerteza)

LÓGICA DO AL BROOKS APLICADA:
- O mercado ALTERNA entre estados a cada 5-10 min (confirmado pelos dados)
- A PRIMEIRA HORA é mais direcional (mais spikes, mais tendência)
- O MEIO DO DIA tende a consolidar
- O WDO é mais lateral que o WIN (overlap 3.6% maior, trend structure 8% menor)
- TRANSIÇÃO é um estado LEGÍTIMO (não é lixo)

THRESHOLDS CALIBRADOS:
Baseados nos percentis reais dos 18 meses:
- WIN: amplitude P20=2.32, P60=3.12 | overlap P40=0.78, P80=0.89 | slope P40=0.72, P80=1.76
- WDO: amplitude P20=2.32, P60=3.12 | overlap P40=0.78, P80=1.00 | slope P40=0.72, P80=1.76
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

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)

# Thresholds calibrados por ativo (baseados nos percentis reais)
THRESHOLDS = {
    'WIN': {
        # Para janela de 5 barras (valores são menores que janela de 10)
        'spike_slope': 2.0,          # Slope forte (> P80 da janela curta)
        'spike_consecutive': 2,       # 2+ barras consecutivas (P95 = 2)
        'spike_dir_strength': 0.6,    # Direcionalidade forte
        
        'trend_forte_slope': 1.2,     # Slope moderado-forte
        'trend_forte_structure': 0.55, # Estrutura HH/HL ou LH/LL
        'trend_forte_overlap_max': 0.80, # Overlap não pode ser muito alto
        
        'pullback_slope_ctx': 1.0,    # Contexto (15 barras) com slope
        'pullback_slope_local': 0.5,  # Local (5 barras) com slope baixo
        'pullback_depth_min': 0.3,    # Retração mínima
        
        'tight_tr_amplitude_max': 1.8, # Amplitude muito baixa (5 barras)
        'tight_tr_overlap_min': 0.75,  # Overlap alto
        'tight_tr_slope_max': 0.5,     # Slope flat
        
        'consolidacao_overlap_min': 0.60, # Overlap moderado
        'consolidacao_slope_max': 0.8,    # Slope baixo
        'consolidacao_structure_max': 0.45, # Sem estrutura de tendência
        
        'broad_tr_amplitude_min': 3.0,  # Amplitude grande (5 barras)
        'broad_tr_slope_max': 0.8,      # Slope baixo
        'broad_tr_dir_strength_max': 0.3, # Sem direção clara
    },
    'WDO': {
        # WDO é mais lateral: thresholds ajustados
        'spike_slope': 1.8,           # Menor que WIN (WDO tem menos slope)
        'spike_consecutive': 2,
        'spike_dir_strength': 0.6,
        
        'trend_forte_slope': 1.0,     # Menor que WIN
        'trend_forte_structure': 0.50, # Menor que WIN
        'trend_forte_overlap_max': 0.85, # Maior que WIN (WDO tem mais overlap)
        
        'pullback_slope_ctx': 0.8,
        'pullback_slope_local': 0.4,
        'pullback_depth_min': 0.3,
        
        'tight_tr_amplitude_max': 1.6, # Menor que WIN (WDO é mais apertado)
        'tight_tr_overlap_min': 0.75,
        'tight_tr_slope_max': 0.4,     # Menor que WIN
        
        'consolidacao_overlap_min': 0.60,
        'consolidacao_slope_max': 0.7,
        'consolidacao_structure_max': 0.42,
        
        'broad_tr_amplitude_min': 2.8, # Menor que WIN
        'broad_tr_slope_max': 0.7,
        'broad_tr_dir_strength_max': 0.3,
    }
}


def compute_metrics_fast(highs, lows, opens, closes, atr):
    """Calcula métricas para uma janela de barras (arrays numpy)."""
    n = len(highs)
    if n < 3 or atr <= 0:
        return None
    
    # Amplitude
    amplitude_atr = (highs.max() - lows.min()) / atr
    
    # Overlap
    overlap_count = 0
    for i in range(1, n):
        ov_high = min(highs[i-1], highs[i])
        ov_low = max(lows[i-1], lows[i])
        overlap = max(0, ov_high - ov_low)
        r1 = highs[i-1] - lows[i-1]
        r2 = highs[i] - lows[i]
        min_r = min(r1, r2)
        if min_r > 0 and overlap / min_r >= 0.50:
            overlap_count += 1
    overlap_pct = overlap_count / (n - 1)
    
    # Slope
    third = max(2, n // 3)
    avg_start = closes[:third].mean()
    avg_end = closes[-third:].mean()
    slope_atr = (avg_end - avg_start) / atr
    abs_slope = abs(slope_atr)
    slope_dir = 1 if slope_atr > 0 else -1
    
    # Barras de tendência
    ranges = highs - lows
    bodies = np.abs(closes - opens)
    valid_mask = ranges > 0
    trend_bar_mask = np.zeros(n, dtype=bool)
    trend_bar_mask[valid_mask] = (bodies[valid_mask] / ranges[valid_mask]) >= 0.55
    trend_bar_pct = trend_bar_mask.sum() / n
    
    # Direcionalidade
    bull_mask = (closes > opens) & trend_bar_mask
    bear_mask = (closes < opens) & trend_bar_mask
    bull_count = bull_mask.sum()
    bear_count = bear_mask.sum()
    total_trend = bull_count + bear_count
    dir_strength = abs(bull_count - bear_count) / max(1, total_trend)
    
    # Consecutividade no final
    consecutive = 0
    last_dir = 0
    for i in range(n-1, -1, -1):
        if ranges[i] > 0 and bodies[i] / ranges[i] >= 0.55:
            d = 1 if closes[i] > opens[i] else -1
            if last_dir == 0:
                last_dir = d
                consecutive = 1
            elif d == last_dir:
                consecutive += 1
            else:
                break
        else:
            break
    
    # Estrutura de tendência (HH/HL ou LH/LL)
    hh = sum(1 for i in range(1, n) if highs[i] > highs[i-1])
    hl = sum(1 for i in range(1, n) if lows[i] > lows[i-1])
    ll = sum(1 for i in range(1, n) if lows[i] < lows[i-1])
    lh = sum(1 for i in range(1, n) if highs[i] < highs[i-1])
    
    trend_structure = max(
        (hh + hl) / (2 * (n-1)),
        (ll + lh) / (2 * (n-1))
    )
    
    # Distância do último close à média
    mean_price = closes.mean()
    distance_mean_atr = abs(closes[-1] - mean_price) / atr
    
    # Pullback depth
    amplitude = highs.max() - lows.min()
    if amplitude > 0:
        if bull_count >= bear_count:
            pullback_depth = (highs.max() - closes[-1]) / amplitude
        else:
            pullback_depth = (closes[-1] - lows.min()) / amplitude
    else:
        pullback_depth = 0.5
    
    return {
        'amplitude_atr': amplitude_atr,
        'overlap_pct': overlap_pct,
        'abs_slope': abs_slope,
        'slope_dir': slope_dir,
        'trend_bar_pct': trend_bar_pct,
        'dir_strength': dir_strength,
        'consecutive': consecutive,
        'trend_structure': trend_structure,
        'distance_mean_atr': distance_mean_atr,
        'pullback_depth': pullback_depth,
    }


def classify_state_v3(metrics_5, metrics_15, asset):
    """
    Classificador V3: Usa janela de 5 barras (estado atual) + 15 barras (contexto).
    Sem default bucket — classifica em 7 estados reais.
    """
    th = THRESHOLDS[asset]
    m5 = metrics_5
    m15 = metrics_15
    
    # === PRIORIDADE 1: SPIKE ===
    # Condição: Slope forte na janela curta + barras consecutivas + direcionalidade
    if (m5['abs_slope'] >= th['spike_slope'] and 
        m5['consecutive'] >= th['spike_consecutive'] and
        m5['dir_strength'] >= th['spike_dir_strength']):
        return 'SPIKE'
    
    # === PRIORIDADE 2: TIGHT_TR ===
    # Condição: Amplitude muito baixa + overlap alto + slope flat (janela curta)
    if (m5['amplitude_atr'] <= th['tight_tr_amplitude_max'] and
        m5['overlap_pct'] >= th['tight_tr_overlap_min'] and
        m5['abs_slope'] <= th['tight_tr_slope_max']):
        return 'TIGHT_TR'
    
    # === PRIORIDADE 3: TENDENCIA_FORTE ===
    # Condição: Slope forte + estrutura + overlap não excessivo
    if (m5['abs_slope'] >= th['trend_forte_slope'] and
        m5['trend_structure'] >= th['trend_forte_structure'] and
        m5['overlap_pct'] <= th['trend_forte_overlap_max']):
        return 'TENDENCIA_FORTE'
    
    # === PRIORIDADE 4: PULLBACK ===
    # Condição: Contexto de tendência (15 barras) + retração local (5 barras)
    if (m15 is not None and
        m15['abs_slope'] >= th['pullback_slope_ctx'] and
        m5['abs_slope'] <= th['pullback_slope_local'] and
        m5['pullback_depth'] >= th['pullback_depth_min']):
        return 'PULLBACK'
    
    # === PRIORIDADE 5: BROAD_TR ===
    # Condição: Amplitude grande + sem direção + slope baixo
    if (m5['amplitude_atr'] >= th['broad_tr_amplitude_min'] and
        m5['abs_slope'] <= th['broad_tr_slope_max'] and
        m5['dir_strength'] <= th['broad_tr_dir_strength_max']):
        return 'BROAD_TR'
    
    # === PRIORIDADE 6: CONSOLIDACAO ===
    # Condição: Overlap moderado-alto + slope baixo + sem estrutura de tendência
    if (m5['overlap_pct'] >= th['consolidacao_overlap_min'] and
        m5['abs_slope'] <= th['consolidacao_slope_max'] and
        m5['trend_structure'] <= th['consolidacao_structure_max']):
        return 'CONSOLIDACAO'
    
    # === PRIORIDADE 7: TRANSICAO ===
    # Tudo que não se encaixa claramente — estado legítimo de incerteza
    return 'TRANSICAO'


def build_bar_data(df, asset_name):
    """Prepara dados para classificação rápida."""
    print(f"  Preparando dados {asset_name}...")
    
    df = df.copy().sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    # ATR14
    df['prev_close'] = df['close'].shift(1)
    df['tr'] = df.apply(lambda r: max(
        r['high'] - r['low'],
        abs(r['high'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low'],
        abs(r['low'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low']
    ), axis=1)
    df['atr_14'] = df['tr'].ewm(span=14, adjust=False).mean()
    
    # Converter time_start para string
    df['time_str'] = df['time_start'].astype(str)
    if hasattr(df['date'].iloc[0], 'strftime'):
        df['date_str'] = df['date'].apply(lambda x: x.strftime('%Y-%m-%d') if hasattr(x, 'strftime') else str(x)[:10])
    else:
        df['date_str'] = df['date'].astype(str).str[:10]
    
    # Pré-computar arrays numpy
    highs = df['high'].values
    lows = df['low'].values
    opens = df['open'].values
    closes = df['close'].values
    atrs = df['atr_14'].values
    
    # Construir lookup: (date_str, time_str) → classificação
    lookup = {}
    
    for i in range(15, len(df)):
        # Janela de 5 barras (estado atual)
        h5 = highs[i-5:i]
        l5 = lows[i-5:i]
        o5 = opens[i-5:i]
        c5 = closes[i-5:i]
        atr = atrs[i]
        
        if atr <= 0:
            continue
        
        metrics_5 = compute_metrics_fast(h5, l5, o5, c5, atr)
        if not metrics_5:
            continue
        
        # Janela de 15 barras (contexto)
        h15 = highs[i-15:i]
        l15 = lows[i-15:i]
        o15 = opens[i-15:i]
        c15 = closes[i-15:i]
        
        metrics_15 = compute_metrics_fast(h15, l15, o15, c15, atr)
        
        # Classificar
        state = classify_state_v3(metrics_5, metrics_15, asset_name)
        
        key = (df.iloc[i]['date_str'], df.iloc[i]['time_str'])
        lookup[key] = state
    
    print(f"    {len(lookup)} barras classificadas")
    return lookup


def get_sm_family(instance_id):
    parts = instance_id.split('_')
    return parts[0]


def main():
    print("=" * 70)
    print("CLASSIFICADOR V3: JANELAS ADAPTATIVAS + SEM DEFAULT BUCKET")
    print("=" * 70)
    print()
    
    # --- PASSO 1: Carregar dados ---
    print("[1/5] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    
    print(f"  WIN: {len(df_win)} barras | WDO: {len(df_wdo)} barras")
    
    # --- PASSO 2: Classificar todas as barras ---
    print("\n[2/5] Classificando todas as barras (V3)...")
    lookup_win = build_bar_data(df_win, 'WIN')
    lookup_wdo = build_bar_data(df_wdo, 'WDO')
    
    # Verificar distribuição
    print("\n  === DISTRIBUIÇÃO DE ESTADOS (V3) ===")
    for asset_name, lookup in [('WIN', lookup_win), ('WDO', lookup_wdo)]:
        state_counts = defaultdict(int)
        for state in lookup.values():
            state_counts[state] += 1
        total = sum(state_counts.values())
        
        print(f"\n  {asset_name}:")
        for state in ['SPIKE', 'TENDENCIA_FORTE', 'PULLBACK', 'TIGHT_TR', 
                      'CONSOLIDACAO', 'BROAD_TR', 'TRANSICAO']:
            count = state_counts.get(state, 0)
            pct = count / total * 100
            print(f"    {state:<18}: {count:>6} ({pct:>5.1f}%)")
    
    # --- PASSO 3: Rodar backtest ---
    print("\n[3/5] Rodando backtest base...")
    
    tmp_win = '/tmp/win_18m_v3.parquet'
    tmp_wdo = '/tmp/wdo_18m_v3.parquet'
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
    
    # --- PASSO 4: Classificar cada trade ---
    print("\n[4/5] Classificando trades no estado V3...")
    
    trade_data = []
    state_counts_trades = defaultdict(int)
    unmatched = 0
    
    for trade in trades:
        instance_id = trade.instance_id
        asset = 'WIN' if 'WIN' in instance_id else 'WDO'
        lookup = lookup_win if asset == 'WIN' else lookup_wdo
        
        entry_time = trade.entry_time
        if hasattr(entry_time, 'date'):
            date_str = entry_time.strftime('%Y-%m-%d')
            time_str = entry_time.strftime('%H:%M:%S')
        else:
            date_str = str(entry_time)[:10]
            time_str = '09:00:00'
        
        # Tentar match exato
        key = (date_str, time_str)
        state = lookup.get(key)
        
        # Se não achou, arredondar para 5 min
        if state is None:
            try:
                parts = time_str.split(':')
                h, m = int(parts[0]), int(parts[1])
                m_rounded = (m // 5) * 5
                key = (date_str, f"{h:02d}:{m_rounded:02d}:00")
                state = lookup.get(key)
            except:
                pass
        
        if state is None:
            state = 'TRANSICAO'
            unmatched += 1
        
        state_counts_trades[state] += 1
        
        trade_data.append({
            'instance_id': instance_id,
            'sm_family': get_sm_family(instance_id),
            'asset': asset,
            'entry_date': date_str,
            'entry_time': str(entry_time),
            'net_pnl': trade.net_pnl,
            'gross_pnl': trade.gross_pnl,
            'brooks_state': state,
            'direction': trade.direction,
        })
    
    if unmatched > 0:
        print(f"  AVISO: {unmatched} trades sem match de barra (classificados como TRANSICAO)")
    
    # Distribuição dos trades por estado
    total_trades = len(trades)
    print(f"\n  === DISTRIBUIÇÃO DOS TRADES POR ESTADO ===")
    for state in ['SPIKE', 'TENDENCIA_FORTE', 'PULLBACK', 'TIGHT_TR', 
                  'CONSOLIDACAO', 'BROAD_TR', 'TRANSICAO']:
        count = state_counts_trades.get(state, 0)
        pct = count / total_trades * 100
        print(f"    {state:<18}: {count:>5} trades ({pct:>5.1f}%)")
    
    # --- PASSO 5: Análise cruzada e Matriz ---
    print("\n[5/5] Análise cruzada SM × Estado e Simulação...")
    
    df_trades = pd.DataFrame(trade_data)
    
    # PnL total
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
    
    # Win rate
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
    
    # Matriz de Permissão
    states_order = ['SPIKE', 'TENDENCIA_FORTE', 'PULLBACK', 'TIGHT_TR', 
                    'CONSOLIDACAO', 'BROAD_TR', 'TRANSICAO']
    
    permission_matrix = {}
    
    for sm in pivot_avg.index:
        permission_matrix[sm] = {}
        for state in states_order:
            if state not in pivot_avg.columns:
                permission_matrix[sm][state] = 'N/A'
                continue
            
            avg_pnl = pivot_avg.loc[sm, state]
            count = int(pivot_count.loc[sm, state]) if state in pivot_count.columns else 0
            wr = pivot_wr.loc[sm, state] if state in pivot_wr.columns else 0.5
            
            if count >= 15 and avg_pnl < 0 and wr < 0.45:
                permission_matrix[sm][state] = 'VETAR'
            elif count >= 10 and avg_pnl < -80:
                permission_matrix[sm][state] = 'VETAR'
            elif count < 8:
                permission_matrix[sm][state] = 'AMOSTRA_INSUF'
            else:
                permission_matrix[sm][state] = 'PERMITIR'
    
    print("\n=== MATRIZ DE PERMISSÃO (V3) ===")
    header = f"{'SM':<6}" + "".join(f"{s:<16}" for s in states_order)
    print(header)
    print("-" * len(header))
    for sm in sorted(permission_matrix.keys()):
        row = f"{sm:<6}"
        for state in states_order:
            val = permission_matrix[sm].get(state, 'N/A')
            row += f"{val:<16}"
        print(row)
    
    # Simulação
    trades_permitidos = []
    trades_vetados = []
    
    for tc in trade_data:
        sm = tc['sm_family']
        state = tc['brooks_state']
        permission = permission_matrix.get(sm, {}).get(state, 'PERMITIR')
        
        if permission == 'VETAR':
            trades_vetados.append(tc)
        else:
            trades_permitidos.append(tc)
    
    pnl_baseline = sum(tc['net_pnl'] for tc in trade_data)
    pnl_com_matriz = sum(tc['net_pnl'] for tc in trades_permitidos)
    pnl_vetados = sum(tc['net_pnl'] for tc in trades_vetados)
    
    # Métricas
    winners_base = sum(tc['net_pnl'] for tc in trade_data if tc['net_pnl'] > 0)
    losers_base = abs(sum(tc['net_pnl'] for tc in trade_data if tc['net_pnl'] <= 0))
    pf_base = winners_base / losers_base if losers_base > 0 else 99
    
    winners_matriz = sum(tc['net_pnl'] for tc in trades_permitidos if tc['net_pnl'] > 0)
    losers_matriz = abs(sum(tc['net_pnl'] for tc in trades_permitidos if tc['net_pnl'] <= 0))
    pf_matriz = winners_matriz / losers_matriz if losers_matriz > 0 else 99
    
    wr_base = sum(1 for tc in trade_data if tc['net_pnl'] > 0) / len(trade_data)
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
    monthly_base = defaultdict(float)
    for tc in trades_permitidos:
        monthly_pnl[tc['entry_date'][:7]] += tc['net_pnl']
    for tc in trade_data:
        monthly_base[tc['entry_date'][:7]] += tc['net_pnl']
    
    months_positive = sum(1 for v in monthly_pnl.values() if v > 0)
    months_total = len(monthly_pnl)
    
    print("\n" + "=" * 70)
    print("RESULTADO DA SIMULAÇÃO V3")
    print("=" * 70)
    
    print(f"\n  {'Métrica':<30} {'Baseline':<18} {'Com Matriz V3':<18}")
    print(f"  {'-'*30} {'-'*18} {'-'*18}")
    print(f"  {'Trades':<30} {len(trade_data):<18} {len(trades_permitidos):<18}")
    print(f"  {'Trades Vetados':<30} {'—':<18} {len(trades_vetados):<18}")
    print(f"  {'PnL Total (R$)':<30} {pnl_baseline:>14,.2f}   {pnl_com_matriz:>14,.2f}")
    print(f"  {'PnL Vetados (R$)':<30} {'—':<18} {pnl_vetados:>14,.2f}")
    print(f"  {'Profit Factor':<30} {pf_base:>14.3f}   {pf_matriz:>14.3f}")
    print(f"  {'Win Rate':<30} {wr_base*100:>13.1f}%   {wr_matriz*100:>13.1f}%")
    print(f"  {'Max Drawdown (R$)':<30} {'—':<18} {max_dd:>14,.2f}")
    print(f"  {'Meses Positivos':<30} {'—':<18} {months_positive}/{months_total}")
    
    # PnL mensal
    print(f"\n  === PnL MENSAL ===")
    print(f"  {'Mês':<10} {'Baseline':>12} {'Com Matriz':>12} {'Delta':>12}")
    print(f"  {'-'*10} {'-'*12} {'-'*12} {'-'*12}")
    for month in sorted(monthly_pnl.keys()):
        base_val = monthly_base.get(month, 0)
        matriz_val = monthly_pnl.get(month, 0)
        delta = matriz_val - base_val
        print(f"  {month:<10} {base_val:>12,.2f} {matriz_val:>12,.2f} {delta:>12,.2f}")
    
    # Salvar
    results = {
        'versao': 'V3_JANELAS_ADAPTATIVAS',
        'distribuicao_estados_win': {k: v for k, v in sorted(
            defaultdict(int, {s: sum(1 for x in lookup_win.values() if x == s) for s in states_order}).items())},
        'distribuicao_estados_wdo': {k: v for k, v in sorted(
            defaultdict(int, {s: sum(1 for x in lookup_wdo.values() if x == s) for s in states_order}).items())},
        'distribuicao_trades': dict(state_counts_trades),
        'matriz_permissao': permission_matrix,
        'resultado': {
            'trades_total': len(trade_data),
            'trades_permitidos': len(trades_permitidos),
            'trades_vetados': len(trades_vetados),
            'pnl_baseline': pnl_baseline,
            'pnl_com_matriz': pnl_com_matriz,
            'pnl_vetados': pnl_vetados,
            'pf_baseline': pf_base,
            'pf_com_matriz': pf_matriz,
            'wr_baseline': wr_base,
            'wr_com_matriz': wr_matriz,
            'max_dd': max_dd,
            'meses_positivos': months_positive,
        },
        'pnl_mensal': dict(monthly_pnl),
        'pnl_mensal_baseline': dict(monthly_base),
    }
    
    output_path = '/home/ubuntu/projeto_trading/etapa9_brooks_v3_resultado.json'
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n  Resultados salvos em: {output_path}")
    print("\n" + "=" * 70)
    print("ANÁLISE V3 CONCLUÍDA")
    print("=" * 70)


if __name__ == '__main__':
    main()
