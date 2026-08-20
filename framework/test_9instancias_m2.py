"""
Teste RÁPIDO: Rodar TODAS as 9 instâncias WDO no M2.
Inclui as desativadas para ver se o timeframe muda o resultado.

As 9 instâncias WDO:
1. SM1_2 (Clássica) — lucrativa
2. SM2_2 (Trade da Bunda) — desativada
3. SM3_2 (Momentum) — desativada
4. SM5_2 (Segunda Barra) — lucrativa
5. SM8_2 (Range Fader) — desativada
6. SM9_2 (Breakout) — desativada
7. SM12_1 (TFO) — lucrativa
8. SM12_3 (Spike & Channel) — lucrativa
9. SM12_4 (Micro Canal) — desativada

Período: Jul-Dez/2023, manhã 9-12.
"""
import sys, numpy as np, pandas as pd
from datetime import date
from collections import defaultdict
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

df_m2 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m2/WDO_2023_M2.parquet')
df_m2['_date'] = pd.to_datetime(df_m2['date']).dt.date

start_date = date(2023, 7, 3)
end_date = date(2023, 12, 28)
BAR_MAX = 90  # Manhã até 12h no M2
dias = len([d for d in sorted(df_m2['_date'].unique()) if start_date <= d <= end_date])

all_dates = sorted(df_m2['_date'].unique())
analysis_dates = [d for d in all_dates if start_date <= d <= end_date]


# ===================================================================
# SIMULAÇÕES SIMPLIFICADAS — Essência de cada setup no M2
# ===================================================================

def sim_sm1_classica(df):
    """SM1 Clássica: Candle de força → entrada no meio → alvo 1:1"""
    body_ratio = 0.50; min_range = 3.0; range_mult = 1.5; max_daily = 8; time_stop = 50
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= BAR_MAX)].sort_values('bar_number')
        if len(day_df) < 6: continue
        position = None; trades_hoje = 0; bars_in_trade = 0; ranges_buffer = []
        for _, bar in day_df.iterrows():
            bar_range = bar['high'] - bar['low']; bar_body = abs(bar['close'] - bar['open'])
            ranges_buffer.append(bar_range)
            if len(ranges_buffer) > 5: ranges_buffer.pop(0)
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100); position = None; continue
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100); position = None; continue
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100); position = None; continue
                continue
            if trades_hoje >= max_daily or len(ranges_buffer) < 5: continue
            avg_range = np.mean(ranges_buffer[:-1])
            if bar_range < min_range or (avg_range > 0 and bar_range < range_mult * avg_range): continue
            if bar_range > 0 and bar_body / bar_range < body_ratio: continue
            direction = 1 if bar['close'] > bar['open'] else -1
            meio = (bar['high'] + bar['low']) / 2
            if direction == 1:
                entry = meio; stop = bar['low'] - 0.5; target = entry + (entry - stop)
            else:
                entry = meio; stop = bar['high'] + 0.5; target = entry - (stop - entry)
            position = {'dir': direction, 'entry': entry, 'stop': stop, 'target': target}
            trades_hoje += 1; bars_in_trade = 0
    return trades


def sim_sm2_trade_da_bunda(df):
    """SM2 Trade da Bunda: Barra com pavio grande (>= 60% do range) na direção contrária.
    Entrada: fechamento. Stop: extremo do pavio. Alvo: 1.5x risco."""
    min_range = 2.5; wick_ratio = 0.55; max_daily = 5; time_stop = 50
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= BAR_MAX)].sort_values('bar_number')
        if len(day_df) < 3: continue
        position = None; trades_hoje = 0; bars_in_trade = 0
        for _, bar in day_df.iterrows():
            bar_range = bar['high'] - bar['low']; bar_body = abs(bar['close'] - bar['open'])
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100); position = None; continue
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100); position = None; continue
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100); position = None; continue
                continue
            if trades_hoje >= max_daily: continue
            if bar_range < min_range: continue
            # Pavio inferior grande = compra (rejeição de baixa)
            lower_wick = min(bar['open'], bar['close']) - bar['low']
            upper_wick = bar['high'] - max(bar['open'], bar['close'])
            if bar_range > 0 and lower_wick / bar_range >= wick_ratio:
                entry = bar['close']; stop = bar['low'] - 0.5; risk = entry - stop
                if risk > 0 and risk < 10:
                    target = entry + risk * 1.5
                    position = {'dir': 1, 'entry': entry, 'stop': stop, 'target': target}
                    trades_hoje += 1; bars_in_trade = 0
            elif bar_range > 0 and upper_wick / bar_range >= wick_ratio:
                entry = bar['close']; stop = bar['high'] + 0.5; risk = stop - entry
                if risk > 0 and risk < 10:
                    target = entry - risk * 1.5
                    position = {'dir': -1, 'entry': entry, 'stop': stop, 'target': target}
                    trades_hoje += 1; bars_in_trade = 0
    return trades


