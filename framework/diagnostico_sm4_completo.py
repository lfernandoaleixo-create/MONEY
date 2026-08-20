"""
Diagnóstico SM4 Completo — Identificar onde o funil bloqueia trades.

Problemas conhecidos:
1. RANGE_MULTIPLIER_10Q = 2.5 (muito restritivo — exige barra 2.5× maior que média)
2. Descredenciamento em até 3 barras (close < open da 10Q) — muito exigente
3. max_risco_pts = 300 WIN / 15 WDO — pode vetar setups válidos
4. BODY_RATIO_10Q = 0.75 — exige corpo muito cheio

Vamos instrumentar cada critério para contar onde morre.
"""

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Bar, Asset, Indicators, State
from engines.data_engine import DataEngine
from engines.backtest_runner import BacktestRunner
from strategies.sm4_pedala_robinho import SM4Base, BODY_RATIO_10Q, RANGE_MULTIPLIER_10Q
from helpers.pattern_detection import is_candle_forca
from helpers.pr_calculator import build_pr_list, get_pr_prices

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


def diagnose_sm4_funil(asset, parquet):
    """Instrumentar a SM4 para contar onde cada armação morre."""
    de = DataEngine(parquet, asset)
    de.load()
    
    # Contadores
    total_bars = 0
    c1_body = 0          # Passa body >= 75%
    c2_range_mult = 0    # Passa range >= 2.5× média
    c3_range_min = 0     # Passa range >= min_range_10q
    c4_cruza_pr = 0      # Passa rompimento de PR
    c5_extremo = 0       # Passa extremo de range (Bollinger)
    all_pass = 0         # Passa TODOS os critérios → armado
    
    # Para o descredenciamento
    armed_count = 0
    descred_count = 0
    descred_risco_alto = 0
    descred_payoff_baixo = 0
    descred_ok = 0
    timeout_count = 0
    
    last_10_ranges = []
    
    for bar, indicators, is_day_start, is_day_end in de.iterate_bars():
        total_bars += 1
        
        last_10_ranges.append(bar.range_size)
        if len(last_10_ranges) > 11:
            last_10_ranges.pop(0)
        
        if len(last_10_ranges) < 6:
            continue
        
        recent = last_10_ranges[:-1]
        prs = get_pr_prices(build_pr_list(bar, indicators))
        
        min_range = 200 if asset == Asset.WIN else 10.0
        
        # Critério 1: Body ratio
        if bar.range_size > 0 and bar.body_size / bar.range_size >= BODY_RATIO_10Q:
            c1_body += 1
        
        # Critério 2: Range >= 2.5× max recente
        max_recent = max(recent) if recent else 1
        if bar.range_size >= RANGE_MULTIPLIER_10Q * max_recent:
            c2_range_mult += 1
        
        # Critério 3: Range >= min_range
        if bar.range_size >= min_range:
            c3_range_min += 1
        
        # Critério 4: Cruza PR
        if prs:
            direction = 1 if bar.close > bar.open else -1
            if direction == 1:
                prs_crossed = [p for p in prs if p < bar.high and p > bar.open]
            else:
                prs_crossed = [p for p in prs if p > bar.low and p < bar.open]
            if prs_crossed:
                c4_cruza_pr += 1
        
        # Critério 5: Extremo de range
        if indicators.bollinger_upper == 0 or indicators.bollinger_lower == 0:
            c5_extremo += 1
        else:
            bb_range = indicators.bollinger_upper - indicators.bollinger_lower
            if bb_range <= 0:
                c5_extremo += 1
            else:
                terco = bb_range / 3.0
                if bar.close > (indicators.bollinger_upper - terco) or \
                   bar.close < (indicators.bollinger_lower + terco):
                    c5_extremo += 1
        
        # Todos juntos (is_candle_forca + extremo)
        result = is_candle_forca(
            bar=bar,
            recent_ranges=recent,
            prs_list=prs,
            min_body_pct=BODY_RATIO_10Q,
            range_multiplier=RANGE_MULTIPLIER_10Q,
            min_range_pts=min_range,
        )
        if result.is_valid:
            all_pass += 1
    
    print(f"\n  FUNIL SM4 ({asset.value}) — {total_bars} barras:")
    print(f"  {'─'*50}")
    print(f"  C1 Body >= 75%:           {c1_body:>6} ({c1_body/total_bars*100:.1f}%)")
    print(f"  C2 Range >= 2.5× média:   {c2_range_mult:>6} ({c2_range_mult/total_bars*100:.2f}%)")
    print(f"  C3 Range >= {min_range} pts:     {c3_range_min:>6} ({c3_range_min/total_bars*100:.1f}%)")
    print(f"  C4 Cruza PR:              {c4_cruza_pr:>6} ({c4_cruza_pr/total_bars*100:.1f}%)")
    print(f"  C5 Extremo Bollinger:     {c5_extremo:>6} ({c5_extremo/total_bars*100:.1f}%)")
    print(f"  TODOS (is_candle_forca):  {all_pass:>6} ({all_pass/total_bars*100:.2f}%)")
    
    # Agora testar com limiares relaxados
    print(f"\n  --- Com RANGE_MULTIPLIER relaxado ---")
    for mult in [2.5, 2.0, 1.8, 1.5]:
        count = 0
        for bar, indicators, is_day_start, is_day_end in de.iterate_bars():
            last_10_ranges_2 = []
            # Simplificação: usar is_candle_forca com mult diferente
            pass
        # Mais simples: contar quantas barras passam C2 com mult diferente
        de2 = DataEngine(parquet, asset)
        de2.load()
        last_r = []
        count = 0
        for bar, indicators, is_day_start, is_day_end in de2.iterate_bars():
            last_r.append(bar.range_size)
            if len(last_r) > 11:
                last_r.pop(0)
            if len(last_r) < 6:
                continue
            recent = last_r[:-1]
            prs = get_pr_prices(build_pr_list(bar, indicators))
            result = is_candle_forca(
                bar=bar,
                recent_ranges=recent,
                prs_list=prs,
                min_body_pct=BODY_RATIO_10Q,
                range_multiplier=mult,
                min_range_pts=min_range,
            )
            if result.is_valid:
                count += 1
        print(f"    mult={mult}: {count} candles 10Q")
    
    return all_pass


