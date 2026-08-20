"""
Teste Smoke + Diagnóstico de Volume — SM10 e SM11 (Onda 4)
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm10_mtr import create_sm10_instances
from strategies.sm11_wedge import create_sm11_instances

# Parquet
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

def test_strategy(name, instances, parquet_path, asset_str):
    """Roda backtest com defaults e reporta volume de trades."""
    from core.models import Asset
    print(f"\n{'='*60}")
    print(f"  {name} — {asset_str}")
    print(f"{'='*60}")
    
    # Filtrar instâncias do ativo
    target_instances = [i for i in instances if i.asset.value == asset_str]
    
    if not target_instances:
        print(f"  Nenhuma instância para {asset_str}")
        return
    
    asset_enum = Asset.WIN if asset_str == 'WIN' else Asset.WDO
    
    runner = BacktestRunner({
        'parquet_path': parquet_path,
        'asset': asset_enum,
        'strategies': target_instances,
    })
    
    result = runner.run()
    
    # Extrair métricas
    trades = result.get('total_trades', 0)
    pf = result.get('profit_factor', 0)
    wr = result.get('win_rate', 0)
    equity = result.get('equity_final', 0)
    
    print(f"  Trades: {trades}")
    print(f"  PF: {pf:.2f}")
    print(f"  WR: {wr:.1f}%")
    print(f"  Equity (1 mini): R$ {equity:.2f}")
    
    if trades == 0:
        print(f"  ⚠️  ZERO TRADES — Precisa de diagnóstico!")
    elif trades < 20:
        print(f"  ⚠️  POUCOS TRADES — Pode precisar de ajuste")
    else:
        print(f"  ✓  Volume adequado para calibração")
    
    return result

if __name__ == '__main__':
    print("="*60)
    print("  TESTE SMOKE + DIAGNÓSTICO — ONDA 4 (SM10 + SM11)")
    print("="*60)
    
    sm10 = create_sm10_instances()
    sm11 = create_sm11_instances()
    
    # SM10 WIN
    test_strategy("SM10 MTR", sm10, PARQUET_WIN, "WIN")
    
    # SM10 WDO
    test_strategy("SM10 MTR", sm10, PARQUET_WDO, "WDO")
    
    # SM11 WIN
    test_strategy("SM11 Wedge", sm11, PARQUET_WIN, "WIN")
    
    # SM11 WDO
    test_strategy("SM11 Wedge", sm11, PARQUET_WDO, "WDO")
    
    print(f"\n{'='*60}")
    print("  DIAGNÓSTICO COMPLETO")
    print("="*60)
