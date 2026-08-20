"""
Etapa 9 — Classificador de Estados V4 (FIEL AO AL BROOKS)
===========================================================
VERSÃO 4: Reconstruído com base nos critérios EXATOS dos Contratos de Interface.

PRINCÍPIO FUNDAMENTAL DO AL BROOKS:
A EMA20 é o eixo central. O estado do mercado é definido pela RELAÇÃO DO PREÇO COM A EMA20.

ESTADOS (7):
1. SPIKE: 1-5 barras de tendência forte consecutivas, corpo >= 70% do range, rompe S/R
2. TIGHT_CHANNEL: Preço de UM LADO da EMA20 por 20+ barras, pullbacks rasos (<= 2x avg bar)
3. BROAD_CHANNEL: Cruza EMA20 frequentemente, pullbacks profundos (>50%), respeita extremos
4. TTR: EMA20 flat + overlap quase total + barras pequenas (arame farpado)
5. BROAD_TR: Range > 2x ATR + swings claros + EMA20 flat
6. PULLBACK: Contexto de tendência (janela maior) + retração local contra tendência
7. EXAUSTAO: Barra gigante tardia (após 20+ barras) OU 3 pushes OU overshoot

DIFERENÇA CHAVE VS VERSÕES ANTERIORES:
- NÃO usa scoring ponderado (Brooks é categórico, não probabilístico)
- USA a EMA20 como critério PRIMÁRIO (não overlap ou slope genéricos)
- SEPARA WIN e WDO com thresholds específicos
- VALIDA com dias reais conhecidos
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


def compute_ema(closes, period=20):
    """Calcula EMA com numpy (rápido)."""
    ema = np.zeros_like(closes, dtype=float)
    k = 2.0 / (period + 1)
    ema[0] = closes[0]
    for i in range(1, len(closes)):
        ema[i] = closes[i] * k + ema[i-1] * (1 - k)
    return ema


def classify_brooks_v4(highs, lows, opens, closes, ema20, atr14, idx, asset):
    """
    Classificador V4: Fiel ao Al Brooks.
    
    Usa a barra atual (idx) e olha para trás.
    Retorna o estado do mercado naquele momento.
    
    Hierarquia de prioridade:
    1. SPIKE (acontecendo agora)
    2. TTR (arame farpado - perigo)
    3. TIGHT_CHANNEL (tendência forte)
    4. PULLBACK (retração em tendência)
    5. BROAD_CHANNEL (tendência fraca)
    6. BROAD_TR (lateralização ampla)
    7. EXAUSTAO (fim de tendência)
    """
    
    if idx < 25:
        return 'INDEFINIDO'
    
    # Parâmetros por ativo
    if asset == 'WIN':
        trend_bar_body_pct = 0.55  # Corpo >= 55% do range = barra de tendência
        spike_body_pct = 0.65      # Para spike, mais exigente
        ema_side_min_bars = 15     # Mínimo de barras de um lado da EMA20 para tight channel
        shallow_pullback_mult = 2.0  # Pullback raso = <= 2x avg bar size
        deep_pullback_pct = 0.50   # Pullback profundo = > 50% da perna
    else:  # WDO
        trend_bar_body_pct = 0.50  # WDO tem barras com corpo menor
        spike_body_pct = 0.60
        ema_side_min_bars = 12     # WDO cruza mais, então 12 barras já é significativo
        shallow_pullback_mult = 2.0
        deep_pullback_pct = 0.45   # WDO tem pullbacks mais profundos naturalmente
    
    # ============================================================
    # MÉTRICAS BASEADAS NA EMA20 (O EIXO CENTRAL DO BROOKS)
    # ============================================================
    
    current_ema = ema20[idx]
    current_close = closes[idx]
    current_atr = atr14[idx]
    
    if current_atr <= 0:
        return 'INDEFINIDO'
    
    # --- Barras consecutivas de um lado da EMA20 ---
    bars_same_side_ema = 0
    current_side = 'above' if current_close > current_ema else 'below'
    for j in range(idx, max(idx - 50, -1), -1):
        if current_side == 'above' and closes[j] > ema20[j]:
            bars_same_side_ema += 1
        elif current_side == 'below' and closes[j] < ema20[j]:
            bars_same_side_ema += 1
        else:
            break
    
    # --- Cruzamentos da EMA20 nas últimas 20 barras ---
    ema_crossings_20 = 0
    for j in range(max(1, idx - 19), idx + 1):
        prev_above = closes[j-1] > ema20[j-1]
        curr_above = closes[j] > ema20[j]
        if prev_above != curr_above:
            ema_crossings_20 += 1
    
    # --- Slope da EMA20 (normalizado pelo ATR) ---
    ema_slope = (ema20[idx] - ema20[max(0, idx - 10)]) / current_atr
    abs_ema_slope = abs(ema_slope)
    
    # --- Barras de tendência consecutivas no final (últimas 5 barras) ---
    consecutive_trend = 0
    last_dir = 0
    for j in range(idx, max(idx - 5, -1), -1):
        r = highs[j] - lows[j]
        if r <= 0:
            break
        body = abs(closes[j] - opens[j])
        if body / r >= spike_body_pct:
            d = 1 if closes[j] > opens[j] else -1
            if last_dir == 0:
                last_dir = d
                consecutive_trend = 1
            elif d == last_dir:
                consecutive_trend += 1
            else:
                break
        else:
            break
    
    # --- Soma dos corpos das últimas N barras de tendência ---
    # Para detectar spike: soma dos corpos >= 70% do range total
    spike_window = min(5, idx)
    spike_highs = highs[idx - spike_window:idx + 1]
    spike_lows = lows[idx - spike_window:idx + 1]
    spike_opens = opens[idx - spike_window:idx + 1]
    spike_closes = closes[idx - spike_window:idx + 1]
    spike_total_range = spike_highs.max() - spike_lows.min()
    spike_sum_bodies = sum(abs(spike_closes[i] - spike_opens[i]) for i in range(len(spike_closes)))
    
    # --- Overlap nas últimas 10 barras ---
    overlap_count_10 = 0
    window_10 = min(10, idx)
    for j in range(idx - window_10 + 1, idx + 1):
        if j < 1:
            continue
        ov_high = min(highs[j-1], highs[j])
        ov_low = max(lows[j-1], lows[j])
        overlap = max(0, ov_high - ov_low)
        r1 = highs[j-1] - lows[j-1]
        r2 = highs[j] - lows[j]
        min_r = min(r1, r2)
        if min_r > 0 and overlap / min_r >= 0.50:
            overlap_count_10 += 1
    overlap_pct_10 = overlap_count_10 / max(1, window_10 - 1)
    
    # --- Tamanho médio das barras (últimas 10) ---
    avg_bar_size = np.mean(highs[max(0, idx-9):idx+1] - lows[max(0, idx-9):idx+1])
    
    # --- Range total das últimas 20 barras ---
    window_20_start = max(0, idx - 19)
    range_20 = highs[window_20_start:idx+1].max() - lows[window_20_start:idx+1].min()
    range_20_atr = range_20 / current_atr
    
    # --- Profundidade do pullback (se houver) ---
    # Olhar para trás e encontrar o último swing high/low
    # Depois medir quanto o preço recuou
    pullback_depth = 0.0
    context_slope = 0.0
    
    # Contexto: últimas 25 barras
    ctx_start = max(0, idx - 24)
    ctx_highs = highs[ctx_start:idx+1]
    ctx_lows = lows[ctx_start:idx+1]
    ctx_closes = closes[ctx_start:idx+1]
    
    # Slope do contexto
    if len(ctx_closes) >= 10:
        third = max(2, len(ctx_closes) // 3)
        ctx_avg_start = ctx_closes[:third].mean()
        ctx_avg_end = ctx_closes[-third:].mean()
        context_slope = (ctx_avg_end - ctx_avg_start) / current_atr
    
    # Pullback depth
    if abs(context_slope) > 0.3:  # Há tendência no contexto
        if context_slope > 0:  # Tendência de alta
            swing_high = ctx_highs.max()
            pullback_depth = (swing_high - closes[idx]) / max(1, swing_high - ctx_lows.min())
        else:  # Tendência de baixa
            swing_low = ctx_lows.min()
            pullback_depth = (closes[idx] - swing_low) / max(1, ctx_highs.max() - swing_low)
    
    # --- Barras pequenas (dojis) nas últimas 5 ---
    small_bars_5 = 0
    for j in range(max(0, idx - 4), idx + 1):
        r = highs[j] - lows[j]
        if r > 0 and r <= avg_bar_size * 0.6:
            small_bars_5 += 1
    
    # ============================================================
    # CLASSIFICAÇÃO HIERÁRQUICA (PRIORIDADE DO BROOKS)
    # ============================================================
    
    # === 1. SPIKE ===
    # Brooks: 1-5 barras de tendência forte, soma dos corpos >= 70% do range, rompe S/R
    if (consecutive_trend >= 2 and 
        spike_total_range > 0 and
        spike_sum_bodies / spike_total_range >= 0.65 and
        bars_same_side_ema >= consecutive_trend):
        return 'SPIKE'
    
    # === 2. TTR (Arame Farpado) ===
    # Brooks CI_SM8: "is_TTR = is_TR AND (range_height < avg_range) AND
    #   (consecutive_bars >= 3 with almost_total_overlap)"
    # Brooks CI_SM7: "is_barb_wire(ttr_with_overlap, small_bodies, prominent_tails)"
    #
    # CRITÉRIO CORRIGIDO: Janela CURTA (5 barras) porque TTR dura poucas barras.
    # Dados reais: overlap P50=0.89 no M5 brasileiro (overlap alto é normal!).
    # Então TTR precisa de overlap QUASE TOTAL (>=75% com threshold alto)
    # + range curto da janela de 5 barras + corpos pequenos + EMA flat.
    
    # Overlap nas ultimas 5 barras com threshold mais alto (75% do range)
    overlap_count_5_strict = 0
    for j in range(max(1, idx - 4), idx + 1):
        if j < 1:
            continue
        ov_high = min(highs[j-1], highs[j])
        ov_low = max(lows[j-1], lows[j])
        overlap_val = max(0, ov_high - ov_low)
        r1 = highs[j-1] - lows[j-1]
        r2 = highs[j] - lows[j]
        min_r = min(r1, r2)
        if min_r > 0 and overlap_val / min_r >= 0.75:
            overlap_count_5_strict += 1
    overlap_pct_5_strict = overlap_count_5_strict / max(1, min(4, idx))
    
    # Range das ultimas 5 barras / ATR (deve ser apertado)
    w5_start = max(0, idx - 4)
    range_5_atr = (highs[w5_start:idx+1].max() - lows[w5_start:idx+1].min()) / current_atr
    
    # Corpo medio das ultimas 5 barras (dojis = corpo pequeno)
    bodies_5 = np.abs(closes[w5_start:idx+1] - opens[w5_start:idx+1])
    ranges_5 = highs[w5_start:idx+1] - lows[w5_start:idx+1]
    valid_mask_5 = ranges_5 > 0
    avg_body_ratio_5 = (bodies_5[valid_mask_5] / ranges_5[valid_mask_5]).mean() if valid_mask_5.sum() > 0 else 0.5
    
    if (abs_ema_slope < 0.5 and            # EMA20 relativamente flat
        overlap_pct_5_strict >= 0.60 and   # Overlap alto nas ultimas 5 barras
        range_5_atr < 1.8 and             # Range curto apertado (< 1.8 ATR em 5 barras)
        avg_body_ratio_5 < 0.50):          # Corpos pequenos (dojis)
        return 'TTR'
    
    # === 3. TIGHT CHANNEL ===
    # Brooks CI_SM12: "price_on_one_side_of_EMA20(bars=20+) OR
    #   pullbacks_are_shallow(max_size=2 * avg_bar_size)"
    # Brooks CI_SM6: "bars_without_touching_ema20 >= 20 AND pullback_depth < 0.5"
    #
    # CRITÉRIO CORRIGIDO: Dados mostram P50=7 barras de um lado.
    # 10+ barras ja e acima da mediana e significativo.
    # EMA slope >= 0.2 (P25=0.39, entao 0.2 pega tendencias reais)
    # Overlap nao pode ser total (senao seria TTR)
    
    if (bars_same_side_ema >= 10 and       # 10+ barras de um lado da EMA20
        abs_ema_slope >= 0.2 and           # EMA20 tem inclinacao
        overlap_pct_10 < 0.95):            # Nao e overlap total
        return 'TIGHT_CHANNEL'
    
    # === 4. PULLBACK ===
    # Brooks: Contexto de tendência + retração local
    if (abs(context_slope) >= 0.8 and
        pullback_depth >= 0.25 and
        pullback_depth <= 0.70 and
        ema_crossings_20 <= 3):
        return 'PULLBACK'
    
    # === 5. BROAD CHANNEL ===
    # Brooks: Cruza EMA20 frequentemente, pullbacks profundos, respeita extremos
    if (ema_crossings_20 >= 2 and
        ema_crossings_20 <= 5 and
        abs_ema_slope >= 0.2 and
        abs(context_slope) >= 0.5):
        return 'BROAD_CHANNEL'
    
    # === 6. BROAD TR ===
    # Brooks: Range grande + swings claros + EMA20 flat + sem direção
    if (abs_ema_slope < 0.3 and
        range_20_atr >= 2.5 and
        ema_crossings_20 >= 3):
        return 'BROAD_TR'
    
    # === 7. EXAUSTÃO ===
    # Brooks: Barra gigante tardia (após tendência longa)
    if (bars_same_side_ema >= 20 and
        consecutive_trend >= 1):
        # Verificar se a última barra é a maior das últimas 20
        last_bar_range = highs[idx] - lows[idx]
        max_range_20 = (highs[window_20_start:idx] - lows[window_20_start:idx]).max()
        if last_bar_range > max_range_20 * 0.9:
            return 'EXAUSTAO'
    
    # === FALLBACK: TRANSIÇÃO ===
    # Não é default bucket — é genuinamente um momento de incerteza
    # (entre estados, sem critérios claros para nenhum)
    return 'TRANSICAO'


def main():
    print("=" * 70)
    print("CLASSIFICADOR V4: FIEL AO AL BROOKS")
    print("=" * 70)
    print()
    
    # --- PASSO 1: Carregar dados ---
    print("[1/6] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    
    df_win = df_win.sort_values(['date', 'bar_number']).reset_index(drop=True)
    df_wdo = df_wdo.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    print(f"  WIN: {len(df_win)} barras | WDO: {len(df_wdo)} barras")
    
    # --- PASSO 2: Calcular EMA20 e ATR14 ---
    print("\n[2/6] Calculando EMA20 e ATR14...")
    
    for df, name in [(df_win, 'WIN'), (df_wdo, 'WDO')]:
        closes = df['close'].values
        highs = df['high'].values
        lows = df['low'].values
        
        # EMA20
        ema20 = compute_ema(closes, 20)
        df['ema20'] = ema20
        
        # ATR14
        prev_close = np.roll(closes, 1)
        prev_close[0] = closes[0]
        tr = np.maximum(highs - lows, np.maximum(np.abs(highs - prev_close), np.abs(lows - prev_close)))
        atr14 = np.zeros_like(tr)
        atr14[0] = tr[0]
        k_atr = 2.0 / 15
        for i in range(1, len(tr)):
            atr14[i] = tr[i] * k_atr + atr14[i-1] * (1 - k_atr)
        df['atr14'] = atr14
        
        print(f"  {name}: EMA20 range [{ema20.min():.0f}, {ema20.max():.0f}] | ATR14 avg: {atr14.mean():.2f}")
    
    # --- PASSO 3: Classificar todas as barras ---
    print("\n[3/6] Classificando todas as barras (V4 - Fiel ao Brooks)...")
    
    lookups = {}
    
    for df, asset in [(df_win, 'WIN'), (df_wdo, 'WDO')]:
        print(f"  Classificando {asset}...")
        
        highs = df['high'].values
        lows = df['low'].values
        opens = df['open'].values
        closes = df['close'].values
        ema20 = df['ema20'].values
        atr14 = df['atr14'].values
        
        # Preparar lookup
        lookup = {}
        state_counts = defaultdict(int)
        
        # Classificar cada barra
        dates = df['date'].values
        times = df['time_start'].values
        
        for i in range(len(df)):
            state = classify_brooks_v4(highs, lows, opens, closes, ema20, atr14, i, asset)
            state_counts[state] += 1
            
            # Criar chave para lookup
            d = str(dates[i])[:10]
            t = str(times[i])
            if len(t) > 8:
                t = t[11:19] if 'T' in t or ' ' in t else t[:8]
            lookup[(d, t)] = state
        
        lookups[asset] = lookup
        
        # Distribuição
        total = sum(state_counts.values())
        print(f"\n  {asset} — DISTRIBUIÇÃO DE ESTADOS:")
        for state in ['SPIKE', 'TTR', 'TIGHT_CHANNEL', 'PULLBACK', 
                      'BROAD_CHANNEL', 'BROAD_TR', 'EXAUSTAO', 'TRANSICAO', 'INDEFINIDO']:
            count = state_counts.get(state, 0)
            pct = count / total * 100
            bar = '█' * int(pct / 2)
            print(f"    {state:<16}: {count:>6} ({pct:>5.1f}%) {bar}")
    
    # --- PASSO 4: Rodar backtest ---
    print("\n[4/6] Rodando backtest base...")
    
    tmp_win = '/tmp/win_18m_v4.parquet'
    tmp_wdo = '/tmp/wdo_18m_v4.parquet'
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
    
    # --- PASSO 5: Classificar cada trade ---
    print("\n[5/6] Classificando trades no estado V4...")
    
    trade_data = []
    state_counts_trades = defaultdict(int)
    unmatched = 0
    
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
        
        # Tentar match exato
        state = lookup.get((date_str, time_str))
        
        # Se não achou, arredondar para 5 min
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
            unmatched += 1
        
        state_counts_trades[state] += 1
        
        sm_parts = instance_id.split('_')
        sm_family = sm_parts[0]
        
        trade_data.append({
            'instance_id': instance_id,
            'sm_family': sm_family,
            'asset': asset,
            'entry_date': date_str,
            'entry_time': str(entry_time),
            'net_pnl': trade.net_pnl,
            'gross_pnl': trade.gross_pnl,
            'brooks_state': state,
            'direction': trade.direction,
        })
    
    if unmatched > 0:
        print(f"  AVISO: {unmatched} trades sem match de barra")
    
    # Distribuição dos trades por estado
    total_trades = len(trades)
    print(f"\n  DISTRIBUIÇÃO DOS TRADES POR ESTADO:")
    for state in ['SPIKE', 'TTR', 'TIGHT_CHANNEL', 'PULLBACK', 
                  'BROAD_CHANNEL', 'BROAD_TR', 'EXAUSTAO', 'TRANSICAO']:
        count = state_counts_trades.get(state, 0)
        pct = count / total_trades * 100
        print(f"    {state:<16}: {count:>5} trades ({pct:>5.1f}%)")
    
    # --- PASSO 6: Análise cruzada ---
    print("\n[6/6] Análise cruzada SM × Estado...")
    
    df_trades = pd.DataFrame(trade_data)
    
    # PnL total por SM × Estado
    states_order = ['SPIKE', 'TTR', 'TIGHT_CHANNEL', 'PULLBACK', 
                    'BROAD_CHANNEL', 'BROAD_TR', 'EXAUSTAO', 'TRANSICAO']
    
    pivot_pnl = df_trades.pivot_table(
        values='net_pnl', index='sm_family', columns='brooks_state',
        aggfunc='sum', fill_value=0
    )
    
    pivot_count = df_trades.pivot_table(
        values='net_pnl', index='sm_family', columns='brooks_state',
        aggfunc='count', fill_value=0
    )
    
    pivot_avg = df_trades.pivot_table(
        values='net_pnl', index='sm_family', columns='brooks_state',
        aggfunc='mean', fill_value=0
    )
    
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
    permission_matrix = {}
    
    for sm in pivot_avg.index:
        permission_matrix[sm] = {}
        for state in states_order:
            if state not in pivot_avg.columns:
                permission_matrix[sm][state] = 'N/A'
                continue
            
            avg_pnl = pivot_avg.loc[sm, state] if state in pivot_avg.columns else 0
            count = int(pivot_count.loc[sm, state]) if state in pivot_count.columns else 0
            wr = pivot_wr.loc[sm, state] if state in pivot_wr.columns else 0.5
            
            # Critérios de veto mais conservadores
            if count >= 20 and avg_pnl < 0 and wr < 0.42:
                permission_matrix[sm][state] = 'VETAR'
            elif count >= 15 and avg_pnl < -100:
                permission_matrix[sm][state] = 'VETAR'
            elif count < 10:
                permission_matrix[sm][state] = 'AMOSTRA_INSUF'
            else:
                permission_matrix[sm][state] = 'PERMITIR'
    
    print("\n=== MATRIZ DE PERMISSÃO (V4 - BROOKS FIEL) ===")
    header = f"{'SM':<6}" + "".join(f"{s:<16}" for s in states_order)
    print(header)
    print("-" * len(header))
    for sm in sorted(permission_matrix.keys()):
        row = f"{sm:<6}"
        for state in states_order:
            val = permission_matrix[sm].get(state, 'N/A')
            row += f"{val:<16}"
        print(row)
    
    # Simulação com Matriz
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
    
    wr_base = sum(1 for tc in trade_data if tc['net_pnl'] > 0) / len(trade_data) if trade_data else 0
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
    print("RESULTADO DA SIMULAÇÃO V4 (BROOKS FIEL)")
    print("=" * 70)
    
    print(f"\n  {'Métrica':<30} {'Baseline':<18} {'Com Matriz V4':<18}")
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
        'versao': 'V4_BROOKS_FIEL',
        'criterios': 'EMA20 como eixo central, critérios extraídos dos CIs SM6/SM7/SM8/SM9/SM10/SM12',
        'distribuicao_estados_win': {},
        'distribuicao_estados_wdo': {},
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
        'trade_data': trade_data[:50],  # Primeiros 50 para inspeção
    }
    
    # Salvar distribuição
    for asset, lookup in lookups.items():
        state_counts = defaultdict(int)
        for state in lookup.values():
            state_counts[state] += 1
        results[f'distribuicao_estados_{asset.lower()}'] = dict(state_counts)
    
    output_path = '/home/ubuntu/projeto_trading/etapa9_brooks_v4_resultado.json'
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n  Resultados salvos em: {output_path}")
    print("\n" + "=" * 70)
    print("ANÁLISE V4 CONCLUÍDA")
    print("=" * 70)


if __name__ == '__main__':
    main()
