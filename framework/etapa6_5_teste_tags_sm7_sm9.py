"""
Etapa 6.5 — Investigação de Tags SM7 e SM9:
- SM7 (Momentum Breakout): atualmente 'trend' — testar com 'both'
- SM9 (Breakout Mode): atualmente 'consolidation' — testar com 'both'

Lógica:
- SM7 pode iniciar tendências a partir de consolidações (momentum surge)
- SM9 pode romper em qualquer contexto (micro-pausa em tendência)
- Se mudar para 'both', o gate nunca veta essas instâncias
- Mas a prioridade dinâmica também não as rebaixa

Teste: Rodar 4 cenários e comparar PnL:
1. BASELINE (sem gate)
2. ATUAL (SM7=trend, SM9=consolidation)
3. SM7=both, SM9=consolidation
4. SM7=both, SM9=both
"""

import sys
import json
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset

PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


def run_scenario(name, enable_gate, sm7_tag=None, sm9_tag=None):
    """Roda cenário com tags customizadas para SM7 e SM9."""
    instances = create_cerebro_instances()
    
    # Override tags se especificado
    for s in instances:
        if sm7_tag and 'SM7' in s.instance_id:
            s.parameters['regime_filter'] = sm7_tag
        if sm9_tag and 'SM9' in s.instance_id:
            s.parameters['regime_filter'] = sm9_tag
    
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    pm_config = {
        'max_positions_win': 1,
        'max_positions_wdo': 1,
        'max_total_positions': 2,
        'enable_correlation_reduction': True,
        'enable_precedence_rules': True,
        'enable_regime_gate': enable_gate,
        'regime_gate_min_confidence': 0.3,
    }
    
    runner_config = {
        'parquet_win': PARQUET_WIN,
        'parquet_wdo': PARQUET_WDO,
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': pm_config,
        'verbose': False,
    }
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    pm = runner.portfolio_manager
    
    # Calcular métricas
    total_pnl = 0
    total_trades = 0
    gross_profit = 0
    gross_loss = 0
    per_instance = {}
    
    for s in instances:
        trades = s._all_trades if hasattr(s, '_all_trades') else []
        if not trades:
            trades = s.closed_trades if hasattr(s, 'closed_trades') else []
        
        inst_pnl = sum(t.net_pnl for t in trades)
        total_pnl += inst_pnl
        total_trades += len(trades)
        gross_profit += sum(t.net_pnl for t in trades if t.net_pnl > 0)
        gross_loss += abs(sum(t.net_pnl for t in trades if t.net_pnl < 0))
        
        per_instance[s.instance_id] = {
            'trades': len(trades),
            'pnl': round(inst_pnl, 2),
            'regime_filter': s.parameters.get('regime_filter'),
        }
    
    pf = round(gross_profit / gross_loss, 2) if gross_loss > 0 else 999
    
    return {
        'name': name,
        'total_trades': total_trades,
        'total_pnl': round(total_pnl, 2),
        'profit_factor': pf,
        'regime_rejections': pm._regime_gate_rejections,
        'per_instance': per_instance,
    }


