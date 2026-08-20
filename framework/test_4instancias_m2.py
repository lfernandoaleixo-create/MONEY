"""
Teste RÁPIDO: Rodar as 4 instâncias WDO lucrativas no M2.
Ajuste proporcional dos thresholds (M2 = M5/2.5 em termos de range por barra).

As 4 instâncias:
- SM1_2 (Clássica): Candle de força → entrada no pullback
- SM5_2 (Segunda Barra): Padrão de 2 barras
- SM12_1 (TFO): Spike nas primeiras barras
- SM12_3 (Spike & Channel): Pullback após spike

Período: Jul-Dez/2023 (mesmo período da nova S/R).
"""
import sys, numpy as np, pandas as pd
from datetime import date, time as dtime
from collections import defaultdict
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

df_m2 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m2/WDO_2023_M2.parquet')
df_m2['_date'] = pd.to_datetime(df_m2['date']).dt.date
df_m5 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet')
df_m5['_date'] = pd.to_datetime(df_m5['date']).dt.date if not isinstance(df_m5['date'].iloc[0], date) else df_m5['date']

start_date = date(2023, 7, 3)
end_date = date(2023, 12, 28)

# ===================================================================
# SIMULAÇÃO SIMPLIFICADA DAS 4 INSTÂNCIAS
# Extraímos a ESSÊNCIA de cada setup e rodamos no M2 e M5
# ===================================================================

def simulate_sm1_classica(df, timeframe, bar_max):
    """SM1 Clássica: Candle de força (body >= X%, range >= Y * média 5 barras)
    Entrada: no pullback ao meio da barra de força
    Alvo: extensão 1:1 do range da barra de força
    Stop: extremo oposto da barra de força
    """
    # Parâmetros ajustados por timeframe
    if timeframe == 'M5':
        body_ratio = 0.50
        range_mult = 1.5
        min_range = 7.0
        max_daily = 5
        time_stop = 20  # barras
    else:  # M2
        body_ratio = 0.50
        range_mult = 1.5
        min_range = 3.0  # 7/2.5 ≈ 3
        max_daily = 8    # mais barras = mais oportunidades
        time_stop = 50   # 20*2.5 = 50 barras M2

    all_dates = sorted(df['_date'].unique())
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= bar_max)].sort_values('bar_number')
        if len(day_df) < 6: continue
        
        position = None
        trades_hoje = 0
        bars_in_trade = 0
        ranges_buffer = []
        
        for idx, (_, bar) in enumerate(day_df.iterrows()):
            bar_range = bar['high'] - bar['low']
            bar_body = abs(bar['close'] - bar['open'])
            ranges_buffer.append(bar_range)
            if len(ranges_buffer) > 5: ranges_buffer.pop(0)
            
            if position:
                bars_in_trade += 1
                # Time stop
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100)
                    position = None; continue
                # Stop
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100)
                    position = None; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100)
                    position = None; continue
                # Alvo
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100)
                    position = None; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100)
                    position = None; continue
                continue
            
            if trades_hoje >= max_daily: continue
            if len(ranges_buffer) < 5: continue
            
            # Detectar candle de força
            avg_range = np.mean(ranges_buffer[:-1])
            if bar_range < min_range: continue
            if avg_range > 0 and bar_range < range_mult * avg_range: continue
            if bar_range > 0 and bar_body / bar_range < body_ratio: continue
            
            # Direção
            direction = 1 if bar['close'] > bar['open'] else -1
            
            # Entrada no meio da barra, stop no extremo, alvo 1:1
            meio = (bar['high'] + bar['low']) / 2
            if direction == 1:
                entry = meio
                stop = bar['low'] - 0.5
                target = entry + (entry - stop)
            else:
                entry = meio
                stop = bar['high'] + 0.5
                target = entry - (stop - entry)
            
            position = {'dir': direction, 'entry': entry, 'stop': stop, 'target': target}
            trades_hoje += 1
            bars_in_trade = 0
    
    return trades


