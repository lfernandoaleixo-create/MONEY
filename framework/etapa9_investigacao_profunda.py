"""
Etapa 9 — Investigação Profunda
================================
O Cérebro tem operacionais para cada ciclo e um Gate de Regime.
Se está falhando nos 18 meses, algo na engrenagem está quebrado.

Esta investigação vai:
1. Mapear o regime REAL de cada mês (usando dados de preço, não o classificador)
2. Verificar QUEM está operando em cada mês (instâncias de tendência vs consolidação)
3. Identificar se o problema é: (a) instâncias no ciclo errado, (b) classificador cego, 
   (c) parâmetros errados, ou (d) outra coisa

Abordagem: Classificar cada MÊS como TENDÊNCIA ou CONSOLIDAÇÃO usando métricas
objetivas de mercado (amplitude, direcionalidade, ADX proxy), e depois cruzar
com quais instâncias operaram e seus resultados.
"""

import sys
import json
import pandas as pd
import numpy as np
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Bar, Indicators, Asset
from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances

# ============================================================
# PARTE 1: CLASSIFICAR REGIME REAL DE CADA MÊS
# ============================================================

def classify_month_regime(df_month, asset_name):
    """
    Classifica o regime de um mês usando métricas OBJETIVAS:
    - Direcionalidade: (close_final - close_inicial) / amplitude_total
      Se > 0.4 → TENDÊNCIA, se < 0.2 → CONSOLIDAÇÃO
    - Amplitude mensal / ATR médio: Se > 15 → TENDÊNCIA, se < 8 → CONSOLIDAÇÃO
    - % de barras com close acima/abaixo da EMA20: Se > 70% → TENDÊNCIA
    """
    if len(df_month) < 20:
        return 'INDEFINIDO', {}
    
    opens = df_month['open'].values
    closes = df_month['close'].values
    highs = df_month['high'].values
    lows = df_month['low'].values
    
    # Amplitude mensal
    max_high = highs.max()
    min_low = lows.min()
    amplitude = max_high - min_low
    
    # Direcionalidade: quanto do range foi "usado" na direção
    move = closes[-1] - opens[0]
    direcionalidade = abs(move) / amplitude if amplitude > 0 else 0
    
    # ATR proxy (média dos ranges das barras)
    ranges = highs - lows
    atr_medio = ranges.mean()
    
    # Amplitude em ATRs
    amplitude_atr = amplitude / atr_medio if atr_medio > 0 else 0
    
    # EMA20 proxy (rolling mean dos closes)
    ema20 = pd.Series(closes).ewm(span=20).mean().values
    above_ema = sum(1 for i in range(len(closes)) if closes[i] > ema20[i])
    pct_above = above_ema / len(closes)
    dominance = max(pct_above, 1 - pct_above)
    
    # Contagem de barras consecutivas na mesma direção (proxy de momentum)
    directions = [1 if closes[i] > closes[i-1] else -1 for i in range(1, len(closes))]
    max_streak = 1
    current_streak = 1
    for i in range(1, len(directions)):
        if directions[i] == directions[i-1]:
            current_streak += 1
            max_streak = max(max_streak, current_streak)
        else:
            current_streak = 1
    
    # Classificação por múltiplos critérios
    score_trend = 0
    score_consol = 0
    
    # Critério 1: Direcionalidade
    if direcionalidade > 0.40:
        score_trend += 2
    elif direcionalidade > 0.25:
        score_trend += 1
    elif direcionalidade < 0.15:
        score_consol += 2
    elif direcionalidade < 0.25:
        score_consol += 1
    
    # Critério 2: Amplitude em ATRs
    if amplitude_atr > 15:
        score_trend += 2
    elif amplitude_atr > 10:
        score_trend += 1
    elif amplitude_atr < 7:
        score_consol += 2
    elif amplitude_atr < 10:
        score_consol += 1
    
    # Critério 3: Dominância EMA
    if dominance > 0.70:
        score_trend += 2
    elif dominance > 0.60:
        score_trend += 1
    elif dominance < 0.55:
        score_consol += 1
    
    # Critério 4: Max streak
    if max_streak >= 8:
        score_trend += 1
    elif max_streak <= 3:
        score_consol += 1
    
    # Decisão
    if score_trend >= 4:
        regime = 'TENDENCIA'
    elif score_consol >= 4:
        regime = 'CONSOLIDACAO'
    elif score_trend > score_consol:
        regime = 'TENDENCIA_FRACA'
    elif score_consol > score_trend:
        regime = 'CONSOLIDACAO_FRACA'
    else:
        regime = 'MISTO'
    
    metrics = {
        'direcionalidade': round(direcionalidade, 3),
        'amplitude_atr': round(amplitude_atr, 1),
        'dominance_ema': round(dominance, 3),
        'max_streak': max_streak,
        'score_trend': score_trend,
        'score_consol': score_consol,
        'move_pts': round(move, 2),
        'amplitude_pts': round(amplitude, 2),
    }
    
    return regime, metrics


