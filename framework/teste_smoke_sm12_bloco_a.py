"""
Teste Smoke + Diagnóstico de Volume — SM12 Bloco A (12.1, 12.3, 12.6)
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm12_spike_channel import create_sm12_bloco_a_instances

# Caminhos dos parquets
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

def run_diagnostic():
    instances = create_sm12_bloco_a_instances()
    
    print("=" * 70)
    print("DIAGNÓSTICO DE VOLUME — SM12 BLOCO A")
    print("=" * 70)
    
    for inst in instances:
        asset_str = str(inst.asset).split('.')[-1]
        parquet = PARQUET_WIN if 'WIN' in inst.instance_id else PARQUET_WDO
        
        config = {
            'parquet_path': parquet,
            'asset': inst.asset,
            'strategies': [inst],
            'capital_inicial': 100000,
            'custo_por_contrato': 0.5 if 'WDO' in inst.instance_id else 0.31,
        }
        
        try:
            runner = BacktestRunner(config)
            result = runner.run()
            
            trades = result.get('total_trades', 0)
            pf = result.get('profit_factor', 0)
            wr = result.get('win_rate', 0)
            equity = result.get('equity_final', 0)
            
            status = "OK" if trades >= 20 else ("BAIXO" if trades >= 5 else "CRITICO")
            
            print(f"\n  {inst.instance_id}:")
            print(f"    Trades: {trades:>4} | PF: {pf:.2f} | WR: {wr:.1f}% | Equity: R$ {equity:.0f} | Status: {status}")
            
        except Exception as e:
            print(f"\n  {inst.instance_id}: ERRO — {e}")
    
    print("\n" + "=" * 70)
    print("DIAGNÓSTICO CONCLUÍDO")
    print("=" * 70)

if __name__ == '__main__':
    run_diagnostic()
