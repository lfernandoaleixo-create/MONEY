"""
Verificação Profunda dos 8 Datasets M5
========================================
Testes realizados:
1. Dias duplicados (dentro de cada arquivo e entre arquivos do mesmo ativo)
2. Barras duplicadas (mesmo date + time_start)
3. Volume médio por dia e por ano (sanity check)
4. Outliers de preço (gaps > 3% entre barras consecutivas)
5. Consistência cruzada WIN vs WDO (mesmos dias úteis)
6. Barras por dia (deve ser 108 ou menos, nunca mais)
7. Horários válidos (09:00 a 17:55, intervalos de 5 min)
8. Preços razoáveis (sem zeros, sem negativos, sem spikes absurdos)
9. Volume total por ano (comparação entre ativos)
10. Verificação de barras vazias (empty_bar=True deve ter volume=0)
"""

import pandas as pd
import numpy as np
from datetime import time
import sys

DATA_DIR = '/home/ubuntu/projeto_trading/dados/m5'

FILES = {
    'WDO_2023': f'{DATA_DIR}/WDO_2023_M5.parquet',
    'WDO_2024': f'{DATA_DIR}/WDO_2024_M5.parquet',
    'WDO_2025': f'{DATA_DIR}/WDO_2025_M5.parquet',
    'WDO_2026': f'{DATA_DIR}/WDO_2026_M5.parquet',
    'WIN_2023': f'{DATA_DIR}/WIN_2023_M5.parquet',
    'WIN_2024': f'{DATA_DIR}/WIN_2024_M5.parquet',
    'WIN_2025': f'{DATA_DIR}/WIN_2025_M5.parquet',
    'WIN_2026': f'{DATA_DIR}/WIN_2026_M5.parquet',
}

# Horários válidos de início de barra M5 (09:00 a 17:55)
VALID_TIMES = []
for h in range(9, 18):
    for m in range(0, 60, 5):
        if h == 17 and m > 55:
            break
        VALID_TIMES.append(f'{h:02d}:{m:02d}:00')

results = []
all_passed = True

def log(test_name, dataset, status, detail=""):
    global all_passed
    icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
    if status == "FAIL":
        all_passed = False
    results.append({
        'test': test_name,
        'dataset': dataset,
        'status': status,
        'detail': detail,
    })
    print(f"  {icon} [{dataset}] {test_name}: {detail}")


print("=" * 80)
print("VERIFICAÇÃO PROFUNDA DOS DADOS M5")
print("=" * 80)

# Carregar todos os datasets
datasets = {}
for name, path in FILES.items():
    datasets[name] = pd.read_parquet(path)

# ============================================================
# TESTE 1: Dias duplicados dentro de cada arquivo
# ============================================================
print("\n--- TESTE 1: Dias duplicados dentro de cada arquivo ---")
for name, df in datasets.items():
    dates = df['date'].tolist()
    # Verificar se há linhas com mesmo date + time_start
    dupes = df.duplicated(subset=['date', 'time_start'], keep=False)
    n_dupes = dupes.sum()
    if n_dupes == 0:
        log("Barras duplicadas", name, "PASS", "0 duplicatas")
    else:
        log("Barras duplicadas", name, "FAIL", f"{n_dupes} barras duplicadas!")

# ============================================================
# TESTE 2: Dias duplicados entre arquivos do mesmo ativo
# ============================================================
print("\n--- TESTE 2: Dias duplicados entre anos (mesmo ativo) ---")
for ativo in ['WDO', 'WIN']:
    all_dates = set()
    overlap_found = False
    for year in ['2023', '2024', '2025', '2026']:
        name = f'{ativo}_{year}'
        df = datasets[name]
        dates_set = set(df['date'].unique())
        overlap = all_dates & dates_set
        if overlap:
            log("Overlap entre anos", name, "FAIL", f"{len(overlap)} dias em comum com anos anteriores: {sorted(list(overlap))[:5]}")
            overlap_found = True
        all_dates |= dates_set
    if not overlap_found:
        log("Overlap entre anos", ativo, "PASS", "0 dias em comum entre arquivos")

