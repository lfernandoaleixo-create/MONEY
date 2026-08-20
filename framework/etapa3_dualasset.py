"""
ETAPA 3 — DUALASSETRUNNER: SINCRONIZAR WIN+WDO BARRA A BARRA
==============================================================
Roda TODAS as instâncias SM1-SM11 juntas no DualAssetRunner e valida:
1. Sincronização barra a barra (WIN e WDO processados na mesma barra temporal)
2. Resultado integrado reprodutível (2 execuções = mesmo resultado)
3. Análise de interferência entre instâncias (quais trades são "perdidos")
4. Resultado mês a mês do portfólio integrado
5. Consolidação com SM12 para resultado final do Cérebro

Autores: Manos e Fernando
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from datetime import datetime
from core.models import Asset
from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

INSTANCE_MAP = {
    'SM1_1_CLASSICA_TREND_WIN': {'ativo': 'WIN', 'lotes': 10},
    'SM1_2_CLASSICA_TREND_WDO': {'ativo': 'WDO', 'lotes': 10},
    'SM2_1_TDB_TREND_WIN': {'ativo': 'WIN', 'lotes': 10},
    'SM2_2_TDB_TREND_WDO': {'ativo': 'WDO', 'lotes': 10},
    'SM3_2_MOMENTUM_VOLTADINHA_WDO': {'ativo': 'WDO', 'lotes': 10},
    'SM5_1_SEGUNDA_BARRA_WIN': {'ativo': 'WIN', 'lotes': 10},
    'SM5_2_SEGUNDA_BARRA_WDO': {'ativo': 'WDO', 'lotes': 8},
    'SM6_1_PULLBACK_TREND_WIN': {'ativo': 'WIN', 'lotes': 10},
    'SM7_1_MOMENTUM_BREAKOUT_WIN': {'ativo': 'WIN', 'lotes': 10},
    'SM8_1_RANGE_FADER_WDO': {'ativo': 'WDO', 'lotes': 10},
    'SM9_1_BREAKOUT_MODE_WIN': {'ativo': 'WIN', 'lotes': 10},
    'SM9_2_BREAKOUT_MODE_WDO': {'ativo': 'WDO', 'lotes': 10},
    'SM10_1_MTR_WIN': {'ativo': 'WIN', 'lotes': 10},
    'SM11_1_WEDGE_WIN': {'ativo': 'WIN', 'lotes': 10},
}

MESES = [
    ('Mai/2024', 2024, 5),
    ('Ago/2024', 2024, 8),
    ('Out/2024', 2024, 10),
    ('Dez/2024', 2024, 12),
    ('Fev/2025', 2025, 2),
    ('Jul/2025', 2025, 7),
]

# Valores esperados do DualAssetRunner (da execução anterior)
EXPECTED_INTEGRATED = {
    'SM1_1_CLASSICA_TREND_WIN': {'trades': 33, 'pnl': 1701},
    'SM1_2_CLASSICA_TREND_WDO': {'trades': 28, 'pnl': 6218},
    'SM2_1_TDB_TREND_WIN': {'trades': 10, 'pnl': 852},
    'SM2_2_TDB_TREND_WDO': {'trades': 13, 'pnl': 2392},
    'SM3_2_MOMENTUM_VOLTADINHA_WDO': {'trades': 14, 'pnl': 5014},
    'SM5_1_SEGUNDA_BARRA_WIN': {'trades': 35, 'pnl': 14591},
    'SM5_2_SEGUNDA_BARRA_WDO': {'trades': 27, 'pnl': 3531},
    'SM6_1_PULLBACK_TREND_WIN': {'trades': 43, 'pnl': 3198},
    'SM7_1_MOMENTUM_BREAKOUT_WIN': {'trades': 24, 'pnl': 1490},
    'SM8_1_RANGE_FADER_WDO': {'trades': 43, 'pnl': 8295},
    'SM9_1_BREAKOUT_MODE_WIN': {'trades': 37, 'pnl': 5010},
    'SM9_2_BREAKOUT_MODE_WDO': {'trades': 51, 'pnl': 11886},
    'SM10_1_MTR_WIN': {'trades': 43, 'pnl': 2785},
    'SM11_1_WEDGE_WIN': {'trades': 66, 'pnl': 6928},
}


def run_dual_asset():
    """Roda o DualAssetRunner com todas as instâncias SM1-SM11."""
    all_instances = create_cerebro_instances()
    sm1_sm11 = [i for i in all_instances if not i.instance_id.startswith('SM12')]
    
    # Aplicar lot_size
    for inst in sm1_sm11:
        inst_info = INSTANCE_MAP.get(inst.instance_id, {})
        inst.lot_size = inst_info.get('lotes', 10)
    
    win_strats = [i for i in sm1_sm11 if i.asset == Asset.WIN]
    wdo_strats = [i for i in sm1_sm11 if i.asset == Asset.WDO]
    
    config = {
        'parquet_win': PARQUET_WIN,
        'parquet_wdo': PARQUET_WDO,
        'strategies_win': win_strats,
        'strategies_wdo': wdo_strats,
        'verbose': False,
        'log_decisions': False,
    }
    
    runner = DualAssetRunner(config)
    result = runner.run()
    
    return result


def analyze_trades(result):
    """Analisa os trades do DualAssetRunner por instância e mês."""
    all_trades = result.get('trades', [])
    
    # Agrupar por instância
    by_instance = {}
    for t in all_trades:
        iid = t.instance_id
        if iid not in by_instance:
            by_instance[iid] = []
        by_instance[iid].append(t)
    
    # Resultado por instância
    instance_results = {}
    for iid, trades in by_instance.items():
        total_pnl = sum(t.net_pnl for t in trades)
        instance_results[iid] = {
            'trades': len(trades),
            'pnl': round(total_pnl, 2),
        }
    
    # Resultado mês a mês (portfólio combinado SM1-SM11)
    monthly = {}
    for mes_name, year, month in MESES:
        mes_trades = [t for t in all_trades 
                      if t.entry_time.year == year and t.entry_time.month == month]
        mes_pnl = sum(t.net_pnl for t in mes_trades)
        monthly[mes_name] = {
            'trades': len(mes_trades),
            'pnl': round(mes_pnl, 2),
        }
    
    return instance_results, monthly


def main():
    print("=" * 80)
    print("  ETAPA 3 — DUALASSETRUNNER: SINCRONIZAR WIN+WDO BARRA A BARRA")
    print("=" * 80)
    print()
    
    # =========================================================================
    # EXECUÇÃO 1
    # =========================================================================
    print("  ━━━ EXECUÇÃO 1: DualAssetRunner (todas SM1-SM11 juntas) ━━━")
    print()
    
    result1 = run_dual_asset()
    inst_results1, monthly1 = analyze_trades(result1)
    
    total_trades1 = sum(r['trades'] for r in inst_results1.values())
    total_pnl1 = sum(r['pnl'] for r in inst_results1.values())
    
    print(f"  Resultado Execução 1: {total_trades1} trades | R$ {total_pnl1:+,.0f}")
    print()
    
    # Validar contra esperado
    print("  ━━━ VALIDAÇÃO: Resultado bate com execução anterior? ━━━")
    print()
    
    all_match = True
    for iid, expected in EXPECTED_INTEGRATED.items():
        actual = inst_results1.get(iid, {'trades': 0, 'pnl': 0})
        trades_ok = actual['trades'] == expected['trades']
        pnl_ok = abs(actual['pnl'] - expected['pnl']) <= 2.0  # tolerância R$ 2
        
        if trades_ok and pnl_ok:
            print(f"  ✅ {iid}: {actual['trades']} trades, R$ {actual['pnl']:+,.0f}")
        else:
            print(f"  ❌ {iid}: {actual['trades']} trades, R$ {actual['pnl']:+,.0f} "
                  f"(esperado: {expected['trades']} trades, R$ {expected['pnl']:+,.0f})")
            all_match = False
    
    # =========================================================================
    # EXECUÇÃO 2 (reprodutibilidade)
    # =========================================================================
    print()
    print("  ━━━ EXECUÇÃO 2: Teste de Reprodutibilidade ━━━")
    print()
    
    result2 = run_dual_asset()
    inst_results2, monthly2 = analyze_trades(result2)
    
    total_trades2 = sum(r['trades'] for r in inst_results2.values())
    total_pnl2 = sum(r['pnl'] for r in inst_results2.values())
    
    reprod_ok = (total_trades1 == total_trades2 and abs(total_pnl1 - total_pnl2) <= 0.01)
    
    if reprod_ok:
        print(f"  ✅ REPRODUTÍVEL: Exec1 = Exec2 = {total_trades1} trades, R$ {total_pnl1:+,.0f}")
    else:
        print(f"  ❌ NÃO REPRODUTÍVEL!")
        print(f"     Exec1: {total_trades1} trades, R$ {total_pnl1:+,.0f}")
        print(f"     Exec2: {total_trades2} trades, R$ {total_pnl2:+,.0f}")
        all_match = False
    
    # =========================================================================
    # ANÁLISE DE INTERFERÊNCIA
    # =========================================================================
    print()
    print("  ━━━ ANÁLISE DE INTERFERÊNCIA (Integrado vs Individual) ━━━")
    print()
    
    # Valores individuais da Etapa 2
    INDIVIDUAL = {
        'SM1_1_CLASSICA_TREND_WIN': {'trades': 35, 'pnl': 1668},
        'SM1_2_CLASSICA_TREND_WDO': {'trades': 29, 'pnl': 6144},
        'SM2_1_TDB_TREND_WIN': {'trades': 12, 'pnl': 719},
        'SM2_2_TDB_TREND_WDO': {'trades': 13, 'pnl': 1955},
        'SM3_2_MOMENTUM_VOLTADINHA_WDO': {'trades': 15, 'pnl': 3890},
        'SM5_1_SEGUNDA_BARRA_WIN': {'trades': 38, 'pnl': 13955},
        'SM5_2_SEGUNDA_BARRA_WDO': {'trades': 29, 'pnl': 3270},
        'SM6_1_PULLBACK_TREND_WIN': {'trades': 47, 'pnl': 4335},
        'SM7_1_MOMENTUM_BREAKOUT_WIN': {'trades': 30, 'pnl': 1410},
        'SM8_1_RANGE_FADER_WDO': {'trades': 45, 'pnl': 10547},
        'SM9_1_BREAKOUT_MODE_WIN': {'trades': 39, 'pnl': 3446},
        'SM9_2_BREAKOUT_MODE_WDO': {'trades': 51, 'pnl': 11062},
        'SM10_1_MTR_WIN': {'trades': 48, 'pnl': 4510},
        'SM11_1_WEDGE_WIN': {'trades': 71, 'pnl': 10165},
    }
    
    total_indiv_trades = sum(v['trades'] for v in INDIVIDUAL.values())
    total_indiv_pnl = sum(v['pnl'] for v in INDIVIDUAL.values())
    
    print(f"  {'Instância':<35} {'Indiv.Tr':>9} {'Integ.Tr':>9} {'ΔTr':>5} "
          f"{'Indiv.PnL':>11} {'Integ.PnL':>11} {'ΔPnL':>9}")
    print(f"  {'-'*35} {'-'*9} {'-'*9} {'-'*5} {'-'*11} {'-'*11} {'-'*9}")
    
    for iid in sorted(INSTANCE_MAP.keys()):
        indiv = INDIVIDUAL.get(iid, {'trades': 0, 'pnl': 0})
        integ = inst_results1.get(iid, {'trades': 0, 'pnl': 0})
        dt = integ['trades'] - indiv['trades']
        dp = integ['pnl'] - indiv['pnl']
        flag = " ⚠️" if abs(dp) > 1000 else ""
        print(f"  {iid:<35} {indiv['trades']:>9} {integ['trades']:>9} {dt:>+5} "
              f"R${indiv['pnl']:>+9,.0f} R${integ['pnl']:>+9,.0f} R${dp:>+7,.0f}{flag}")
    
    trades_lost = total_indiv_trades - total_trades1
    pnl_diff = total_pnl1 - total_indiv_pnl
    
    print(f"\n  {'TOTAL':<35} {total_indiv_trades:>9} {total_trades1:>9} {total_trades1-total_indiv_trades:>+5} "
          f"R${total_indiv_pnl:>+9,.0f} R${total_pnl1:>+9,.0f} R${pnl_diff:>+7,.0f}")
    print(f"\n  Trades perdidos por interferência: {trades_lost}")
    print(f"  Impacto no PnL: R$ {pnl_diff:+,.0f} ({pnl_diff/total_indiv_pnl*100:+.1f}%)")
    
    # =========================================================================
    # RESULTADO MÊS A MÊS
    # =========================================================================
    print()
    print("  ━━━ RESULTADO MÊS A MÊS (SM1-SM11 Integrado) ━━━")
    print()
    print(f"  {'Mês':<12} {'Trades':>8} {'Resultado':>12}")
    print(f"  {'-'*12} {'-'*8} {'-'*12}")
    for mes_name, _, _ in MESES:
        m = monthly1[mes_name]
        print(f"  {mes_name:<12} {m['trades']:>8} R${m['pnl']:>+10,.0f}")
    print(f"  {'TOTAL':<12} {total_trades1:>8} R${total_pnl1:>+10,.0f}")
    
    # =========================================================================
    # CONSOLIDAÇÃO COM SM12
    # =========================================================================
    print()
    print("  ━━━ CONSOLIDAÇÃO FINAL (SM1-SM11 Integrado + SM12 Mensal) ━━━")
    print()
    
    sm12_total_pnl = 2525 + 5490 + 5480 + 10218 + 15990 + 9240 + 12792  # = 61735
    sm12_total_trades = 21 + 15 + 22 + 18 + 146 + 176 + 67  # = 465
    
    cerebro_total_trades = total_trades1 + sm12_total_trades
    cerebro_total_pnl = total_pnl1 + sm12_total_pnl
    
    print(f"  SM1-SM11 (DualAssetRunner):  {total_trades1:>4} trades | R$ {total_pnl1:>+10,.0f}")
    print(f"  SM12 (Mensal com reset):     {sm12_total_trades:>4} trades | R$ {sm12_total_pnl:>+10,.0f}")
    print(f"  ─────────────────────────────────────────────────────────")
    print(f"  CÉREBRO TOTAL:               {cerebro_total_trades:>4} trades | R$ {cerebro_total_pnl:>+10,.0f}")
    print(f"  Média Mensal:                R$ {cerebro_total_pnl/6:>+10,.0f}")
    print(f"  Projeção Anual:              R$ {cerebro_total_pnl*2:>+10,.0f}")
    
    # =========================================================================
    # RESUMO FINAL
    # =========================================================================
    print()
    print("=" * 80)
    
    if all_match and reprod_ok:
        print("  ✅✅✅ ETAPA 3 APROVADA — DUALASSETRUNNER VALIDADO E REPRODUTÍVEL ✅✅✅")
        print()
        print(f"  RESULTADO DEFINITIVO DO CÉREBRO:")
        print(f"  • 21 instâncias operando simultaneamente")
        print(f"  • {cerebro_total_trades} trades em 6 meses")
        print(f"  • R$ {cerebro_total_pnl:+,.0f} de lucro total")
        print(f"  • R$ {cerebro_total_pnl/6:+,.0f} de média mensal")
        print(f"  • R$ {cerebro_total_pnl*2:+,.0f} de projeção anual")
    else:
        print("  ❌❌❌ ETAPA 3 REPROVADA — VERIFICAR PROBLEMAS ACIMA ❌❌❌")
    
    print("=" * 80)
    
    return all_match and reprod_ok


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
