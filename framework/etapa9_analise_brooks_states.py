"""
Etapa 9 — Análise Cruzada: Trades × 6 Estados do Al Brooks
=============================================================
OBJETIVO: Para cada trade dos 18 meses (2.610 trades), classificar o estado
do mercado no momento EXATO da entrada usando a taxonomia do Al Brooks:

1. SPIKE — Rompimento forte (barras grandes consecutivas, preço longe da EMA20)
2. SMALL_PULLBACK — Tendência forte com pullbacks rasos (preço colado na EMA20)
3. BROAD_CHANNEL — Canal amplo / tendência fraca (pullbacks profundos cruzam EMA20)
4. TIGHT_TR — Trading Range apertado (barras pequenas, overlap alto, EMA20 flat)
5. BROAD_TR — Trading Range amplo (amplitude grande, reversões nas extremidades)
6. CLIMAX — Exaustão / clímax (barra gigante após tendência longa)

METODOLOGIA:
- Rodar o backtest base (sem gate de regime) para obter os 2.610 trades
- Para cada trade, reconstruir o contexto de mercado usando as últimas 20 barras
  antes da entrada
- Classificar o estado usando métricas quantificáveis derivadas do Al Brooks
- Cruzar performance (PnL) de cada SM por estado
- Construir a Matriz de Permissão ideal

IMPORTANTE: Este script NÃO altera nenhum código existente.
"""

import sys
import json
import numpy as np
import pandas as pd
from datetime import date, datetime, time as dtime
from collections import defaultdict
from dataclasses import dataclass
from typing import List, Tuple, Dict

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

# Mapeamento de instâncias para setup-mãe
def get_sm_family(instance_id):
    """Extrai o número do SM da instância (ex: SM1_1_CLASSICA_WIN -> SM1)"""
    parts = instance_id.split('_')
    return parts[0]  # SM1, SM2, etc.

# Classificação de regime por instância (do cerebro_factory)
TREND_INSTANCES = [
    'SM1_1_CLASSICA_WIN', 'SM1_2_CLASSICA_WDO',
    'SM2_1_TDB_TREND_WIN', 'SM2_2_TDB_TREND_WDO',
    'SM3_2_MOMENTUM_VOLTADINHA_WDO',
    'SM5_1_SEGUNDA_BARRA_WIN', 'SM5_2_SEGUNDA_BARRA_WDO',
    'SM6_1_PULLBACK_TREND_WIN',
    'SM10_1_MTR_WIN', 'SM10_2_MTR_WDO',
    'SM11_1_WEDGE_WIN',
    'SM12_3_SC_WIN', 'SM12_4_DL_WDO', 'SM12_6_RO_WIN',
]

CONSOLIDATION_INSTANCES = [
    'SM8_1_RANGE_FADER_WDO',
]

BOTH_INSTANCES = [
    'SM7_1_MOMENTUM_BREAKOUT_WIN',
    'SM9_1_BREAKOUT_WIN', 'SM9_2_BREAKOUT_WDO',
    'SM12_1_TFO_WIN', 'SM12_2_MC_WIN', 'SM12_5_MC_WDO',
]


# ============================================================
# CLASSIFICADOR DE 6 ESTADOS DO AL BROOKS
# ============================================================

