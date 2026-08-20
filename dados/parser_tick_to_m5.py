#!/usr/bin/env python3
"""
Parser Tick → M5 Enriquecido — Projeto MONEY
=============================================
Converte CSV tick a tick da Nelogica em barras M5 com 20+1 campos.

VERSÃO: 1.1 (corrigida após auditoria)
CORREÇÕES v1.1:
  1. Validação cruzada automatizada (releitura independente do CSV em N dias)
  2. Tratamento de leilão pré-09:00 (Auction com time >= 08:55:00 → barra 0)
  3. Certificado completo (MD5 do CSV, tamanho, nome interno)
  4. Ranges S2 realistas (WDO: 200K-5M, WIN: 500K-8M)
  5. Precisão por ativo (WDO: 2 decimais, WIN: 0 decimais)

Uso:
    python3 parser_tick_to_m5.py --input /path/to/CSV --output /path/to/output.parquet [--asset WDO|WIN]

Autor: Manus AI (Projeto MONEY)
Data: 12/07/2026
Versão: 1.1
"""

import argparse
import hashlib
import json
import os
import random
import sys
import time
from datetime import datetime, date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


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

# Horário de negociação (sessão regular)
SESSION_START = 90000000   # 09:00:00.000
SESSION_END   = 180000000  # 18:00:00.000 (exclusive)

# CORREÇÃO v1.1: Leilão pré-abertura — incluir Auction a partir de 08:55:00
AUCTION_PRE_START = 85500000  # 08:55:00.000

# Barras M5: de 09:00 a 17:55 (última barra = 17:55:00 – 17:59:59.999)
BAR_INTERVAL_MINUTES = 5
BARS_PER_DAY = 108           # 9h × 12 barras/hora

# Chunk size para leitura do CSV (linhas por chunk)
CHUNK_SIZE = 2_000_000

# CORREÇÃO v1.1: Número de dias para validação cruzada automatizada
CROSS_VALIDATION_DAYS = 5


# =============================================================================
# FUNÇÕES AUXILIARES
# =============================================================================

def time_to_bar_index(time_val):
    """
    Converte timestamp HHMMSSmmm em índice de barra M5 (0-based).
    Barra 0 = 09:00:00.000 – 09:04:59.999
    Barra 1 = 09:05:00.000 – 09:09:59.999
    ...
    Barra 107 = 17:55:00.000 – 17:59:59.999
    
    Trades de leilão pré-09:00 → barra 0.
    """
    hours = time_val // 10000000
    minutes = (time_val % 10000000) // 100000
    
    # Trades antes de 09:00 (leilão) → barra 0
    if hours < 9:
        return 0
    
    total_minutes = (hours - 9) * 60 + minutes
    bar_idx = total_minutes // BAR_INTERVAL_MINUTES
    
    return bar_idx


def bar_index_to_time_start(bar_idx):
    """Converte índice de barra em horário de início (string HH:MM:SS)."""
    total_minutes = bar_idx * BAR_INTERVAL_MINUTES
    hours = 9 + total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours:02d}:{minutes:02d}:00"


def bar_index_to_time_end(bar_idx):
    """Converte índice de barra em horário de fim (string HH:MM:SS.mmm)."""
    total_minutes = (bar_idx + 1) * BAR_INTERVAL_MINUTES - 1
    hours = 9 + total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours:02d}:{minutes:02d}:59.999"


def compute_md5(filepath):
    """Calcula MD5 de um arquivo (streaming, funciona com arquivos grandes)."""
    hash_md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192 * 1024), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def format_number(n):
    """Formata número com separador de milhar."""
    return f"{n:,.0f}".replace(",", ".")


def detect_asset(avg_price):
    """Detecta se é WDO ou WIN pelo preço médio."""
    if avg_price < 10000:
        return 'WDO'
    else:
        return 'WIN'


# =============================================================================
# PARSER PRINCIPAL
# =============================================================================

