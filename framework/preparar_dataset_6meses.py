"""
Prepara o dataset de 6 meses representativos para calibração.
Meses selecionados (conforme Documento de Métrica Master v2.0):
  1. Dez/2024 (Tendência/Tendência)
  2. Ago/2024 (Tendência/Normal)
  3. Fev/2025 (Consolidação/Consolidação)
  4. Out/2024 (Consolidação/Normal)
  5. Mai/2024 (Normal/Normal)
  6. Jul/2025 (Normal/Normal)
"""
import pandas as pd
import os

DATA_DIR = "/home/ubuntu/projeto_trading/dados/m5"
OUTPUT_DIR = "/home/ubuntu/projeto_trading/dados/m5"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Meses representativos (ano, mês)
MESES = [
    (2024, 12),  # Dez/2024 - Tendência
    (2024, 8),   # Ago/2024 - Tendência
    (2025, 2),   # Fev/2025 - Consolidação
    (2024, 10),  # Out/2024 - Consolidação
    (2024, 5),   # Mai/2024 - Normal
    (2025, 7),   # Jul/2025 - Normal
]

def load_and_filter(asset: str):
    """Carrega todos os Parquets de um ativo e filtra os 6 meses."""
    # Carregar todos os anos
    dfs = []
    for year in [2023, 2024, 2025, 2026]:
        path = os.path.join(DATA_DIR, f"{asset}_{year}_M5.parquet")
        if os.path.exists(path):
            df = pd.read_parquet(path)
            dfs.append(df)
            print(f"  Carregado: {asset}_{year}_M5.parquet ({len(df)} barras)")
    
    full_df = pd.concat(dfs, ignore_index=True)
    full_df['date'] = pd.to_datetime(full_df['date'])
    full_df = full_df.sort_values(['date', 'time_start']).reset_index(drop=True)
    print(f"  Total {asset}: {len(full_df)} barras")
    
    # Filtrar os 6 meses
    mask = pd.Series([False] * len(full_df))
    for year, month in MESES:
        m = (full_df['date'].dt.year == year) & (full_df['date'].dt.month == month)
        mask = mask | m
    
    filtered = full_df[mask].reset_index(drop=True)
    print(f"  Filtrado (6 meses): {len(filtered)} barras")
    
    # Verificar cobertura
    for year, month in MESES:
        m = (filtered['date'].dt.year == year) & (filtered['date'].dt.month == month)
        count = m.sum()
        days = filtered[m]['date'].dt.date.nunique()
        print(f"    {year}-{month:02d}: {count} barras, {days} dias")
    
    return filtered

print("=" * 60)
print("PREPARANDO DATASET DE 6 MESES REPRESENTATIVOS")
print("=" * 60)

print("\n--- WIN ---")
win_df = load_and_filter("WIN")

print("\n--- WDO ---")
wdo_df = load_and_filter("WDO")

# Salvar
win_path = os.path.join(OUTPUT_DIR, "WIN_6MESES_REPRESENTATIVOS.parquet")
wdo_path = os.path.join(OUTPUT_DIR, "WDO_6MESES_REPRESENTATIVOS.parquet")

win_df.to_parquet(win_path, index=False)
wdo_df.to_parquet(wdo_path, index=False)

print(f"\n✅ Salvo: {win_path} ({len(win_df)} barras)")
print(f"✅ Salvo: {wdo_path} ({len(wdo_df)} barras)")

# Resumo final
print(f"\n{'=' * 60}")
print(f"RESUMO DO DATASET")
print(f"{'=' * 60}")
print(f"WIN: {len(win_df)} barras, {win_df['date'].nunique()} dias")
print(f"WDO: {len(wdo_df)} barras, {wdo_df['date'].nunique()} dias")
print(f"Meses cobertos: {len(MESES)}")
print(f"Regimes: 2 Tendência + 2 Consolidação + 2 Normal")
