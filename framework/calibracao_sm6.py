"""
Calibração SM6 — Pullback Trend (Grid Search)
==============================================
Fase 1: Parâmetros de entrada (pullback_legs, expiracao, profundidade, min/max bars)
Fase 2: Parâmetros de saída (stop_mode, target_rr, trail_trigger)

Segue o padrão da calibracao_sm3_v4_definitiva.py:
- Grid search com multiprocessing
- Ranking por PF (com filtro de trades mínimos)
- Regra do Platô Multivariado
- Flush de log para acompanhamento

Gate de Qualidade (IMUTÁVEL):
- PF >= 1.30
- WR >= 30%
- Trades >= 15
- MaxDD <= 30%
"""

import sys
import os
import json
import itertools
import time as time_module
from datetime import datetime
from multiprocessing import Pool, cpu_count

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.backtest_runner import BacktestRunner
from strategies.sm6_pullback_trend import SM6Base, create_sm6_instances
from core.models import Asset, State

# ================================================================
# CONFIGURAÇÃO
# ================================================================

# Dados IS
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

# Gate de Qualidade
GATE_PF = 1.30
GATE_WR = 0.30
GATE_TRADES = 15
GATE_MAXDD_PCT = 0.30

# Capital base para cálculo de MaxDD%
CAPITAL_BASE = 140000.0

# Log
LOG_FILE = '/home/ubuntu/projeto_trading/framework/calibracao_sm6_log.txt'
RESULTS_FILE = '/home/ubuntu/projeto_trading/framework/calibracao_sm6_resultados.json'


# ================================================================
# GRID DE PARÂMETROS
# ================================================================

# Fase 1: Parâmetros de entrada
GRID_ENTRADA = {
    'pullback_legs_target': [1, 2, 3],
    'expiracao_barras': [1, 2, 3],
    'profundidade_max_pct': [0.50, 0.60, 0.66, 0.75],
    'min_pullback_bars': [3, 5, 7],
    'max_pullback_bars': [15, 20, 25, 30],
}

# Fase 2: Parâmetros de saída (fixar melhor entrada, variar saída)
GRID_SAIDA = {
    'stop_mode': ['pa', 'estrutural', 'money_management'],
    'target_rr': [1.5, 2.0, 2.5, 3.0],
    'trail_trigger_mult': [1.0, 1.5, 2.0],
}


# ================================================================
# FUNÇÕES DE CALIBRAÇÃO
# ================================================================

def run_single_backtest(params_tuple):
    """
    Roda um backtest com uma combinação de parâmetros.
    Retorna dict com resultado + parâmetros.
    """
    params, asset_str, instance_id = params_tuple
    
    try:
        asset = Asset.WIN if asset_str == 'WIN' else Asset.WDO
        parquet_path = PARQUET_WIN if asset == Asset.WIN else PARQUET_WDO
        
        # Criar instância com parâmetros específicos
        config = {
            'id': instance_id,
            'asset': asset,
            'description': f'Calibração {instance_id}',
            'params': params,
            'max_daily_trades': 3,
            'time_stop_bars': params.get('time_stop_bars', 20),
            'allowed_directions': [1, -1],
            'lot_size': 1,
        }
        
        strategy = SM6Base(config)
        
        # Rodar backtest
        runner_config = {
            'parquet_path': parquet_path,
            'asset': asset,
            'strategies': [strategy],
        }
        
        runner = BacktestRunner(runner_config)
        result = runner.run()
        
        return {
            'params': params,
            'asset': asset_str,
            'instance_id': instance_id,
            'equity_final': result.get('equity_final', 0),
            'profit_factor': result.get('profit_factor', 0),
            'win_rate': result.get('win_rate', 0),
            'max_drawdown': result.get('max_drawdown', 0),
            'total_trades': result.get('total_trades', 0),
            'total_wins': result.get('total_wins', 0),
            'total_losses': result.get('total_losses', 0),
        }
    
    except Exception as e:
        return {
            'params': params,
            'asset': asset_str,
            'instance_id': instance_id,
            'error': str(e),
            'equity_final': 0,
            'profit_factor': 0,
            'win_rate': 0,
            'max_drawdown': 0,
            'total_trades': 0,
        }


def passes_gate(result: dict) -> bool:
    """Verifica se o resultado passa no Gate de Qualidade."""
    pf = result.get('profit_factor', 0)
    wr = result.get('win_rate', 0)
    trades = result.get('total_trades', 0)
    maxdd = abs(result.get('max_drawdown', 0))
    
    maxdd_pct = maxdd / CAPITAL_BASE if CAPITAL_BASE > 0 else 1.0
    
    return (
        pf >= GATE_PF and
        wr >= GATE_WR and
        trades >= GATE_TRADES and
        maxdd_pct <= GATE_MAXDD_PCT
    )


def log(msg: str):
    """Log com flush."""
    timestamp = datetime.now().strftime('%H:%M:%S')
    line = f"[{timestamp}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, 'a') as f:
        f.write(line + '\n')