def process_csv_to_m5(input_path, output_path, asset=None, verbose=True):
    """
    Processa CSV tick a tick e gera Parquet M5 enriquecido.
    
    CORREÇÕES v1.1:
    - Inclui trades de Auction pré-09:00 (>= 08:55) na barra 0
    - Precisão numérica por ativo (WDO=2 decimais, WIN=0 decimais)
    - Calcula MD5 do CSV de entrada
    """
    
    input_path = Path(input_path)
    output_path = Path(output_path)
    
    if not input_path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {input_path}")
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # =========================================================================
    # FASE 0: MD5 do arquivo de entrada (CORREÇÃO v1.1)
    # =========================================================================
    
    if verbose:
        print(f"\n{'='*70}")
        print(f"  PARSER TICK → M5 ENRIQUECIDO (v1.1)")
        print(f"  Entrada: {input_path}")
        print(f"  Saída:   {output_path}")
        print(f"{'='*70}\n")
        print(f"  Calculando MD5 do CSV de entrada...")
    
    csv_md5 = compute_md5(input_path)
    csv_size = input_path.stat().st_size
    
    if verbose:
        print(f"  MD5: {csv_md5}")
        print(f"  Tamanho: {csv_size / (1024**3):.2f} GB ({csv_size:,} bytes)")
        print()
    
    # =========================================================================
    # FASE 1: Leitura e Agregação em Chunks
    # =========================================================================
    
    start_time = time.time()
    
    bars = {}  # key = (date_int, bar_idx) → dict com acumuladores
    
    total_lines_read = 0
    total_lines_session = 0
    total_lines_excluded = 0
    total_lines_aftermarket = 0
    total_lines_auction_pre = 0  # CORREÇÃO v1.1: contar leilão pré-09:00
    chunk_count = 0
    
    all_dates = set()
    
    if verbose:
        print(f"  Lendo CSV em chunks de {CHUNK_SIZE:,} linhas...")
        print()
    
    reader = pd.read_csv(
        input_path,
        names=CSV_COLUMNS,
        dtype=CSV_DTYPES,
        header=0,
        chunksize=CHUNK_SIZE,
        low_memory=True
    )
    
    for chunk in reader:
        chunk_count += 1
        chunk_lines = len(chunk)
        total_lines_read += chunk_lines
        
        if verbose and chunk_count % 5 == 1:
            elapsed = time.time() - start_time
            rate = total_lines_read / elapsed if elapsed > 0 else 0
            print(f"  Chunk {chunk_count:3d} | "
                  f"Linhas: {format_number(total_lines_read)} | "
                  f"Velocidade: {rate/1e6:.2f}M linhas/s | "
                  f"Tempo: {elapsed:.0f}s")
        
        # Filtrar after-market (aft != 'N')
        mask_aft = chunk['aft'] == 'N'
        excluded_aft = (~mask_aft).sum()
        total_lines_aftermarket += excluded_aft
        chunk = chunk[mask_aft]
        
        # CORREÇÃO v1.1: Sessão regular + leilão pré-abertura
        # Incluir: time >= 09:00:00 E time < 18:00:00 (sessão regular)
        # OU: time >= 08:55:00 E time < 09:00:00 E trade_type == "Auction" (leilão pré)
        mask_session = (chunk['time'] >= SESSION_START) & (chunk['time'] < SESSION_END)
        mask_auction_pre = (
            (chunk['time'] >= AUCTION_PRE_START) & 
            (chunk['time'] < SESSION_START) & 
            (chunk['trade_type'] == 'Auction')
        )
        
        # Contar leilão pré-09:00 incluído
        auction_pre_count = mask_auction_pre.sum()
        total_lines_auction_pre += auction_pre_count
        
        # Combinar: sessão regular OU leilão pré-abertura
        mask_include = mask_session | mask_auction_pre
        excluded_session = (~mask_include).sum()
        total_lines_excluded += excluded_session
        chunk = chunk[mask_include]
        
        total_lines_session += len(chunk)
        
        if len(chunk) == 0:
            continue
        
        # Calcular bar_index para cada trade (vetorizado)
        hours = chunk['time'].values // 10000000
        minutes = (chunk['time'].values % 10000000) // 100000
        
        # CORREÇÃO v1.1: trades pré-09:00 → barra 0
        total_minutes = (hours - 9) * 60 + minutes
        bar_indices = total_minutes // BAR_INTERVAL_MINUTES
        # Trades antes de 09:00 terão total_minutes negativo → forçar barra 0
        bar_indices = np.where(hours < 9, 0, bar_indices)
        chunk = chunk.copy()
        chunk['bar_idx'] = bar_indices
        
        # Filtrar barras válidas (0 a 107)
        mask_valid_bar = (chunk['bar_idx'] >= 0) & (chunk['bar_idx'] < BARS_PER_DAY)
        chunk = chunk[mask_valid_bar]
        
        if len(chunk) == 0:
            continue
        
        # Registrar datas
        all_dates.update(chunk['date'].unique())
        
        # Pré-calcular campos de agressão
        chunk['is_buyer'] = chunk['trade_type'] == 'AggressorBuyer'
        chunk['is_seller'] = chunk['trade_type'] == 'AggressorSeller'
        chunk['is_rlp'] = chunk['trade_type'] == 'RLP'
        chunk['is_auction'] = chunk['trade_type'] == 'Auction'
        chunk['price_x_qty'] = chunk['price'] * chunk['qty']
        
        # Agregar por (date, bar_idx)
        grouped = chunk.groupby(['date', 'bar_idx'])
        
        for (date_val, bar_idx), group in grouped:
            key = (int(date_val), int(bar_idx))
            
            if key not in bars:
                bars[key] = {
                    'open_price': group['price'].iloc[0],
                    'open_time': group['time'].iloc[0],
                    'high': group['price'].max(),
                    'low': group['price'].min(),
                    'close_price': group['price'].iloc[-1],
                    'close_time': group['time'].iloc[-1],
                    'volume': int(group['qty'].sum()),
                    'trades_count': len(group),
                    'financial_vol': float(group['vol'].sum()),
                    'aggressor_buy_qty': int(group.loc[group['is_buyer'], 'qty'].sum()),
                    'aggressor_sell_qty': int(group.loc[group['is_seller'], 'qty'].sum()),
                    'rlp_qty': int(group.loc[group['is_rlp'], 'qty'].sum()),
                    'auction_qty': int(group.loc[group['is_auction'], 'qty'].sum()),
                    'sum_price_x_qty': float(group['price_x_qty'].sum()),
                    'max_single_trade': int(group['qty'].max()),
                }
            else:
                bar = bars[key]
                first_time = group['time'].iloc[0]
                if first_time < bar['open_time']:
                    bar['open_price'] = group['price'].iloc[0]
                    bar['open_time'] = first_time
                
                last_time = group['time'].iloc[-1]
                if last_time > bar['close_time']:
                    bar['close_price'] = group['price'].iloc[-1]
                    bar['close_time'] = last_time
                
                bar['high'] = max(bar['high'], group['price'].max())
                bar['low'] = min(bar['low'], group['price'].min())
                
                bar['volume'] += int(group['qty'].sum())
                bar['trades_count'] += len(group)
                bar['financial_vol'] += float(group['vol'].sum())
                bar['aggressor_buy_qty'] += int(group.loc[group['is_buyer'], 'qty'].sum())
                bar['aggressor_sell_qty'] += int(group.loc[group['is_seller'], 'qty'].sum())
                bar['rlp_qty'] += int(group.loc[group['is_rlp'], 'qty'].sum())
                bar['auction_qty'] += int(group.loc[group['is_auction'], 'qty'].sum())
                bar['sum_price_x_qty'] += float(group['price_x_qty'].sum())
                bar['max_single_trade'] = max(bar['max_single_trade'], int(group['qty'].max()))
    
    elapsed_read = time.time() - start_time
    
    if verbose:
        print(f"\n  ✅ Leitura concluída em {elapsed_read:.0f}s")
        print(f"     Linhas lidas: {format_number(total_lines_read)}")
        print(f"     Linhas incluídas (sessão + leilão pré): {format_number(total_lines_session)}")
        print(f"     Linhas excluídas (fora horário): {format_number(total_lines_excluded)}")
        print(f"     Linhas excluídas (after-market): {format_number(total_lines_aftermarket)}")
        print(f"     Trades de leilão pré-09:00 incluídos: {format_number(total_lines_auction_pre)}")
        print(f"     Barras brutas acumuladas: {format_number(len(bars))}")
        print(f"     Dias únicos: {len(all_dates)}")
    
    # =========================================================================
    # FASE 2: Montar DataFrame M5 com barras vazias
    # =========================================================================
    
    if verbose:
        print(f"\n  Montando DataFrame M5 com preenchimento de barras vazias...")
    
    sorted_dates = sorted(all_dates)
    
    # CORREÇÃO v1.1: Detectar ativo e definir precisão
    # Pegar preço de uma barra qualquer para detectar
    sample_key = next(iter(bars))
    sample_price = bars[sample_key]['open_price']
    detected_asset = detect_asset(sample_price) if asset is None else asset
    price_decimals = 2 if detected_asset == 'WDO' else 0
    
    if verbose:
        print(f"  Ativo detectado: {detected_asset} (precisão: {price_decimals} decimais)")
    
    rows = []
    
    for date_val in sorted_dates:
        n_bars = BARS_PER_DAY
        
        prev_close = None
        cum_sum_pxq = 0.0
        cum_sum_qty = 0
        cum_delta = 0
        
        # CORREÇÃO v1.2: Para dias com horário reduzido (Carnaval, etc.),
        # encontrar o open da primeira barra com dados para preencher barras
        # vazias no início do dia (em vez de 0.0)
        first_bar_price = None
        for bi in range(n_bars):
            k = (date_val, bi)
            if k in bars:
                first_bar_price = bars[k]['open_price']
                break
        
        for bar_idx in range(n_bars):
            key = (date_val, bar_idx)
            
            if key in bars:
                bar = bars[key]
                
                open_price = bar['open_price']
                high = bar['high']
                low = bar['low']
                close = bar['close_price']
                volume = bar['volume']
                trades_count = bar['trades_count']
                financial_vol = bar['financial_vol']
                aggressor_buy_qty = bar['aggressor_buy_qty']
                aggressor_sell_qty = bar['aggressor_sell_qty']
                rlp_qty = bar['rlp_qty']
                auction_qty = bar['auction_qty']
                sum_pxq = bar['sum_price_x_qty']
                max_single_trade = bar['max_single_trade']
                empty_bar = False
                
                vwap_bar = sum_pxq / volume if volume > 0 else close
                
                cum_sum_pxq += sum_pxq
                cum_sum_qty += volume
                vwap_cumulative = cum_sum_pxq / cum_sum_qty if cum_sum_qty > 0 else close
                
                delta = aggressor_buy_qty - aggressor_sell_qty
                cum_delta += delta
                
                prev_close = close
                
            else:
                # Barra vazia
                if prev_close is not None:
                    fill_price = prev_close
                elif first_bar_price is not None:
                    # CORREÇÃO v1.2: usar open da 1ª barra com dados
                    # (dia com horário reduzido — barras vazias no início)
                    fill_price = first_bar_price
                else:
                    # Caso extremo: dia inteiro sem trades
                    fill_price = 0.0
                
                open_price = fill_price
                high = fill_price
                low = fill_price
                close = fill_price
                volume = 0
                trades_count = 0
                financial_vol = 0.0
                aggressor_buy_qty = 0
                aggressor_sell_qty = 0
                rlp_qty = 0
                auction_qty = 0
                max_single_trade = 0
                vwap_bar = fill_price
                vwap_cumulative = cum_sum_pxq / cum_sum_qty if cum_sum_qty > 0 else fill_price
                delta = 0
                empty_bar = True
            
            rows.append({
                'date': date_val,
                'time_start': bar_index_to_time_start(bar_idx),
                'time_end': bar_index_to_time_end(bar_idx),
                'open': round(open_price, price_decimals),
                'high': round(high, price_decimals),
                'low': round(low, price_decimals),
                'close': round(close, price_decimals),
                'volume': volume,
                'trades_count': trades_count,
                'financial_vol': round(financial_vol, 2),
                'aggressor_buy_qty': aggressor_buy_qty,
                'aggressor_sell_qty': aggressor_sell_qty,
                'delta': delta,
                'rlp_qty': rlp_qty,
                'auction_qty': auction_qty,
                'vwap_bar': round(vwap_bar, 4),
                'vwap_cumulative': round(vwap_cumulative, 4),
                'max_single_trade': max_single_trade,
                'cum_delta': cum_delta,
                'bar_number': bar_idx + 1,
                'empty_bar': empty_bar,
            })
    
    df_m5 = pd.DataFrame(rows)
    df_m5['date'] = pd.to_datetime(df_m5['date'].astype(str), format='%Y%m%d').dt.date
    
    if verbose:
        print(f"  ✅ DataFrame M5 criado: {len(df_m5)} barras ({len(sorted_dates)} dias × {BARS_PER_DAY} barras)")
        empty_count = df_m5['empty_bar'].sum()
        print(f"     Barras com dados: {len(df_m5) - empty_count}")
        print(f"     Barras vazias: {empty_count}")
    
    # =========================================================================
    # FASE 3: Salvar como Parquet
    # =========================================================================
    
    if verbose:
        print(f"\n  Salvando Parquet...")
    
    df_m5.to_parquet(output_path, engine='pyarrow', compression='snappy', index=False)
    
    output_size = output_path.stat().st_size
    
    if verbose:
        print(f"  ✅ Parquet salvo: {output_path}")
        print(f"     Tamanho: {output_size / (1024**2):.2f} MB")
    
    # =========================================================================
    # FASE 4: Retornar metadados
    # =========================================================================
    
    elapsed_total = time.time() - start_time
    
    metadata = {
        'input_path': str(input_path),
        'output_path': str(output_path),
        'csv_md5': csv_md5,
        'csv_size_bytes': csv_size,
        'csv_filename': input_path.name,
        'asset': detected_asset,
        'price_decimals': price_decimals,
        'total_lines_read': total_lines_read,
        'total_lines_session': total_lines_session,
        'total_lines_excluded_time': total_lines_excluded,
        'total_lines_excluded_aft': total_lines_aftermarket,
        'total_lines_auction_pre': total_lines_auction_pre,
        'total_days': len(sorted_dates),
        'date_start': str(sorted_dates[0]) if sorted_dates else None,
        'date_end': str(sorted_dates[-1]) if sorted_dates else None,
        'total_bars': len(df_m5),
        'empty_bars': int(df_m5['empty_bar'].sum()),
        'total_volume': int(df_m5['volume'].sum()),
        'total_trades': int(df_m5['trades_count'].sum()),
        'price_min': float(df_m5[df_m5['volume'] > 0]['low'].min()),
        'price_max': float(df_m5[df_m5['volume'] > 0]['high'].max()),
        'output_size_bytes': output_size,
        'processing_time_seconds': round(elapsed_total, 1),
    }
    
    if verbose:
        print(f"\n{'='*70}")
        print(f"  PROCESSAMENTO CONCLUÍDO")
        print(f"  Tempo total: {elapsed_total:.0f}s ({elapsed_total/60:.1f} min)")
        print(f"  Barras M5: {format_number(len(df_m5))}")
        print(f"  Volume total: {format_number(df_m5['volume'].sum())} contratos")
        print(f"  Preço: {metadata['price_min']:.{price_decimals}f} – {metadata['price_max']:.{price_decimals}f}")
        print(f"{'='*70}\n")
    
    return df_m5, metadata


