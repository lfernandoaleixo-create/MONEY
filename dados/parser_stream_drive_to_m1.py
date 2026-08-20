#!/usr/bin/env python3
"""
Parser Streaming: Google Drive ZIP → M1 Parquet
================================================
Lê o ZIP tick a tick diretamente do Google Drive via HTTP streaming,
descompacta em memória e gera barras de 1 minuto.

NUNCA salva o CSV/ZIP no disco — apenas o parquet M1 final (~10MB).

Uso:
    python3 parser_stream_drive_to_m1.py --file-id <GOOGLE_DRIVE_FILE_ID> --output <output.parquet> --asset WDO

Autor: Manus AI (Projeto MONEY)
Data: 09/08/2026
"""

import argparse
import io
import os
import sys
import time
import zipfile
from datetime import datetime, date
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import requests

# =============================================================================
# CONFIGURAÇÃO
# =============================================================================

# Colunas do CSV da Nelogica
CSV_COLUMNS = [
    'ticker', 'date', 'time', 'trade_number', 'price',
    'qty', 'vol', 'buy_agent', 'sell_agent', 'trade_type', 'aft'
]

CSV_DTYPES = {
    'ticker': 'str',
    'date': 'int32',
    'time': 'int64',
    'trade_number': 'int64',
    'price': 'float64',
    'qty': 'int64',
    'vol': 'float64',
    'buy_agent': 'str',
    'sell_agent': 'str',
    'trade_type': 'str',
    'aft': 'str'
}

# Horário de negociação
SESSION_START = 90000000   # 09:00:00.000
SESSION_END   = 180000000  # 18:00:00.000

# Barras M1: de 09:00 a 17:59 (última barra = 17:59:00 – 17:59:59.999)
BAR_INTERVAL_MINUTES = 1
BARS_PER_DAY = 540  # 9h × 60 barras/hora

# Chunk size para leitura
CHUNK_SIZE = 2_000_000


# =============================================================================
# FUNÇÕES AUXILIARES
# =============================================================================

def time_to_bar_index_m1(time_val):
    """
    Converte timestamp HHMMSSmmm em índice de barra M1 (0-based).
    Barra 0 = 09:00:00.000 – 09:00:59.999
    Barra 1 = 09:01:00.000 – 09:01:59.999
    ...
    Barra 539 = 17:59:00.000 – 17:59:59.999
    """
    hours = time_val // 10000000
    minutes = (time_val % 10000000) // 100000

    # Trades antes de 09:00 (leilão) → barra 0
    if hours < 9:
        return 0

    total_minutes = (hours - 9) * 60 + minutes
    bar_idx = total_minutes  # M1: cada minuto é uma barra

    if bar_idx >= BARS_PER_DAY:
        bar_idx = BARS_PER_DAY - 1

    return bar_idx


def bar_index_to_time_start_m1(bar_idx):
    """Converte índice de barra M1 em horário de início."""
    total_minutes = bar_idx
    hours = 9 + total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours:02d}:{minutes:02d}:00"


def bar_index_to_time_end_m1(bar_idx):
    """Converte índice de barra M1 em horário de fim."""
    total_minutes = bar_idx
    hours = 9 + total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours:02d}:{minutes:02d}:59.999"


def get_drive_download_url(file_id):
    """Gera URL de download direto do Google Drive."""
    return f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t"


def download_from_drive_to_memory(file_id, verbose=True):
    """
    Baixa o ZIP do Google Drive em memória (BytesIO).
    Usa URL direta com confirmação de virus scan.
    """
    session = requests.Session()
    url = get_drive_download_url(file_id)
    
    if verbose:
        print(f"  Conectando ao Google Drive...")
    
    response = session.get(url, stream=True)
    
    # Verificar se retornou HTML (página de confirmação)
    content_type = response.headers.get('Content-Type', '')
    if 'text/html' in content_type:
        raise RuntimeError(f"Drive retornou HTML em vez do arquivo. Content-Type: {content_type}")
    
    # Ler em memória com progresso
    total_size = int(response.headers.get('content-length', 0))
    if verbose and total_size:
        print(f"  Tamanho do ZIP: {total_size / (1024**3):.2f} GB")
    
    buffer = io.BytesIO()
    downloaded = 0
    last_report = 0
    
    for chunk in response.iter_content(chunk_size=8 * 1024 * 1024):  # 8MB chunks
        buffer.write(chunk)
        downloaded += len(chunk)
        if verbose and total_size and (downloaded - last_report) > 100 * 1024 * 1024:
            pct = downloaded / total_size * 100
            print(f"  Download: {downloaded / (1024**3):.2f} GB ({pct:.1f}%)")
            last_report = downloaded
    
    if verbose:
        print(f"  Download completo: {downloaded / (1024**3):.2f} GB")
    
    buffer.seek(0)
    return buffer