def sim_sm3_momentum(df):
    """SM3 Momentum: 3 barras consecutivas na mesma direção.
    Entrada: fechamento da 3ª. Stop: mínimo das 3 (compra). Alvo: extensão."""
    min_body = 1.0; max_daily = 5; time_stop = 50
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= BAR_MAX)].sort_values('bar_number')
        if len(day_df) < 5: continue
        position = None; trades_hoje = 0; bars_in_trade = 0; bar_list = []
        for _, bar in day_df.iterrows():
            bar_list.append(bar)
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100); position = None; continue
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100); position = None; continue
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100); position = None; continue
                continue
            if trades_hoje >= max_daily or len(bar_list) < 3: continue
            b1, b2, b3 = bar_list[-3], bar_list[-2], bar_list[-1]
            # 3 barras de alta
            if (b1['close'] > b1['open'] + min_body and b2['close'] > b2['open'] + min_body and b3['close'] > b3['open'] + min_body):
                entry = b3['close']; stop = min(b1['low'], b2['low'], b3['low']) - 0.5
                risk = entry - stop
                if 0 < risk < 12:
                    target = entry + risk * 1.2
                    position = {'dir': 1, 'entry': entry, 'stop': stop, 'target': target}
                    trades_hoje += 1; bars_in_trade = 0
            # 3 barras de baixa
            elif (b1['close'] < b1['open'] - min_body and b2['close'] < b2['open'] - min_body and b3['close'] < b3['open'] - min_body):
                entry = b3['close']; stop = max(b1['high'], b2['high'], b3['high']) + 0.5
                risk = stop - entry
                if 0 < risk < 12:
                    target = entry - risk * 1.2
                    position = {'dir': -1, 'entry': entry, 'stop': stop, 'target': target}
                    trades_hoje += 1; bars_in_trade = 0
    return trades


def sim_sm5_segunda_barra(df):
    """SM5 Segunda Barra: Barra 1 forte + Barra 2 confirma."""
    body_ratio = 0.55; min_range = 2.0; max_daily = 5; time_stop = 50
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= BAR_MAX)].sort_values('bar_number')
        if len(day_df) < 3: continue
        position = None; trades_hoje = 0; bars_in_trade = 0; prev_bar = None
        for _, bar in day_df.iterrows():
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100); position = None; prev_bar = bar; continue
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100); position = None; prev_bar = bar; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100); position = None; prev_bar = bar; continue
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100); position = None; prev_bar = bar; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100); position = None; prev_bar = bar; continue
                prev_bar = bar; continue
            if trades_hoje >= max_daily or prev_bar is None: prev_bar = bar; continue
            prev_range = prev_bar['high'] - prev_bar['low']
            prev_body = abs(prev_bar['close'] - prev_bar['open'])
            if prev_range < min_range or (prev_range > 0 and prev_body/prev_range < body_ratio): prev_bar = bar; continue
            prev_dir = 1 if prev_bar['close'] > prev_bar['open'] else -1
            bar_dir = 1 if bar['close'] > bar['open'] else -1
            if bar_dir != prev_dir: prev_bar = bar; continue
            if prev_dir == 1:
                entry = bar['close']; stop = min(prev_bar['low'], bar['low']) - 0.5
                risk = entry - stop; target = entry + risk * 1.5
            else:
                entry = bar['close']; stop = max(prev_bar['high'], bar['high']) + 0.5
                risk = stop - entry; target = entry - risk * 1.5
            if risk <= 0 or risk > 12: prev_bar = bar; continue
            position = {'dir': prev_dir, 'entry': entry, 'stop': stop, 'target': target}
            trades_hoje += 1; bars_in_trade = 0; prev_bar = bar
    return trades


