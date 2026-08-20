"""
Instância Operacional: Reversão em Suporte/Resistência — WDO
=============================================================
Lógica pura:
1. Usa o Market Reader V3 (Radar Dinâmico) para mapear zonas de briga ±40 pts
2. Quando o preço chega numa zona FORTE:
   - Se é SUPORTE + delta positivo (comprador defendendo) → COMPRA
   - Se é RESISTÊNCIA + delta negativo (vendedor defendendo) → VENDE
3. Alvo curto (5-7 pts), stop curto (3-5 pts)
4. Filtros adicionais: força mínima da zona, volume relativo, absorção

Calibração: Jan-Jun/2025 (6 meses nunca usados)
Validação: Jul-Dez/2024 ou Jul-Dez/2025

Autores: Manos e Fernando
Data: 09/08/2026
"""

import sys
import numpy as np
import pandas as pd
from datetime import date, time as dtime
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.market_reader import MarketReader, MarketState, ProximidadeZona, FluxoControle

# ============================================================
# PARÂMETROS (serão calibrados)
# ============================================================

PARAMS = {
    'alvo_pts': 6.0,           # Alvo em pontos
    'stop_pts': 4.0,           # Stop em pontos
    'zona_peso_min': 2.0,      # Peso mínimo da zona para operar
    'volume_max_rel': 1.5,     # Volume máximo relativo (acima = rompimento, não reversão)
    'delta_min_confirmacao': 500,  # Delta mínimo para confirmar direção
    'hora_inicio': dtime(9, 5),    # Início das operações
    'hora_fim': dtime(13, 0),      # Fim das operações
    'max_trades_dia': 8,       # Máximo de trades por dia
    'cooldown_barras': 3,      # Barras de espera entre trades
    'lot_size': 10,            # 10 minis
}

# ============================================================
# DADOS
# ============================================================

PARQUET_WDO_2025 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2025_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

CALIBRACAO_START = date(2025, 1, 2)
CALIBRACAO_END = date(2025, 6, 30)

# Precisamos de 20 dias antes para alimentar o Market Reader
PRE_FEED_START = date(2024, 12, 1)


