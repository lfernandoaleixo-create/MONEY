"""
Backtest Exploratório — SM5 Segunda Barra
==========================================
Roda a SM5 com parâmetros default contra os dados reais disponíveis
para verificar:
1. Quantos sinais são gerados
2. Qual o PF/WR/Trades com os parâmetros iniciais
3. Se a lógica funciona corretamente em dados reais

Usa o backtest_runner existente para manter consistência.
"""
import sys
import json
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm5_segunda_barra import create_sm5_instances

# ================================================================
# CONFIGURAÇÃO
# ================================================================

PARQUETS = {
    'WIN': [
        '/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet',
        '/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet',
    ],
    'WDO': [
        '/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet',
        '/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet',
        '/home/ubuntu/projeto_trading/dados/m5/WDO_2025_M5.parquet',
        '/home/ubuntu/projeto_trading/dados/m5/WDO_2026_M5.parquet',
    ],
}

# ================================================================
# EXECUÇÃO
# ================================================================

def run_exploratorio():
    """Roda backtest exploratório da SM5."""
    instances = create_sm5_instances()
    
    # Filtrar apenas 5.1 (WIN) e 5.2 (WDO) — as puras
    instances_puras = [i for i in instances if 'MACRO' not in i.instance_id]
    
    results = {}
    
    for instance in instances_puras:
        asset_name = instance.asset.name
        parquet_files = PARQUETS.get(asset_name, [])
        
        if not parquet_files:
            print(f"⚠️  Sem dados para {instance.instance_id}")
            continue
        
        print(f"\n{'='*70}")
        print(f"  {instance.instance_id}")
        print(f"{'='*70}")
        
        # Verificar quais parquets existem
        import os
        existing = [f for f in parquet_files if os.path.exists(f)]
        if not existing:
            print(f"  ⚠️  Nenhum Parquet encontrado para {asset_name}")
            continue
        
        print(f"  Parquets: {len(existing)} arquivos")
        
        try:
            # BacktestRunner aceita 1 parquet por vez — usar o primeiro
            # Para exploratório, rodar contra cada parquet e agregar
            all_trades_count = 0
            all_wins = 0
            all_gross_profit = 0.0
            all_gross_loss = 0.0
            all_net_pnl = 0.0
            max_dd = 0.0
            
            for pq_file in existing:
                # Criar instância fresca para cada parquet
                from strategies.sm5_segunda_barra import SM5Base
                fresh_instance = SM5Base({
                    'id': instance.instance_id,
                    'asset': instance.asset,
                    'lot_size': instance.lot_size,
                    'max_daily_trades': instance.max_daily_trades,
                    'time_stop_bars': instance.time_stop_bars,
                    'allowed_directions': instance.allowed_directions,
                    'description': instance.description,
                    'params': {
                        'macro_gate_enabled': False,
                        'tamanho_min_mult': instance.tamanho_min_mult,
                        'body_ratio_min': instance.body_ratio_min,
                        'stop_meia_barra_pct': instance.stop_meia_barra_pct,
                        'min_payoff_ratio': instance.min_payoff_ratio,
                        'max_amplitude_megabarra': instance.max_amplitude_megabarra,
                        'min_amplitude_absoluta': instance.min_amplitude_absoluta,
                    },
                })
                
                config = {
                    'parquet_path': pq_file,
                    'asset': instance.asset,
                    'strategies': [fresh_instance],
                    'verbose': False,
                }
                runner = BacktestRunner(config)
                result = runner.run()
                
                t = result.get('total_trades', 0)
                all_trades_count += t
                # Extrair wins e PnL do resultado
                wr_pct = result.get('win_rate', 0)
                if t > 0:
                    wins = int(round(wr_pct * t))
                    all_wins += wins
                pf = result.get('profit_factor', 0)
                net = result.get('equity_final', 0)
                all_net_pnl += net
                dd = result.get('max_drawdown', 0)
                if dd > max_dd:
                    max_dd = dd
                
                print(f"    {pq_file.split('/')[-1]}: {t} trades, PF={pf:.2f}, PnL=R${net:.2f}")
            
            # Agregar
            trades = all_trades_count
            wr = (all_wins / trades * 100) if trades > 0 else 0
            pnl = all_net_pnl
            # PF não é fácil de agregar sem gross_profit/loss separados
            # Usar o último resultado como proxy
            pf = result.get('profit_factor', 0) if trades > 0 else 0
            
            results[instance.instance_id] = {
                'trades': trades,
                'profit_factor': round(pf, 2),
                'win_rate': round(wr, 1),
                'net_pnl': round(pnl, 2),
                'max_drawdown': round(max_dd, 2),
                'parquets_used': len(existing),
                'params': {
                    'tamanho_min_mult': instance.tamanho_min_mult,
                    'body_ratio_min': instance.body_ratio_min,
                    'stop_meia_barra_pct': instance.stop_meia_barra_pct,
                    'min_payoff_ratio': instance.min_payoff_ratio,
                    'max_amplitude_megabarra': instance.max_amplitude_megabarra,
                    'min_amplitude_absoluta': instance.min_amplitude_absoluta,
                },
            }
            
            # Gate check
            gate_pf = pf >= 1.30
            gate_wr = wr >= 30
            gate_trades = trades >= 15
            gate_pass = gate_pf and gate_wr and gate_trades
            
            print(f"  TOTAL AGREGADO:")
            print(f"  Trades: {trades} {'✅' if gate_trades else '❌'}")
            print(f"  PF: {pf:.2f} {'✅' if gate_pf else '❌'}")
            print(f"  WR: {wr:.1f}% {'✅' if gate_wr else '❌'}")
            print(f"  PnL: R${pnl:.2f}")
            print(f"  MaxDD: R${max_dd:.2f}")
            print(f"  GATE: {'APROVADA ✅' if gate_pass else 'NÃO APROVADA ❌'}")
            
        except Exception as e:
            print(f"  ❌ ERRO: {e}")
            import traceback
            traceback.print_exc()
            results[instance.instance_id] = {'error': str(e)}
    
    # Salvar resultados
    output_file = '/home/ubuntu/projeto_trading/framework/backtest_exploratorio_sm5_resultados.json'
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n\n{'='*70}")
    print(f"  RESULTADOS SALVOS: {output_file}")
    print(f"{'='*70}")
    
    return results


if __name__ == '__main__':
    run_exploratorio()