def main():
    print("=" * 70)
    print("  ETAPA 6.5 — TESTE DE TAGS SM7 e SM9")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)
    
    # Cenário 1: BASELINE (sem gate)
    baseline = run_scenario("BASELINE (sem gate)", enable_gate=False)
    print(f"\n  1. BASELINE:         {baseline['total_trades']} trades, PnL=R$ {baseline['total_pnl']:,.2f}, PF={baseline['profit_factor']}")
    
    # Cenário 2: ATUAL (SM7=trend, SM9=consolidation)
    atual = run_scenario("ATUAL (SM7=trend, SM9=consol)", enable_gate=True, sm7_tag='trend', sm9_tag='consolidation')
    print(f"  2. ATUAL:            {atual['total_trades']} trades, PnL=R$ {atual['total_pnl']:,.2f}, PF={atual['profit_factor']}, Vetos={atual['regime_rejections']}")
    
    # Cenário 3: SM7=both, SM9=consolidation
    c3 = run_scenario("SM7=both, SM9=consol", enable_gate=True, sm7_tag='both', sm9_tag='consolidation')
    print(f"  3. SM7=both:         {c3['total_trades']} trades, PnL=R$ {c3['total_pnl']:,.2f}, PF={c3['profit_factor']}, Vetos={c3['regime_rejections']}")
    
    # Cenário 4: SM7=both, SM9=both
    c4 = run_scenario("SM7=both, SM9=both", enable_gate=True, sm7_tag='both', sm9_tag='both')
    print(f"  4. SM7+SM9=both:     {c4['total_trades']} trades, PnL=R$ {c4['total_pnl']:,.2f}, PF={c4['profit_factor']}, Vetos={c4['regime_rejections']}")
    
    # Cenário 5: SM7=trend, SM9=both
    c5 = run_scenario("SM7=trend, SM9=both", enable_gate=True, sm7_tag='trend', sm9_tag='both')
    print(f"  5. SM9=both:         {c5['total_trades']} trades, PnL=R$ {c5['total_pnl']:,.2f}, PF={c5['profit_factor']}, Vetos={c5['regime_rejections']}")
    
    # Comparação
    print(f"\n\n  {'='*70}")
    print(f"  COMPARAÇÃO")
    print(f"  {'='*70}")
    scenarios = [baseline, atual, c3, c4, c5]
    print(f"\n  {'Cenário':<30} {'Trades':>7} {'PnL':>12} {'PF':>6} {'Vetos':>6} {'Delta':>12}")
    print(f"  {'-'*73}")
    for s in scenarios:
        delta = s['total_pnl'] - baseline['total_pnl']
        print(f"  {s['name']:<30} {s['total_trades']:>7} {s['total_pnl']:>12,.2f} {s['profit_factor']:>6.2f} {s['regime_rejections']:>6} {delta:>+12,.2f}")
    
    # Detalhe SM7 e SM9
    print(f"\n\n  {'='*70}")
    print(f"  DETALHE SM7 e SM9")
    print(f"  {'='*70}")
    for iid in ['SM7_1_MOMENTUM_BREAKOUT_WIN', 'SM9_1_BREAKOUT_MODE_WIN', 'SM9_2_BREAKOUT_MODE_WDO']:
        print(f"\n  {iid}:")
        for s in scenarios:
            inst = s['per_instance'].get(iid, {'trades': 0, 'pnl': 0})
            print(f"    {s['name']:<30}: {inst['trades']:>3} trades, PnL=R$ {inst['pnl']:>10,.2f}")
    
    # Melhor cenário
    best = max(scenarios[1:], key=lambda x: x['total_pnl'])
    print(f"\n\n  MELHOR CENÁRIO: {best['name']} (PnL=R$ {best['total_pnl']:,.2f}, Delta=R$ {best['total_pnl'] - baseline['total_pnl']:+,.2f})")
    
    # Salvar
    output = {
        'timestamp': datetime.now().isoformat(),
        'scenarios': {s['name']: {k: v for k, v in s.items() if k != 'per_instance'} for s in scenarios},
        'best': best['name'],
        'recommendation': '',
    }
    
    # Determinar recomendação
    if best == c4:
        output['recommendation'] = "Mudar SM7 e SM9 para 'both' — breakouts operam em qualquer regime"
    elif best == c3:
        output['recommendation'] = "Mudar SM7 para 'both' — momentum breakout pode iniciar tendências"
    elif best == c5:
        output['recommendation'] = "Mudar SM9 para 'both' — breakout pode romper em qualquer contexto"
    elif best == atual:
        output['recommendation'] = "Manter tags atuais — SM7=trend, SM9=consolidation"
    
    print(f"\n  RECOMENDAÇÃO: {output['recommendation']}")
    
    with open('/home/ubuntu/projeto_trading/framework/output_etapa6_5_tags_sm7_sm9.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\n  Resultados salvos em output_etapa6_5_tags_sm7_sm9.json")


if __name__ == '__main__':
    main()