# ============================================================
# PARTE 2: RODAR BACKTEST E COLETAR TRADES POR MÊS/INSTÂNCIA
# ============================================================

def run_full_backtest():
    """Roda o backtest completo nos 18 meses e retorna trades detalhados."""
    # Concatenar parquets 2023+2024 em arquivos temporários
    import pandas as pd
    
    win_23 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet')
    win_24 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet')
    win_all = pd.concat([win_23, win_24], ignore_index=True)
    win_path = '/tmp/WIN_18MESES_M5.parquet'
    win_all.to_parquet(win_path)
    
    wdo_23 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet')
    wdo_24 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet')
    wdo_all = pd.concat([wdo_23, wdo_24], ignore_index=True)
    wdo_path = '/tmp/WDO_18MESES_M5.parquet'
    wdo_all.to_parquet(wdo_path)
    
    instances = create_cerebro_instances()
    
    strategies_win = [s for s in instances if 'WIN' in s.instance_id]
    strategies_wdo = [s for s in instances if 'WDO' in s.instance_id]
    
    config = {
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'parquet_win': win_path,
        'parquet_wdo': wdo_path,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_regime_gate': True,
            'regime_gate_min_confidence': 0.3,
        },
    }
    
    runner = DualAssetRunner(config)
    result = runner.run()
    return result


# ============================================================
# PARTE 3: CRUZAR REGIMES COM PERFORMANCE
# ============================================================

