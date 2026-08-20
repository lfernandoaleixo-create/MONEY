"""
Simulação S/R WDO M1 com FLUXO ACUMULADO inteligente.
Em vez de sair por delta de uma barra isolada (>= 1500 contra),
monitora o momentum do fluxo acumulado desde a entrada.

CONCEITO:
- Ao entrar, acumula delta barra a barra
- Fluxo crescente = trade vivo
- Saída por fluxo: quando o acumulado REVERTER de forma consistente
  (pico do fluxo - fluxo atual > threshold = momentum perdido)

Período: Jul-Dez/2023, manhã 9-12.
"""
import sys, numpy as np, pandas as pd
from datetime import date
from collections import defaultdict
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.zone_engine_m1 import ZoneEngineM1

# Carregar dados M1
df_m1 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m1/WDO_2023_M1.parquet')
df_m1['_date'] = pd.to_datetime(df_m1['date']).dt.date

MEDIANA_VOL_M1 = df_m1[df_m1['volume'] > 0]['volume'].median()
print(f"Mediana volume M1: {MEDIANA_VOL_M1:.0f}")

start_date = date(2023, 7, 3)
end_date = date(2023, 12, 28)
BAR_MAX = 180
DELTA_T = 300
VOL_T = 2.0


def run_sim_fluxo_acumulado(df, start_date, end_date, fluxo_reversal_threshold):
    """
    Simulação com saída por reversão de fluxo acumulado.
    
    fluxo_reversal_threshold: quanto o fluxo precisa cair do pico para sair.
    Ex: 1500 = se o fluxo acumulado cair 1500 do pico máximo, sai.
    """
    all_dates = sorted(df['_date'].unique())
    pre_dates = [d for d in all_dates if d < start_date][-20:]
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    engine = ZoneEngineM1(lookback_days=20)
    for d in pre_dates:
        day_df = df[df['_date'] == d].sort_values('bar_number')
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta'], 'bar_number': r['bar_number']} 
                    for _, r in day_df.iterrows()]
        engine.on_new_day(day_bars, day_date=d)
    
    trades = []
    trades_por_mes = defaultdict(list)
    
    for day_idx, current_date in enumerate(analysis_dates):
        day_df = df[(df['_date'] == current_date)].sort_values('bar_number')
        manha_df = day_df[day_df['bar_number'] <= BAR_MAX]
        if len(day_df) == 0: continue
        
        if day_idx > 0:
            prev_date = analysis_dates[day_idx - 1]
            prev_df = df[df['_date'] == prev_date].sort_values('bar_number')
            if len(prev_df) > 0:
                prev_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                              'volume': r['volume'], 'delta': r['delta'], 'bar_number': r['bar_number']} 
                             for _, r in prev_df.iterrows()]
                engine.on_new_day(prev_bars, day_date=prev_date)
        
        position = None
        trades_hoje = 0
        cooldown_until = 0
        
        # Estado do fluxo acumulado do trade
        trade_cum_delta = 0
        trade_peak_delta = 0
        
        for _, bar in manha_df.iterrows():
            bar_num = bar['bar_number']
            if bar_num < 2: continue
            
            current_price = bar['close']
            delta = bar.get('delta', 0)
            volume = bar.get('volume', 0)
            bar_body = abs(bar['close'] - bar['open'])
            
            zones = engine.get_zones(current_price)
            proximity, closest_zone = engine.classify_proximity(current_price)
            
            # Gerenciar posição aberta
            if position:
                pos = position
                closed = False
                
                # Acumular fluxo do trade
                if pos['direction'] == 'long':
                    trade_cum_delta += delta  # Delta positivo = a favor
                else:
                    trade_cum_delta += (-delta)  # Para short, invertemos
                
                # Atualizar pico
                if trade_cum_delta > trade_peak_delta:
                    trade_peak_delta = trade_cum_delta
                
                # STOP TÉCNICO (zona rompida com corpo)
                if pos['direction'] == 'long':
                    if bar['close'] < pos['entry_zone'] - 3.0 and bar['close'] < bar['open'] and bar_body >= 1.5:
                        pnl = (bar['close'] - pos['entry_price']) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'stop'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                elif pos['direction'] == 'short':
                    if bar['close'] > pos['entry_zone'] + 3.0 and bar['close'] > bar['open'] and bar_body >= 1.5:
                        pnl = (pos['entry_price'] - bar['close']) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'stop'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                
                if not closed:
                    # ALVO: próxima zona oposta
                    if pos['direction'] == 'long' and pos['target'] > 0:
                        if bar['high'] >= pos['target']:
                            pnl = (pos['target'] - pos['entry_price']) * 100
                            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'alvo'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                            position = None; closed = True
                    elif pos['direction'] == 'short' and pos['target'] > 0:
                        if bar['low'] <= pos['target']:
                            pnl = (pos['entry_price'] - pos['target']) * 100
                            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'alvo'})
                            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                            position = None; closed = True
                
                if not closed:
                    # SAÍDA POR REVERSÃO DE FLUXO ACUMULADO
                    # O fluxo caiu do pico mais que o threshold = momentum perdido
                    fluxo_drawdown = trade_peak_delta - trade_cum_delta
                    if fluxo_drawdown >= fluxo_reversal_threshold:
                        pnl = ((bar['close'] - pos['entry_price']) if pos['direction'] == 'long' else (pos['entry_price'] - bar['close'])) * 100
                        trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'fluxo_reverteu'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
                        position = None; closed = True
                
                if not closed:
                    # STOP MAX (segurança)
                    if (pos['direction'] == 'long' and (pos['entry_price'] - bar['low']) > 15) or \
                       (pos['direction'] == 'short' and (bar['high'] - pos['entry_price']) > 15):
                        trades.append({'date': current_date, 'pnl': -1500, 'result': 'loss', 'exit': 'stop_max'})
                        trades_por_mes[current_date.strftime('%Y-%m')].append(-1500)
                        position = None; closed = True
                
                continue
            
            # NOVA ENTRADA
            if trades_hoje >= 10 or bar_num <= cooldown_until: continue
            if proximity not in ('na_zona_suporte', 'na_zona_resistencia'): continue
            if closest_zone is None: continue
            if closest_zone['weight'] < 1.5: continue
            
            volume_rel = volume / MEDIANA_VOL_M1 if MEDIANA_VOL_M1 > 0 else 0
            if volume_rel > VOL_T: continue
            
            if proximity == 'na_zona_suporte' and delta >= DELTA_T:
                resistances = sorted([z for z in zones if z['type'] == 'resistance' and z['price'] > current_price + 2], key=lambda z: z['price'])
                target = resistances[0]['price'] if resistances else current_price + 8
                
                dist_alvo = target - current_price
                dist_stop = current_price - closest_zone['price'] + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                
                position = {'direction': 'long', 'entry_price': current_price, 
                           'entry_zone': closest_zone['price'], 'target': target}
                trades_hoje += 1
                cooldown_until = bar_num + 2
                trade_cum_delta = delta  # Começa com o delta da barra de entrada
                trade_peak_delta = delta
                
            elif proximity == 'na_zona_resistencia' and delta <= -DELTA_T:
                supports = sorted([z for z in zones if z['type'] == 'support' and z['price'] < current_price - 2], key=lambda z: z['price'], reverse=True)
                target = supports[0]['price'] if supports else current_price - 8
                
                dist_alvo = current_price - target
                dist_stop = closest_zone['price'] - current_price + 3.0
                if dist_stop > 0 and dist_alvo / dist_stop < 1.0: continue
                
                position = {'direction': 'short', 'entry_price': current_price,
                           'entry_zone': closest_zone['price'], 'target': target}
                trades_hoje += 1
                cooldown_until = bar_num + 2
                trade_cum_delta = abs(delta)  # Para short, delta negativo é a favor
                trade_peak_delta = abs(delta)
        
        # Fechar no fim do dia
        if position:
            last = manha_df.iloc[-1]
            pnl = ((last['close'] - position['entry_price']) if position['direction'] == 'long' else (position['entry_price'] - last['close'])) * 100
            trades.append({'date': current_date, 'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss', 'exit': 'fim_dia'})
            trades_por_mes[current_date.strftime('%Y-%m')].append(pnl)
            position = None
    
    return trades, trades_por_mes, len(analysis_dates)


