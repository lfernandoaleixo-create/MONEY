"""
Validação Cruzada: DualAssetRunner (integrado) vs BacktestRunner (individual)
==============================================================================
Compara os resultados de cada instância SM1-SM11 rodando:
1. Integrada no DualAssetRunner (todas juntas — como o Cérebro real opera)
2. Individual no BacktestRunner (isolada — como foi calibrada)

Objetivo: Identificar se há interferência entre instâncias no modo integrado.
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')
import json

from core.models import Asset
from engines.backtest_runner import BacktestRunner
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


def run_individual(instance):
    """Roda uma instância isolada no BacktestRunner."""
    asset = instance.asset
    parquet = PARQUET_WIN if asset == Asset.WIN else PARQUET_WDO
    
    runner_config = {
        'parquet_path': parquet,
        'asset': asset,
        'strategies': [instance],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    result = runner.run()
    
    trades = runner._all_trades
    total_pnl = sum(t.net_pnl for t in trades)
    return {
        'trades': len(trades),
        'pnl': round(total_pnl, 2),
    }


def run_integrated():
    """Roda todas as instâncias SM1-SM11 juntas no DualAssetRunner."""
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
    
    # Agrupar trades por instance_id
    all_trades = result.get('trades', [])
    by_instance = {}
    for t in all_trades:
        iid = t.instance_id
        if iid not in by_instance:
            by_instance[iid] = []
        by_instance[iid].append(t)
    
    integrated = {}
    for iid, trades in by_instance.items():
        total_pnl = sum(t.net_pnl for t in trades)
        integrated[iid] = {
            'trades': len(trades),
            'pnl': round(total_pnl, 2),
        }
    
    return integrated


def main():
    from copy import deepcopy
    
    print("=" * 80)
    print("  VALIDAÇÃO CRUZADA: DualAssetRunner vs BacktestRunner Individual")
    print("=" * 80)
    print()
    
    # 1. Rodar integrado
    print("  [1/2] Rodando DualAssetRunner (integrado)...")
    integrated = run_integrated()
    
    # 2. Rodar individual
    print("  [2/2] Rodando BacktestRunner (individual) para cada instância...")
    all_instances = create_cerebro_instances()
    sm1_sm11 = [i for i in all_instances if not i.instance_id.startswith('SM12')]
    
    individual = {}
    for inst in sm1_sm11:
        inst_info = INSTANCE_MAP.get(inst.instance_id, {})
        inst.lot_size = inst_info.get('lotes', 10)
        
        # Precisamos criar nova instância para cada teste individual
        # (a instância já foi usada no integrado e pode ter estado)
        # Re-criar a partir do factory
        pass
    
    # Re-criar instâncias limpas para individual
    all_instances_clean = create_cerebro_instances()
    sm1_sm11_clean = [i for i in all_instances_clean if not i.instance_id.startswith('SM12')]
    
    for inst in sm1_sm11_clean:
        inst_info = INSTANCE_MAP.get(inst.instance_id, {})
        inst.lot_size = inst_info.get('lotes', 10)
        
        result = run_individual(inst)
        individual[inst.instance_id] = result
        print(f"    {inst.instance_id}: {result['trades']} trades, R$ {result['pnl']:+,.0f}")
    
    # 3. Comparar
    print("\n" + "=" * 80)
    print("  COMPARAÇÃO: INTEGRADO vs INDIVIDUAL")
    print("=" * 80)
    print(f"\n  {'Instância':<35} {'Integ.Trades':>12} {'Indiv.Trades':>12} {'ΔTr':>5} "
          f"{'Integ.PnL':>12} {'Indiv.PnL':>12} {'ΔPnL':>10}")
    print(f"  {'-'*35} {'-'*12} {'-'*12} {'-'*5} {'-'*12} {'-'*12} {'-'*10}")
    
    total_integ_pnl = 0
    total_indiv_pnl = 0
    discrepancias = []
    
    for iid in INSTANCE_MAP.keys():
        integ = integrated.get(iid, {'trades': 0, 'pnl': 0})
        indiv = individual.get(iid, {'trades': 0, 'pnl': 0})
        
        dt = integ['trades'] - indiv['trades']
        dp = integ['pnl'] - indiv['pnl']
        
        total_integ_pnl += integ['pnl']
        total_indiv_pnl += indiv['pnl']
        
        flag = " ⚠️" if abs(dp) > 500 or abs(dt) > 3 else ""
        print(f"  {iid:<35} {integ['trades']:>12} {indiv['trades']:>12} {dt:>+5} "
              f"R${integ['pnl']:>+10,.0f} R${indiv['pnl']:>+10,.0f} R${dp:>+8,.0f}{flag}")
        
        if abs(dp) > 500 or abs(dt) > 3:
            discrepancias.append({
                'id': iid,
                'delta_trades': dt,
                'delta_pnl': dp,
                'integ_trades': integ['trades'],
                'indiv_trades': indiv['trades'],
            })
    
    print(f"\n  {'TOTAL':<35} {'':>12} {'':>12} {'':>5} "
          f"R${total_integ_pnl:>+10,.0f} R${total_indiv_pnl:>+10,.0f} R${total_integ_pnl-total_indiv_pnl:>+8,.0f}")
    
    # Resumo
    print(f"\n  Discrepâncias significativas: {len(discrepancias)}")
    if discrepancias:
        print("  ATENÇÃO: As seguintes instâncias têm comportamento diferente no modo integrado:")
        for d in discrepancias:
            print(f"    - {d['id']}: ΔTrades={d['delta_trades']:+d}, ΔPnL=R$ {d['delta_pnl']:+,.0f}")
    else:
        print("  ✓ TODAS as instâncias são consistentes entre modo integrado e individual!")
    
    # Salvar resultado
    output = {
        'integrated': integrated,
        'individual': individual,
        'total_integrated_pnl': total_integ_pnl,
        'total_individual_pnl': total_indiv_pnl,
        'delta_total': total_integ_pnl - total_indiv_pnl,
        'discrepancias': discrepancias,
    }
    
    with open('/home/ubuntu/projeto_trading/validacao_cruzada_resultado.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\n  Resultado salvo em: validacao_cruzada_resultado.json")


if __name__ == '__main__':
    main()