def sim_sm8_range_fader(df):
    """SM8 Range Fader: Compra no suporte do range / vende na resistência.
    Detecta range (high/low das últimas 30 barras) e opera nos extremos."""
    lookback = 30; max_daily = 5; time_stop = 50; touch_pct = 0.03
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= BAR_MAX)].sort_values('bar_number')
        if len(day_df) < lookback + 5: continue
        position = None; trades_hoje = 0; bars_in_trade = 0; bar_list = []
        for _, bar in day_df.iterrows():
            bar_list.append(bar)
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100); position = None; continue
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100); position = None; continue
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100); position = None; continue
                continue
            if trades_hoje >= max_daily or len(bar_list) < lookback: continue
            window = bar_list[-lookback:]
            range_high = max(b['high'] for b in window)
            range_low = min(b['low'] for b in window)
            range_size = range_high - range_low
            if range_size < 5: continue
            # Compra no suporte
            if bar['low'] <= range_low + range_size * touch_pct:
                entry = bar['close']; stop = range_low - 1.0; target = range_low + range_size * 0.5
                risk = entry - stop
                if 0 < risk < 10:
                    position = {'dir': 1, 'entry': entry, 'stop': stop, 'target': target}
                    trades_hoje += 1; bars_in_trade = 0
            # Vende na resistência
            elif bar['high'] >= range_high - range_size * touch_pct:
                entry = bar['close']; stop = range_high + 1.0; target = range_high - range_size * 0.5
                risk = stop - entry
                if 0 < risk < 10:
                    position = {'dir': -1, 'entry': entry, 'stop': stop, 'target': target}
                    trades_hoje += 1; bars_in_trade = 0
    return trades


def sim_sm9_breakout(df):
    """SM9 Breakout: Rompimento do range das últimas 20 barras com volume."""
    lookback = 20; max_daily = 5; time_stop = 50
    MEDIANA_VOL = df[df['volume'] > 0]['volume'].median()
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= BAR_MAX)].sort_values('bar_number')
        if len(day_df) < lookback + 5: continue
        position = None; trades_hoje = 0; bars_in_trade = 0; bar_list = []
        for _, bar in day_df.iterrows():
            bar_list.append(bar)
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100); position = None; continue
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100); position = None; continue
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100); position = None; continue
                continue
            if trades_hoje >= max_daily or len(bar_list) < lookback: continue
            window = bar_list[-lookback-1:-1]
            range_high = max(b['high'] for b in window)
            range_low = min(b['low'] for b in window)
            range_size = range_high - range_low
            if range_size < 3: continue
            # Breakout para cima com volume
            if bar['close'] > range_high and bar.get('volume', 0) > MEDIANA_VOL * 1.3:
                entry = bar['close']; stop = range_high - range_size * 0.3
                risk = entry - stop; target = entry + risk * 1.5
                if 0 < risk < 12:
                    position = {'dir': 1, 'entry': entry, 'stop': stop, 'target': target}
                    trades_hoje += 1; bars_in_trade = 0
            # Breakout para baixo com volume
            elif bar['close'] < range_low and bar.get('volume', 0) > MEDIANA_VOL * 1.3:
                entry = bar['close']; stop = range_low + range_size * 0.3
                risk = stop - entry; target = entry - risk * 1.5
                if 0 < risk < 12:
                    position = {'dir': -1, 'entry': entry, 'stop': stop, 'target': target}
                    trades_hoje += 1; bars_in_trade = 0
    return trades