# ================================================================
# FASE 1: CALIBRAÇÃO DE ENTRADA
# ================================================================

def calibrar_fase1(asset_str: str):
    """
    Grid search nos parâmetros de entrada.
    Fixa saída em valores conservadores.
    """
    log(f"\n{'='*60}")
    log(f"FASE 1 — CALIBRAÇÃO DE ENTRADA — {asset_str}")
    log(f"{'='*60}")
    
    # Gerar todas as combinações
    keys = list(GRID_ENTRADA.keys())
    values = list(GRID_ENTRADA.values())
    combinations = list(itertools.product(*values))
    
    log(f"Total de combinações: {len(combinations)}")
    
    # Preparar tarefas
    tasks = []
    for i, combo in enumerate(combinations):
        params = dict(zip(keys, combo))
        # Fixar parâmetros de saída em valores conservadores
        params['stop_mode'] = 'pa'
        params['target_rr'] = 2.0
        params['trail_trigger_mult'] = 1.5
        params['macro_filter_enabled'] = True
        params['macro_gate_enabled'] = False
        params['time_stop_bars'] = 20
        
        instance_id = f"SM6_CAL_F1_{asset_str}_{i:04d}"
        tasks.append((params, asset_str, instance_id))
    
    # Rodar em paralelo
    n_workers = max(1, cpu_count() - 1)
    log(f"Workers: {n_workers}")
    
    start_time = time_module.time()
    
    with Pool(n_workers) as pool:
        results = pool.map(run_single_backtest, tasks)
    
    elapsed = time_module.time() - start_time
    log(f"Fase 1 concluída em {elapsed:.1f}s")
    
    # Filtrar resultados válidos
    valid = [r for r in results if r.get('total_trades', 0) > 0 and 'error' not in r]
    passed = [r for r in valid if passes_gate(r)]
    
    log(f"Resultados válidos: {len(valid)}/{len(results)}")
    log(f"Passaram no Gate: {len(passed)}/{len(valid)}")
    
    # Ranking por PF
    passed.sort(key=lambda x: x['profit_factor'], reverse=True)
    
    # Top 10
    log(f"\nTOP 10 — Fase 1 ({asset_str}):")
    log(f"{'Rank':<5} {'PF':<6} {'WR':<6} {'Trades':<7} {'MaxDD':<8} {'Equity':<10} {'Params'}")
    for i, r in enumerate(passed[:10]):
        maxdd_pct = abs(r['max_drawdown']) / CAPITAL_BASE * 100
        log(f"{i+1:<5} {r['profit_factor']:<6.2f} {r['win_rate']*100:<6.1f} "
            f"{r['total_trades']:<7} {maxdd_pct:<8.1f}% R${r['equity_final']:<10.0f} "
            f"{r['params']}")
    
    return passed, valid


# ================================================================
# FASE 2: CALIBRAÇÃO DE SAÍDA
# ================================================================

def calibrar_fase2(best_entrada_params: dict, asset_str: str):
    """
    Grid search nos parâmetros de saída.
    Fixa entrada nos melhores parâmetros da Fase 1.
    """
    log(f"\n{'='*60}")
    log(f"FASE 2 — CALIBRAÇÃO DE SAÍDA — {asset_str}")
    log(f"{'='*60}")
    log(f"Parâmetros de entrada fixados: {best_entrada_params}")
    
    # Gerar combinações de saída
    keys = list(GRID_SAIDA.keys())
    values = list(GRID_SAIDA.values())
    combinations = list(itertools.product(*values))
    
    log(f"Total de combinações: {len(combinations)}")
    
    # Preparar tarefas
    tasks = []
    for i, combo in enumerate(combinations):
        params = best_entrada_params.copy()
        saida_params = dict(zip(keys, combo))
        params.update(saida_params)
        params['macro_filter_enabled'] = True
        params['macro_gate_enabled'] = False
        params['time_stop_bars'] = 20
        
        instance_id = f"SM6_CAL_F2_{asset_str}_{i:04d}"
        tasks.append((params, asset_str, instance_id))
    
    # Rodar em paralelo
    n_workers = max(1, cpu_count() - 1)
    
    start_time = time_module.time()
    
    with Pool(n_workers) as pool:
        results = pool.map(run_single_backtest, tasks)
    
    elapsed = time_module.time() - start_time
    log(f"Fase 2 concluída em {elapsed:.1f}s")
    
    # Filtrar
    valid = [r for r in results if r.get('total_trades', 0) > 0 and 'error' not in r]
    passed = [r for r in valid if passes_gate(r)]
    
    log(f"Resultados válidos: {len(valid)}/{len(results)}")
    log(f"Passaram no Gate: {len(passed)}/{len(valid)}")
    
    # Ranking
    passed.sort(key=lambda x: x['profit_factor'], reverse=True)
    
    log(f"\nTOP 10 — Fase 2 ({asset_str}):")
    log(f"{'Rank':<5} {'PF':<6} {'WR':<6} {'Trades':<7} {'MaxDD':<8} {'Equity':<10} {'Stop':<12} {'RR':<5} {'Trail'}")
    for i, r in enumerate(passed[:10]):
        maxdd_pct = abs(r['max_drawdown']) / CAPITAL_BASE * 100
        log(f"{i+1:<5} {r['profit_factor']:<6.2f} {r['win_rate']*100:<6.1f} "
            f"{r['total_trades']:<7} {maxdd_pct:<8.1f}% R${r['equity_final']:<10.0f} "
            f"{r['params'].get('stop_mode','?'):<12} {r['params'].get('target_rr','?'):<5} "
            f"{r['params'].get('trail_trigger_mult','?')}")
    
    return passed, valid