def simulate_sm5_segunda_barra(df, timeframe, bar_max):
    """SM5 Segunda Barra: Barra 1 fecha forte, Barra 2 confirma na mesma direção.
    Entrada: fechamento da barra 2
    Stop: mínimo das 2 barras (compra) ou máximo (venda)
    Alvo: 1.5x o risco
    """
    if timeframe == 'M5':
        body_ratio = 0.55
        min_range = 5.0
        max_daily = 3
        time_stop = 20
    else:
        body_ratio = 0.55
        min_range = 2.0
        max_daily = 5
        time_stop = 50

    all_dates = sorted(df['_date'].unique())
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= bar_max)].sort_values('bar_number')
        if len(day_df) < 3: continue
        
        position = None
        trades_hoje = 0
        bars_in_trade = 0
        prev_bar = None
        
        for _, bar in day_df.iterrows():
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100)
                    position = None; prev_bar = bar; continue
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100)
                    position = None; prev_bar = bar; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100)
                    position = None; prev_bar = bar; continue
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100)
                    position = None; prev_bar = bar; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100)
                    position = None; prev_bar = bar; continue
                prev_bar = bar; continue
            
            if trades_hoje >= max_daily or prev_bar is None:
                prev_bar = bar; continue
            
            # Barra 1 (anterior) precisa ser forte
            prev_range = prev_bar['high'] - prev_bar['low']
            prev_body = abs(prev_bar['close'] - prev_bar['open'])
            if prev_range < min_range or (prev_range > 0 and prev_body/prev_range < body_ratio):
                prev_bar = bar; continue
            
            prev_dir = 1 if prev_bar['close'] > prev_bar['open'] else -1
            
            # Barra 2 (atual) confirma na mesma direção
            bar_dir = 1 if bar['close'] > bar['open'] else -1
            if bar_dir != prev_dir:
                prev_bar = bar; continue
            
            # Entrada
            if prev_dir == 1:
                entry = bar['close']
                stop = min(prev_bar['low'], bar['low']) - 0.5
                risk = entry - stop
                target = entry + risk * 1.5
            else:
                entry = bar['close']
                stop = max(prev_bar['high'], bar['high']) + 0.5
                risk = stop - entry
                target = entry - risk * 1.5
            
            if risk <= 0: prev_bar = bar; continue
            
            position = {'dir': prev_dir, 'entry': entry, 'stop': stop, 'target': target}
            trades_hoje += 1
            bars_in_trade = 0
            prev_bar = bar
    
    return trades


def simulate_sm12_tfo(df, timeframe, bar_max):
    """SM12_1 TFO: Spike nas primeiras 6 barras do dia.
    Se as primeiras barras formam um spike forte, entra na direção.
    Stop: extremo oposto do spike
    Alvo: extensão 1:1
    """
    if timeframe == 'M5':
        spike_max_bar = 6
        min_spike_range = 15.0
        max_daily = 5
        time_stop = 15
    else:
        spike_max_bar = 15  # 6*2.5
        min_spike_range = 8.0
        max_daily = 5
        time_stop = 38

    all_dates = sorted(df['_date'].unique())
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= bar_max)].sort_values('bar_number')
        if len(day_df) < spike_max_bar + 5: continue
        
        # Detectar spike nas primeiras barras
        first_bars = day_df[day_df['bar_number'] <= spike_max_bar]
        if len(first_bars) < 3: continue
        
        spike_high = first_bars['high'].max()
        spike_low = first_bars['low'].min()
        spike_range = spike_high - spike_low
        
        if spike_range < min_spike_range: continue
        
        # Direção do spike
        spike_open = first_bars.iloc[0]['open']
        spike_close = first_bars.iloc[-1]['close']
        direction = 1 if spike_close > spike_open else -1
        
        # Entrar após o spike
        position = None
        bars_in_trade = 0
        entry_bar = spike_max_bar + 1
        
        rest_bars = day_df[day_df['bar_number'] > spike_max_bar]
        entered = False
        
        for _, bar in rest_bars.iterrows():
            if position:
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar['close'] - position['entry']) if position['dir'] == 1 else (position['entry'] - bar['close'])
                    trades.append(pts * 100)
                    position = None; continue
                if position['dir'] == 1 and bar['low'] <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100)
                    position = None; continue
                elif position['dir'] == -1 and bar['high'] >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100)
                    position = None; continue
                if position['dir'] == 1 and bar['high'] >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100)
                    position = None; continue
                elif position['dir'] == -1 and bar['low'] <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100)
                    position = None; continue
                continue
            
            if entered: continue
            
            # Entrar na primeira barra após spike
            if direction == 1:
                entry = bar['close']
                stop = spike_low - 0.5
                risk = entry - stop
                target = entry + risk
            else:
                entry = bar['close']
                stop = spike_high + 0.5
                risk = stop - entry
                target = entry - risk
            
            if risk <= 0 or risk > 20: continue
            
            position = {'dir': direction, 'entry': entry, 'stop': stop, 'target': target}
            bars_in_trade = 0
            entered = True
    
    return trades


