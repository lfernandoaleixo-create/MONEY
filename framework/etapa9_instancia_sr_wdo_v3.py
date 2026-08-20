"""
Instância S/R WDO V3 — Stop Técnico + Alvo na Próxima Zona + Aguenta Balanço
==============================================================================
Lógica baseada na filosofia do Fernando:
- STOP: Técnico — quando a zona de entrada ROMPE de verdade (fecha além com corpo)
- ALVO: Próxima zona do radar (não pontos fixos)
- BALANÇO: Aguentar oscilação normal de 2-3 pts sem sair
- SAÍDA POR FLUXO: Se o delta vira forte contra, sai independente do preço
- NÃO usa trailing, NÃO usa breakeven (o balanço dos HFTs tira)

Calibração: Jan-Jun/2025
"""

import sys
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.market_reader import MarketReader, MarketState, ProximidadeZona, FluxoControle, DirecaoMacro

PARQUET_WDO_2025 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2025_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

CALIBRACAO_START = date(2025, 1, 2)
CALIBRACAO_END = date(2025, 6, 30)


def run_simulation_v3(params, df_all, start_date, end_date):
    """
    V3: Stop técnico + alvo na próxima zona + gestão por fluxo.
    """
    df_all = df_all.copy()
    df_all['_date'] = pd.to_datetime(df_all['date']).dt.date
    df_all = df_all.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    all_dates = sorted(df_all['_date'].unique())
    pre_dates = [d for d in all_dates if d < start_date][-20:]
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    reader = MarketReader(asset='WDO')
    
    for d in pre_dates:
        day_df = df_all[df_all['_date'] == d]
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta']} for _, r in day_df.iterrows()]
        day_data = {'date': d, 'open': day_df.iloc[0]['open'], 'high': day_df['high'].max(),
                    'low': day_df['low'].min(), 'close': day_df.iloc[-1]['close']}
        reader.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
    
    trades = []
    
    for day_idx, current_date in enumerate(analysis_dates):
        day_df = df_all[df_all['_date'] == current_date].sort_values('bar_number')
        if len(day_df) == 0:
            continue
        
        if day_idx > 0:
            prev_date = analysis_dates[day_idx - 1]
            prev_df = df_all[df_all['_date'] == prev_date]
            if len(prev_df) > 0:
                day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                             'volume': r['volume'], 'delta': r['delta']} for _, r in prev_df.iterrows()]
                day_data = {'date': prev_date, 'open': prev_df.iloc[0]['open'],
                            'high': prev_df['high'].max(), 'low': prev_df['low'].min(),
                            'close': prev_df.iloc[-1]['close']}
                reader.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
        
        trades_hoje = 0
        cooldown_until = 0
        position = None
        entry_price = 0
        entry_bar = 0
        entry_zone_price = 0  # Preço da zona onde entramos (para stop técnico)
        target_zone_price = 0  # Preço da próxima zona (alvo)
        
        bars_list = list(day_df.iterrows())
        
        for bar_idx, (_, bar) in enumerate(bars_list):
            bar_num = bar['bar_number']
            if bar_num < 2 or bar_num > 49:
                continue
            
            bar_dict = {
                'open': bar['open'], 'high': bar['high'],
                'low': bar['low'], 'close': bar['close'],
                'volume': bar.get('volume', 20000),
                'delta': bar.get('delta', 0),
                'cum_delta': bar.get('cum_delta', 0),
                'vwap_cumulative': bar.get('vwap_cumulative', bar['close']),
                'max_single_trade': bar.get('max_single_trade', 300),
                'trades_count': bar.get('trades_count', 5000),
            }
            
            state = reader.read(bar_dict)
            delta = bar.get('delta', 0)
            bar_body = abs(bar['close'] - bar['open'])
            bar_range = bar['high'] - bar['low']
            
            # === GESTÃO DE POSIÇÃO ===
            if position is not None:
                
                # 1. STOP TÉCNICO: A zona de entrada ROMPEU?
                # Rompimento = preço FECHA além da zona com corpo significativo
                stop_triggered = False
                if position == 'long':
                    # Stop: fecha ABAIXO da zona de entrada com corpo de baixa
                    rompeu_zona = bar['close'] < entry_zone_price - params['margem_rompimento']
                    corpo_contra = bar['close'] < bar['open'] and bar_body >= params['corpo_min_rompimento']
                    if rompeu_zona and corpo_contra:
                        stop_triggered = True
                elif position == 'short':
                    # Stop: fecha ACIMA da zona de entrada com corpo de alta
                    rompeu_zona = bar['close'] > entry_zone_price + params['margem_rompimento']
                    corpo_contra = bar['close'] > bar['open'] and bar_body >= params['corpo_min_rompimento']
                    if rompeu_zona and corpo_contra:
                        stop_triggered = True
                
                if stop_triggered:
                    if position == 'long':
                        pnl = (bar['close'] - entry_price) * params['lot_size'] * 10
                    else:
                        pnl = (entry_price - bar['close']) * params['lot_size'] * 10
                    trades.append({'date': current_date, 'direction': position,
                        'entry_price': entry_price, 'exit_price': bar['close'],
                        'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss',
                        'exit_reason': 'stop_tecnico', 'bars_held': bar_num - entry_bar})
                    position = None
                    cooldown_until = bar_num + params['cooldown_barras']
                    continue
                
                # 2. ALVO: Chegou na próxima zona?
                alvo_atingido = False
                if position == 'long' and target_zone_price > 0:
                    if bar['high'] >= target_zone_price:
                        alvo_atingido = True
                        exit_price = target_zone_price
                elif position == 'short' and target_zone_price > 0:
                    if bar['low'] <= target_zone_price:
                        alvo_atingido = True
                        exit_price = target_zone_price
                
                if alvo_atingido:
                    if position == 'long':
                        pnl = (exit_price - entry_price) * params['lot_size'] * 10
                    else:
                        pnl = (entry_price - exit_price) * params['lot_size'] * 10
                    trades.append({'date': current_date, 'direction': position,
                        'entry_price': entry_price, 'exit_price': exit_price,
                        'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss',
                        'exit_reason': 'alvo_zona', 'bars_held': bar_num - entry_bar})
                    position = None
                    cooldown_until = bar_num + params['cooldown_barras']
                    continue
                
                # 3. SAÍDA POR FLUXO: Delta virou FORTE contra?
                if params['usar_saida_fluxo']:
                    if position == 'long' and delta <= -params['delta_saida_contra']:
                        # Vendedor forte apareceu — sai
                        pnl = (bar['close'] - entry_price) * params['lot_size'] * 10
                        trades.append({'date': current_date, 'direction': position,
                            'entry_price': entry_price, 'exit_price': bar['close'],
                            'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss',
                            'exit_reason': 'fluxo_contra', 'bars_held': bar_num - entry_bar})
                        position = None
                        cooldown_until = bar_num + params['cooldown_barras']
                        continue
                    elif position == 'short' and delta >= params['delta_saida_contra']:
                        pnl = (entry_price - bar['close']) * params['lot_size'] * 10
                        trades.append({'date': current_date, 'direction': position,
                            'entry_price': entry_price, 'exit_price': bar['close'],
                            'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss',
                            'exit_reason': 'fluxo_contra', 'bars_held': bar_num - entry_bar})
                        position = None
                        cooldown_until = bar_num + params['cooldown_barras']
                        continue
                
                # 4. STOP MÁXIMO DE SEGURANÇA (catástrofe)
                if position == 'long' and (entry_price - bar['low']) > params['stop_max_pts']:
                    pnl = -params['stop_max_pts'] * params['lot_size'] * 10
                    trades.append({'date': current_date, 'direction': position,
                        'entry_price': entry_price, 'exit_price': entry_price - params['stop_max_pts'],
                        'pnl': pnl, 'result': 'loss',
                        'exit_reason': 'stop_max', 'bars_held': bar_num - entry_bar})
                    position = None
                    cooldown_until = bar_num + params['cooldown_barras']
                    continue
                elif position == 'short' and (bar['high'] - entry_price) > params['stop_max_pts']:
                    pnl = -params['stop_max_pts'] * params['lot_size'] * 10
                    trades.append({'date': current_date, 'direction': position,
                        'entry_price': entry_price, 'exit_price': entry_price + params['stop_max_pts'],
                        'pnl': pnl, 'result': 'loss',
                        'exit_reason': 'stop_max', 'bars_held': bar_num - entry_bar})
                    position = None
                    cooldown_until = bar_num + params['cooldown_barras']
                    continue
                
                continue  # Aguentar o balanço — não sair
            
            # === SINAL DE ENTRADA ===
            if trades_hoje >= params['max_trades_dia']:
                continue
            if bar_num <= cooldown_until:
                continue
            
            # Condição 1: NA ZONA
            if state.proximidade_zona not in (ProximidadeZona.NA_ZONA_SUPORTE, ProximidadeZona.NA_ZONA_RESISTENCIA):
                continue
            
            # Condição 2: Zona forte
            if state.zona_mais_proxima_peso < params['zona_peso_min']:
                continue
            
            # Condição 3: Volume NÃO explosivo
            volume_rel = bar.get('volume', 20000) / 19878
            if volume_rel > params['volume_max_rel']:
                continue
            
            # Condição 4: Delta confirma
            if state.proximidade_zona == ProximidadeZona.NA_ZONA_SUPORTE:
                if delta < params['delta_min_confirmacao']:
                    continue
                
                # Encontrar PRÓXIMA ZONA acima (alvo)
                zonas_acima = [z for z in reader._zones 
                              if z['type'] == 'resistance' and z['price'] > bar['close'] + 2]
                if zonas_acima:
                    zonas_acima.sort(key=lambda z: z['price'])
                    target_zone_price = zonas_acima[0]['price']
                else:
                    target_zone_price = bar['close'] + params['alvo_default_pts']
                
                # Calcular RR projetado ANTES de entrar
                dist_alvo = target_zone_price - bar['close']
                dist_stop = bar['close'] - state.zona_mais_proxima_preco + params['margem_rompimento']
                rr_projetado = dist_alvo / dist_stop if dist_stop > 0 else 0
                if rr_projetado < params.get('rr_minimo', 1.0):
                    continue
                
                position = 'long'
                entry_price = bar['close']
                entry_bar = bar_num
                entry_zone_price = state.zona_mais_proxima_preco
                trades_hoje += 1
                
            elif state.proximidade_zona == ProximidadeZona.NA_ZONA_RESISTENCIA:
                if delta > -params['delta_min_confirmacao']:
                    continue
                
                # Encontrar PRÓXIMA ZONA abaixo (alvo)
                zonas_abaixo = [z for z in reader._zones 
                               if z['type'] == 'support' and z['price'] < bar['close'] - 2]
                if zonas_abaixo:
                    zonas_abaixo.sort(key=lambda z: z['price'], reverse=True)
                    target_zone_price = zonas_abaixo[0]['price']
                else:
                    target_zone_price = bar['close'] - params['alvo_default_pts']
                
                # Calcular RR projetado ANTES de entrar
                dist_alvo = bar['close'] - target_zone_price
                dist_stop = state.zona_mais_proxima_preco - bar['close'] + params['margem_rompimento']
                rr_projetado = dist_alvo / dist_stop if dist_stop > 0 else 0
                if rr_projetado < params.get('rr_minimo', 1.0):
                    continue
                
                position = 'short'
                entry_price = bar['close']
                entry_bar = bar_num
                entry_zone_price = state.zona_mais_proxima_preco
                trades_hoje += 1
        
        # Fechar posição no fim do dia
        if position is not None:
            last_bar = day_df.iloc[-1]
            if position == 'long':
                pnl = (last_bar['close'] - entry_price) * params['lot_size'] * 10
            else:
                pnl = (entry_price - last_bar['close']) * params['lot_size'] * 10
            trades.append({'date': current_date, 'direction': position,
                'entry_price': entry_price, 'exit_price': last_bar['close'],
                'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss',
                'exit_reason': 'time_stop', 'bars_held': 99})
            position = None
    
    # Métricas
    if not trades:
        return {'trades': [], 'pnl': 0, 'wr': 0, 'trades_dia': 0, 'n_trades': 0,
                'avg_win': 0, 'avg_loss': 0, 'rr': 0, 'monthly': {}, 'meses_positivos': 0, 'total_meses': 0}
    
    total_pnl = sum(t['pnl'] for t in trades)
    wins = [t for t in trades if t['result'] == 'win']
    losses = [t for t in trades if t['result'] == 'loss']
    wr = len(wins) / len(trades) * 100
    n_days = len(analysis_dates)
    avg_win = np.mean([t['pnl'] for t in wins]) if wins else 0
    avg_loss = np.mean([abs(t['pnl']) for t in losses]) if losses else 0
    rr = avg_win / avg_loss if avg_loss > 0 else 0
    
    monthly = defaultdict(float)
    for t in trades:
        key = f"{t['date'].year}-{t['date'].month:02d}"
        monthly[key] += t['pnl']
    
    # Razões de saída
    exit_reasons = defaultdict(int)
    for t in trades:
        exit_reasons[t.get('exit_reason', 'unknown')] += 1
    
    return {
        'trades': trades, 'pnl': total_pnl, 'wr': wr,
        'trades_dia': len(trades) / n_days, 'n_trades': len(trades),
        'avg_win': avg_win, 'avg_loss': avg_loss, 'rr': rr,
        'monthly': dict(monthly),
        'meses_positivos': sum(1 for v in monthly.values() if v > 0),
        'total_meses': len(monthly),
        'exit_reasons': dict(exit_reasons),
    }


