"""
ETAPA 2 — VALIDAÇÃO INDIVIDUAL (CADA INSTÂNCIA REPRODUZ O RESULTADO DA CALIBRAÇÃO)
====================================================================================
Roda cada instância SM1-SM11 INDIVIDUALMENTE no BacktestRunner e confirma que:
1. O número de trades bate com o esperado
2. O PnL total bate com o esperado
3. Os trades são reprodutíveis (mesma seed = mesmo resultado)

Para SM12, roda mês a mês com reset e valida igualmente.

Referência de valores esperados: resultado do comparar_nova_vs_oficial.py (individual)

Autores: Manos e Fernando
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from engines.backtest_runner import BacktestRunner
from engines.data_engine import DataEngine
from strategies.cerebro_factory import create_cerebro_instances, get_sm12_configs
from copy import deepcopy
from datetime import datetime

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

# Valores ESPERADOS da calibração individual (BacktestRunner isolado)
# Fonte: validar_dual_vs_individual.py rodado anteriormente
EXPECTED_INDIVIDUAL = {
    'SM1_1_CLASSICA_TREND_WIN': {'trades': 35, 'pnl': 1668.0},
    'SM1_2_CLASSICA_TREND_WDO': {'trades': 29, 'pnl': 6144.0},
    'SM2_1_TDB_TREND_WIN': {'trades': 12, 'pnl': 719.0},
    'SM2_2_TDB_TREND_WDO': {'trades': 13, 'pnl': 1955.0},
    'SM3_2_MOMENTUM_VOLTADINHA_WDO': {'trades': 15, 'pnl': 3890.0},
    'SM5_1_SEGUNDA_BARRA_WIN': {'trades': 38, 'pnl': 13955.0},
    'SM5_2_SEGUNDA_BARRA_WDO': {'trades': 29, 'pnl': 3270.0},
    'SM6_1_PULLBACK_TREND_WIN': {'trades': 47, 'pnl': 4335.0},
    'SM7_1_MOMENTUM_BREAKOUT_WIN': {'trades': 30, 'pnl': 1410.0},
    'SM8_1_RANGE_FADER_WDO': {'trades': 45, 'pnl': 10547.0},
    'SM9_1_BREAKOUT_MODE_WIN': {'trades': 39, 'pnl': 3446.0},
    'SM9_2_BREAKOUT_MODE_WDO': {'trades': 51, 'pnl': 11062.0},
    'SM10_1_MTR_WIN': {'trades': 48, 'pnl': 4510.0},
    'SM11_1_WEDGE_WIN': {'trades': 71, 'pnl': 10165.0},
}

# SM12 esperados (mês a mês com reset)
EXPECTED_SM12 = {
    'SM12_1_TFO_WIN': {'trades': 21, 'pnl': 2525.0},
    'SM12_1_TFO_WDO': {'trades': 15, 'pnl': 5490.0},
    'SM12_3_SC_WIN': {'trades': 22, 'pnl': 5480.0},
    'SM12_3_SC_WDO': {'trades': 18, 'pnl': 10218.0},
    'SM12_6_RO_WIN': {'trades': 146, 'pnl': 15990.0},
    'SM12_2_MC_WIN': {'trades': 176, 'pnl': 9240.0},
    'SM12_4_DL_WDO': {'trades': 67, 'pnl': 12792.0},
}

MESES = [
    ('Mai/2024', '2024-05-01', '2024-05-31'),
    ('Ago/2024', '2024-08-01', '2024-08-31'),
    ('Out/2024', '2024-10-01', '2024-10-31'),
    ('Dez/2024', '2024-12-01', '2024-12-31'),
    ('Fev/2025', '2025-02-01', '2025-02-28'),
    ('Jul/2025', '2025-07-01', '2025-07-31'),
]


def run_individual_sm1_sm11(inst):
    """Roda uma instância SM1-SM11 isolada no BacktestRunner."""
    parquet = PARQUET_WIN if inst.asset == Asset.WIN else PARQUET_WDO
    
    runner_config = {
        'parquet_path': parquet,
        'asset': inst.asset,
        'strategies': [inst],
        'verbose': False,
    }
    runner = BacktestRunner(runner_config)
    result = runner.run()
    
    trades = runner._all_trades
    total_pnl = sum(t.net_pnl for t in trades)
    
    return {
        'trades': len(trades),
        'pnl': round(total_pnl, 2),
        'trade_list': trades,
    }


def run_sm12_monthly(sm12_cfg):
    """Roda uma instância SM12 mês a mês com reset."""
    inst_class = sm12_cfg['class']
    inst_config = sm12_cfg['config']
    inst_asset = sm12_cfg['asset']
    
    # Carregar dados
    if inst_asset == Asset.WIN:
        de = DataEngine(PARQUET_WIN, Asset.WIN)
    else:
        de = DataEngine(PARQUET_WDO, Asset.WDO)
    de.load()
    df_full = de.df.copy()
    date_col = 'date' if 'date' in df_full.columns else df_full.columns[0]
    
    all_trades = []
    
    for mes_name, start, end in MESES:
        mask = (df_full[date_col] >= start) & (df_full[date_col] <= end)
        df_mes = df_full[mask].copy()
        
        if len(df_mes) == 0:
            continue
        
        # Nova instância (reset)
        new_config = deepcopy(inst_config)
        new_config['lot_size'] = 10
        strategy = inst_class(new_config)
        
        parquet = PARQUET_WIN if inst_asset == Asset.WIN else PARQUET_WDO
        runner_config = {
            'parquet_path': parquet,
            'asset': inst_asset,
            'strategies': [strategy],
            'verbose': False,
        }
        runner = BacktestRunner(runner_config)
        runner.data_engine.df = df_mes
        
        result = runner.run()
        trades = runner._all_trades
        all_trades.extend(trades)
    
    total_pnl = sum(t.net_pnl for t in all_trades)
    return {
        'trades': len(all_trades),
        'pnl': round(total_pnl, 2),
        'trade_list': all_trades,
    }


def main():
    print("=" * 80)
    print("  ETAPA 2 — VALIDAÇÃO INDIVIDUAL")
    print("  Cada instância reproduz o resultado da calibração?")
    print("=" * 80)
    print()
    
    # =========================================================================
    # PARTE 1: SM1-SM11 (BacktestRunner individual)
    # =========================================================================
    print("  ━━━ PARTE 1: SM1-SM11 (BacktestRunner individual) ━━━")
    print()
    
    all_instances = create_cerebro_instances()
    sm1_sm11 = [i for i in all_instances if not i.instance_id.startswith('SM12')]
    
    total_passed = 0
    total_failed = 0
    results_detail = []
    
    for inst in sm1_sm11:
        expected = EXPECTED_INDIVIDUAL.get(inst.instance_id)
        if not expected:
            print(f"  ⚠️  {inst.instance_id}: sem referência esperada, pulando")
            continue
        
        result = run_individual_sm1_sm11(inst)
        
        trades_ok = result['trades'] == expected['trades']
        # Tolerância de R$ 1 para arredondamento
        pnl_ok = abs(result['pnl'] - expected['pnl']) <= 1.0
        
        if trades_ok and pnl_ok:
            print(f"  ✅ {inst.instance_id}: {result['trades']} trades, R$ {result['pnl']:+,.0f} "
                  f"(esperado: {expected['trades']} trades, R$ {expected['pnl']:+,.0f})")
            total_passed += 1
        else:
            print(f"  ❌ {inst.instance_id}: {result['trades']} trades, R$ {result['pnl']:+,.0f} "
                  f"(esperado: {expected['trades']} trades, R$ {expected['pnl']:+,.0f})")
            if not trades_ok:
                print(f"       ΔTrades = {result['trades'] - expected['trades']:+d}")
            if not pnl_ok:
                print(f"       ΔPnL = R$ {result['pnl'] - expected['pnl']:+,.0f}")
            total_failed += 1
        
        results_detail.append({
            'id': inst.instance_id,
            'expected_trades': expected['trades'],
            'actual_trades': result['trades'],
            'expected_pnl': expected['pnl'],
            'actual_pnl': result['pnl'],
            'passed': trades_ok and pnl_ok,
        })
    
    # =========================================================================
    # PARTE 2: SM12 (mês a mês com reset)
    # =========================================================================
    print()
    print("  ━━━ PARTE 2: SM12 (mês a mês com reset) ━━━")
    print()
    
    sm12_configs = get_sm12_configs()
    
    for sm12_cfg in sm12_configs:
        inst_id = sm12_cfg['id']
        expected = EXPECTED_SM12.get(inst_id)
        if not expected:
            print(f"  ⚠️  {inst_id}: sem referência esperada, pulando")
            continue
        
        result = run_sm12_monthly(sm12_cfg)
        
        trades_ok = result['trades'] == expected['trades']
        pnl_ok = abs(result['pnl'] - expected['pnl']) <= 1.0
        
        if trades_ok and pnl_ok:
            print(f"  ✅ {inst_id}: {result['trades']} trades, R$ {result['pnl']:+,.0f} "
                  f"(esperado: {expected['trades']} trades, R$ {expected['pnl']:+,.0f})")
            total_passed += 1
        else:
            print(f"  ❌ {inst_id}: {result['trades']} trades, R$ {result['pnl']:+,.0f} "
                  f"(esperado: {expected['trades']} trades, R$ {expected['pnl']:+,.0f})")
            if not trades_ok:
                print(f"       ΔTrades = {result['trades'] - expected['trades']:+d}")
            if not pnl_ok:
                print(f"       ΔPnL = R$ {result['pnl'] - expected['pnl']:+,.0f}")
            total_failed += 1
        
        results_detail.append({
            'id': inst_id,
            'expected_trades': expected['trades'],
            'actual_trades': result['trades'],
            'expected_pnl': expected['pnl'],
            'actual_pnl': result['pnl'],
            'passed': trades_ok and pnl_ok,
        })
    
    # =========================================================================
    # TESTE DE REPRODUTIBILIDADE (rodar 2x e confirmar mesmo resultado)
    # =========================================================================
    print()
    print("  ━━━ PARTE 3: Teste de Reprodutibilidade (2ª execução) ━━━")
    print()
    
    # Rodar SM5 WIN (a mais complexa) novamente para confirmar determinismo
    all_instances_2 = create_cerebro_instances()
    sm5_win = [i for i in all_instances_2 if i.instance_id == 'SM5_1_SEGUNDA_BARRA_WIN'][0]
    result2 = run_individual_sm1_sm11(sm5_win)
    
    sm5_first = next(r for r in results_detail if r['id'] == 'SM5_1_SEGUNDA_BARRA_WIN')
    if result2['trades'] == sm5_first['actual_trades'] and abs(result2['pnl'] - sm5_first['actual_pnl']) <= 0.01:
        print(f"  ✅ SM5_1_SEGUNDA_BARRA_WIN: Reprodutível (2ª exec = {result2['trades']} trades, R$ {result2['pnl']:+,.0f})")
    else:
        print(f"  ❌ SM5_1_SEGUNDA_BARRA_WIN: NÃO REPRODUTÍVEL!")
        print(f"       1ª exec: {sm5_first['actual_trades']} trades, R$ {sm5_first['actual_pnl']:+,.0f}")
        print(f"       2ª exec: {result2['trades']} trades, R$ {result2['pnl']:+,.0f}")
        total_failed += 1
    
    # Rodar SM8 WDO (oficial) novamente
    all_instances_3 = create_cerebro_instances()
    sm8_wdo = [i for i in all_instances_3 if i.instance_id == 'SM8_1_RANGE_FADER_WDO'][0]
    result3 = run_individual_sm1_sm11(sm8_wdo)
    
    sm8_first = next(r for r in results_detail if r['id'] == 'SM8_1_RANGE_FADER_WDO')
    if result3['trades'] == sm8_first['actual_trades'] and abs(result3['pnl'] - sm8_first['actual_pnl']) <= 0.01:
        print(f"  ✅ SM8_1_RANGE_FADER_WDO: Reprodutível (2ª exec = {result3['trades']} trades, R$ {result3['pnl']:+,.0f})")
    else:
        print(f"  ❌ SM8_1_RANGE_FADER_WDO: NÃO REPRODUTÍVEL!")
        total_failed += 1
    
    # =========================================================================
    # RESUMO FINAL
    # =========================================================================
    print()
    print("=" * 80)
    print(f"  RESULTADO DA VALIDAÇÃO")
    print(f"  Total instâncias validadas: {total_passed + total_failed}")
    print(f"  Aprovadas: {total_passed}")
    print(f"  Reprovadas: {total_failed}")
    print()
    
    total_pnl_all = sum(r['actual_pnl'] for r in results_detail)
    total_trades_all = sum(r['actual_trades'] for r in results_detail)
    print(f"  Total Trades (individual): {total_trades_all}")
    print(f"  Total PnL (individual): R$ {total_pnl_all:+,.0f}")
    print()
    
    if total_failed == 0:
        print("  ✅✅✅ ETAPA 2 APROVADA — TODAS AS INSTÂNCIAS REPRODUZEM A CALIBRAÇÃO ✅✅✅")
    else:
        print(f"  ❌❌❌ ETAPA 2 REPROVADA — {total_failed} FALHAS ❌❌❌")
    
    print("=" * 80)
    
    return total_failed == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
