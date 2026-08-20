"""
Etapa 9 — Teste da Parcial 1:1 em Todas as Instâncias
=======================================================
Roda o backtest de 18 meses DUAS vezes:
1. SEM parcial (baseline — como está hoje)
2. COM parcial 1:1 ativa em todas as instâncias (exceto SM8)

Gera relatório individual por instância mostrando o impacto.
"""

import sys
import json
import numpy as np
import pandas as pd
from datetime import date
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances

# ============================================================
# CONFIGURAÇÃO
# ============================================================

PARQUET_WIN_2023 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet'
PARQUET_WDO_2023 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet'
PARQUET_WIN_2024 = '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet'
PARQUET_WDO_2024 = '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet'

START_DATE = date(2023, 7, 1)
END_DATE = date(2024, 12, 31)


def prepare_data():
    """Carrega e prepara os dados de 18 meses."""
    print("[1/4] Carregando dados...")
    df_win = pd.concat([pd.read_parquet(PARQUET_WIN_2023), pd.read_parquet(PARQUET_WIN_2024)])
    df_wdo = pd.concat([pd.read_parquet(PARQUET_WDO_2023), pd.read_parquet(PARQUET_WDO_2024)])
    
    df_win['_date'] = pd.to_datetime(df_win['date']).dt.date
    df_wdo['_date'] = pd.to_datetime(df_wdo['date']).dt.date
    df_win = df_win[(df_win['_date'] >= START_DATE) & (df_win['_date'] <= END_DATE)].drop(columns=['_date'])
    df_wdo = df_wdo[(df_wdo['_date'] >= START_DATE) & (df_wdo['_date'] <= END_DATE)].drop(columns=['_date'])
    df_win = df_win.sort_values(['date', 'bar_number']).reset_index(drop=True)
    df_wdo = df_wdo.sort_values(['date', 'bar_number']).reset_index(drop=True)
    
    # Salvar em temp
    tmp_win = '/tmp/win_parcial_test.parquet'
    tmp_wdo = '/tmp/wdo_parcial_test.parquet'
    df_win.to_parquet(tmp_win)
    df_wdo.to_parquet(tmp_wdo)
    
    print(f"  WIN: {len(df_win)} barras | WDO: {len(df_wdo)} barras")
    return tmp_win, tmp_wdo


def run_backtest(tmp_win, tmp_wdo, enable_parcial=False, label=""):
    """Roda o backtest com ou sem parcial."""
    print(f"\n[{'COM' if enable_parcial else 'SEM'}] Rodando backtest {label}...")
    
    instances = create_cerebro_instances()
    
    # Configurar parcial em cada instância
    if enable_parcial:
        for inst in instances:
            # SM8 (Range Fader) NÃO usa parcial — opera lateralidade com alvo curto
            if 'SM8' not in inst.instance_id:
                inst._usar_parcial_1_1 = True
            else:
                inst._usar_parcial_1_1 = False
    else:
        for inst in instances:
            inst._usar_parcial_1_1 = False
    
    # Separar por ativo
    from core.models import Asset
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    config = {
        'parquet_win': tmp_win,
        'parquet_wdo': tmp_wdo,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': {
            'max_positions_win': 2,
            'max_positions_wdo': 2,
            'max_total_positions': 4,
            'enable_precedence_rules': True,
            'enable_correlation_reduction': True,
            'enable_regime_gate': False,  # Sem regime gate para isolar o efeito da parcial
        },
    }
    
    # Monkey-patch: injetar chamada de parcial no loop de gestão
    # Como a parcial precisa ser chamada dentro do on_bar de cada instância,
    # e não queremos editar cada instância individualmente, vamos usar um approach diferente:
    # Wrappear o on_bar de cada instância para chamar a parcial automaticamente
    if enable_parcial:
        for inst in instances:
            if getattr(inst, '_usar_parcial_1_1', False):
                original_on_bar = inst.on_bar
                
                def make_wrapped_on_bar(instance, orig_fn):
                    def wrapped_on_bar(bar, indicators):
                        orig_fn(bar, indicators)
                        # Após o on_bar original, aplicar parcial se posicionado
                        if instance.state.value == 'POSITIONED' and instance.position is not None:
                            instance._aplicar_parcial_1_1(bar)
                    return wrapped_on_bar
                
                inst.on_bar = make_wrapped_on_bar(inst, original_on_bar)
    
    runner = DualAssetRunner(config)
    result = runner.run()
    
    trades = result.get('trades', [])
    print(f"  Total trades: {len(trades)}")
    
    return trades


