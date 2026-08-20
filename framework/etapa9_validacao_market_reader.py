"""
Validação Rigorosa do Market Reader — WDO
==========================================
Pega dias reais, roda o Market Reader barra a barra, e mostra:
1. Quais zonas foram identificadas no início do dia
2. Quando o preço tocou uma zona, o que o fluxo disse
3. O que REALMENTE aconteceu depois (segurou ou rompeu?)
4. A leitura estava certa ou errada?

Vamos pegar 5 dias com características diferentes:
- 1 dia de tendência forte (alta ou baixa)
- 1 dia lateral (range apertado)
- 1 dia de reversão (começou para um lado e virou)
- 1 dia normal (misto)
- 1 dia de spike na abertura
"""

import sys
import numpy as np
import pandas as pd
from datetime import date, time as dtime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
from helpers.market_reader import MarketReader, MarketState, ProximidadeZona, FluxoControle

PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'


def main():
    print("=" * 80)
    print("VALIDAÇÃO RIGOROSA DO MARKET READER — WDO")
    print("=" * 80)
    
    # Carregar dados
    df = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    df['_date'] = pd.to_datetime(df['date']).dt.date
    df = df.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    all_dates = sorted(df['_date'].unique())
    
    # Primeiro: encontrar dias com características específicas
    print("\n[1/3] Identificando dias com características específicas...")
    
    daily = df.groupby('_date').agg(
        day_open=('open', 'first'), day_high=('high', 'max'),
        day_low=('low', 'min'), day_close=('close', 'last'),
        total_volume=('volume', 'sum'),
    ).reset_index()
    daily['amplitude'] = daily['day_high'] - daily['day_low']
    daily['direcao'] = daily['day_close'] - daily['day_open']
    
    # Filtrar período de análise
    daily = daily[(daily['_date'] >= date(2024, 1, 1)) & (daily['_date'] <= date(2024, 12, 31))]
    
    # Dia de tendência forte (alta amplitude + direção clara)
    tendencia = daily[daily['amplitude'] > daily['amplitude'].quantile(0.85)]
    dia_tendencia = tendencia.iloc[5]['_date']  # Pegar o 6º mais volátil
    
    # Dia lateral (baixa amplitude)
    lateral = daily[daily['amplitude'] < daily['amplitude'].quantile(0.15)]
    dia_lateral = lateral.iloc[3]['_date']
    
    # Dia de reversão (abriu forte para um lado e fechou do outro)
    daily['gap_vs_close'] = abs(daily['direcao']) / daily['amplitude']
    reversao = daily[(daily['gap_vs_close'] < 0.15) & (daily['amplitude'] > daily['amplitude'].median())]
    dia_reversao = reversao.iloc[2]['_date'] if len(reversao) > 2 else daily.iloc[100]['_date']
    
    # Dia normal (amplitude mediana)
    normal = daily[(daily['amplitude'] > daily['amplitude'].quantile(0.4)) & 
                   (daily['amplitude'] < daily['amplitude'].quantile(0.6))]
    dia_normal = normal.iloc[10]['_date']
    
    # Dia de spike na abertura (grande movimento nas primeiras barras)
    dia_spike = date(2024, 3, 6)  # Vamos usar um dia que sabemos ter sido forte
    
    dias_teste = [
        (dia_tendencia, "TENDÊNCIA FORTE"),
        (dia_lateral, "LATERAL/CONSOLIDADO"),
        (dia_reversao, "REVERSÃO"),
        (dia_normal, "NORMAL/MISTO"),
        (dia_spike, "SPIKE NA ABERTURA"),
    ]
    
    print(f"\n  Dias selecionados:")
    for d, desc in dias_teste:
        row = daily[daily['_date'] == d]
        if len(row) > 0:
            amp = row.iloc[0]['amplitude']
            dir_pts = row.iloc[0]['direcao']
            print(f"    {d} ({desc}): Amplitude={amp:.1f} pts, Direção={dir_pts:+.1f} pts")
    
    # Inicializar Market Reader com 20 dias antes do primeiro dia de teste
    print("\n[2/3] Inicializando Market Reader...")
    reader = MarketReader(asset='WDO')
    
    primeiro_dia_teste = min(d for d, _ in dias_teste)
    pre_dates = [d for d in all_dates if d < primeiro_dia_teste][-20:]
    
    for d in pre_dates:
        day_df = df[df['_date'] == d]
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta']} for _, r in day_df.iterrows()]
        day_data = {'date': d, 'open': day_df.iloc[0]['open'], 'high': day_df['high'].max(),
                    'low': day_df['low'].min(), 'close': day_df.iloc[-1]['close']}
        reader.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
    
    # Processar cada dia de teste
    print("\n[3/3] Validando barra a barra...")
    
    # Alimentar o reader dia a dia até cada dia de teste
    sorted_test_dates = sorted(set(d for d, _ in dias_teste))
    
    for target_date in sorted_test_dates:
        # Alimentar todos os dias entre o último e o target
        days_between = [d for d in all_dates if d > pre_dates[-1] and d < target_date]
        for d in days_between:
            day_df = df[df['_date'] == d]
            if len(day_df) == 0:
                continue
            day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                         'volume': r['volume'], 'delta': r['delta']} for _, r in day_df.iterrows()]
            day_data = {'date': d, 'open': day_df.iloc[0]['open'], 'high': day_df['high'].max(),
                        'low': day_df['low'].min(), 'close': day_df.iloc[-1]['close']}
            reader.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
        pre_dates.append(target_date)  # Atualizar referência
        
        # Encontrar a descrição deste dia
        desc = next((d_desc for d_date, d_desc in dias_teste if d_date == target_date), "")
        
        # Processar o dia de teste barra a barra
        day_df = df[df['_date'] == target_date].sort_values('bar_number')
        
        if len(day_df) == 0:
            print(f"\n  ⚠️ Sem dados para {target_date}")
            continue
        
        print(f"\n\n{'='*80}")
        print(f"  DIA: {target_date} — {desc}")
        print(f"  Open={day_df.iloc[0]['open']:.1f} | High={day_df['high'].max():.1f} | Low={day_df['low'].min():.1f} | Close={day_df.iloc[-1]['close']:.1f}")
        print(f"  Amplitude: {day_df['high'].max() - day_df['low'].min():.1f} pts")
        print(f"{'='*80}")
        
        # Mostrar zonas identificadas
        print(f"\n  ZONAS IDENTIFICADAS (dos 20 dias anteriores):")
        zonas_fortes = [z for z in reader._zones if z['weight'] >= 0.3]
        zonas_fortes.sort(key=lambda z: z['price'])
        
        day_open = day_df.iloc[0]['open']
        day_close = day_df.iloc[-1]['close']
        
        for z in zonas_fortes[:15]:  # Mostrar as 15 mais relevantes
            dist = abs(z['price'] - day_open)
            tipo_pt = "SUP" if z['type'] == 'support' else "RES"
            print(f"    {tipo_pt} {z['price']:.1f} (peso={z['weight']:.2f}, toques={z['touches']}) — dist abertura: {dist:.1f} pts")
        
        if len(zonas_fortes) > 15:
            print(f"    ... e mais {len(zonas_fortes) - 15} zonas")
        
        # Processar barras e verificar toques em zonas
        print(f"\n  EVENTOS (toques em zonas + leitura de fluxo):")
        
        toques = 0
        acertos = 0
        erros = 0
        
        for idx, (_, bar) in enumerate(day_df.iterrows()):
            if idx > 48:  # Limitar a 9:00-13:00
                break
            
            bar_dict = {
                'open': bar['open'], 'high': bar['high'], 'low': bar['low'], 'close': bar['close'],
                'volume': bar.get('volume', 20000), 'delta': bar.get('delta', 0),
                'cum_delta': bar.get('cum_delta', 0),
                'vwap_cumulative': bar.get('vwap_cumulative', bar['close']),
                'max_single_trade': bar.get('max_single_trade', 300),
                'trades_count': bar.get('trades_count', 5000),
            }
            
            state = reader.read(bar_dict)
            
            # Só reportar quando está NA ZONA
            if state.proximidade_zona in (ProximidadeZona.NA_ZONA_SUPORTE, ProximidadeZona.NA_ZONA_RESISTENCIA):
                toques += 1
                
                # Verificar o que aconteceu nas próximas 5 barras
                future_bars = day_df.iloc[idx+1:idx+6]
                if len(future_bars) > 0:
                    if state.proximidade_zona == ProximidadeZona.NA_ZONA_SUPORTE:
                        # Suporte: esperamos que o preço SUBA
                        max_after = future_bars['high'].max()
                        min_after = future_bars['low'].min()
                        subiu = max_after - bar['close']
                        desceu = bar['close'] - min_after
                        segurou = subiu > desceu
                    else:
                        # Resistência: esperamos que o preço DESÇA
                        max_after = future_bars['high'].max()
                        min_after = future_bars['low'].min()
                        subiu = max_after - bar['close']
                        desceu = bar['close'] - min_after
                        segurou = desceu > subiu
                    
                    if segurou:
                        acertos += 1
                        resultado = "✅ ACERTOU"
                    else:
                        erros += 1
                        resultado = "❌ ERROU"
                    
                    # Só mostrar os primeiros 10 toques para não poluir
                    if toques <= 10:
                        hora = f"Barra {bar['bar_number']:>2}"
                        zona_tipo = "SUP" if state.proximidade_zona == ProximidadeZona.NA_ZONA_SUPORTE else "RES"
                        fluxo = state.fluxo_controle.value
                        print(f"    {hora} | {zona_tipo} {state.zona_mais_proxima_preco:.1f} | "
                              f"Fluxo: {fluxo:<18} | Vol: {state.volume_relativo:.1f}x | "
                              f"Absorção: {'SIM' if state.absorcao_detectada else 'não'} | {resultado}")
        
        # Resumo do dia
        if toques > 0:
            taxa_acerto = acertos / toques * 100
            print(f"\n  RESUMO: {toques} toques em zonas | {acertos} acertos | {erros} erros | Taxa: {taxa_acerto:.1f}%")
        else:
            print(f"\n  RESUMO: Nenhum toque em zona detectado neste dia")
        
        # Atualizar reader com este dia
        day_bars = [{'open': r['open'], 'high': r['high'], 'low': r['low'], 'close': r['close'],
                     'volume': r['volume'], 'delta': r['delta']} for _, r in day_df.iterrows()]
        day_data = {'date': target_date, 'open': day_df.iloc[0]['open'], 'high': day_df['high'].max(),
                    'low': day_df['low'].min(), 'close': day_df.iloc[-1]['close']}
        reader.on_new_day(day_data, day_bars, today_open=day_df.iloc[0]['open'])
    
    print("\n\n" + "=" * 80)
    print("FIM DA VALIDAÇÃO")
    print("=" * 80)


if __name__ == '__main__':
    main()
