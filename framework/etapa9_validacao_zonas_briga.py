"""
Etapa 9 — Validação do Módulo de Zonas de Briga no WDO
========================================================
Roda o módulo de Zonas de Briga nos 18 meses de dados reais e mede:
1. Quantos sinais são gerados por dia
2. Win Rate real (preço atingiu o alvo antes do stop?)
3. PnL total com 10 minis
4. Distribuição por tipo de sinal (reversão suporte vs resistência)
"""

import sys
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from helpers.zonas_briga_engine import ZonasBrigaEngine, SinalZona

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)
QTY_MINIS = 10
VALOR_PONTO_WDO = 10.0  # R$ 10 por ponto por mini


def main():
    print("=" * 80)
    print("VALIDAÇÃO: MÓDULO DE ZONAS DE BRIGA — WDO")
    print("=" * 80)
    
    # Carregar dados
    print("\n[1/4] Carregando dados WDO...")
    df = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    df['_date'] = pd.to_datetime(df['date']).dt.date
    df = df[df['_date'] <= END_DATE].sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    # Dados diários
    daily = df.groupby('_date').agg(
        day_open=('open', 'first'), day_high=('high', 'max'),
        day_low=('low', 'min'), day_close=('close', 'last'),
    ).reset_index().sort_values('_date').reset_index(drop=True)
    daily.rename(columns={'_date': 'date'}, inplace=True)
    
    # Inicializar engine
    print("\n[2/4] Inicializando Zonas de Briga Engine...")
    engine = ZonasBrigaEngine(asset='WDO')
    
    # Pré-alimentar com 20 dias antes do START_DATE
    pre_days = daily[daily['date'] < START_DATE].tail(20)
    for _, row in pre_days.iterrows():
        engine.update_day({
            'date': row['date'], 'open': row['day_open'],
            'high': row['day_high'], 'low': row['day_low'], 'close': row['day_close']
        })
    
    # Processar dia a dia
    print("\n[3/4] Processando 18 meses barra a barra...")
    
    analysis_days = daily[daily['date'] >= START_DATE].reset_index(drop=True)
    
    all_trades = []  # {date, tipo, direcao, entrada, stop, alvo, resultado_pts, pnl, win}
    sinais_por_dia = defaultdict(int)
    
    prev_date = None
    
    for _, day_row in analysis_days.iterrows():
        today = day_row['date']
        
        # Atualizar engine com o dia anterior (se mudou de dia)
        if prev_date is not None and prev_date != today:
            prev_day_data = daily[daily['date'] == prev_date]
            if len(prev_day_data) > 0:
                row = prev_day_data.iloc[0]
                engine.update_day({
                    'date': prev_date, 'open': row['day_open'],
                    'high': row['day_high'], 'low': row['day_low'], 'close': row['day_close']
                })
        
        # Pegar barras do dia (horário: 9:00 às 13:00 — conforme Fernando opera)
        today_bars = df[(df['_date'] == today) & (df['bar_number'] <= 48)].sort_values('bar_number')
        # bar_number 48 = 4 horas de pregão (48 barras × 5 min = 240 min = 4h, 9:00-13:00)
        
        # Rastrear posição aberta
        posicao_aberta = None  # {direcao, entrada, stop, alvo, tipo}
        
        for _, bar in today_bars.iterrows():
            bar_dict = {
                'open': bar['open'], 'high': bar['high'],
                'low': bar['low'], 'close': bar['close'],
                'volume': bar['volume'], 'delta': bar['delta'],
                'cum_delta': bar['cum_delta'],
                'trades_count': bar['trades_count'],
                'max_single_trade': bar['max_single_trade'],
            }
            
            # Se tem posição aberta, verificar stop/alvo
            if posicao_aberta:
                if posicao_aberta['direcao'] == 1:  # Compra
                    if bar['low'] <= posicao_aberta['stop']:
                        # Stopado
                        resultado = posicao_aberta['stop'] - posicao_aberta['entrada']
                        pnl = resultado * QTY_MINIS * VALOR_PONTO_WDO
                        all_trades.append({
                            'date': today, 'tipo': posicao_aberta['tipo'],
                            'direcao': 1, 'entrada': posicao_aberta['entrada'],
                            'resultado_pts': resultado, 'pnl': pnl, 'win': False,
                        })
                        posicao_aberta = None
                    elif bar['high'] >= posicao_aberta['alvo']:
                        # Alvo atingido
                        resultado = posicao_aberta['alvo'] - posicao_aberta['entrada']
                        pnl = resultado * QTY_MINIS * VALOR_PONTO_WDO
                        all_trades.append({
                            'date': today, 'tipo': posicao_aberta['tipo'],
                            'direcao': 1, 'entrada': posicao_aberta['entrada'],
                            'resultado_pts': resultado, 'pnl': pnl, 'win': True,
                        })
                        posicao_aberta = None
                else:  # Venda
                    if bar['high'] >= posicao_aberta['stop']:
                        # Stopado
                        resultado = posicao_aberta['entrada'] - posicao_aberta['stop']
                        pnl = resultado * QTY_MINIS * VALOR_PONTO_WDO
                        all_trades.append({
                            'date': today, 'tipo': posicao_aberta['tipo'],
                            'direcao': -1, 'entrada': posicao_aberta['entrada'],
                            'resultado_pts': resultado, 'pnl': pnl, 'win': False,
                        })
                        posicao_aberta = None
                    elif bar['low'] <= posicao_aberta['alvo']:
                        # Alvo atingido
                        resultado = posicao_aberta['entrada'] - posicao_aberta['alvo']
                        pnl = resultado * QTY_MINIS * VALOR_PONTO_WDO
                        all_trades.append({
                            'date': today, 'tipo': posicao_aberta['tipo'],
                            'direcao': -1, 'entrada': posicao_aberta['entrada'],
                            'resultado_pts': resultado, 'pnl': pnl, 'win': True,
                        })
                        posicao_aberta = None
            
            # Se não tem posição, verificar sinal
            if posicao_aberta is None:
                sinal = engine.check_signal(bar_dict)
                if sinal:
                    posicao_aberta = {
                        'direcao': sinal.direcao,
                        'entrada': sinal.preco_entrada,
                        'stop': sinal.stop_loss,
                        'alvo': sinal.take_profit,
                        'tipo': sinal.tipo,
                    }
                    sinais_por_dia[today] += 1
        
        # Fechar posição aberta no final do horário (time stop)
        if posicao_aberta:
            last_bar = today_bars.iloc[-1] if len(today_bars) > 0 else None
            if last_bar is not None:
                if posicao_aberta['direcao'] == 1:
                    resultado = last_bar['close'] - posicao_aberta['entrada']
                else:
                    resultado = posicao_aberta['entrada'] - last_bar['close']
                pnl = resultado * QTY_MINIS * VALOR_PONTO_WDO
                all_trades.append({
                    'date': today, 'tipo': posicao_aberta['tipo'],
                    'direcao': posicao_aberta['direcao'],
                    'entrada': posicao_aberta['entrada'],
                    'resultado_pts': resultado, 'pnl': pnl,
                    'win': resultado > 0,
                })
            posicao_aberta = None
        
        prev_date = today
    
    # === RESULTADOS ===
    print("\n\n[4/4] RESULTADOS")
    print("=" * 80)
    
    df_trades = pd.DataFrame(all_trades)
    
    if len(df_trades) == 0:
        print("  NENHUM TRADE GERADO!")
        return
    
    total_trades = len(df_trades)
    total_pnl = df_trades['pnl'].sum()
    winners = df_trades[df_trades['win'] == True]
    wr = len(winners) / total_trades * 100
    avg_win = winners['pnl'].mean() if len(winners) > 0 else 0
    losers = df_trades[df_trades['win'] == False]
    avg_loss = losers['pnl'].mean() if len(losers) > 0 else 0
    
    dias_com_trades = len(sinais_por_dia)
    total_dias = len(analysis_days)
    sinais_dia_media = total_trades / total_dias
    
    print(f"\n  RESUMO GERAL:")
    print(f"    Total trades: {total_trades}")
    print(f"    PnL Total: R$ {total_pnl:,.0f}")
    print(f"    Win Rate: {wr:.1f}%")
    print(f"    Média ganho: R$ {avg_win:,.0f}")
    print(f"    Média perda: R$ {avg_loss:,.0f}")
    print(f"    RR real: {abs(avg_win/avg_loss):.2f}" if avg_loss != 0 else "")
    print(f"    Trades/dia: {sinais_dia_media:.2f}")
    print(f"    Dias com trades: {dias_com_trades}/{total_dias} ({dias_com_trades/total_dias*100:.1f}%)")
    
    # Por tipo de sinal
    print(f"\n  POR TIPO DE SINAL:")
    for tipo in df_trades['tipo'].unique():
        subset = df_trades[df_trades['tipo'] == tipo]
        pnl_tipo = subset['pnl'].sum()
        wr_tipo = len(subset[subset['win'] == True]) / len(subset) * 100
        print(f"    {tipo}: {len(subset)} trades | PnL R$ {pnl_tipo:,.0f} | WR {wr_tipo:.1f}%")
    
    # Mês a mês
    print(f"\n  MÊS A MÊS:")
    df_trades['month'] = df_trades['date'].apply(lambda d: f"{d.year}-{d.month:02d}")
    monthly = df_trades.groupby('month').agg(
        trades=('pnl', 'count'),
        pnl=('pnl', 'sum'),
        wr=('win', 'mean'),
    ).reset_index()
    
    for _, row in monthly.iterrows():
        mark = "✅" if row['pnl'] > 0 else "❌"
        print(f"    {mark} {row['month']}: {row['trades']:>3} trades | R$ {row['pnl']:>10,.0f} | WR {row['wr']*100:.1f}%")
    
    meses_positivos = len(monthly[monthly['pnl'] > 0])
    print(f"\n    Meses positivos: {meses_positivos}/{len(monthly)}")
    print(f"    PnL/mês: R$ {total_pnl/18:,.0f}")
    print(f"    PnL/dia: R$ {total_pnl/total_dias:,.0f}")
    
    # Projeção
    print(f"\n  PROJEÇÃO 18 MESES (com 10 minis):")
    print(f"    PnL total: R$ {total_pnl:,.0f}")
    print(f"    Se fosse APENAS WDO com Zonas de Briga: R$ {total_pnl:,.0f}")
    print(f"    + WIN existente (R$ 41.144): R$ {total_pnl + 41144:,.0f}")
    
    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
