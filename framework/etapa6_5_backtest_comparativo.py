"""
Etapa 6.5 — Backtest Comparativo: Cérebro com Gate de Regime vs Baseline.

Cenários:
1. BASELINE (regime_gate DESATIVADO) — reproduz o resultado da Etapa 5
2. NOVO CÉREBRO (regime_gate ATIVADO) — com seleção contextual inteligente
3. DIAGNÓSTICO — quantifica vetos por regime e prioridade dinâmica
"""

import sys
import json
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from engines.portfolio_manager import PortfolioManager
from core.models import Asset

# Caminhos dos dados
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


def run_scenario(name: str, enable_regime_gate: bool, verbose: bool = False) -> dict:
    """Roda um cenário completo e retorna métricas."""
    print(f"\n{'='*60}")
    print(f"  CENÁRIO: {name}")
    print(f"  regime_gate={'ON' if enable_regime_gate else 'OFF'}")
    print(f"{'='*60}")
    
    # Criar instâncias
    instances = create_cerebro_instances()
    
    # Separar por ativo
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    # Criar PM com config
    pm_config = {
        'max_positions_win': 1,
        'max_positions_wdo': 1,
        'max_total_positions': 2,
        'enable_correlation_reduction': True,
        'enable_precedence_rules': True,
        'enable_regime_gate': enable_regime_gate,
    }
    
    # Criar runner (usa config dict)
    runner_config = {
        'parquet_win': PARQUET_WIN,
        'parquet_wdo': PARQUET_WDO,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': pm_config,
        'verbose': verbose,
    }
    runner = DualAssetRunner(runner_config)
    pm = runner.portfolio_manager
    
    # Executar
    result = runner.run()
    
    # Coletar métricas extras do PM
    regime_rejections = pm._regime_gate_rejections
    
    # Métricas por instância
    per_instance = {}
    for s in instances:
        trades = s._all_trades
        if trades:
            pnl = sum(t.net_pnl for t in trades)
            wins = sum(1 for t in trades if t.net_pnl > 0)
            per_instance[s.instance_id] = {
                'trades': len(trades),
                'pnl': round(pnl, 2),
                'wr': round(wins / len(trades) * 100, 1) if trades else 0,
                'regime_filter': s.parameters.get('regime_filter', None),
            }
    
    # Resumo
    total_trades = result.get('total_trades', 0)
    total_pnl = result.get('total_pnl', 0)
    pf = result.get('profit_factor', 0)
    max_dd = result.get('max_drawdown', 0)
    
    print(f"\n  RESULTADO:")
    print(f"    Trades: {total_trades}")
    print(f"    PnL Total: R$ {total_pnl:,.2f}")
    print(f"    Profit Factor: {pf:.2f}")
    print(f"    Max Drawdown: R$ {max_dd:,.2f}")
    print(f"    Vetos por Regime: {regime_rejections}")
    
    return {
        'name': name,
        'enable_regime_gate': enable_regime_gate,
        'total_trades': total_trades,
        'total_pnl': round(total_pnl, 2),
        'profit_factor': round(pf, 2),
        'max_drawdown': round(max_dd, 2),
        'regime_rejections': regime_rejections,
        'per_instance': per_instance,
    }