def analyze_results(trades_sem, trades_com):
    """Analisa e compara os resultados por instância."""
    print("\n[4/4] Analisando resultados por instância...")
    
    # Agrupar por instância
    def group_by_instance(trades):
        groups = defaultdict(list)
        for t in trades:
            groups[t.instance_id].append(t)
        return groups
    
    sem = group_by_instance(trades_sem)
    com = group_by_instance(trades_com)
    
    # Todas as instâncias
    all_ids = sorted(set(list(sem.keys()) + list(com.keys())))
    
    print("\n" + "=" * 100)
    print("RELATÓRIO: IMPACTO DA PARCIAL 1:1 POR INSTÂNCIA")
    print("=" * 100)
    print(f"\n{'Instância':<35} {'Trades S':>8} {'PnL SEM':>12} {'Trades C':>8} {'PnL COM':>12} {'Delta':>10} {'Veredicto':<12}")
    print("-" * 100)
    
    total_sem = 0
    total_com = 0
    melhorou = 0
    piorou = 0
    neutro = 0
    
    results_detail = []
    
    for inst_id in all_ids:
        trades_s = sem.get(inst_id, [])
        trades_c = com.get(inst_id, [])
        
        pnl_s = sum(t.net_pnl for t in trades_s)
        pnl_c = sum(t.net_pnl for t in trades_c)
        delta = pnl_c - pnl_s
        
        total_sem += pnl_s
        total_com += pnl_c
        
        # Win rates
        wr_s = len([t for t in trades_s if t.net_pnl > 0]) / len(trades_s) * 100 if trades_s else 0
        wr_c = len([t for t in trades_c if t.net_pnl > 0]) / len(trades_c) * 100 if trades_c else 0
        
        if delta > 500:
            veredicto = "✅ MELHOR"
            melhorou += 1
        elif delta < -500:
            veredicto = "❌ PIOR"
            piorou += 1
        else:
            veredicto = "➖ NEUTRO"
            neutro += 1
        
        print(f"  {inst_id:<33} {len(trades_s):>8} {pnl_s:>12,.0f} {len(trades_c):>8} {pnl_c:>12,.0f} {delta:>+10,.0f} {veredicto}")
        
        results_detail.append({
            'instance': inst_id,
            'trades_sem': len(trades_s),
            'pnl_sem': pnl_s,
            'wr_sem': wr_s,
            'trades_com': len(trades_c),
            'pnl_com': pnl_c,
            'wr_com': wr_c,
            'delta': delta,
            'veredicto': veredicto,
        })
    
    print("-" * 100)
    delta_total = total_com - total_sem
    print(f"  {'TOTAL':<33} {'':>8} {total_sem:>12,.0f} {'':>8} {total_com:>12,.0f} {delta_total:>+10,.0f}")
    
    print(f"\n  RESUMO:")
    print(f"    Melhoraram: {melhorou} instâncias")
    print(f"    Pioraram:   {piorou} instâncias")
    print(f"    Neutras:    {neutro} instâncias")
    print(f"    Delta Total: R$ {delta_total:+,.0f}")
    
    return results_detail


def main():
    print("=" * 80)
    print("TESTE DA PARCIAL 1:1 — IMPACTO INDIVIDUAL POR INSTÂNCIA")
    print("Período: Jul/2023 a Dez/2024 (18 meses)")
    print("Config: 10 minis, 2x2, sem regime gate (isolando efeito da parcial)")
    print("=" * 80)
    
    # Preparar dados
    tmp_win, tmp_wdo = prepare_data()
    
    # Rodar SEM parcial (baseline)
    print("\n[2/4] Rodando BASELINE (sem parcial)...")
    trades_sem = run_backtest(tmp_win, tmp_wdo, enable_parcial=False, label="BASELINE")
    
    # Rodar COM parcial
    print("\n[3/4] Rodando COM PARCIAL 1:1...")
    trades_com = run_backtest(tmp_win, tmp_wdo, enable_parcial=True, label="COM PARCIAL")
    
    # Analisar
    results = analyze_results(trades_sem, trades_com)
    
    # Salvar resultado
    output_path = '/home/ubuntu/projeto_trading/etapa9_resultado_parcial_1_1.json'
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\n  Resultado salvo em: {output_path}")
    
    print("\n" + "=" * 80)
    print("TESTE CONCLUÍDO")
    print("=" * 80)


if __name__ == '__main__':
    main()