def main():
    print("=" * 70)
    print("  INVESTIGAÇÃO PROFUNDA — ETAPA 9")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)
    
    # --- Carregar dados de preço para classificar regimes ---
    print("\n  [1/4] Classificando regime REAL de cada mês...")
    
    win_2023 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet')
    win_2024 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet')
    wdo_2023 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet')
    wdo_2024 = pd.read_parquet('/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet')
    
    win_all = pd.concat([win_2023, win_2024], ignore_index=True)
    wdo_all = pd.concat([wdo_2023, wdo_2024], ignore_index=True)
    
    # Garantir coluna date como datetime
    if 'date' in win_all.columns:
        win_all['date'] = pd.to_datetime(win_all['date'])
        win_all['year_month'] = win_all['date'].dt.to_period('M')
    elif 'time' in win_all.columns:
        win_all['time'] = pd.to_datetime(win_all['time'])
        win_all['year_month'] = win_all['time'].dt.to_period('M')
    
    if 'date' in wdo_all.columns:
        wdo_all['date'] = pd.to_datetime(wdo_all['date'])
        wdo_all['year_month'] = wdo_all['date'].dt.to_period('M')
    elif 'time' in wdo_all.columns:
        wdo_all['time'] = pd.to_datetime(wdo_all['time'])
        wdo_all['year_month'] = wdo_all['time'].dt.to_period('M')
    
    # Classificar cada mês
    regimes_win = {}
    regimes_wdo = {}
    
    print("\n  --- REGIME MENSAL WIN ---")
    print(f"  {'Mês':<10} {'Regime':<20} {'Direc':<7} {'Amp/ATR':<8} {'EMA%':<7} {'Streak':<7} {'Score T/C'}")
    print("  " + "-" * 75)
    
    for period, group in win_all.groupby('year_month'):
        if period < pd.Period('2023-07', 'M'):
            continue
        regime, metrics = classify_month_regime(group, 'WIN')
        regimes_win[str(period)] = {'regime': regime, 'metrics': metrics}
        print(f"  {str(period):<10} {regime:<20} {metrics.get('direcionalidade', 0):<7} "
              f"{metrics.get('amplitude_atr', 0):<8} {metrics.get('dominance_ema', 0):<7} "
              f"{metrics.get('max_streak', 0):<7} {metrics.get('score_trend', 0)}/{metrics.get('score_consol', 0)}")
    
    print("\n  --- REGIME MENSAL WDO ---")
    print(f"  {'Mês':<10} {'Regime':<20} {'Direc':<7} {'Amp/ATR':<8} {'EMA%':<7} {'Streak':<7} {'Score T/C'}")
    print("  " + "-" * 75)
    
    for period, group in wdo_all.groupby('year_month'):
        if period < pd.Period('2023-07', 'M'):
            continue
        regime, metrics = classify_month_regime(group, 'WDO')
        regimes_wdo[str(period)] = {'regime': regime, 'metrics': metrics}
        print(f"  {str(period):<10} {regime:<20} {metrics.get('direcionalidade', 0):<7} "
              f"{metrics.get('amplitude_atr', 0):<8} {metrics.get('dominance_ema', 0):<7} "
              f"{metrics.get('max_streak', 0):<7} {metrics.get('score_trend', 0)}/{metrics.get('score_consol', 0)}")
    
    # --- Rodar backtest ---
    print("\n  [2/4] Rodando backtest integrado nos 18 meses...")
    result = run_full_backtest()
    trades = result.get('trades', [])
    print(f"  Total de trades: {len(trades)}")
    
    # --- Organizar trades por mês e instância ---
    print("\n  [3/4] Cruzando trades com regimes de mercado...")
    
    trades_by_month = defaultdict(list)
    for t in trades:
        month_key = t.entry_time.strftime('%Y-%m')
        trades_by_month[month_key].append(t)
    
    # Para cada mês, mostrar:
    # - Regime do mercado
    # - Quais instâncias operaram
    # - Resultado por tipo (trend vs consolidation vs both)
    
    print("\n  [4/4] ANÁLISE CRUZADA: REGIME vs QUEM OPEROU vs RESULTADO")
    print("=" * 70)
    
    # Tags de regime das instâncias
    instance_regime_tags = {
        'SM1_1_CLASSICA_WIN': 'trend',
        'SM1_2_CLASSICA_WDO': 'trend',
        'SM2_1_TDB_TREND_WIN': 'trend',
        'SM2_2_TDB_TREND_WDO': 'trend',
        'SM3_2_MOMENTUM_VOLTADINHA_WDO': 'trend',
        'SM5_1_SEGUNDA_BARRA_WIN': 'trend',
        'SM5_2_SEGUNDA_BARRA_WDO': 'trend',
        'SM6_1_PULLBACK_TREND_WIN': 'trend',
        'SM7_1_MOMENTUM_BREAKOUT_WIN': 'both',
        'SM8_1_RANGE_FADER_WDO': 'consolidation',
        'SM9_1_BREAKOUT_MODE_WIN': 'both',
        'SM9_2_BREAKOUT_MODE_WDO': 'both',
        'SM10_1_MTR_WIN': 'trend',
        'SM11_1_WEDGE_WIN': 'trend',
        'SM12_1_TFO_WIN': 'both',
        'SM12_1_TFO_WDO': 'both',
        'SM12_2_MC_WIN': 'both',
        'SM12_3_SC_WIN': 'trend',
        'SM12_3_SC_WDO': 'trend',
        'SM12_4_DL_WDO': 'trend',
        'SM12_6_RO_WIN': 'trend',
    }
    
    monthly_analysis = []
    
    for month_key in sorted(trades_by_month.keys()):
        month_trades = trades_by_month[month_key]
        
        # Determinar regime do mês (usar WIN como referência principal)
        regime_info = regimes_win.get(month_key, {})
        regime = regime_info.get('regime', 'DESCONHECIDO')
        
        # Separar trades por tag de regime
        pnl_by_tag = {'trend': 0.0, 'consolidation': 0.0, 'both': 0.0}
        trades_by_tag = {'trend': 0, 'consolidation': 0, 'both': 0}
        wins_by_tag = {'trend': 0, 'consolidation': 0, 'both': 0}
        
        instance_pnl = defaultdict(float)
        instance_trades_count = defaultdict(int)
        
        for t in month_trades:
            tag = instance_regime_tags.get(t.instance_id, 'both')
            pnl_by_tag[tag] += t.net_pnl
            trades_by_tag[tag] += 1
            if t.net_pnl > 0:
                wins_by_tag[tag] += 1
            instance_pnl[t.instance_id] += t.net_pnl
            instance_trades_count[t.instance_id] += 1
        
        total_pnl = sum(t.net_pnl for t in month_trades)
        
        print(f"\n  {'='*60}")
        print(f"  MÊS: {month_key} | REGIME WIN: {regime}")
        print(f"  PnL Total: R$ {total_pnl:,.2f} | Trades: {len(month_trades)}")
        print(f"  {'─'*60}")
        print(f"  Por tipo de instância:")
        for tag in ['trend', 'consolidation', 'both']:
            if trades_by_tag[tag] > 0:
                wr = wins_by_tag[tag] / trades_by_tag[tag] * 100
                print(f"    {tag:<15}: {trades_by_tag[tag]:>3} trades | WR {wr:>5.1f}% | PnL R$ {pnl_by_tag[tag]:>10,.2f}")
        
        # Top 3 melhores e piores instâncias do mês
        sorted_instances = sorted(instance_pnl.items(), key=lambda x: x[1])
        if len(sorted_instances) >= 3:
            print(f"  Piores 3:")
            for inst, pnl in sorted_instances[:3]:
                tag = instance_regime_tags.get(inst, '?')
                print(f"    {inst:<35} [{tag}] R$ {pnl:>10,.2f} ({instance_trades_count[inst]} trades)")
            print(f"  Melhores 3:")
            for inst, pnl in sorted_instances[-3:]:
                tag = instance_regime_tags.get(inst, '?')
                print(f"    {inst:<35} [{tag}] R$ {pnl:>10,.2f} ({instance_trades_count[inst]} trades)")
        
        monthly_analysis.append({
            'month': month_key,
            'regime_win': regime,
            'total_pnl': total_pnl,
            'total_trades': len(month_trades),
            'pnl_trend': pnl_by_tag['trend'],
            'pnl_consolidation': pnl_by_tag['consolidation'],
            'pnl_both': pnl_by_tag['both'],
            'trades_trend': trades_by_tag['trend'],
            'trades_consolidation': trades_by_tag['consolidation'],
            'trades_both': trades_by_tag['both'],
        })
    
    # --- RESUMO FINAL ---
    print("\n" + "=" * 70)
    print("  RESUMO: PERFORMANCE POR REGIME DE MERCADO")
    print("=" * 70)
    
    # Agrupar meses por regime
    regime_groups = defaultdict(list)
    for m in monthly_analysis:
        regime_groups[m['regime_win']].append(m)
    
    for regime, months in sorted(regime_groups.items()):
        total_pnl = sum(m['total_pnl'] for m in months)
        total_trades = sum(m['total_trades'] for m in months)
        pnl_trend = sum(m['pnl_trend'] for m in months)
        pnl_consol = sum(m['pnl_consolidation'] for m in months)
        pnl_both = sum(m['pnl_both'] for m in months)
        month_names = [m['month'] for m in months]
        
        print(f"\n  REGIME: {regime} ({len(months)} meses: {', '.join(month_names)})")
        print(f"    PnL Total: R$ {total_pnl:>12,.2f} | Trades: {total_trades}")
        print(f"    PnL instâncias TREND:        R$ {pnl_trend:>12,.2f}")
        print(f"    PnL instâncias CONSOLIDATION: R$ {pnl_consol:>12,.2f}")
        print(f"    PnL instâncias BOTH:          R$ {pnl_both:>12,.2f}")
    
    # Salvar resultado
    with open('etapa9_investigacao_profunda_resultado.json', 'w') as f:
        json.dump({
            'regimes_win': regimes_win,
            'regimes_wdo': regimes_wdo,
            'monthly_analysis': monthly_analysis,
        }, f, indent=2, default=str)
    
    print(f"\n  Resultado salvo em etapa9_investigacao_profunda_resultado.json")


if __name__ == '__main__':
    main()