def run_simulation(params, df_all, start_date, end_date, verbose=False):
    """
    Roda a simulação da instância S/R com os parâmetros dados.
    
    Returns:
        dict com trades, PnL, WR, etc.
    """
    df_all = df_all.copy()
    df_all['_date'] = pd.to_datetime(df_all['date']).dt.date
    df_all = df_all.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    all_dates = sorted(df_all['_date'].unique())
    
    # Separar período de pré-alimentação e análise
    pre_dates = [d for d in all_dates if d < start_date][-20:]
    analysis_dates = [d for d in all_dates if start_date <= d <= end_date]
    
    # Inicializar Market Reader
    reader = MarketReader(asset='WDO')
    
    # Pré-alimentar
    for d in pre_dates:
        day_df = df_all[df_all['_date'] == d]
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta']} for _, r in day_df.iterrows()]
        day_data = {'date': d, 'open': day_df.iloc[0]['open'], 'high': day_df['high'].max(),
                    'low': day_df['low'].min(), 'close': day_df.iloc[-1]['close']}
        reader.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
    
    # Simular dia a dia
    trades = []
    
    for day_idx, current_date in enumerate(analysis_dates):
        day_df = df_all[df_all['_date'] == current_date].sort_values('bar_number')
        
        if len(day_df) == 0:
            continue
        
        # Alimentar o reader com o dia anterior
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
        position = None  # None, 'long', 'short'
        entry_price = 0
        entry_bar = 0
        
        # Processar barra a barra
        for bar_idx, (_, bar) in enumerate(day_df.iterrows()):
            bar_num = bar['bar_number']
            
            # Verificar horário
            bar_time = bar.get('time_start', None)
            if bar_time is not None:
                if hasattr(bar_time, 'time'):
                    bt = bar_time.time() if hasattr(bar_time, 'time') else bar_time
                else:
                    bt = bar_time
            
            # Simplificar: usar bar_number como proxy de horário
            # Barra 1 = 9:00, cada barra = 5 min
            # hora_inicio 9:05 = barra 2, hora_fim 13:00 = barra 49
            if bar_num < 2 or bar_num > 49:
                continue
            
            # Ler estado do mercado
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
            
            # Se tem posição aberta, gerenciar
            if position is not None:
                if position == 'long':
                    # Verificar alvo
                    if bar['high'] >= entry_price + params['alvo_pts']:
                        pnl = params['alvo_pts'] * params['lot_size'] * 10  # R$10/pt * 10 minis
                        trades.append({
                            'date': current_date, 'direction': 'long',
                            'entry_price': entry_price, 'exit_price': entry_price + params['alvo_pts'],
                            'pnl': pnl, 'result': 'win', 'bars_held': bar_num - entry_bar,
                            'zona_peso': state.zona_mais_proxima_peso,
                        })
                        position = None
                        cooldown_until = bar_num + params['cooldown_barras']
                        continue
                    # Verificar stop
                    if bar['low'] <= entry_price - params['stop_pts']:
                        pnl = -params['stop_pts'] * params['lot_size'] * 10
                        trades.append({
                            'date': current_date, 'direction': 'long',
                            'entry_price': entry_price, 'exit_price': entry_price - params['stop_pts'],
                            'pnl': pnl, 'result': 'loss', 'bars_held': bar_num - entry_bar,
                            'zona_peso': state.zona_mais_proxima_peso,
                        })
                        position = None
                        cooldown_until = bar_num + params['cooldown_barras']
                        continue
                        
                elif position == 'short':
                    # Verificar alvo
                    if bar['low'] <= entry_price - params['alvo_pts']:
                        pnl = params['alvo_pts'] * params['lot_size'] * 10
                        trades.append({
                            'date': current_date, 'direction': 'short',
                            'entry_price': entry_price, 'exit_price': entry_price - params['alvo_pts'],
                            'pnl': pnl, 'result': 'win', 'bars_held': bar_num - entry_bar,
                            'zona_peso': state.zona_mais_proxima_peso,
                        })
                        position = None
                        cooldown_until = bar_num + params['cooldown_barras']
                        continue
                    # Verificar stop
                    if bar['high'] >= entry_price + params['stop_pts']:
                        pnl = -params['stop_pts'] * params['lot_size'] * 10
                        trades.append({
                            'date': current_date, 'direction': 'short',
                            'entry_price': entry_price, 'exit_price': entry_price + params['stop_pts'],
                            'pnl': pnl, 'result': 'loss', 'bars_held': bar_num - entry_bar,
                            'zona_peso': state.zona_mais_proxima_peso,
                        })
                        position = None
                        cooldown_until = bar_num + params['cooldown_barras']
                        continue
                continue  # Se tem posição, não abre outra
            
            # Sem posição — verificar sinal de entrada
            if trades_hoje >= params['max_trades_dia']:
                continue
            if bar_num <= cooldown_until:
                continue
            
            # REGRA DE ENTRADA: Preço na zona + confirmação de fluxo
            delta = bar.get('delta', 0)
            volume = bar.get('volume', 20000)
            volume_rel = volume / 19878  # Mediana WDO
            
            # Condição 1: Estar NA ZONA (dentro de 3 pts)
            if state.proximidade_zona not in (ProximidadeZona.NA_ZONA_SUPORTE, ProximidadeZona.NA_ZONA_RESISTENCIA):
                continue
            
            # Condição 2: Zona forte o suficiente
            if state.zona_mais_proxima_peso < params['zona_peso_min']:
                continue
            
            # Condição 3: Volume NÃO explosivo (se volume alto = rompimento, não reversão)
            if volume_rel > params['volume_max_rel']:
                continue
            
            # Condição 4: Delta confirma a direção da reversão
            if state.proximidade_zona == ProximidadeZona.NA_ZONA_SUPORTE:
                # No suporte: delta deve ser positivo (comprador defendendo)
                if delta >= params['delta_min_confirmacao']:
                    position = 'long'
                    entry_price = bar['close']
                    entry_bar = bar_num
                    trades_hoje += 1
                    
            elif state.proximidade_zona == ProximidadeZona.NA_ZONA_RESISTENCIA:
                # Na resistência: delta deve ser negativo (vendedor defendendo)
                if delta <= -params['delta_min_confirmacao']:
                    position = 'short'
                    entry_price = bar['close']
                    entry_bar = bar_num
                    trades_hoje += 1
        
        # Fechar posição aberta no fim do dia (time stop)
        if position is not None:
            last_bar = day_df.iloc[-1]
            if position == 'long':
                pnl = (last_bar['close'] - entry_price) * params['lot_size'] * 10
            else:
                pnl = (entry_price - last_bar['close']) * params['lot_size'] * 10
            trades.append({
                'date': current_date, 'direction': position,
                'entry_price': entry_price, 'exit_price': last_bar['close'],
                'pnl': pnl, 'result': 'win' if pnl > 0 else 'loss',
                'bars_held': last_bar['bar_number'] - entry_bar,
                'zona_peso': 0,
            })
            position = None
    
    # Calcular métricas
    if not trades:
        return {'trades': [], 'pnl': 0, 'wr': 0, 'trades_dia': 0, 'n_trades': 0}
    
    total_pnl = sum(t['pnl'] for t in trades)
    wins = [t for t in trades if t['result'] == 'win']
    losses = [t for t in trades if t['result'] == 'loss']
    wr = len(wins) / len(trades) * 100
    n_days = len(analysis_dates)
    trades_dia = len(trades) / n_days
    avg_win = np.mean([t['pnl'] for t in wins]) if wins else 0
    avg_loss = np.mean([abs(t['pnl']) for t in losses]) if losses else 0
    rr = avg_win / avg_loss if avg_loss > 0 else 0
    
    # Mês a mês
    monthly = defaultdict(float)
    for t in trades:
        key = f"{t['date'].year}-{t['date'].month:02d}"
        monthly[key] += t['pnl']
    
    return {
        'trades': trades,
        'pnl': total_pnl,
        'wr': wr,
        'trades_dia': trades_dia,
        'n_trades': len(trades),
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'rr': rr,
        'monthly': dict(monthly),
        'meses_positivos': sum(1 for v in monthly.values() if v > 0),
        'total_meses': len(monthly),
    }