# ============================================================
# TESTE 3: Volume médio por dia e por ano
# ============================================================
print("\n--- TESTE 3: Volume médio por dia ---")
for name, df in datasets.items():
    daily_vol = df.groupby('date')['volume'].sum()
    avg_vol = daily_vol.mean()
    min_vol = daily_vol.min()
    max_vol = daily_vol.max()
    
    # Sanity: WDO deve ter 200K-5M/dia, WIN deve ter 500K-25M/dia
    ativo = name.split('_')[0]
    if ativo == 'WDO':
        ok = 200_000 <= avg_vol <= 5_000_000
    else:
        ok = 500_000 <= avg_vol <= 25_000_000
    
    status = "PASS" if ok else "WARN"
    log("Volume médio/dia", name, status, 
        f"Avg={avg_vol:,.0f} | Min={min_vol:,.0f} | Max={max_vol:,.0f}")

# ============================================================
# TESTE 4: Outliers de preço (gaps > 3% entre barras consecutivas)
# ============================================================
print("\n--- TESTE 4: Gaps de preço > 3% entre barras consecutivas ---")
for name, df in datasets.items():
    # Só considerar barras com volume > 0
    df_real = df[df['volume'] > 0].copy()
    if len(df_real) < 2:
        continue
    
    # Calcular gap percentual
    closes = df_real['close'].values
    gaps = np.abs(np.diff(closes) / closes[:-1]) * 100
    
    # Filtrar: gaps > 3% que NÃO são na abertura do dia
    dates = df_real['date'].values
    big_gaps = []
    for i, gap in enumerate(gaps):
        if gap > 3.0:
            # Verificar se é mudança de dia (gap de abertura é normal)
            if dates[i] != dates[i+1]:
                continue  # Gap entre dias é normal
            big_gaps.append((i, gap, closes[i], closes[i+1]))
    
    if len(big_gaps) == 0:
        log("Gaps intraday > 3%", name, "PASS", "0 gaps anômalos")
    else:
        log("Gaps intraday > 3%", name, "WARN", 
            f"{len(big_gaps)} gaps (max={max(g[1] for g in big_gaps):.1f}%)")

# ============================================================
# TESTE 5: Consistência cruzada WIN vs WDO (mesmos dias úteis)
# ============================================================
print("\n--- TESTE 5: Consistência cruzada WIN vs WDO (mesmos dias) ---")
for year in ['2023', '2024', '2025', '2026']:
    wdo_dates = set(datasets[f'WDO_{year}']['date'].unique())
    win_dates = set(datasets[f'WIN_{year}']['date'].unique())
    
    only_wdo = wdo_dates - win_dates
    only_win = win_dates - wdo_dates
    common = wdo_dates & win_dates
    
    if only_wdo or only_win:
        log(f"Mesmos dias {year}", f"WDO vs WIN", "WARN",
            f"Comum={len(common)} | Só WDO={len(only_wdo)} | Só WIN={len(only_win)}")
        if only_wdo:
            print(f"       Dias só no WDO: {sorted(list(only_wdo))[:5]}")
        if only_win:
            print(f"       Dias só no WIN: {sorted(list(only_win))[:5]}")
    else:
        log(f"Mesmos dias {year}", f"WDO vs WIN", "PASS", f"{len(common)} dias em comum, 0 diferenças")

# ============================================================
# TESTE 6: Barras por dia (deve ser <= 108)
# ============================================================
print("\n--- TESTE 6: Barras por dia (max 108) ---")
for name, df in datasets.items():
    bars_per_day = df.groupby('date').size()
    max_bars = bars_per_day.max()
    min_bars = bars_per_day.min()
    
    if max_bars > 108:
        log("Barras/dia <= 108", name, "FAIL", f"Max={max_bars} barras em um dia!")
    elif min_bars < 50:
        log("Barras/dia <= 108", name, "WARN", f"Min={min_bars} (dia curto?), Max={max_bars}")
    else:
        log("Barras/dia <= 108", name, "PASS", f"Min={min_bars}, Max={max_bars}")