def simulate_sm12_spike_channel(df, timeframe, bar_max):
    """SM12_3 Spike & Channel: Spike forte seguido de canal (pullback).
    Entrada no pullback (retração de 40-60% do spike).
    Stop: além do pullback
    Alvo: reteste do extremo do spike
    """
    if timeframe == 'M5':
        min_spike_range = 12.0
        spike_bars = 5
        channel_bars = 8
        max_daily = 5
        time_stop = 20
    else:
        min_spike_range = 5.0
        spike_bars = 12
        channel_bars = 20
        max_daily = 5
        time_stop = 50

    all_dates = sorted(df['_date'].unique())
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    trades = []
    for current_date in analysis_dates:
        day_df = df[(df['_date'] == current_date) & (df['bar_number'] <= bar_max)].sort_values('bar_number')
        if len(day_df) < spike_bars + channel_bars + 5: continue
        
        position = None
        bars_in_trade = 0
        trades_hoje = 0
        
        bars_list = day_df.values.tolist()
        cols = {c: i for i, c in enumerate(day_df.columns)}
        
        for i in range(spike_bars, len(bars_list) - 1):
            if position:
                bar_h = bars_list[i][cols['high']]
                bar_l = bars_list[i][cols['low']]
                bar_c = bars_list[i][cols['close']]
                bars_in_trade += 1
                if bars_in_trade >= time_stop:
                    pts = (bar_c - position['entry']) if position['dir'] == 1 else (position['entry'] - bar_c)
                    trades.append(pts * 100)
                    position = None; continue
                if position['dir'] == 1 and bar_l <= position['stop']:
                    trades.append((position['stop'] - position['entry']) * 100)
                    position = None; continue
                elif position['dir'] == -1 and bar_h >= position['stop']:
                    trades.append((position['entry'] - position['stop']) * 100)
                    position = None; continue
                if position['dir'] == 1 and bar_h >= position['target']:
                    trades.append((position['target'] - position['entry']) * 100)
                    position = None; continue
                elif position['dir'] == -1 and bar_l <= position['target']:
                    trades.append((position['entry'] - position['target']) * 100)
                    position = None; continue
                continue
            
            if trades_hoje >= max_daily: continue
            
            # Verificar spike nas últimas spike_bars barras
            window = bars_list[max(0, i-spike_bars):i]
            if len(window) < spike_bars: continue
            
            w_highs = [b[cols['high']] for b in window]
            w_lows = [b[cols['low']] for b in window]
            spike_h = max(w_highs)
            spike_l = min(w_lows)
            spike_range = spike_h - spike_l
            
            if spike_range < min_spike_range: continue
            
            # Direção do spike
            w_open = window[0][cols['open']]
            w_close = window[-1][cols['close']]
            direction = 1 if w_close > w_open else -1
            
            # Verificar pullback (retração 40-60%)
            current_close = bars_list[i][cols['close']]
            if direction == 1:
                retrace = (spike_h - current_close) / spike_range
                if 0.30 <= retrace <= 0.65:
                    entry = current_close
                    stop = spike_l - 0.5
                    target = spike_h
                    risk = entry - stop
                    if risk > 0 and risk < 15:
                        position = {'dir': 1, 'entry': entry, 'stop': stop, 'target': target}
                        trades_hoje += 1; bars_in_trade = 0
            else:
                retrace = (current_close - spike_l) / spike_range
                if 0.30 <= retrace <= 0.65:
                    entry = current_close
                    stop = spike_h + 0.5
                    target = spike_l
                    risk = stop - entry
                    if risk > 0 and risk < 15:
                        position = {'dir': -1, 'entry': entry, 'stop': stop, 'target': target}
                        trades_hoje += 1; bars_in_trade = 0
    
    return trades


# ===== RODAR TODAS =====
print('=' * 100)
print('  4 INSTÂNCIAS WDO: M5 vs M2 — Jul-Dez/2023')
print('=' * 100)
print()

strategies = [
    ('SM1_2 Clássica', simulate_sm1_classica),
    ('SM5_2 Segunda Barra', simulate_sm5_segunda_barra),
    ('SM12_1 TFO', simulate_sm12_tfo),
    ('SM12_3 Spike&Channel', simulate_sm12_spike_channel),
]

print(f'  {"Instância":<22} | {"TF":>3} | {"Trades":>6} | {"T/dia":>5} | {"PnL":>10} | {"WR":>5} | {"PtsW":>5} | {"PtsL":>5} | {"RR":>4} | {"PF":>4}')
print(f'  {"-"*22}-+-{"-"*3}-+-{"-"*6}-+-{"-"*5}-+-{"-"*10}-+-{"-"*5}-+-{"-"*5}-+-{"-"*5}-+-{"-"*4}-+-{"-"*4}')

total_m5 = 0
total_m2 = 0
dias = len([d for d in sorted(df_m5['_date'].unique()) if start_date <= d <= end_date])

for name, sim_func in strategies:
    for tf, df_tf, bar_max in [('M5', df_m5, 36), ('M2', df_m2, 90)]:
        trades = sim_func(df_tf, tf, bar_max)
        if not trades or len(trades) < 5:
            print(f'  {name:<22} | {tf:>3} | {"<5":>6}')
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
        
        if tf == 'M5': total_m5 += pnl
        else: total_m2 += pnl
        
        emoji = '✅' if pnl > 0 else '❌'
        print(f'  {emoji}{name:<21} | {tf:>3} | {len(trades):>6} | {len(trades)/dias:>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {pts_w:>5.1f} | {pts_l:>5.1f} | {rr:>4.2f} | {pf:>4.2f}')

print()
print(f'  TOTAL M5: R$ {total_m5:,.0f}')
print(f'  TOTAL M2: R$ {total_m2:,.0f}')
print(f'  Diferença: R$ {total_m2 - total_m5:+,.0f}')
