"""
Validação Zonas de Briga V2 — Com densidade real de linhas
"""

import sys
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.zonas_briga_engine_v2 import ZonasBrigaEngineV2

PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)
QTY_MINIS = 10
VALOR_PONTO = 10.0  # R$ 10/ponto/mini


def main():
    print("=" * 80)
    print("VALIDAÇÃO V2: ZONAS DE BRIGA COM DENSIDADE REAL — WDO")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/3] Carregando dados...")
    df = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    df['_date'] = pd.to_datetime(df['date']).dt.date
    df = df[df['_date'] <= END_DATE].sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    # Organizar por dia
    all_dates = sorted(df['_date'].unique())
    analysis_dates = [d for d in all_dates if d >= START_DATE]
    pre_dates = [d for d in all_dates if d < START_DATE][-20:]  # 20 dias antes
    
    # Inicializar engine
    engine = ZonasBrigaEngineV2(asset='WDO')
    
    # Pré-alimentar com 20 dias anteriores
    print("\n[2/3] Pré-alimentando com 20 dias...")
    for d in pre_dates:
        day_df = df[df['_date'] == d]
        day_bars = []
        for _, bar in day_df.iterrows():
            day_bars.append({
                'open': bar['open'], 'high': bar['high'],
                'low': bar['low'], 'close': bar['close'],
                'volume': bar['volume'], 'delta': bar['delta'],
            })
        day_data = {
            'date': d,
            'open': day_df.iloc[0]['open'],
            'high': day_df['high'].max(),
            'low': day_df['low'].min(),
            'close': day_df.iloc[-1]['close'],
        }
        engine.update_day_bars(day_bars, day_data)
    
    print(f"  Zonas iniciais: {engine.zone_count} zonas fortes")
    
    # Processar dia a dia
    print("\n[3/3] Processando 18 meses...")
    
    all_trades = []
    sinais_por_dia = defaultdict(int)
    zonas_por_dia = []
    
    for day_idx, today in enumerate(analysis_dates):
        day_df = df[df['_date'] == today].sort_values('bar_number')
        
        # Limitar a 9:00-13:00 (primeiras 48 barras)
        day_df = day_df[day_df['bar_number'] <= 48]
        
        if len(day_df) == 0:
            continue
        
        zonas_por_dia.append(engine.zone_count)
        
        # Processar barra a barra
        posicao = None
        max_trades_dia = 5  # Máximo 5 trades por dia (disciplina)
        trades_hoje = 0
        
        for _, bar in day_df.iterrows():
            bar_dict = {
                'open': bar['open'], 'high': bar['high'],
                'low': bar['low'], 'close': bar['close'],
                'volume': bar['volume'], 'delta': bar['delta'],
            }
            
            # Gerenciar posição aberta
            if posicao:
                if posicao['direcao'] == 1:  # Compra
                    if bar['low'] <= posicao['stop']:
                        resultado = posicao['stop'] - posicao['entrada']
                        pnl = resultado * QTY_MINIS * VALOR_PONTO
                        all_trades.append({'date': today, 'tipo': posicao['tipo'],
                            'resultado_pts': resultado, 'pnl': pnl, 'win': False})
                        posicao = None
                        trades_hoje += 1
                    elif bar['high'] >= posicao['alvo']:
                        resultado = posicao['alvo'] - posicao['entrada']
                        pnl = resultado * QTY_MINIS * VALOR_PONTO
                        all_trades.append({'date': today, 'tipo': posicao['tipo'],
                            'resultado_pts': resultado, 'pnl': pnl, 'win': True})
                        posicao = None
                        trades_hoje += 1
                else:  # Venda
                    if bar['high'] >= posicao['stop']:
                        resultado = posicao['entrada'] - posicao['stop']
                        pnl = resultado * QTY_MINIS * VALOR_PONTO
                        all_trades.append({'date': today, 'tipo': posicao['tipo'],
                            'resultado_pts': resultado, 'pnl': pnl, 'win': False})
                        posicao = None
                        trades_hoje += 1
                    elif bar['low'] <= posicao['alvo']:
                        resultado = posicao['entrada'] - posicao['alvo']
                        pnl = resultado * QTY_MINIS * VALOR_PONTO
                        all_trades.append({'date': today, 'tipo': posicao['tipo'],
                            'resultado_pts': resultado, 'pnl': pnl, 'win': True})
                        posicao = None
                        trades_hoje += 1
            
            # Buscar novo sinal (se não tem posição e não atingiu limite diário)
            if posicao is None and trades_hoje < max_trades_dia:
                sinal = engine.check_signal(bar_dict)
                if sinal:
                    posicao = {
                        'direcao': sinal.direcao,
                        'entrada': sinal.preco_entrada,
                        'stop': sinal.stop_loss,
                        'alvo': sinal.take_profit,
                        'tipo': sinal.tipo,
                    }
                    sinais_por_dia[today] += 1
        
        # Time stop no final do horário
        if posicao:
            last_close = day_df.iloc[-1]['close']
            if posicao['direcao'] == 1:
                resultado = last_close - posicao['entrada']
            else:
                resultado = posicao['entrada'] - last_close
            pnl = resultado * QTY_MINIS * VALOR_PONTO
            all_trades.append({'date': today, 'tipo': posicao['tipo'],
                'resultado_pts': resultado, 'pnl': pnl, 'win': resultado > 0})
            posicao = None
        
        # Atualizar engine com o dia completo (para o próximo dia)
        full_day_df = df[df['_date'] == today]
        day_bars = []
        for _, bar in full_day_df.iterrows():
            day_bars.append({
                'open': bar['open'], 'high': bar['high'],
                'low': bar['low'], 'close': bar['close'],
                'volume': bar['volume'], 'delta': bar['delta'],
            })
        day_data = {
            'date': today,
            'open': full_day_df.iloc[0]['open'],
            'high': full_day_df['high'].max(),
            'low': full_day_df['low'].min(),
            'close': full_day_df.iloc[-1]['close'],
        }
        engine.update_day_bars(day_bars, day_data)
        
        if (day_idx + 1) % 50 == 0:
            print(f"    {day_idx + 1}/{len(analysis_dates)} dias processados...")
    
    # === RESULTADOS ===
    print("\n\n" + "=" * 80)
    print("RESULTADOS V2")
    print("=" * 80)
    
    df_trades = pd.DataFrame(all_trades)
    
    if len(df_trades) == 0:
        print("  NENHUM TRADE!")
        return
    
    total_trades = len(df_trades)
    total_pnl = df_trades['pnl'].sum()
    winners = df_trades[df_trades['win'] == True]
    wr = len(winners) / total_trades * 100
    avg_win = winners['pnl'].mean() if len(winners) > 0 else 0
    losers = df_trades[df_trades['win'] == False]
    avg_loss = losers['pnl'].mean() if len(losers) > 0 else 0
    
    total_dias = len(analysis_dates)
    trades_dia = total_trades / total_dias
    dias_com_trades = len(sinais_por_dia)
    
    print(f"\n  RESUMO:")
    print(f"    Total trades: {total_trades}")
    print(f"    PnL Total: R$ {total_pnl:,.0f}")
    print(f"    Win Rate: {wr:.1f}%")
    print(f"    Média ganho: R$ {avg_win:,.0f} | Média perda: R$ {avg_loss:,.0f}")
    print(f"    RR real: {abs(avg_win/avg_loss):.2f}" if avg_loss != 0 else "")
    print(f"    Trades/dia: {trades_dia:.2f}")
    print(f"    Dias com trades: {dias_com_trades}/{total_dias} ({dias_com_trades/total_dias*100:.1f}%)")
    print(f"    Zonas fortes (média): {np.mean(zonas_por_dia):.1f}")
    
    # Por tipo
    print(f"\n  POR TIPO:")
    for tipo in df_trades['tipo'].unique():
        s = df_trades[df_trades['tipo'] == tipo]
        print(f"    {tipo}: {len(s)} trades | R$ {s['pnl'].sum():,.0f} | WR {len(s[s['win']])/len(s)*100:.1f}%")
    
    # Mês a mês
    print(f"\n  MÊS A MÊS:")
    df_trades['month'] = df_trades['date'].apply(lambda d: f"{d.year}-{d.month:02d}")
    monthly = df_trades.groupby('month').agg(trades=('pnl','count'), pnl=('pnl','sum'), wr=('win','mean'))
    
    meses_pos = 0
    for month, row in monthly.iterrows():
        mark = "✅" if row['pnl'] > 0 else "❌"
        if row['pnl'] > 0: meses_pos += 1
        print(f"    {mark} {month}: {int(row['trades']):>4} trades | R$ {row['pnl']:>10,.0f} | WR {row['wr']*100:.1f}%")
    
    print(f"\n    Meses positivos: {meses_pos}/{len(monthly)}")
    print(f"    PnL/mês: R$ {total_pnl/18:,.0f}")
    print(f"    PnL/dia: R$ {total_pnl/total_dias:,.0f}")
    
    # Comparação
    print(f"\n  COMPARAÇÃO:")
    print(f"    V1 (só max/min diário): 338 trades | R$ 8.408 | WR 45.6% | 0.9/dia")
    print(f"    V2 (densidade real):    {total_trades} trades | R$ {total_pnl:,.0f} | WR {wr:.1f}% | {trades_dia:.1f}/dia")
    
    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