# =============================================================================
# VALIDAÇÃO INTERNA (coerência do DataFrame)
# =============================================================================

def validate_internal(df_m5, metadata, verbose=True):
    """
    Validação interna: verifica coerência do DataFrame M5.
    NÃO substitui a validação cruzada (que relê o CSV).
    """
    
    if verbose:
        print(f"\n{'='*70}")
        print(f"  VALIDAÇÃO INTERNA — Coerência do DataFrame M5")
        print(f"{'='*70}\n")
    
    results = {}
    asset = metadata['asset']
    
    # V9: Barras por dia (1 a 108)
    bars_per_day = df_m5.groupby('date').size()
    v9_pass = (bars_per_day >= 1).all() and (bars_per_day <= BARS_PER_DAY).all()
    results['V9_barras'] = 'PASS' if v9_pass else f'FAIL (min={bars_per_day.min()}, max={bars_per_day.max()})'
    if verbose:
        print(f"  V9  Barras/dia: {'✅ PASS' if v9_pass else '❌ FAIL'} — min={bars_per_day.min()}, max={bars_per_day.max()}")
    
    # V10: Sem NaN em OHLCV
    ohlcv_cols = ['open', 'high', 'low', 'close', 'volume']
    nan_count = df_m5[ohlcv_cols].isna().sum().sum()
    v10_pass = nan_count == 0
    results['V10_nan'] = 'PASS' if v10_pass else f'FAIL ({nan_count} NaN)'
    if verbose:
        print(f"  V10 NaN:        {'✅ PASS' if v10_pass else '❌ FAIL'} — {nan_count} NaN em OHLCV")
    
    # V11: OHLC consistente (low ≤ open,close ≤ high)
    non_empty = df_m5[df_m5['volume'] > 0]
    v11_pass = (
        (non_empty['low'] <= non_empty['open']).all() and
        (non_empty['open'] <= non_empty['high']).all() and
        (non_empty['low'] <= non_empty['close']).all() and
        (non_empty['close'] <= non_empty['high']).all()
    )
    results['V11_ohlc'] = 'PASS' if v11_pass else 'FAIL'
    if verbose:
        print(f"  V11 OHLC:       {'✅ PASS' if v11_pass else '❌ FAIL'} — low ≤ open,close ≤ high")
    
    # V12: Sequência temporal monotonicamente crescente
    df_sorted = df_m5.sort_values(['date', 'bar_number'])
    v12_pass = df_sorted['bar_number'].tolist() == df_m5['bar_number'].tolist() and \
               df_sorted['date'].tolist() == df_m5['date'].tolist()
    results['V12_sequencia'] = 'PASS' if v12_pass else 'FAIL'
    if verbose:
        print(f"  V12 Sequência:  {'✅ PASS' if v12_pass else '❌ FAIL'} — ordem cronológica")
    
    # Delta consistência interna
    delta_check = (df_m5['delta'] == df_m5['aggressor_buy_qty'] - df_m5['aggressor_sell_qty']).all()
    results['delta_formula'] = 'PASS' if delta_check else 'FAIL'
    if verbose:
        print(f"  Δ   Formula:    {'✅ PASS' if delta_check else '❌ FAIL'} — delta = buy - sell")
    
    # =========================================================================
    # TESTES ESTATÍSTICOS (S1-S5)
    # =========================================================================
    
    if verbose:
        print(f"\n  --- Testes Estatísticos ---\n")
    
    # S1: Preço médio razoável
    avg_price = non_empty['close'].mean()
    if asset == 'WDO':
        s1_pass = 4000 <= avg_price <= 7000
        s1_range = "4000-7000 (WDO)"
    else:
        s1_pass = 80000 <= avg_price <= 160000
        s1_range = "80000-160000 (WIN)"
    results['S1_preco'] = 'PASS' if s1_pass else f'WARN (avg={avg_price:.2f})'
    if verbose:
        print(f"  S1  Preço médio: {'✅ PASS' if s1_pass else '⚠️ WARN'} — avg={avg_price:.2f} (range: {s1_range})")
    
    # S2: Volume médio/dia (CORREÇÃO v1.1: ranges ampliados)
    vol_per_day = df_m5.groupby('date')['volume'].sum()
    avg_vol_day = vol_per_day.mean()
    if asset == 'WDO':
        s2_pass = 200_000 <= avg_vol_day <= 5_000_000
        s2_range = "200K-5M (WDO)"
    else:
        s2_pass = 500_000 <= avg_vol_day <= 8_000_000
        s2_range = "500K-8M (WIN)"
    results['S2_volume'] = 'PASS' if s2_pass else f'WARN (avg/dia={avg_vol_day:.0f})'
    if verbose:
        print(f"  S2  Vol/dia:    {'✅ PASS' if s2_pass else '⚠️ WARN'} — avg={format_number(avg_vol_day)}/dia (range: {s2_range})")
    
    # S3: % agressão > 60%
    total_vol = df_m5['volume'].sum()
    total_agg = df_m5['aggressor_buy_qty'].sum() + df_m5['aggressor_sell_qty'].sum()
    pct_agg = total_agg / total_vol * 100 if total_vol > 0 else 0
    s3_pass = pct_agg > 60
    results['S3_agressao'] = 'PASS' if s3_pass else f'WARN ({pct_agg:.1f}%)'
    if verbose:
        print(f"  S3  Agressão:   {'✅ PASS' if s3_pass else '⚠️ WARN'} — {pct_agg:.1f}% (esperado >60%)")
    
    # S4: Sem sábados/domingos
    dates_series = pd.to_datetime(df_m5['date'].unique())
    weekdays = dates_series.dayofweek
    weekend_count = ((weekdays == 5) | (weekdays == 6)).sum()
    s4_pass = weekend_count == 0
    results['S4_dias_uteis'] = 'PASS' if s4_pass else f'FAIL ({weekend_count} fins de semana)'
    if verbose:
        print(f"  S4  Dias úteis: {'✅ PASS' if s4_pass else '❌ FAIL'} — {weekend_count} fins de semana")
    
    # S5: Gaps > 5% intraday
    non_empty_sorted = non_empty.sort_values(['date', 'bar_number']).reset_index(drop=True)
    if len(non_empty_sorted) > 1:
        closes = non_empty_sorted['close'].values
        opens_next = non_empty_sorted['open'].values
        dates_arr = non_empty_sorted['date'].values
        same_day = dates_arr[:-1] == dates_arr[1:]
        gaps = np.abs(opens_next[1:] - closes[:-1]) / closes[:-1] * 100
        gaps_same_day = gaps[same_day]
        big_gaps = int((gaps_same_day > 5).sum())
    else:
        big_gaps = 0
    s5_pass = big_gaps == 0
    results['S5_gaps'] = 'PASS' if s5_pass else f'WARN ({big_gaps} gaps >5%)'
    if verbose:
        print(f"  S5  Gaps:       {'✅ PASS' if s5_pass else '⚠️ WARN'} — {big_gaps} gaps >5% intraday")
    
    return results