def main():
    print("=" * 80)
    print("INSTÂNCIA S/R WDO — CALIBRAÇÃO Jan-Jun/2025")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/3] Carregando dados WDO 2024+2025...")
    df_2024 = pd.read_parquet(PARQUET_WDO_2024)
    df_2025 = pd.read_parquet(PARQUET_WDO_2025)
    df_all = pd.concat([df_2024, df_2025]).reset_index(drop=True)
    
    # Adicionar bar_number se não existir
    if 'bar_number' not in df_all.columns:
        df_all['_date_tmp'] = pd.to_datetime(df_all['date']).dt.date
        df_all['bar_number'] = df_all.groupby('_date_tmp').cumcount() + 1
        df_all = df_all.drop(columns=['_date_tmp'])
    
    print(f"  Total: {len(df_all)} barras")
    
    # Rodar com parâmetros base
    print("\n[2/3] Rodando simulação com parâmetros base...")
    result = run_simulation(PARAMS, df_all, CALIBRACAO_START, CALIBRACAO_END, verbose=True)
    
    print(f"\n  RESULTADO BASE (Jan-Jun/2025):")
    print(f"    Trades: {result['n_trades']} | Trades/dia: {result['trades_dia']:.2f}")
    print(f"    PnL: R$ {result['pnl']:,.0f}")
    print(f"    Win Rate: {result['wr']:.1f}%")
    print(f"    Avg Win: R$ {result['avg_win']:,.0f} | Avg Loss: R$ {result['avg_loss']:,.0f}")
    print(f"    RR: {result['rr']:.2f}")
    print(f"    Meses positivos: {result['meses_positivos']}/{result['total_meses']}")
    
    print(f"\n  MÊS A MÊS:")
    for month, pnl in sorted(result['monthly'].items()):
        emoji = "✅" if pnl > 0 else "❌"
        print(f"    {emoji} {month}: R$ {pnl:,.0f}")
    
    # Testar variações de parâmetros
    print("\n\n[3/3] Testando variações de parâmetros...")
    
    variations = [
        {'name': 'Alvo 5, Stop 3', 'alvo_pts': 5.0, 'stop_pts': 3.0},
        {'name': 'Alvo 7, Stop 4', 'alvo_pts': 7.0, 'stop_pts': 4.0},
        {'name': 'Alvo 8, Stop 5', 'alvo_pts': 8.0, 'stop_pts': 5.0},
        {'name': 'Zona peso 1.5', 'zona_peso_min': 1.5},
        {'name': 'Zona peso 3.0', 'zona_peso_min': 3.0},
        {'name': 'Delta 300', 'delta_min_confirmacao': 300},
        {'name': 'Delta 800', 'delta_min_confirmacao': 800},
        {'name': 'Volume max 1.2', 'volume_max_rel': 1.2},
        {'name': 'Volume max 2.0', 'volume_max_rel': 2.0},
        {'name': 'Max 5 trades/dia', 'max_trades_dia': 5},
        {'name': 'Max 12 trades/dia', 'max_trades_dia': 12},
        {'name': 'Sem cooldown', 'cooldown_barras': 1},
    ]
    
    print(f"\n  {'Variação':<25} | {'Trades':>6} | {'T/dia':>5} | {'PnL':>10} | {'WR':>5} | {'RR':>4} | {'M+':>3}")
    print(f"  {'-'*25}-+-{'-'*6}-+-{'-'*5}-+-{'-'*10}-+-{'-'*5}-+-{'-'*4}-+-{'-'*3}")
    
    # Resultado base primeiro
    print(f"  {'BASE (6/4/2.0/500/1.5)':<25} | {result['n_trades']:>6} | {result['trades_dia']:>5.2f} | R${result['pnl']:>8,.0f} | {result['wr']:>4.1f}% | {result['rr']:>4.2f} | {result['meses_positivos']:>2}/{result['total_meses']}")
    
    for var in variations:
        test_params = PARAMS.copy()
        for k, v in var.items():
            if k != 'name':
                test_params[k] = v
        
        r = run_simulation(test_params, df_all, CALIBRACAO_START, CALIBRACAO_END)
        print(f"  {var['name']:<25} | {r['n_trades']:>6} | {r['trades_dia']:>5.2f} | R${r['pnl']:>8,.0f} | {r['wr']:>4.1f}% | {r['rr']:>4.2f} | {r['meses_positivos']:>2}/{r['total_meses']}")
    
    print("\n" + "=" * 80)
    print("FIM DA CALIBRAÇÃO")
    print("=" * 80)


if __name__ == '__main__':
    main()