def process_zip_stream_to_m1(zip_buffer, output_path, asset='WDO', verbose=True):
    """
    Processa o ZIP em memória e gera parquet M1.
    Lê o CSV interno do ZIP em chunks sem extrair para disco.
    """
    if verbose:
        print(f"\n  Abrindo ZIP em memória...")
    
    zf = zipfile.ZipFile(zip_buffer)
    csv_names = [n for n in zf.namelist() if n.endswith('.csv')]
    
    if not csv_names:
        raise ValueError("Nenhum CSV encontrado no ZIP!")
    
    csv_name = csv_names[0]
    if verbose:
        print(f"  CSV interno: {csv_name}")
        info = zf.getinfo(csv_name)
        print(f"  Tamanho descompactado: {info.file_size / (1024**3):.2f} GB")
    
    # Abrir CSV dentro do ZIP como stream
    csv_file = zf.open(csv_name)
    
    # Ler em chunks via pandas
    start_time = time.time()
    bars = {}  # key = (date_int, bar_idx) → acumuladores
    total_lines = 0
    total_session = 0
    chunk_count = 0
    all_dates = set()
    
    if verbose:
        print(f"\n  Processando CSV em chunks de {CHUNK_SIZE:,} linhas...")
    
    # Wrapper para TextIOWrapper (zipfile retorna bytes)
    import io as _io
    text_stream = _io.TextIOWrapper(csv_file, encoding='utf-8', errors='replace')
    
    reader = pd.read_csv(
        text_stream,
        names=CSV_COLUMNS,
        dtype=CSV_DTYPES,
        header=0,
        chunksize=CHUNK_SIZE,
        low_memory=True
    )
    
    for chunk in reader:
        chunk_count += 1
        chunk_lines = len(chunk)
        total_lines += chunk_lines
        
        if verbose and chunk_count % 10 == 1:
            elapsed = time.time() - start_time
            rate = total_lines / elapsed if elapsed > 0 else 0
            print(f"    Chunk {chunk_count:3d} | "
                  f"Linhas: {total_lines:,.0f} | "
                  f"Vel: {rate/1e6:.2f}M/s | "
                  f"Tempo: {elapsed:.0f}s")
        
        # Filtrar after-market
        chunk = chunk[chunk['aft'] == 'N']
        
        # Filtrar sessão regular (09:00 - 18:00)
        mask_session = (chunk['time'] >= SESSION_START) & (chunk['time'] < SESSION_END)
        chunk = chunk[mask_session]
        
        if len(chunk) == 0:
            continue
        
        total_session += len(chunk)
        
        # Calcular bar_index M1
        chunk['bar_idx'] = chunk['time'].apply(time_to_bar_index_m1)
        
        # Determinar agressor (formato Nelogica: AggressorBuyer, AggressorSeller, RLP, Auction)
        chunk['is_buy'] = chunk['trade_type'] == 'AggressorBuyer'
        chunk['is_sell'] = chunk['trade_type'] == 'AggressorSeller'
        
        # Agrupar por (date, bar_idx)
        for (dt, bar_idx), group in chunk.groupby(['date', 'bar_idx']):
            all_dates.add(dt)
            key = (dt, bar_idx)
            
            prices = group['price'].values
            qtys = group['qty'].values
            buy_qty = group.loc[group['is_buy'], 'qty'].sum()
            sell_qty = group.loc[group['is_sell'], 'qty'].sum()
            
            if key not in bars:
                bars[key] = {
                    'open': prices[0],
                    'high': prices.max(),
                    'low': prices.min(),
                    'close': prices[-1],
                    'volume': qtys.sum(),
                    'trades_count': len(group),
                    'aggressor_buy_qty': int(buy_qty),
                    'aggressor_sell_qty': int(sell_qty),
                    'max_single_trade': int(qtys.max()),
                    'vwap_num': (prices * qtys).sum(),
                    'vwap_den': qtys.sum(),
                }
            else:
                b = bars[key]
                b['high'] = max(b['high'], prices.max())
                b['low'] = min(b['low'], prices.min())
                b['close'] = prices[-1]
                b['volume'] += qtys.sum()
                b['trades_count'] += len(group)
                b['aggressor_buy_qty'] += int(buy_qty)
                b['aggressor_sell_qty'] += int(sell_qty)
                b['max_single_trade'] = max(b['max_single_trade'], int(qtys.max()))
                b['vwap_num'] += (prices * qtys).sum()
                b['vwap_den'] += qtys.sum()
    
    csv_file.close()
    zf.close()
    
    elapsed = time.time() - start_time
    if verbose:
        print(f"\n  Processamento concluído!")
        print(f"  Linhas totais: {total_lines:,.0f}")
        print(f"  Linhas sessão: {total_session:,.0f}")
        print(f"  Dias úteis: {len(all_dates)}")
        print(f"  Barras M1 geradas: {len(bars)}")
        print(f"  Tempo: {elapsed:.1f}s")
    
    # =========================================================================
    # FASE 2: Montar DataFrame M1
    # =========================================================================
    
    if verbose:
        print(f"\n  Montando DataFrame M1...")
    
    sorted_dates = sorted(all_dates)
    rows = []
    
    for dt in sorted_dates:
        # Converter date int para string
        dt_str = str(dt)
        date_obj = f"{dt_str[:4]}-{dt_str[4:6]}-{dt_str[6:8]}"
        
        cum_delta = 0
        cum_volume = 0
        cum_vwap_num = 0
        cum_vwap_den = 0
        
        for bar_idx in range(BARS_PER_DAY):
            key = (dt, bar_idx)
            
            if key in bars:
                b = bars[key]
                delta = b['aggressor_buy_qty'] - b['aggressor_sell_qty']
                cum_delta += delta
                cum_volume += b['volume']
                cum_vwap_num += b['vwap_num']
                cum_vwap_den += b['vwap_den']
                vwap_bar = b['vwap_num'] / b['vwap_den'] if b['vwap_den'] > 0 else b['close']
                vwap_cum = cum_vwap_num / cum_vwap_den if cum_vwap_den > 0 else b['close']
                
                rows.append({
                    'date': date_obj,
                    'time_start': bar_index_to_time_start_m1(bar_idx),
                    'time_end': bar_index_to_time_end_m1(bar_idx),
                    'open': b['open'],
                    'high': b['high'],
                    'low': b['low'],
                    'close': b['close'],
                    'volume': b['volume'],
                    'trades_count': b['trades_count'],
                    'aggressor_buy_qty': b['aggressor_buy_qty'],
                    'aggressor_sell_qty': b['aggressor_sell_qty'],
                    'delta': delta,
                    'cum_delta': cum_delta,
                    'vwap_bar': round(vwap_bar, 2),
                    'vwap_cumulative': round(vwap_cum, 2),
                    'max_single_trade': b['max_single_trade'],
                    'bar_number': bar_idx + 1,
                    'empty_bar': False,
                })
            else:
                # Barra vazia — preencher com close anterior
                prev_close = rows[-1]['close'] if rows else 0
                rows.append({
                    'date': date_obj,
                    'time_start': bar_index_to_time_start_m1(bar_idx),
                    'time_end': bar_index_to_time_end_m1(bar_idx),
                    'open': prev_close,
                    'high': prev_close,
                    'low': prev_close,
                    'close': prev_close,
                    'volume': 0,
                    'trades_count': 0,
                    'aggressor_buy_qty': 0,
                    'aggressor_sell_qty': 0,
                    'delta': 0,
                    'cum_delta': cum_delta,
                    'vwap_bar': prev_close,
                    'vwap_cumulative': cum_vwap_num / cum_vwap_den if cum_vwap_den > 0 else prev_close,
                    'max_single_trade': 0,
                    'bar_number': bar_idx + 1,
                    'empty_bar': True,
                })
    
    # Liberar memória dos acumuladores
    del bars
    
    df = pd.DataFrame(rows)
    del rows
    
    if verbose:
        print(f"  DataFrame: {df.shape[0]} linhas × {df.shape[1]} colunas")
        print(f"  Barras vazias: {df['empty_bar'].sum()}")
        print(f"  Memória: {df.memory_usage(deep=True).sum() / (1024**2):.1f} MB")
    
    # =========================================================================
    # FASE 3: Salvar Parquet
    # =========================================================================
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    df.to_parquet(output_path, index=False, compression='snappy')
    
    file_size = output_path.stat().st_size
    if verbose:
        print(f"\n  Parquet salvo: {output_path}")
        print(f"  Tamanho: {file_size / (1024**2):.1f} MB")
        print(f"\n  {'='*50}")
        print(f"  CONCLUÍDO COM SUCESSO!")
        print(f"  {'='*50}")
    
    return df


# =============================================================================
# MAIN
# =============================================================================

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Parser Streaming Drive → M1')
    parser.add_argument('--file-id', required=True, help='Google Drive file ID')
    parser.add_argument('--output', required=True, help='Caminho do parquet M1 de saída')
    parser.add_argument('--asset', default='WDO', help='Ativo (WDO ou WIN)')
    args = parser.parse_args()
    
    print(f"\n{'='*70}")
    print(f"  PARSER STREAMING: Google Drive → M1 Parquet")
    print(f"  File ID: {args.file_id}")
    print(f"  Output: {args.output}")
    print(f"  Asset: {args.asset}")
    print(f"{'='*70}")
    
    # Fase 1: Download em memória
    zip_buffer = download_from_drive_to_memory(args.file_id)
    
    # Fase 2: Processar e gerar M1
    df = process_zip_stream_to_m1(zip_buffer, args.output, asset=args.asset)
    
    # Liberar memória
    del zip_buffer
    
    print(f"\n  Primeiras 5 barras:")
    print(df.head().to_string())
    print(f"\n  Últimas 5 barras:")
    print(df.tail().to_string())