# =============================================================================
# VALIDAÇÃO CRUZADA (CORREÇÃO v1.1 — releitura independente do CSV)
# =============================================================================

def validate_cross(df_m5, input_path, metadata, n_days=CROSS_VALIDATION_DAYS, verbose=True):
    """
    VALIDAÇÃO CRUZADA INDEPENDENTE (CORREÇÃO v1.1).
    
    Relê o CSV original para N dias aleatórios e compara:
    - V1: Dias totais
    - V2: Volume total do dia
    - V3: Trades total do dia
    - V4: High do dia (max price)
    - V5: Low do dia (min price)
    - V6: Open do dia (1º trade)
    - V7: Close do dia (último trade)
    - V8: Delta do dia (buy - sell)
    
    Esta é a validação REAL — independente do parser.
    """
    
    if verbose:
        print(f"\n{'='*70}")
        print(f"  VALIDAÇÃO CRUZADA INDEPENDENTE (v1.1)")
        print(f"  Relendo CSV original para {n_days} dias aleatórios")
        print(f"{'='*70}\n")
    
    input_path = Path(input_path)
    
    # Selecionar N dias aleatórios
    all_dates = sorted(df_m5['date'].unique())
    
    # Garantir reprodutibilidade mas com boa cobertura
    random.seed(42)
    if len(all_dates) <= n_days:
        sample_dates = all_dates
    else:
        # Incluir primeiro, último e N-2 aleatórios
        sample_dates = [all_dates[0], all_dates[-1]]
        remaining = [d for d in all_dates if d not in sample_dates]
        sample_dates += random.sample(remaining, min(n_days - 2, len(remaining)))
    
    sample_dates_int = [int(pd.Timestamp(d).strftime('%Y%m%d')) for d in sample_dates]
    
    if verbose:
        print(f"  Dias selecionados: {[str(d) for d in sample_dates]}")
        print(f"  Relendo CSV ({input_path.stat().st_size / (1024**3):.2f} GB)...")
        print()
    
    # Reler CSV e extrair dados dos dias selecionados
    csv_day_data = {d: {'trades': [], 'count': 0} for d in sample_dates_int}
    
    start_cv = time.time()
    
    reader = pd.read_csv(
        input_path,
        names=CSV_COLUMNS,
        dtype=CSV_DTYPES,
        header=0,
        chunksize=CHUNK_SIZE,
        low_memory=True
    )
    
    # Contar dias totais no CSV (para V1)
    csv_all_dates = set()
    
    for chunk in reader:
        # Filtrar aft=N
        chunk = chunk[chunk['aft'] == 'N']
        
        # Registrar todas as datas (para V1)
        csv_all_dates.update(chunk['date'].unique())
        
        # Filtrar sessão regular + leilão pré
        mask_session = (chunk['time'] >= SESSION_START) & (chunk['time'] < SESSION_END)
        mask_auction_pre = (
            (chunk['time'] >= AUCTION_PRE_START) & 
            (chunk['time'] < SESSION_START) & 
            (chunk['trade_type'] == 'Auction')
        )
        chunk = chunk[mask_session | mask_auction_pre]
        
        # Extrair dados dos dias selecionados
        for date_int in sample_dates_int:
            day_chunk = chunk[chunk['date'] == date_int]
            if len(day_chunk) > 0:
                csv_day_data[date_int]['trades'].append(day_chunk)
                csv_day_data[date_int]['count'] += len(day_chunk)
    
    elapsed_cv = time.time() - start_cv
    
    if verbose:
        print(f"  Releitura concluída em {elapsed_cv:.0f}s")
        print()
    
    # =========================================================================
    # Executar comparações dia a dia
    # =========================================================================
    
    results = {}
    all_pass = True
    
    # V1: Total de dias
    csv_days_with_session = len([d for d in csv_all_dates 
                                  if any(csv_day_data.get(d, {}).get('count', 0) > 0 
                                         for _ in [None])])
    # Simplificar: contar dias no CSV que têm trades na sessão
    # (já filtramos acima, então csv_all_dates pode incluir dias fora da sessão)
    # Usar o total de dias que o parser encontrou vs total no CSV
    m5_days = df_m5['date'].nunique()
    # Para V1 real, precisamos contar dias com trades na sessão regular
    # Vamos usar os dados que já coletamos
    v1_pass = True  # Será verificado abaixo
    
    if verbose:
        print(f"  V1  Dias no M5: {m5_days} | Dias no CSV (com aft=N): {len(csv_all_dates)}")
    
    # Verificar cada dia
    day_results = []
    
    for date_int in sample_dates_int:
        date_str = str(date_int)
        date_obj = pd.Timestamp(f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}").date()
        
        # Dados do CSV para este dia
        if csv_day_data[date_int]['trades']:
            csv_day = pd.concat(csv_day_data[date_int]['trades'], ignore_index=True)
            csv_day = csv_day.sort_values('time')
        else:
            if verbose:
                print(f"  ⚠️ Dia {date_obj}: sem trades no CSV (pulando)")
            continue
        
        # Dados do M5 para este dia
        m5_day = df_m5[df_m5['date'] == date_obj]
        
        if len(m5_day) == 0:
            if verbose:
                print(f"  ❌ Dia {date_obj}: presente no CSV mas ausente no M5!")
            all_pass = False
            day_results.append({'date': str(date_obj), 'result': 'FAIL - ausente no M5'})
            continue
        
        # Comparações
        day_ok = True
        day_detail = {'date': str(date_obj)}
        
        # V2: Volume
        csv_vol = int(csv_day['qty'].sum())
        m5_vol = int(m5_day['volume'].sum())
        v2_ok = csv_vol == m5_vol
        day_detail['V2_volume'] = f"{'PASS' if v2_ok else 'FAIL'} (CSV={csv_vol}, M5={m5_vol})"
        if not v2_ok:
            day_ok = False
        
        # V3: Trades
        csv_trades = len(csv_day)
        m5_trades = int(m5_day['trades_count'].sum())
        v3_ok = csv_trades == m5_trades
        day_detail['V3_trades'] = f"{'PASS' if v3_ok else 'FAIL'} (CSV={csv_trades}, M5={m5_trades})"
        if not v3_ok:
            day_ok = False
        
        # Filtrar apenas barras com dados (ignorar barras vazias para V4-V7)
        m5_day_data = m5_day[m5_day['volume'] > 0]
        
        # V4: High (barras com dados apenas)
        csv_high = csv_day['price'].max()
        m5_high = m5_day_data['high'].max() if len(m5_day_data) > 0 else 0
        v4_ok = abs(csv_high - m5_high) < 0.01
        day_detail['V4_high'] = f"{'PASS' if v4_ok else 'FAIL'} (CSV={csv_high}, M5={m5_high})"
        if not v4_ok:
            day_ok = False
        
        # V5: Low (barras com dados apenas)
        csv_low = csv_day['price'].min()
        m5_low = m5_day_data['low'].min() if len(m5_day_data) > 0 else 0
        v5_ok = abs(csv_low - m5_low) < 0.01
        day_detail['V5_low'] = f"{'PASS' if v5_ok else 'FAIL'} (CSV={csv_low}, M5={m5_low})"
        if not v5_ok:
            day_ok = False
        
        # V6: Open (1ª barra com dados, não barra vazia)
        csv_open = csv_day['price'].iloc[0]
        m5_open = m5_day_data.iloc[0]['open'] if len(m5_day_data) > 0 else 0
        v6_ok = abs(csv_open - m5_open) < 0.01
        day_detail['V6_open'] = f"{'PASS' if v6_ok else 'FAIL'} (CSV={csv_open}, M5={m5_open})"
        if not v6_ok:
            day_ok = False
        
        # V7: Close (última barra com dados)
        csv_close = csv_day['price'].iloc[-1]
        m5_close = m5_day_data.iloc[-1]['close'] if len(m5_day_data) > 0 else 0
        v7_ok = abs(csv_close - m5_close) < 0.01
        day_detail['V7_close'] = f"{'PASS' if v7_ok else 'FAIL'} (CSV={csv_close}, M5={m5_close})"
        if not v7_ok:
            day_ok = False
        
        # V8: Delta
        csv_buy = int(csv_day[csv_day['trade_type'] == 'AggressorBuyer']['qty'].sum())
        csv_sell = int(csv_day[csv_day['trade_type'] == 'AggressorSeller']['qty'].sum())
        csv_delta = csv_buy - csv_sell
        m5_delta = int(m5_day.iloc[-1]['cum_delta'])
        v8_ok = csv_delta == m5_delta
        day_detail['V8_delta'] = f"{'PASS' if v8_ok else 'FAIL'} (CSV={csv_delta}, M5={m5_delta})"
        if not v8_ok:
            day_ok = False
        
        day_detail['resultado'] = 'PASS' if day_ok else 'FAIL'
        day_results.append(day_detail)
        
        if not day_ok:
            all_pass = False
        
        if verbose:
            status = "✅" if day_ok else "❌"
            print(f"  {status} Dia {date_obj}: V2={'✓' if v2_ok else '✗'} V3={'✓' if v3_ok else '✗'} "
                  f"V4={'✓' if v4_ok else '✗'} V5={'✓' if v5_ok else '✗'} "
                  f"V6={'✓' if v6_ok else '✗'} V7={'✓' if v7_ok else '✗'} V8={'✓' if v8_ok else '✗'}")
    
    # Resultado consolidado
    results = {
        'V1_dias': f"PASS (M5={m5_days}, CSV={len(csv_all_dates)})" if m5_days == len(csv_all_dates) else f"FAIL (M5={m5_days}, CSV={len(csv_all_dates)})",
        'dias_testados': len(day_results),
        'dias_pass': sum(1 for d in day_results if d.get('resultado') == 'PASS'),
        'dias_fail': sum(1 for d in day_results if d.get('resultado') == 'FAIL'),
        'detalhes': day_results,
        'todos_passaram': all_pass,
    }
    
    if m5_days != len(csv_all_dates):
        all_pass = False
        results['todos_passaram'] = False
    
    if verbose:
        print(f"\n{'='*70}")
        n_pass = results['dias_pass']
        n_total = results['dias_testados']
        print(f"  RESULTADO VALIDAÇÃO CRUZADA: {'✅ APROVADA' if all_pass else '❌ FALHA'}")
        print(f"  Dias testados: {n_total} | Pass: {n_pass} | Fail: {n_total - n_pass}")
        print(f"  V1 (dias totais): {results['V1_dias']}")
        print(f"{'='*70}\n")
    
    return results, all_pass