def classify_brooks_state(bars_window: List[dict], atr: float, ema20: float, asset: str) -> str:
    """
    Classifica o estado do mercado nos 6 estados do Al Brooks.
    
    Usa as últimas 20 barras antes da entrada do trade para determinar
    o contexto exato no momento da decisão.
    
    Parâmetros calculados:
    - Amplitude total da janela (em pontos e em ATRs)
    - Overlap entre barras consecutivas
    - Distância do preço à EMA20
    - Inclinação (slope) da EMA20 (via closes)
    - Tamanho relativo das barras (body vs range)
    - Contagem de barras de tendência consecutivas
    
    Returns: Um dos 6 estados: SPIKE, SMALL_PULLBACK, BROAD_CHANNEL, 
             TIGHT_TR, BROAD_TR, CLIMAX
    """
    if len(bars_window) < 10 or atr <= 0 or ema20 <= 0:
        return 'BROAD_CHANNEL'  # Default conservador
    
    # === MÉTRICAS FUNDAMENTAIS ===
    
    # 1. Amplitude total da janela
    max_high = max(b['high'] for b in bars_window)
    min_low = min(b['low'] for b in bars_window)
    amplitude = max_high - min_low
    amplitude_atr = amplitude / atr if atr > 0 else 0
    
    # 2. Overlap entre barras consecutivas
    overlap_count = 0
    total_pairs = len(bars_window) - 1
    for i in range(1, len(bars_window)):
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
    
    # 3. Distância do último close à EMA20 (em ATRs)
    last_close = bars_window[-1]['close']
    distance_ema = abs(last_close - ema20) / atr if atr > 0 else 0
    
    # 4. Slope da EMA20 (usando closes como proxy)
    closes = [b['close'] for b in bars_window]
    if len(closes) >= 10:
        # Slope = (média dos últimos 5 closes - média dos primeiros 5 closes) / ATR
        avg_recent = np.mean(closes[-5:])
        avg_old = np.mean(closes[:5])
        slope = (avg_recent - avg_old) / atr if atr > 0 else 0
    else:
        slope = 0
    abs_slope = abs(slope)
    
    # 5. Barras de tendência consecutivas (corpo > 60% do range, mesma direção)
    trend_bars_count = 0
    last_direction = 0
    for b in reversed(bars_window):
        body = abs(b['close'] - b['open'])
        bar_range = b['high'] - b['low']
        if bar_range > 0 and body / bar_range >= 0.60:
            direction = 1 if b['close'] > b['open'] else -1
            if last_direction == 0:
                last_direction = direction
                trend_bars_count = 1
            elif direction == last_direction:
                trend_bars_count += 1
            else:
                break
        else:
            break
    
    # 6. Tamanho médio das barras (em ATRs)
    bar_ranges = [b['high'] - b['low'] for b in bars_window]
    avg_bar_range_atr = np.mean(bar_ranges) / atr if atr > 0 else 0
    
    # 7. Maior barra da janela (para detectar clímax)
    max_bar_range = max(bar_ranges)
    max_bar_atr = max_bar_range / atr if atr > 0 else 0
    # A maior barra é a última ou penúltima? (clímax = barra gigante no final)
    last_bar_range = bars_window[-1]['high'] - bars_window[-1]['low']
    is_last_bar_largest = (last_bar_range >= max_bar_range * 0.90)
    
    # 8. Posição do preço em relação à EMA20 (% de barras acima/abaixo)
    bars_above_ema = sum(1 for b in bars_window if b['close'] > ema20)
    bars_below_ema = sum(1 for b in bars_window if b['close'] < ema20)
    dominance = max(bars_above_ema, bars_below_ema) / len(bars_window)
    
    # 9. Pullback depth (quanto o preço recuou em relação ao extremo)
    # Para tendência de alta: (max_high - last_close) / amplitude
    # Para tendência de baixa: (last_close - min_low) / amplitude
    if amplitude > 0:
        if bars_above_ema >= bars_below_ema:
            pullback_depth = (max_high - last_close) / amplitude
        else:
            pullback_depth = (last_close - min_low) / amplitude
    else:
        pullback_depth = 0.5
    
    # === CLASSIFICAÇÃO POR PRIORIDADE ===
    
    # PRIORIDADE 0: CLIMAX (Exaustão)
    # Barra gigante (> 3x ATR) no final de uma sequência de tendência (> 15 barras)
    # OU a última barra é a maior das últimas 20 E é > 2.5x ATR
    if is_last_bar_largest and max_bar_atr >= 2.5 and trend_bars_count >= 3:
        return 'CLIMAX'
    
    # PRIORIDADE 1: SPIKE (Rompimento Forte)
    # 3+ barras de tendência consecutivas com corpo grande + preço longe da EMA20
    if trend_bars_count >= 3 and distance_ema >= 1.5 and abs_slope >= 1.0:
        return 'SPIKE'
    
    # PRIORIDADE 2: TIGHT_TR (Trading Range Apertado / Arame Farpado)
    # Overlap alto (>70%) + amplitude baixa (<1.5 ATR) + slope flat
    if overlap_pct >= 0.70 and amplitude_atr < 1.5 and abs_slope < 0.5:
        return 'TIGHT_TR'
    
    # PRIORIDADE 3: SMALL_PULLBACK (Tendência Forte com Pullbacks Rasos)
    # Dominância direcional alta (>75%) + preço perto da EMA20 (<1.5 ATR) + slope forte
    if dominance >= 0.70 and distance_ema < 1.5 and abs_slope >= 0.8 and pullback_depth < 0.35:
        return 'SMALL_PULLBACK'
    
    # PRIORIDADE 4: BROAD_TR (Trading Range Amplo)
    # Amplitude grande (>2 ATR) + overlap moderado + slope flat + dominância baixa
    if amplitude_atr >= 2.0 and abs_slope < 0.6 and dominance < 0.70:
        return 'BROAD_TR'
    
    # PRIORIDADE 5: BROAD_CHANNEL (Canal Amplo / Tendência Fraca)
    # Dominância moderada + slope moderado + pullbacks profundos
    if dominance >= 0.55 and abs_slope >= 0.4:
        return 'BROAD_CHANNEL'
    
    # DEFAULT: Se nada se encaixa claramente, classificar pela amplitude
    if amplitude_atr < 1.8:
        return 'TIGHT_TR'
    else:
        return 'BROAD_TR'


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def build_bars_lookup(df, asset_name):
    """
    Constrói um dicionário de barras por (date, bar_number) para lookup rápido.
    Também calcula EMA20 e ATR14 rolling para cada barra.
    """
    print(f"  Construindo lookup de barras para {asset_name}...")
    
    # Converter date para string se necessário
    df = df.copy()
    if hasattr(df['date'].iloc[0], 'strftime'):
        df['_date_str'] = df['date'].apply(lambda x: x.strftime('%Y-%m-%d') if hasattr(x, 'strftime') else str(x))
    else:
        df['_date_str'] = df['date'].astype(str)
    
    # Calcular ATR14 rolling
    df['range'] = df['high'] - df['low']
    df['prev_close'] = df['close'].shift(1)
    df['tr'] = df.apply(lambda r: max(
        r['high'] - r['low'],
        abs(r['high'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low'],
        abs(r['low'] - r['prev_close']) if pd.notna(r['prev_close']) else r['high'] - r['low']
    ), axis=1)
    df['atr_14'] = df['tr'].ewm(span=14, adjust=False).mean()
    
    # Calcular EMA20 rolling
    df['ema_20'] = df['close'].ewm(span=20, adjust=False).mean()
    
    # Construir lookup: para cada barra, guardar as últimas 20 barras
    bars_by_date_time = {}
    
    dates = df['_date_str'].unique()
    
    for d in dates:
        day_df = df[df['_date_str'] == d].sort_values('bar_number')
        for idx, row in day_df.iterrows():
            key = (d, row['time_start'])
            bars_by_date_time[key] = {
                'atr_14': row['atr_14'],
                'ema_20': row['ema_20'],
            }
    
    # Construir janelas de 20 barras para cada posição
    all_bars = df.sort_values(['_date_str', 'bar_number']).to_dict('records')
    
    # Criar índice rápido
    bar_windows = {}
    for i, row in enumerate(all_bars):
        key = (row['_date_str'], row['time_start'])
        # Pegar as últimas 20 barras (incluindo a atual)
        start_idx = max(0, i - 19)
        window = all_bars[start_idx:i+1]
        bar_windows[key] = {
            'window': window,
            'atr_14': row['atr_14'],
            'ema_20': row['ema_20'],
        }
    
    print(f"    {len(bar_windows)} barras indexadas")
    return bar_windows


def classify_trade(trade, bar_windows_win, bar_windows_wdo):
    """
    Classifica um trade no estado Brooks correspondente.
    """
    instance_id = trade.instance_id
    asset = 'WIN' if 'WIN' in instance_id else 'WDO'
    
    # Obter data e hora da entrada
    entry_time = trade.entry_time
    if hasattr(entry_time, 'date'):
        t_date = entry_time.date()
        t_time_str = entry_time.strftime('%H:%M:%S')
    else:
        t_date = entry_time
        t_time_str = '09:00:00'
    
    date_str = t_date.strftime('%Y-%m-%d') if hasattr(t_date, 'strftime') else str(t_date)
    
    # Buscar a janela de barras mais próxima
    bar_windows = bar_windows_win if asset == 'WIN' else bar_windows_wdo
    
    # Tentar encontrar a barra exata
    key = (date_str, t_time_str)
    
    if key not in bar_windows:
        # Tentar arredondar para o intervalo de 5 min mais próximo
        # Formato: HH:MM:SS -> arredondar minutos para múltiplo de 5
        try:
            parts = t_time_str.split(':')
            h, m = int(parts[0]), int(parts[1])
            m_rounded = (m // 5) * 5
            t_time_rounded = f"{h:02d}:{m_rounded:02d}:00"
            key = (date_str, t_time_rounded)
        except:
            pass
    
    if key not in bar_windows:
        return 'BROAD_CHANNEL'  # Default se não encontrar
    
    data = bar_windows[key]
    window = data['window']
    atr = data['atr_14']
    ema20 = data['ema_20']
    
    state = classify_brooks_state(window, atr, ema20, asset)
    return state


# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 70)
    print("ANÁLISE CRUZADA: TRADES × 6 ESTADOS DO AL BROOKS")
    print("=" * 70)
    print()
    
    # --- PASSO 1: Carregar dados e rodar backtest base ---
    print("[1/5] Carregando dados e rodando backtest base...")
    
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    # Filtrar período IS
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    
    tmp_win = '/tmp/win_18m_brooks.parquet'
    tmp_wdo = '/tmp/wdo_18m_brooks.parquet'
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
            'regime_gate_min_confidence': 0.99,  # Desabilita gate
        },
    }
    
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    trades = result.get('trades', [])
    print(f"   Trades obtidos: {len(trades)}")
    
    # --- PASSO 2: Construir lookup de barras ---
    print("\n[2/5] Construindo lookup de barras com indicadores...")
    bar_windows_win = build_bars_lookup(df_win, 'WIN')
    bar_windows_wdo = build_bars_lookup(df_wdo, 'WDO')
    
    # --- PASSO 3: Classificar cada trade ---
    print("\n[3/5] Classificando cada trade nos 6 estados do Brooks...")
    
    trade_classifications = []
    state_counts = defaultdict(int)
    
    for i, trade in enumerate(trades):
        state = classify_trade(trade, bar_windows_win, bar_windows_wdo)
        state_counts[state] += 1
        
        trade_classifications.append({
            'instance_id': trade.instance_id,
            'sm_family': get_sm_family(trade.instance_id),
            'asset': 'WIN' if 'WIN' in trade.instance_id else 'WDO',
            'entry_date': str(trade.entry_time.date() if hasattr(trade.entry_time, 'date') else trade.entry_time),
            'net_pnl': trade.net_pnl,
            'brooks_state': state,
        })
    
    print(f"   Classificação concluída!")
    print(f"   Distribuição dos estados:")
    for state, count in sorted(state_counts.items(), key=lambda x: -x[1]):
        pct = count / len(trades) * 100
        print(f"     {state:<16}: {count:>5} trades ({pct:.1f}%)")
    
    # --- PASSO 4: Análise cruzada SM × Estado ---
    print("\n[4/5] Analisando performance por SM × Estado Brooks...")
    
    df_trades = pd.DataFrame(trade_classifications)
    
    # Tabela: PnL por SM × Estado
    pivot_pnl = df_trades.pivot_table(
        values='net_pnl', 
        index='sm_family', 
        columns='brooks_state', 
        aggfunc='sum',
        fill_value=0
    )
    
    # Tabela: Contagem de trades por SM × Estado
    pivot_count = df_trades.pivot_table(
        values='net_pnl', 
        index='sm_family', 
        columns='brooks_state', 
        aggfunc='count',
        fill_value=0
    )
    
    # Tabela: PnL médio por trade (SM × Estado)
    pivot_avg = df_trades.pivot_table(
        values='net_pnl', 
        index='sm_family', 
        columns='brooks_state', 
        aggfunc='mean',
        fill_value=0
    )
    
    print("\n=== PnL TOTAL POR SM × ESTADO (R$) ===")
    print(pivot_pnl.round(2).to_string())
    
    print("\n=== TRADES POR SM × ESTADO ===")
    print(pivot_count.to_string())
    
    print("\n=== PnL MÉDIO POR TRADE (R$) ===")
    print(pivot_avg.round(2).to_string())
    
    # --- PASSO 5: Construir Matriz de Permissão ---
    print("\n[5/5] Construindo Matriz de Permissão...")
    
    # Critério: Se o PnL médio por trade é NEGATIVO naquele estado, VETAR
    # Se é positivo, PERMITIR
    permission_matrix = {}
    
    for sm in pivot_avg.index:
        permission_matrix[sm] = {}
        for state in pivot_avg.columns:
            avg_pnl = pivot_avg.loc[sm, state]
            count = pivot_count.loc[sm, state] if sm in pivot_count.index and state in pivot_count.columns else 0
            
            # Só vetar se tiver amostra suficiente (>= 10 trades) E PnL médio negativo
            if count >= 10 and avg_pnl < 0:
                permission_matrix[sm][state] = 'VETAR'
            elif count < 10:
                permission_matrix[sm][state] = 'AMOSTRA_INSUF'
            else:
                permission_matrix[sm][state] = 'PERMITIR'
    
    print("\n=== MATRIZ DE PERMISSÃO ===")
    print("(VETAR = PnL médio negativo com >= 10 trades)")
    states_order = ['SPIKE', 'SMALL_PULLBACK', 'BROAD_CHANNEL', 'TIGHT_TR', 'BROAD_TR', 'CLIMAX']
    header = f"{'SM':<6}" + "".join(f"{s:<16}" for s in states_order)
    print(header)
    print("-" * len(header))
    for sm in sorted(permission_matrix.keys()):
        row = f"{sm:<6}"
        for state in states_order:
            val = permission_matrix[sm].get(state, 'N/A')
            row += f"{val:<16}"
        print(row)
    
    # --- SIMULAÇÃO: Aplicar Matriz como filtro ---
    print("\n=== SIMULAÇÃO: RESULTADO COM MATRIZ DE PERMISSÃO ===")
    
    # Filtrar trades vetados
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
    
    print(f"\n  Trades totais (baseline): {len(trade_classifications)}")
    print(f"  Trades permitidos:        {len(trades_permitidos)}")
    print(f"  Trades vetados:           {len(trades_vetados)}")
    print(f"\n  PnL Baseline:             R$ {pnl_baseline:,.2f}")
    print(f"  PnL Com Matriz:           R$ {pnl_com_matriz:,.2f}")
    print(f"  PnL dos Vetados:          R$ {pnl_vetados:,.2f}")
    print(f"  Ganho (Delta):            R$ {pnl_com_matriz - pnl_baseline:,.2f}")
    
    # Profit Factor com matriz
    winners_matriz = sum(tc['net_pnl'] for tc in trades_permitidos if tc['net_pnl'] > 0)
    losers_matriz = abs(sum(tc['net_pnl'] for tc in trades_permitidos if tc['net_pnl'] <= 0))
    pf_matriz = winners_matriz / losers_matriz if losers_matriz > 0 else 99
    
    winners_base = sum(tc['net_pnl'] for tc in trade_classifications if tc['net_pnl'] > 0)
    losers_base = abs(sum(tc['net_pnl'] for tc in trade_classifications if tc['net_pnl'] <= 0))
    pf_base = winners_base / losers_base if losers_base > 0 else 99
    
    print(f"\n  PF Baseline:              {pf_base:.3f}")
    print(f"  PF Com Matriz:            {pf_matriz:.3f}")
    
    # Max Drawdown com matriz
    equity = 0
    peak = 0
    max_dd = 0
    for tc in trades_permitidos:
        equity += tc['net_pnl']
        if equity > peak:
            peak = equity
        dd = peak - equity
        if dd > max_dd:
            max_dd = dd
    
    print(f"  Max DD Com Matriz:        R$ {max_dd:,.2f}")
    
    # Meses positivos
    monthly_pnl = defaultdict(float)
    for tc in trades_permitidos:
        month_key = tc['entry_date'][:7]  # YYYY-MM
        monthly_pnl[month_key] += tc['net_pnl']
    
    months_positive = sum(1 for v in monthly_pnl.values() if v > 0)
    months_total = len(monthly_pnl)
    print(f"  Meses Positivos:          {months_positive}/{months_total}")
    
    # --- SALVAR RESULTADOS ---
    results = {
        'distribuicao_estados': dict(state_counts),
        'pnl_por_sm_estado': pivot_pnl.to_dict(),
        'trades_por_sm_estado': pivot_count.to_dict(),
        'avg_pnl_por_sm_estado': pivot_avg.to_dict(),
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
            'max_dd_com_matriz': max_dd,
            'meses_positivos': months_positive,
            'meses_total': months_total,
        },
        'trades_classificados': trade_classifications,
    }
    
    output_path = '/home/ubuntu/projeto_trading/etapa9_analise_brooks_states_resultado.json'
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n  Resultados salvos em: {output_path}")
    print("\n" + "=" * 70)
    print("ANÁLISE CONCLUÍDA")
    print("=" * 70)


if __name__ == '__main__':
    main()