def main():
    print("=" * 80)
    print("INSTÂNCIA S/R WDO V3 — Stop Técnico + Alvo Zona + Gestão por Fluxo")
    print("=" * 80)
    
    df_2024 = pd.read_parquet(PARQUET_WDO_2024)
    df_2025 = pd.read_parquet(PARQUET_WDO_2025)
    df_all = pd.concat([df_2024, df_2025]).reset_index(drop=True)
    
    if 'bar_number' not in df_all.columns:
        df_all['_date_tmp'] = pd.to_datetime(df_all['date']).dt.date
        df_all['bar_number'] = df_all.groupby('_date_tmp').cumcount() + 1
        df_all = df_all.drop(columns=['_date_tmp'])
    
    print(f"\n  Dados: {len(df_all)} barras")
    
    configs = [
        {'name': 'A: margem2 corpo1.5 delta500 fluxo1500',
         'margem_rompimento': 2.0, 'corpo_min_rompimento': 1.5,
         'delta_min_confirmacao': 500, 'delta_saida_contra': 1500,
         'zona_peso_min': 2.0, 'volume_max_rel': 1.5,
         'alvo_default_pts': 8.0, 'stop_max_pts': 12.0,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'usar_saida_fluxo': True},
        
        {'name': 'B: margem1.5 corpo1.0 delta300 fluxo1200',
         'margem_rompimento': 1.5, 'corpo_min_rompimento': 1.0,
         'delta_min_confirmacao': 300, 'delta_saida_contra': 1200,
         'zona_peso_min': 2.0, 'volume_max_rel': 1.5,
         'alvo_default_pts': 8.0, 'stop_max_pts': 12.0,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'usar_saida_fluxo': True},
        
        {'name': 'C: margem2.5 corpo2.0 delta500 fluxo2000',
         'margem_rompimento': 2.5, 'corpo_min_rompimento': 2.0,
         'delta_min_confirmacao': 500, 'delta_saida_contra': 2000,
         'zona_peso_min': 2.0, 'volume_max_rel': 1.5,
         'alvo_default_pts': 8.0, 'stop_max_pts': 12.0,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'usar_saida_fluxo': True},
        
        {'name': 'D: margem2 corpo1.5 delta500 SEM fluxo',
         'margem_rompimento': 2.0, 'corpo_min_rompimento': 1.5,
         'delta_min_confirmacao': 500, 'delta_saida_contra': 9999,
         'zona_peso_min': 2.0, 'volume_max_rel': 1.5,
         'alvo_default_pts': 8.0, 'stop_max_pts': 12.0,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'usar_saida_fluxo': False},
        
        {'name': 'E: margem2 corpo1.5 delta300 zona1.5 vol2.0',
         'margem_rompimento': 2.0, 'corpo_min_rompimento': 1.5,
         'delta_min_confirmacao': 300, 'delta_saida_contra': 1500,
         'zona_peso_min': 1.5, 'volume_max_rel': 2.0,
         'alvo_default_pts': 8.0, 'stop_max_pts': 12.0,
         'max_trades_dia': 10, 'cooldown_barras': 1, 'lot_size': 10,
         'usar_saida_fluxo': True},
        
        {'name': 'F: margem3 corpo2.0 delta500 stopmax15',
         'margem_rompimento': 3.0, 'corpo_min_rompimento': 2.0,
         'delta_min_confirmacao': 500, 'delta_saida_contra': 1500,
         'zona_peso_min': 2.0, 'volume_max_rel': 1.5,
         'alvo_default_pts': 10.0, 'stop_max_pts': 15.0,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'usar_saida_fluxo': True},
        
        {'name': 'G: margem2 corpo1.5 delta500 fluxo1000',
         'margem_rompimento': 2.0, 'corpo_min_rompimento': 1.5,
         'delta_min_confirmacao': 500, 'delta_saida_contra': 1000,
         'zona_peso_min': 2.0, 'volume_max_rel': 1.5,
         'alvo_default_pts': 8.0, 'stop_max_pts': 12.0,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'usar_saida_fluxo': True},
    ]
    
    print(f"\n  {'Config':<45} | {'Trades':>6} | {'T/dia':>5} | {'PnL':>10} | {'WR':>5} | {'RR':>4} | {'M+':>3}")
    print(f"  {'-'*45}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*5}-+-{'-'*4}-+-{'-'*3}")
    
    best_pnl = -999999
    best_config = None
    best_result = None
    
    for cfg in configs:
        params = {k: v for k, v in cfg.items() if k != 'name'}
        r = run_simulation_v3(params, df_all, CALIBRACAO_START, CALIBRACAO_END)
        
        emoji = "✅" if r['pnl'] > 0 else "❌"
        print(f"  {emoji} {cfg['name']:<43} | {r['n_trades']:>6} | {r['trades_dia']:>5.2f} | R${r['pnl']:>8,.0f} | {r['wr']:>4.1f}% | {r['rr']:>4.2f} | {r['meses_positivos']:>2}/{r['total_meses']}")
        
        if r['pnl'] > best_pnl:
            best_pnl = r['pnl']
            best_config = cfg
            best_result = r
    
    print(f"\n\n  MELHOR: {best_config['name']}")
    print(f"    PnL: R$ {best_pnl:,.0f} | WR: {best_result['wr']:.1f}% | RR: {best_result['rr']:.2f}")
    print(f"    Trades/dia: {best_result['trades_dia']:.2f}")
    print(f"    Razões de saída: {best_result['exit_reasons']}")
    print(f"\n  MÊS A MÊS:")
    for month, pnl in sorted(best_result['monthly'].items()):
        emoji = "✅" if pnl > 0 else "❌"
        print(f"    {emoji} {month}: R$ {pnl:,.0f}")
    
    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
