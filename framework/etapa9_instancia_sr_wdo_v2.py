"""
Instância S/R WDO V2 — Com Confirmação de 2 Barras + Rejeição + Macro
======================================================================
Melhorias sobre V1:
1. Confirmação de 2 barras: Não entra na primeira barra que toca a zona.
   Espera que a barra seguinte CONFIRME (feche a favor da reversão).
2. Barra de rejeição: A barra que toca a zona deve ter pavio contra >= 50% do range
   (mostra que o mercado REJEITOU aquele nível).
3. Contexto macro: Só compra no suporte se macro é ALTA ou LATERAL.
   Só vende na resistência se macro é BAIXA ou LATERAL.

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


def run_simulation_v2(params, df_all, start_date, end_date):
    """Simulação V2 com confirmação, rejeição e macro."""
    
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
        
        # Alimentar reader com dia anterior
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
        
        # Variáveis do dia
        trades_hoje = 0
        cooldown_until = 0
        position = None
        entry_price = 0
        entry_bar = 0
        
        # Estado de "armamento" — espera confirmação
        armed = False
        armed_direction = None  # 'long' ou 'short'
        armed_bar = 0
        armed_zona_peso = 0
        
        bars_list = list(day_df.iterrows())
        
        for bar_idx, (_, bar) in enumerate(bars_list):
            bar_num = bar['bar_number']
            
            # Horário: barra 2 (9:05) até barra 49 (13:00)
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
            bar_range = bar['high'] - bar['low']
            
            # === GESTÃO DE POSIÇÃO ===
            if position is not None:
                if position == 'long':
                    if bar['high'] >= entry_price + params['alvo_pts']:
                        trades.append({'date': current_date, 'direction': 'long',
                            'entry_price': entry_price, 'pnl': params['alvo_pts'] * params['lot_size'] * 10,
                            'result': 'win', 'bars_held': bar_num - entry_bar})
                        position = None
                        cooldown_until = bar_num + params['cooldown_barras']
                        continue
                    if bar['low'] <= entry_price - params['stop_pts']:
                        trades.append({'date': current_date, 'direction': 'long',
                            'entry_price': entry_price, 'pnl': -params['stop_pts'] * params['lot_size'] * 10,
                            'result': 'loss', 'bars_held': bar_num - entry_bar})
                        position = None
                        cooldown_until = bar_num + params['cooldown_barras']
                        continue
                elif position == 'short':
                    if bar['low'] <= entry_price - params['alvo_pts']:
                        trades.append({'date': current_date, 'direction': 'short',
                            'entry_price': entry_price, 'pnl': params['alvo_pts'] * params['lot_size'] * 10,
                            'result': 'win', 'bars_held': bar_num - entry_bar})
                        position = None
                        cooldown_until = bar_num + params['cooldown_barras']
                        continue
                    if bar['high'] >= entry_price + params['stop_pts']:
                        trades.append({'date': current_date, 'direction': 'short',
                            'entry_price': entry_price, 'pnl': -params['stop_pts'] * params['lot_size'] * 10,
                            'result': 'loss', 'bars_held': bar_num - entry_bar})
                        position = None
                        cooldown_until = bar_num + params['cooldown_barras']
                        continue
                continue
            
            # === CONFIRMAÇÃO (barra 2) ===
            if armed and bar_num == armed_bar + 1:
                # Verificar se a barra de confirmação fecha a favor
                if armed_direction == 'long' and bar['close'] > bar['open']:
                    # Confirmou: barra de alta após toque no suporte
                    position = 'long'
                    entry_price = bar['close']
                    entry_bar = bar_num
                    trades_hoje += 1
                    armed = False
                    continue
                elif armed_direction == 'short' and bar['close'] < bar['open']:
                    # Confirmou: barra de baixa após toque na resistência
                    position = 'short'
                    entry_price = bar['close']
                    entry_bar = bar_num
                    trades_hoje += 1
                    armed = False
                    continue
                else:
                    # Não confirmou — desarma
                    armed = False
            elif armed and bar_num > armed_bar + 1:
                # Passou mais de 1 barra — desarma
                armed = False
            
            # === SINAL DE ARMAMENTO (barra 1 — toque na zona) ===
            if trades_hoje >= params['max_trades_dia']:
                continue
            if bar_num <= cooldown_until:
                continue
            if armed:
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
            
            # Condição 4: Barra de REJEIÇÃO (pavio contra >= X% do range)
            if bar_range < 0.5:  # Barra sem range = ignora
                continue
            
            if state.proximidade_zona == ProximidadeZona.NA_ZONA_SUPORTE:
                # No suporte: pavio inferior (rejeição de baixa) deve ser grande
                pavio_inferior = min(bar['open'], bar['close']) - bar['low']
                rejeicao_pct = pavio_inferior / bar_range
                
                if rejeicao_pct < params['rejeicao_min_pct']:
                    continue
                
                # Condição 5: Macro favorável (alta ou lateral)
                if params['usar_macro'] and state.direcao_macro == DirecaoMacro.BAIXA:
                    continue
                
                # Condição 6: Delta positivo (comprador presente)
                delta = bar.get('delta', 0)
                if delta < params['delta_min_confirmacao']:
                    continue
                
                # ARMA para compra
                armed = True
                armed_direction = 'long'
                armed_bar = bar_num
                armed_zona_peso = state.zona_mais_proxima_peso
                
            elif state.proximidade_zona == ProximidadeZona.NA_ZONA_RESISTENCIA:
                # Na resistência: pavio superior (rejeição de alta) deve ser grande
                pavio_superior = bar['high'] - max(bar['open'], bar['close'])
                rejeicao_pct = pavio_superior / bar_range
                
                if rejeicao_pct < params['rejeicao_min_pct']:
                    continue
                
                # Condição 5: Macro favorável (baixa ou lateral)
                if params['usar_macro'] and state.direcao_macro == DirecaoMacro.ALTA:
                    continue
                
                # Condição 6: Delta negativo (vendedor presente)
                delta = bar.get('delta', 0)
                if delta > -params['delta_min_confirmacao']:
                    continue
                
                # ARMA para venda
                armed = True
                armed_direction = 'short'
                armed_bar = bar_num
                armed_zona_peso = state.zona_mais_proxima_peso
        
        # Fechar posição no fim do dia
        if position is not None:
            last_bar = day_df.iloc[-1]
            if position == 'long':
                pnl = (last_bar['close'] - entry_price) * params['lot_size'] * 10
            else:
                pnl = (entry_price - last_bar['close']) * params['lot_size'] * 10
            trades.append({'date': current_date, 'direction': position,
                'entry_price': entry_price, 'pnl': pnl,
                'result': 'win' if pnl > 0 else 'loss', 'bars_held': 99})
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
    
    return {
        'trades': trades, 'pnl': total_pnl, 'wr': wr,
        'trades_dia': len(trades) / n_days, 'n_trades': len(trades),
        'avg_win': avg_win, 'avg_loss': avg_loss, 'rr': rr,
        'monthly': dict(monthly),
        'meses_positivos': sum(1 for v in monthly.values() if v > 0),
        'total_meses': len(monthly),
    }


def main():
    print("=" * 80)
    print("INSTÂNCIA S/R WDO V2 — Confirmação + Rejeição + Macro")
    print("=" * 80)
    
    df_2024 = pd.read_parquet(PARQUET_WDO_2024)
    df_2025 = pd.read_parquet(PARQUET_WDO_2025)
    df_all = pd.concat([df_2024, df_2025]).reset_index(drop=True)
    
    if 'bar_number' not in df_all.columns:
        df_all['_date_tmp'] = pd.to_datetime(df_all['date']).dt.date
        df_all['bar_number'] = df_all.groupby('_date_tmp').cumcount() + 1
        df_all = df_all.drop(columns=['_date_tmp'])
    
    print(f"\n  Dados: {len(df_all)} barras")
    
    # Testar múltiplas configurações
    configs = [
        {'name': 'A: 6/4 rej30% delta300 macro',
         'alvo_pts': 6.0, 'stop_pts': 4.0, 'zona_peso_min': 2.0,
         'volume_max_rel': 1.5, 'delta_min_confirmacao': 300,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'rejeicao_min_pct': 0.30, 'usar_macro': True},
        
        {'name': 'B: 5/3 rej30% delta300 macro',
         'alvo_pts': 5.0, 'stop_pts': 3.0, 'zona_peso_min': 2.0,
         'volume_max_rel': 1.5, 'delta_min_confirmacao': 300,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'rejeicao_min_pct': 0.30, 'usar_macro': True},
        
        {'name': 'C: 7/5 rej30% delta300 macro',
         'alvo_pts': 7.0, 'stop_pts': 5.0, 'zona_peso_min': 2.0,
         'volume_max_rel': 1.5, 'delta_min_confirmacao': 300,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'rejeicao_min_pct': 0.30, 'usar_macro': True},
        
        {'name': 'D: 6/4 rej20% delta300 macro',
         'alvo_pts': 6.0, 'stop_pts': 4.0, 'zona_peso_min': 2.0,
         'volume_max_rel': 1.5, 'delta_min_confirmacao': 300,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'rejeicao_min_pct': 0.20, 'usar_macro': True},
        
        {'name': 'E: 6/4 rej40% delta300 macro',
         'alvo_pts': 6.0, 'stop_pts': 4.0, 'zona_peso_min': 2.0,
         'volume_max_rel': 1.5, 'delta_min_confirmacao': 300,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'rejeicao_min_pct': 0.40, 'usar_macro': True},
        
        {'name': 'F: 6/4 rej30% delta500 macro',
         'alvo_pts': 6.0, 'stop_pts': 4.0, 'zona_peso_min': 2.0,
         'volume_max_rel': 1.5, 'delta_min_confirmacao': 500,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'rejeicao_min_pct': 0.30, 'usar_macro': True},
        
        {'name': 'G: 6/4 rej30% delta300 SEM macro',
         'alvo_pts': 6.0, 'stop_pts': 4.0, 'zona_peso_min': 2.0,
         'volume_max_rel': 1.5, 'delta_min_confirmacao': 300,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'rejeicao_min_pct': 0.30, 'usar_macro': False},
        
        {'name': 'H: 6/4 rej30% delta300 zona1.0',
         'alvo_pts': 6.0, 'stop_pts': 4.0, 'zona_peso_min': 1.0,
         'volume_max_rel': 1.5, 'delta_min_confirmacao': 300,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'rejeicao_min_pct': 0.30, 'usar_macro': True},
        
        {'name': 'I: 6/4 rej30% delta300 zona3.0',
         'alvo_pts': 6.0, 'stop_pts': 4.0, 'zona_peso_min': 3.0,
         'volume_max_rel': 1.5, 'delta_min_confirmacao': 300,
         'max_trades_dia': 8, 'cooldown_barras': 2, 'lot_size': 10,
         'rejeicao_min_pct': 0.30, 'usar_macro': True},
        
        {'name': 'J: 5/3 rej20% delta300 SEM macro',
         'alvo_pts': 5.0, 'stop_pts': 3.0, 'zona_peso_min': 1.5,
         'volume_max_rel': 2.0, 'delta_min_confirmacao': 300,
         'max_trades_dia': 10, 'cooldown_barras': 1, 'lot_size': 10,
         'rejeicao_min_pct': 0.20, 'usar_macro': False},
    ]
    
    print(f"\n  {'Config':<35} | {'Trades':>6} | {'T/dia':>5} | {'PnL':>10} | {'WR':>5} | {'RR':>4} | {'M+':>3}")
    print(f"  {'-'*35}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*5}-+-{'-'*4}-+-{'-'*3}")
    
    best_pnl = -999999
    best_config = None
    
    for cfg in configs:
        params = {k: v for k, v in cfg.items() if k != 'name'}
        r = run_simulation_v2(params, df_all, CALIBRACAO_START, CALIBRACAO_END)
        
        emoji = "✅" if r['pnl'] > 0 else "❌"
        print(f"  {emoji} {cfg['name']:<33} | {r['n_trades']:>6} | {r['trades_dia']:>5.2f} | R${r['pnl']:>8,.0f} | {r['wr']:>4.1f}% | {r['rr']:>4.2f} | {r['meses_positivos']:>2}/{r['total_meses']}")
        
        if r['pnl'] > best_pnl:
            best_pnl = r['pnl']
            best_config = cfg
            best_result = r
    
    print(f"\n\n  MELHOR CONFIGURAÇÃO: {best_config['name']}")
    print(f"    PnL: R$ {best_pnl:,.0f} | WR: {best_result['wr']:.1f}% | RR: {best_result['rr']:.2f}")
    print(f"    Trades/dia: {best_result['trades_dia']:.2f}")
    print(f"\n  MÊS A MÊS:")
    for month, pnl in sorted(best_result['monthly'].items()):
        emoji = "✅" if pnl > 0 else "❌"
        print(f"    {emoji} {month}: R$ {pnl:,.0f}")
    
    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