# ===== TESTAR DIFERENTES THRESHOLDS DE REVERSÃO =====
thresholds = [1000, 1500, 2000, 2500, 3000, 4000, 5000]

print()
print("=" * 100)
print("  TESTE FLUXO ACUMULADO — Threshold de reversão (Jul-Dez/2023, manhã 9-12)")
print("  Novo Zone Engine + Delta entrada 300 + Volume 2.0x")
print("=" * 100)
print()
print(f"  {'Threshold':>9} | {'Trades':>6} | {'T/dia':>5} | {'PnL':>10} | {'WR':>5} | {'PtsW':>5} | {'PtsL':>5} | {'RR':>4} | {'PF':>4} | {'Meses+':>6}")
print(f"  {'-'*9}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*4}-+-{'-'*4}-+-{'-'*6}")

for thresh in thresholds:
    trades, trades_mes, dias = run_sim_fluxo_acumulado(df_m1, start_date, end_date, thresh)
    if not trades or len(trades) < 20:
        continue
    
    pnl = sum(t['pnl'] for t in trades)
    wins = [t for t in trades if t['result'] == 'win']
    losses = [t for t in trades if t['result'] == 'loss']
    wr = len(wins)/len(trades)*100
    avg_w = np.mean([t['pnl'] for t in wins]) if wins else 0
    avg_l = np.mean([abs(t['pnl']) for t in losses]) if losses else 0
    pts_w = avg_w / 100
    pts_l = avg_l / 100
    rr = pts_w / pts_l if pts_l > 0 else 0
    gross_w = sum(t['pnl'] for t in wins)
    gross_l = sum(abs(t['pnl']) for t in losses)
    pf = gross_w / gross_l if gross_l > 0 else 0
    
    meses = ['2023-07', '2023-08', '2023-09', '2023-10', '2023-11', '2023-12']
    meses_pos = sum(1 for m in meses if sum(trades_mes.get(m, [])) > 0)
    
    emoji = '✅' if pnl > 0 else '❌'
    print(f"  {emoji} {thresh:>7} | {len(trades):>6} | {len(trades)/dias:>5.2f} | R${pnl:>8,.0f} | {wr:>4.1f}% | {pts_w:>5.1f} | {pts_l:>5.1f} | {rr:>4.2f} | {pf:>4.2f} | {meses_pos}/6")

# Referência
print()
print(f"  REFERÊNCIA (saída por delta isolado 1500):")
print(f"    Novo engine anterior: 1084 trades | 8.74/dia | R$23.100 | WR 43.5% | PF 1.14 | 4/6")