# ================================================================
# MAIN
# ================================================================

def main():
    """Executa calibração completa da SM6."""
    log(f"\n{'#'*60}")
    log(f"# CALIBRAÇÃO SM6 — PULLBACK TREND")
    log(f"# Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"{'#'*60}")
    
    all_results = {}
    
    for asset_str in ['WIN', 'WDO']:
        log(f"\n\n{'*'*60}")
        log(f"* ATIVO: {asset_str}")
        log(f"{'*'*60}")
        
        # Fase 1
        passed_f1, all_f1 = calibrar_fase1(asset_str)
        
        if not passed_f1:
            log(f"NENHUMA combinação passou no Gate para {asset_str} na Fase 1!")
            # Relaxar: pegar o melhor mesmo sem passar
            all_f1_sorted = sorted(
                [r for r in all_f1 if r.get('total_trades', 0) >= 5],
                key=lambda x: x.get('profit_factor', 0),
                reverse=True
            )
            if all_f1_sorted:
                best_entrada = all_f1_sorted[0]['params']
                log(f"Usando melhor resultado mesmo sem Gate: PF={all_f1_sorted[0]['profit_factor']:.2f}")
            else:
                log(f"Nenhum resultado válido para {asset_str}. Pulando.")
                continue
        else:
            # Regra do Platô: pegar parâmetros que aparecem mais no top 5
            top5_params = [r['params'] for r in passed_f1[:5]]
            
            # Encontrar parâmetros mais comuns
            from collections import Counter
            param_counts = {}
            for key in GRID_ENTRADA.keys():
                values_top = [p[key] for p in top5_params]
                most_common = Counter(values_top).most_common(1)[0][0]
                param_counts[key] = most_common
            
            best_entrada = param_counts.copy()
            best_entrada['macro_filter_enabled'] = True
            best_entrada['macro_gate_enabled'] = False
            log(f"\nPlatô Multivariado (entrada): {best_entrada}")
        
        # Fase 2
        passed_f2, all_f2 = calibrar_fase2(best_entrada, asset_str)
        
        if passed_f2:
            # Platô na saída
            top5_saida = [r['params'] for r in passed_f2[:5]]
            from collections import Counter
            saida_plato = {}
            for key in GRID_SAIDA.keys():
                values_top = [p[key] for p in top5_saida]
                most_common = Counter(values_top).most_common(1)[0][0]
                saida_plato[key] = most_common
            
            final_params = best_entrada.copy()
            final_params.update(saida_plato)
            
            log(f"\n{'='*60}")
            log(f"RESULTADO FINAL — {asset_str}")
            log(f"{'='*60}")
            log(f"Parâmetros finais: {final_params}")
            log(f"Melhor resultado Gate: PF={passed_f2[0]['profit_factor']:.2f}, "
                f"WR={passed_f2[0]['win_rate']*100:.1f}%, "
                f"Trades={passed_f2[0]['total_trades']}, "
                f"Equity=R${passed_f2[0]['equity_final']:.0f}")
            
            all_results[asset_str] = {
                'final_params': final_params,
                'best_result': passed_f2[0],
                'top5_results': passed_f2[:5],
                'total_tested': len(all_f1) + len(all_f2),
            }
        else:
            # Usar melhor da Fase 2 mesmo sem Gate
            all_f2_sorted = sorted(
                [r for r in all_f2 if r.get('total_trades', 0) >= 5],
                key=lambda x: x.get('profit_factor', 0),
                reverse=True
            )
            if all_f2_sorted:
                final_params = all_f2_sorted[0]['params']
                all_results[asset_str] = {
                    'final_params': final_params,
                    'best_result': all_f2_sorted[0],
                    'gate_passed': False,
                    'total_tested': len(all_f1) + len(all_f2),
                }
                log(f"Melhor sem Gate: PF={all_f2_sorted[0]['profit_factor']:.2f}")
    
    # Salvar resultados
    with open(RESULTS_FILE, 'w') as f:
        json.dump(all_results, f, indent=2, default=str)
    
    log(f"\nResultados salvos em: {RESULTS_FILE}")
    log(f"Calibração SM6 finalizada: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    return all_results


if __name__ == '__main__':
    main()