def run_sm4_backtest(asset, parquet, label, params_override=None):
    """Roda backtest SM4 com parâmetros customizados."""
    params = {
        'limiar_assimetria': RANGE_MULTIPLIER_10Q,
        'gate_absorcao_enabled': False,
    }
    if params_override:
        params.update(params_override)
    
    config = {
        'id': f'SM4_{label}',
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 3,
        'time_stop_bars': 20,
        'allowed_directions': [1, -1],
        'description': f'SM4 {label}',
        'params': params,
    }
    
    strategy = SM4Base(config)
    
    runner_config = {
        'parquet_path': parquet,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    
    runner = BacktestRunner(runner_config)
    result = runner.run()
    return result


def main():
    print("=" * 80)
    print("  DIAGNÓSTICO SM4 — PEDALA ROBINHO")
    print("=" * 80)
    
    # Funil detalhado
    for asset, parquet in [(Asset.WIN, PARQUET_WIN), (Asset.WDO, PARQUET_WDO)]:
        diagnose_sm4_funil(asset, parquet)
    
    # Backtest com variações
    print(f"\n{'='*80}")
    print("  BACKTEST SM4 — VARIAÇÕES DE PARÂMETROS")
    print(f"{'='*80}")
    
    scenarios = [
        ("DEFAULT (2.5×)", {}),
        ("MULT=2.0", {'limiar_assimetria': 2.0}),
        ("MULT=1.8", {'limiar_assimetria': 1.8}),
        ("MULT=1.5", {'limiar_assimetria': 1.5}),
    ]
    
    for asset_name, asset, parquet in [("WIN", Asset.WIN, PARQUET_WIN), ("WDO", Asset.WDO, PARQUET_WDO)]:
        print(f"\n  {asset_name}:")
        print(f"  {'Cenário':<20} {'Trades':>7} {'PF':>7} {'WR':>7}")
        print(f"  {'─'*45}")
        for label, params in scenarios:
            result = run_sm4_backtest(asset, parquet, f"{asset_name}_{label}", params)
            trades = result['total_trades']
            pf = result.get('profit_factor', 0)
            wr = result.get('win_rate', 0) * 100
            print(f"  {label:<20} {trades:>7} {pf:>7.2f} {wr:>6.1f}%")


if __name__ == '__main__':
    main()