# ============================================================
# TESTE 7: Horários válidos (09:00 a 17:55, intervalos de 5 min)
# ============================================================
print("\n--- TESTE 7: Horários válidos ---")
for name, df in datasets.items():
    unique_times = df['time_start'].unique()
    invalid_times = [t for t in unique_times if t not in VALID_TIMES]
    
    if len(invalid_times) == 0:
        log("Horários válidos", name, "PASS", f"{len(unique_times)} horários únicos, todos válidos")
    else:
        log("Horários válidos", name, "FAIL", f"{len(invalid_times)} horários inválidos: {invalid_times[:5]}")

# ============================================================
# TESTE 8: Preços razoáveis
# ============================================================
print("\n--- TESTE 8: Preços razoáveis (sem zeros, negativos, ou absurdos) ---")
for name, df in datasets.items():
    ativo = name.split('_')[0]
    
    # Zeros ou negativos
    zeros = ((df['open'] <= 0) | (df['high'] <= 0) | (df['low'] <= 0) | (df['close'] <= 0)).sum()
    
    # Range razoável
    if ativo == 'WDO':
        out_of_range = ((df['close'] < 3000) | (df['close'] > 8000)).sum()
    else:
        out_of_range = ((df['close'] < 80000) | (df['close'] > 250000)).sum()
    
    if zeros == 0 and out_of_range == 0:
        log("Preços razoáveis", name, "PASS", "0 zeros, 0 fora do range")
    else:
        log("Preços razoáveis", name, "FAIL", f"Zeros={zeros}, Fora do range={out_of_range}")

# ============================================================
# TESTE 9: Volume total por ano (comparação)
# ============================================================
print("\n--- TESTE 9: Volume total por ano ---")
for ativo in ['WDO', 'WIN']:
    print(f"  {ativo}:")
    for year in ['2023', '2024', '2025', '2026']:
        name = f'{ativo}_{year}'
        df = datasets[name]
        total_vol = df['volume'].sum()
        days = df['date'].nunique()
        avg = total_vol / days if days > 0 else 0
        print(f"    {year}: {total_vol:>12,} contratos em {days} dias (avg {avg:,.0f}/dia)")

# ============================================================
# TESTE 10: Barras vazias consistentes
# ============================================================
print("\n--- TESTE 10: Barras vazias (empty_bar=True → volume=0) ---")
for name, df in datasets.items():
    empty = df[df['empty_bar'] == True]
    if len(empty) == 0:
        log("Barras vazias", name, "PASS", "0 barras vazias")
        continue
    
    # Verificar que volume=0 nas barras vazias
    bad_empty = empty[empty['volume'] != 0]
    if len(bad_empty) == 0:
        log("Barras vazias", name, "PASS", f"{len(empty)} barras vazias, todas com volume=0")
    else:
        log("Barras vazias", name, "FAIL", f"{len(bad_empty)} barras vazias COM volume!")

# ============================================================
# RESUMO FINAL
# ============================================================
print("\n" + "=" * 80)
print("RESUMO FINAL")
print("=" * 80)

pass_count = sum(1 for r in results if r['status'] == 'PASS')
warn_count = sum(1 for r in results if r['status'] == 'WARN')
fail_count = sum(1 for r in results if r['status'] == 'FAIL')

print(f"\n  ✅ PASS: {pass_count}")
print(f"  ⚠️  WARN: {warn_count}")
print(f"  ❌ FAIL: {fail_count}")

if fail_count == 0:
    print("\n  🎯 TODOS OS TESTES CRÍTICOS PASSARAM!")
    if warn_count > 0:
        print(f"  ⚠️  {warn_count} warnings para investigar (não são bloqueantes)")
else:
    print(f"\n  🚨 {fail_count} FALHAS CRÍTICAS — INVESTIGAR ANTES DE PROSSEGUIR!")

print("\n" + "=" * 80)