def sim_sm12_tfo(df):
    """SM12_1 TFO: Spike nas primeiras barras do dia."""
    spike_max_bar = 15; min_spike_range = 8.0; max_daily = 5; time_stop = 38
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= BAR_MAX)].sort_values('bar_number')
        if len(day_df) < spike_max_bar + 5: continue
        first_bars = day_df[day_df['bar_number'] <= spike_max_bar]
        if len(first_bars) < 3: continue
        spike_high = first_bars['high'].max(); spike_low = first_bars['low'].min()
        spike_range = spike_high - spike_low
        if spike_range < min_spike_range: continue
        spike_open = first_bars.iloc[0]['open']; spike_close = first_bars.iloc[-1]['close']
        direction = 1 if spike_close > spike_open else -1
        position = None; bars_in_trade = 0; entered = False
        for _, bar in day_df[day_df['bar_number'] > spike_max_bar].iterrows():
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100); position = None; continue
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100); position = None; continue
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100); position = None; continue
                continue
            if entered: continue
            if direction == 1:
                entry = bar['close']; stop = spike_low - 0.5; risk = entry - stop; target = entry + risk
            else:
                entry = bar['close']; stop = spike_high + 0.5; risk = stop - entry; target = entry - risk
            if risk <= 0 or risk > 20: continue
            position = {'dir': direction, 'entry': entry, 'stop': stop, 'target': target}
            bars_in_trade = 0; entered = True
    return trades


def sim_sm12_spike_channel(df):
    """SM12_3 Spike & Channel: Spike + pullback 40-60%."""
    min_spike_range = 5.0; spike_bars = 12; max_daily = 5; time_stop = 50
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= BAR_MAX)].sort_values('bar_number')
        if len(day_df) < spike_bars + 10: continue
        position = None; trades_hoje = 0; bars_in_trade = 0
        bars_list = list(day_df.itertuples(index=False))
        for i in range(spike_bars, len(bars_list)):
            bar = bars_list[i]
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar.close - position['entry']) if position['dir'] == 1 else (position['entry'] - bar.close)
                    trades.append(pts * 100); position = None; continue
                if position['dir'] == 1 and bar.low <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar.high >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100); position = None; continue
                if position['dir'] == 1 and bar.high >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar.low <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100); position = None; continue
                continue
            if trades_hoje >= max_daily: continue
            window = bars_list[max(0, i-spike_bars):i]
            if len(window) < spike_bars: continue
            spike_h = max(b.high for b in window); spike_l = min(b.low for b in window)
            spike_range = spike_h - spike_l
            if spike_range < min_spike_range: continue
            w_open = window[0].open; w_close = window[-1].close
            direction = 1 if w_close > w_open else -1
            if direction == 1:
                retrace = (spike_h - bar.close) / spike_range
                if 0.30 <= retrace <= 0.65:
                    entry = bar.close; stop = spike_l - 0.5; target = spike_h
                    risk = entry - stop
                    if 0 < risk < 15:
                        position = {'dir': 1, 'entry': entry, 'stop': stop, 'target': target}
                        trades_hoje += 1; bars_in_trade = 0
            else:
                retrace = (bar.close - spike_l) / spike_range
                if 0.30 <= retrace <= 0.65:
                    entry = bar.close; stop = spike_h + 0.5; target = spike_l
                    risk = stop - entry
                    if 0 < risk < 15:
                        position = {'dir': -1, 'entry': entry, 'stop': stop, 'target': target}
                        trades_hoje += 1; bars_in_trade = 0
    return trades


def sim_sm12_micro_canal(df):
    """SM12_4 Micro Canal: 5+ barras formando canal estreito, entrada no rompimento."""
    canal_bars = 10; max_range_pct = 0.4; max_daily = 5; time_stop = 50
    MEDIANA_VOL = df[df['volume'] > 0]['volume'].median()
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= BAR_MAX)].sort_values('bar_number')
        if len(day_df) < canal_bars + 5: continue
        position = None; trades_hoje = 0; bars_in_trade = 0; bar_list = []
        for _, bar in day_df.iterrows():
            bar_list.append(bar)
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100); position = None; continue
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100); position = None; continue
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100); position = None; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100); position = None; continue
                continue
            if trades_hoje >= max_daily or len(bar_list) < canal_bars: continue
            window = bar_list[-canal_bars:]
            canal_high = max(b['high'] for b in window)
            canal_low = min(b['low'] for b in window)
            canal_range = canal_high - canal_low
            # Canal estreito: range < 40% do range médio das barras
            avg_bar_range = np.mean([b['high'] - b['low'] for b in window])
            if avg_bar_range > 0 and canal_range > avg_bar_range * 3: continue
            if canal_range < 2: continue
            # Rompimento para cima
            if bar['close'] > canal_high and bar.get('volume', 0) > MEDIANA_VOL:
                entry = bar['close']; stop = canal_low - 0.5; risk = entry - stop
                target = entry + canal_range
                if 0 < risk < 12:
                    position = {'dir': 1, 'entry': entry, 'stop': stop, 'target': target}
                    trades_hoje += 1; bars_in_trade = 0
            elif bar['close'] < canal_low and bar.get('volume', 0) > MEDIANA_VOL:
                entry = bar['close']; stop = canal_high + 0.5; risk = stop - entry
                target = entry - canal_range
                if 0 < risk < 12:
                    position = {'dir': -1, 'entry': entry, 'stop': stop, 'target': target}
                    trades_hoje += 1; bars_in_trade = 0
    return trades


