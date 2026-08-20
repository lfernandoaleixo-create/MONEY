"""
Helper: Agregação M5 → M15
============================
Converte um Parquet de barras M5 em barras M15 (3 barras M5 = 1 barra M15).
A agregação é feita por dia, agrupando barras consecutivas em blocos de 3.

Mantém TODAS as 21 colunas que o DataEngine._row_to_bar() exige.

Uso:
    from helpers.aggregate_m5_to_m15 import aggregate_parquet_m5_to_m15
    df_m15 = aggregate_parquet_m5_to_m15('/path/to/WDO_M5.parquet')
"""
import pandas as pd
import numpy as np
from typing import Optional


def aggregate_parquet_m5_to_m15(parquet_path: str) -> pd.DataFrame:
    """
    Lê um Parquet M5 e retorna um DataFrame com barras M15.
    
    Regras de agregação (3 barras M5 → 1 barra M15):
    - date: mantém
    - time_start: da 1ª barra M5
    - time_end: da 3ª barra M5
    - open: open da 1ª barra M5
    - high: max(high) das 3 barras
    - low: min(low) das 3 barras
    - close: close da 3ª barra
    - volume: sum
    - trades_count: sum
    - financial_vol: sum
    - aggressor_buy_qty: sum
    - aggressor_sell_qty: sum
    - delta: sum
    - rlp_qty: sum
    - auction_qty: sum (geralmente 0 exceto na 1ª barra)
    - vwap_bar: média ponderada por volume
    - vwap_cumulative: da 3ª barra (é cumulativo)
    - max_single_trade: max
    - cum_delta: da 3ª barra (é cumulativo)
    - bar_number: sequencial no dia (1, 2, 3, ...)
    - empty_bar: True se TODAS as barras do bloco forem empty
    """
    df = pd.read_parquet(parquet_path)
    df = df.sort_values(['date', 'time_start']).reset_index(drop=True)
    
    m15_rows = []
    
    # Agrupar por dia
    for day, day_df in df.groupby('date'):
        day_df = day_df.reset_index(drop=True)
        n_bars = len(day_df)
        
        bar_num = 0
        i = 0
        while i < n_bars:
            # Pegar bloco de 3 (ou menos no final)
            end = min(i + 3, n_bars)
            block = day_df.iloc[i:end]
            bar_num += 1
            
            # Calcular VWAP ponderada por volume
            total_vol = block['volume'].sum()
            if total_vol > 0:
                vwap_bar = (block['vwap_bar'] * block['volume']).sum() / total_vol
            else:
                vwap_bar = block['vwap_bar'].mean()
            
            row = {
                'date': day,
                'time_start': block.iloc[0]['time_start'],
                'time_end': block.iloc[-1]['time_end'],
                'open': block.iloc[0]['open'],
                'high': block['high'].max(),
                'low': block['low'].min(),
                'close': block.iloc[-1]['close'],
                'volume': int(block['volume'].sum()),
                'trades_count': int(block['trades_count'].sum()),
                'financial_vol': float(block['financial_vol'].sum()),
                'aggressor_buy_qty': int(block['aggressor_buy_qty'].sum()),
                'aggressor_sell_qty': int(block['aggressor_sell_qty'].sum()),
                'delta': int(block['delta'].sum()),
                'rlp_qty': int(block['rlp_qty'].sum()),
                'auction_qty': int(block['auction_qty'].sum()),
                'vwap_bar': float(vwap_bar),
                'vwap_cumulative': float(block.iloc[-1]['vwap_cumulative']),
                'max_single_trade': int(block['max_single_trade'].max()),
                'cum_delta': int(block.iloc[-1]['cum_delta']),
                'bar_number': bar_num,
                'empty_bar': bool(block['empty_bar'].all()),
            }
            
            m15_rows.append(row)
            i = end
    
    df_m15 = pd.DataFrame(m15_rows)
    return df_m15


def aggregate_and_save(input_path: str, output_path: str) -> int:
    """
    Agrega M5→M15 e salva como Parquet.
    
    Returns:
        Número de barras M15 geradas.
    """
    df_m15 = aggregate_parquet_m5_to_m15(input_path)
    df_m15.to_parquet(output_path, index=False)
    return len(df_m15)


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 3:
        print("Uso: python aggregate_m5_to_m15.py <input_m5.parquet> <output_m15.parquet>")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_path = sys.argv[2]
    
    n = aggregate_and_save(input_path, output_path)
    print(f"Agregação concluída: {n} barras M15 geradas → {output_path}")
