"""
INVESTIGAÇÃO DO GATE DE REGIME — Por que está tão passivo?
===========================================================
O Gate fez apenas 16 vetos em 12 meses (2024).
Preciso entender:
1. Qual regime o classificador está detectando na maioria das barras?
2. Qual a confiança média? (se < 0.3, nunca veta)
3. Quantas barras são TREND vs CONSOLIDATION vs TRANSITION?
4. As instâncias frágeis (SM12_4_DL_WDO etc) estão gerando sinais em barras de consolidação?
"""

import sys
import time
import pandas as pd
import numpy as np
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.data_engine import DataEngine
from helpers.regime_classifier import classify_regime


def analyze_regime_distribution(parquet_path, asset_label):
    """Analisa a distribuição de regimes ao longo do período."""
    de = DataEngine(parquet_path, asset_label)
    de.load()

    regime_counts = defaultdict(int)
    confidence_by_regime = defaultdict(list)
    confidence_above_03 = 0
    total_bars = 0
    bars_with_warmup = 0

    # Buffer para classificar regime (precisa de 30 barras)
    bars_buffer = []

    last_indicators = None

    for bar, indicators, is_day_start, is_day_end in de.iterate_bars():
        total_bars += 1

        if not indicators.warmup_complete:
            continue

        bars_with_warmup += 1
        bars_buffer.append(bar)
        last_indicators = indicators

        # Manter apenas últimas 50 barras
        if len(bars_buffer) > 50:
            bars_buffer = bars_buffer[-50:]

        # Classificar a cada 5 barras (para não ser muito lento)
        if bars_with_warmup % 5 == 0 and len(bars_buffer) >= 30:
            result = classify_regime(bars_buffer[-30:], last_indicators)
            regime = result.regime.value.lower() if hasattr(result.regime, 'value') else str(result.regime)
            confidence = result.confidence

            regime_counts[regime] += 1
            confidence_by_regime[regime].append(confidence)

            if confidence >= 0.3:
                confidence_above_03 += 1

    total_classified = sum(regime_counts.values())

    print(f"\n  === {asset_label} ({parquet_path.split('/')[-1]}) ===")
    print(f"  Total barras: {total_bars} | Com warmup: {bars_with_warmup} | Classificadas: {total_classified}")
    print(f"\n  Distribuição de Regimes:")
    for regime, count in sorted(regime_counts.items(), key=lambda x: -x[1]):
        pct = count / total_classified * 100 if total_classified > 0 else 0
        avg_conf = np.mean(confidence_by_regime[regime]) if confidence_by_regime[regime] else 0
        median_conf = np.median(confidence_by_regime[regime]) if confidence_by_regime[regime] else 0
        print(f"    {regime:<15}: {count:>5} ({pct:>5.1f}%) | Confiança média: {avg_conf:.3f} | Mediana: {median_conf:.3f}")

    pct_above = confidence_above_03 / total_classified * 100 if total_classified > 0 else 0
    print(f"\n  Barras com confiança >= 0.3: {confidence_above_03}/{total_classified} ({pct_above:.1f}%)")

    # Verificar: quantas barras de CONSOLIDATION têm confiança >= 0.3?
    # (essas são as que poderiam vetar instâncias de TREND)
    consol_above_03 = sum(1 for c in confidence_by_regime.get('consolidation', []) if c >= 0.3)
    trend_above_03 = sum(1 for c in confidence_by_regime.get('trend', []) if c >= 0.3)
    print(f"  CONSOLIDATION com conf >= 0.3: {consol_above_03} (vetaria instâncias de TREND)")
    print(f"  TREND com conf >= 0.3: {trend_above_03} (vetaria instâncias de CONSOLIDATION)")

    return {
        'regime_counts': dict(regime_counts),
        'confidence_by_regime': {k: {'mean': float(np.mean(v)), 'median': float(np.median(v))}
                                  for k, v in confidence_by_regime.items()},
        'pct_above_03': pct_above,
    }


def main():
    print("=" * 70)
    print("  INVESTIGAÇÃO DO GATE DE REGIME")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)

    # Analisar 2024 (onde temos o maior volume de dados)
    print("\n  [1/2] Analisando WIN 2024...")
    result_win = analyze_regime_distribution('../dados/m5/WIN_2024_M5.parquet', 'WIN')

    print("\n  [2/2] Analisando WDO 2024...")
    result_wdo = analyze_regime_distribution('../dados/m5/WDO_2024_M5.parquet', 'WDO')

    # --- Diagnóstico ---
    print("\n" + "=" * 70)
    print("  DIAGNÓSTICO")
    print("=" * 70)

    # O Gate só veta SM8 (consolidation) quando regime = TREND com conf >= 0.3
    # Mas SM12_4_DL_WDO (trend) deveria ser vetada quando regime = CONSOLIDATION com conf >= 0.3
    # Se poucas barras são CONSOLIDATION com conf >= 0.3, o Gate nunca veta instâncias de TREND

    print(f"\n  O Gate de Regime veta uma instância 'trend' quando:")
    print(f"    - Regime detectado = CONSOLIDATION")
    print(f"    - Confiança >= 0.3")
    print(f"")
    print(f"  O Gate de Regime veta uma instância 'consolidation' quando:")
    print(f"    - Regime detectado = TREND")
    print(f"    - Confiança >= 0.3")
    print(f"")
    print(f"  PROBLEMA: Se o classificador raramente detecta CONSOLIDATION com alta confiança,")
    print(f"  as instâncias de TREND (como SM12_4_DL_WDO) NUNCA serão vetadas.")
    print(f"")
    print(f"  SOLUÇÃO POSSÍVEL: O Gate precisa ser mais agressivo OU o classificador")
    print(f"  precisa ser recalibrado para detectar consolidação com mais frequência.")


if __name__ == '__main__':
    main()