# ===== RODAR TODAS =====
print('=' * 95)
print('  9 INSTÂNCIAS WDO NO M2 — Jul-Dez/2023, manhã 9-12')
print('=' * 95)
print()
print(f'  {"Instância":<25} | {"Status":>8} | {"Trades":>6} | {"T/dia":>5} | {"PnL":>10} | {"WR":>5} | {"PtsW":>5} | {"PtsL":>5} | {"RR":>4} | {"PF":>4}')
print(f'  {"-"*25}-+-{"-"*8}-+-{"-"*6}-+-{"-"*5}-+-{"-"*10}-+-{"-"*5}-+-{"-"*5}-+-{"-"*5}-+-{"-"*4}-+-{"-"*4}')

strategies = [
    ('SM1_2 Clássica', sim_sm1_classica, 'ATIVA'),
    ('SM2_2 Trade da Bunda', sim_sm2_trade_da_bunda, 'DESATIV'),
    ('SM3_2 Momentum', sim_sm3_momentum, 'DESATIV'),
    ('SM5_2 Segunda Barra', sim_sm5_segunda_barra, 'ATIVA'),
    ('SM8_2 Range Fader', sim_sm8_range_fader, 'DESATIV'),
    ('SM9_2 Breakout', sim_sm9_breakout, 'DESATIV'),
    ('SM12_1 TFO', sim_sm12_tfo, 'ATIVA'),
    ('SM12_3 Spike&Channel', sim_sm12_spike_channel, 'ATIVA'),
    ('SM12_4 Micro Canal', sim_sm12_micro_canal, 'DESATIV'),
]

total_pnl = 0
lucrativas = []

for name, sim_func, status in strategies:
    trades = sim_func(df_m2)
    if not trades or len(trades) < 5:
        print(f'  {name:<25} | {status:>8} | {"<5":>6}')
        continue
    
    pnl = sum(trades)
    wins = [t for t in trades if t > 0]
    losses = [t for t in trades if t <= 0]
    wr = len(wins)/len(trades)*100
    avg_w = np.mean(wins) if wins else 0
    avg_l = np.mean([abs(t) for t in losses]) if losses else 0
    pts_w = avg_w / 100
    pts_l = avg_l / 100
    rr = pts_w / pts_l if pts_l > 0 else 0
    gross_w = sum(wins)
    gross_l = sum(abs(t) for t in losses)
    pf = gross_w / gross_l if gross_l > 0 else 0
    
    total_pnl += pnl
    if pnl > 0: lucrativas.append((name, pnl))
    
    emoji = '✅' if pnl > 0 else '❌'
    print(f'  {emoji}{name:<24} | {status:>8} | {len(trades):>6} | {len(trades)/dias:>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {pts_w:>5.1f} | {pts_l:>5.1f} | {rr:>4.2f} | {pf:>4.2f}')

print()
print(f'  TOTAL 9 INSTÂNCIAS M2: R$ {total_pnl:,.0f}')
print(f'  Lucrativas: {len(lucrativas)} — {", ".join(f"{n} (R${p:,.0f})" for n, p in lucrativas)}')
print()
print(f'  + Nova S/R Híbrida M1/M2: R$ 34.750')
print(f'  = TOTAL POTENCIAL: R$ {total_pnl + 34750:,.0f} em 6 meses')