def main():
    print("=" * 70)
    print("  ETAPA 6.5 — BACKTEST COMPARATIVO: GATE DE REGIME")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)
    
    # Cenário 1: BASELINE (sem gate de regime)
    baseline = run_scenario("BASELINE (sem gate de regime)", enable_regime_gate=False)
    
    # Cenário 2: NOVO CÉREBRO (com gate de regime)
    novo = run_scenario("NOVO CÉREBRO (com gate de regime)", enable_regime_gate=True)
    
    # === COMPARAÇÃO ===
    print("\n\n" + "=" * 70)
    print("  COMPARAÇÃO FINAL")
    print("=" * 70)
    
    delta_pnl = novo['total_pnl'] - baseline['total_pnl']
    delta_trades = novo['total_trades'] - baseline['total_trades']
    delta_pf = novo['profit_factor'] - baseline['profit_factor']
    
    hdr = f"  {'Métrica':<25} {'BASELINE':>15} {'NOVO CÉREBRO':>15} {'DELTA':>12}"
    print(f"\n{hdr}")
    print(f"  {'-'*67}")
    b_t = baseline['total_trades']
    n_t = novo['total_trades']
    b_p = baseline['total_pnl']
    n_p = novo['total_pnl']
    b_pf = baseline['profit_factor']
    n_pf = novo['profit_factor']
    b_dd = baseline['max_drawdown']
    n_dd = novo['max_drawdown']
    b_rj = baseline['regime_rejections']
    n_rj = novo['regime_rejections']
    print(f"  {'Trades':<25} {b_t:>15} {n_t:>15} {delta_trades:>+12}")
    print(f"  {'PnL Total':<25} {b_p:>15,.2f} {n_p:>15,.2f} {delta_pnl:>+12,.2f}")
    print(f"  {'Profit Factor':<25} {b_pf:>15.2f} {n_pf:>15.2f} {delta_pf:>+12.2f}")
    print(f"  {'Max Drawdown':<25} {b_dd:>15,.2f} {n_dd:>15,.2f}")
    print(f"  {'Vetos por Regime':<25} {b_rj:>15} {n_rj:>15}")
    
    # Análise por instância — quem ganhou e quem perdeu
    print("\n\n  IMPACTO POR INSTÂNCIA (diferença PnL):")
    print(f"  {'Instância':<35} {'Regime Filter':<15} {'Baseline PnL':>12} {'Novo PnL':>12} {'Delta':>10}")
    print(f"  {'-'*84}")
    
    all_ids = set(list(baseline['per_instance'].keys()) + list(novo['per_instance'].keys()))
    sorted_ids = sorted(all_ids)
    
    for iid in sorted_ids:
        b = baseline['per_instance'].get(iid, {'pnl': 0, 'trades': 0, 'regime_filter': '?'})
        n = novo['per_instance'].get(iid, {'pnl': 0, 'trades': 0, 'regime_filter': '?'})
        delta = n['pnl'] - b['pnl']
        rf = n.get('regime_filter', b.get('regime_filter', '?'))
        marker = " ✓" if delta > 0 else (" ✗" if delta < 0 else "")
        print(f"  {iid:<35} {str(rf):<15} {b['pnl']:>12,.2f} {n['pnl']:>12,.2f} {delta:>+10,.2f}{marker}")
    
    # Veredicto
    print("\n\n" + "=" * 70)
    if delta_pnl > 0:
        print(f"  ✅ VEREDICTO: NOVO CÉREBRO SUPERIOR (+R$ {delta_pnl:,.2f})")
        print(f"     O Gate de Regime adicionou inteligência contextual real.")
    elif delta_pnl == 0:
        print(f"  ⚠️  VEREDICTO: RESULTADO IDÊNTICO (delta = R$ 0)")
        print(f"     O Gate de Regime não teve efeito nos dados de teste.")
    else:
        print(f"  ❌ VEREDICTO: REGRESSÃO DETECTADA (R$ {delta_pnl:,.2f})")
        print(f"     O Gate de Regime vetou trades lucrativos. Investigar!")
    print("=" * 70)
    
    # Salvar resultados
    output = {
        'timestamp': datetime.now().isoformat(),
        'baseline': baseline,
        'novo_cerebro': novo,
        'delta_pnl': delta_pnl,
        'delta_trades': delta_trades,
        'delta_pf': delta_pf,
    }
    
    with open('/home/ubuntu/projeto_trading/framework/output_etapa6_5_comparativo.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\n  Resultados salvos em output_etapa6_5_comparativo.json")


if __name__ == '__main__':
    main()