# =============================================================================
# MAIN
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description='Parser Tick → M5 Enriquecido (v1.1)')
    parser.add_argument('--input', required=True, help='Caminho para o CSV de entrada')
    parser.add_argument('--output', required=True, help='Caminho para o Parquet de saída')
    parser.add_argument('--asset', choices=['WDO', 'WIN'], default=None, help='Ativo (auto-detectado se não informado)')
    parser.add_argument('--cross-validate', action='store_true', default=True, help='Executar validação cruzada')
    parser.add_argument('--cv-days', type=int, default=CROSS_VALIDATION_DAYS, help='Dias para validação cruzada')
    parser.add_argument('--quiet', action='store_true', help='Modo silencioso')
    
    args = parser.parse_args()
    verbose = not args.quiet
    
    # Processar
    df_m5, metadata = process_csv_to_m5(args.input, args.output, asset=args.asset, verbose=verbose)
    
    # Validação interna
    internal_results = validate_internal(df_m5, metadata, verbose=verbose)
    
    # Validação cruzada (CORREÇÃO v1.1)
    cross_results = None
    cross_pass = True
    if args.cross_validate:
        cross_results, cross_pass = validate_cross(
            df_m5, args.input, metadata, n_days=args.cv_days, verbose=verbose
        )
    
    # Resultado final
    internal_pass = all('PASS' in str(v) for v in internal_results.values())
    all_pass = internal_pass and cross_pass
    
    # Gerar certificado (CORREÇÃO v1.1: completo)
    cert_path = Path(args.output).with_suffix('.json')
    
    certificate = {
        'versao_parser': '1.1',
        'arquivo_origem': metadata['csv_filename'],
        'csv_md5': metadata['csv_md5'],
        'csv_tamanho_bytes': metadata['csv_size_bytes'],
        'ativo': metadata['asset'],
        'precisao_precos': metadata['price_decimals'],
        'csv_linhas_total': metadata['total_lines_read'],
        'csv_linhas_sessao': metadata['total_lines_session'],
        'csv_linhas_excluidas_horario': metadata['total_lines_excluded_time'],
        'csv_linhas_excluidas_aftermarket': metadata['total_lines_excluded_aft'],
        'csv_linhas_leilao_pre_0900': metadata['total_lines_auction_pre'],
        'processado_em': datetime.now().isoformat(),
        'periodo': {
            'inicio': metadata['date_start'],
            'fim': metadata['date_end']
        },
        'dias_uteis': metadata['total_days'],
        'barras_m5_total': metadata['total_bars'],
        'barras_por_dia': BARS_PER_DAY,
        'barras_vazias': metadata['empty_bars'],
        'volume_total_contratos': metadata['total_volume'],
        'trades_total_sessao': metadata['total_trades'],
        'preco_min': metadata['price_min'],
        'preco_max': metadata['price_max'],
        'tempo_processamento_segundos': metadata['processing_time_seconds'],
        'validacao_interna': internal_results,
        'validacao_cruzada': cross_results,
        'arquivo_saida': os.path.basename(args.output),
        'tamanho_saida_bytes': metadata['output_size_bytes'],
        'todos_testes_passaram': all_pass,
    }
    
    with open(cert_path, 'w') as f:
        json.dump(certificate, f, indent=2, default=str)
    
    if verbose:
        print(f"  📄 Certificado salvo: {cert_path}")
        if all_pass:
            print(f"\n  🎯 PROCESSAMENTO E VALIDAÇÃO COMPLETOS — APROVADO")
        else:
            print(f"\n  ⚠️  ATENÇÃO: Nem todos os testes passaram. Revisar antes de prosseguir.")
    
    if not all_pass:
        sys.exit(1)


if __name__ == '__main__':
    main()
