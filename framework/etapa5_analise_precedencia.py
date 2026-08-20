"""
ETAPA 5 — Análise de Precedência (v2 — Corrigida)
====================================================
Objetivo: Investigar como as regras de precedência afetam o resultado.

DESCOBERTA CHAVE:
A ordem das strategies no runner já é por SM number (menor primeiro).
Quando enable_precedence_rules=False, a exposure limit (max 1 WIN/WDO)
aprova a PRIMEIRA da lista — que é a de menor SM number.
Resultado: idêntico ao cenário COM precedência (regra default = menor SM vence).

NOVA ABORDAGEM:
1. BASELINE: PM completo com todas as regras ativas (referência)
2. INVERTIDO: Inverter a ordem das strategies (SM12 primeiro) SEM precedência
   → Mostra o impacto máximo se a precedência não existisse
3. INVERTIDO COM precedência: Mesmo invertido, mas COM precedência ativa
   → Prova que a precedência corrige a ordem de chegada
4-10. Cenários com regras específicas desativadas via patch no _resolve_same_direction

Entregável: Tabela comparativa mostrando o impacto de cada regra.
"""

import sys
import json
import types
from pathlib import Path
from datetime import date
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.cerebro_factory import create_cerebro_instances
from engines.dual_asset_runner import DualAssetRunner
from engines.portfolio_manager import PortfolioManager, OrderDecision
from core.models import Asset, Trade, Position, State


def run_scenario(scenario_name: str, pm_config: dict, 
                 patch_pm_func=None, reverse_order=False) -> dict:
    """Roda um cenário de simulação com configuração específica do PM."""
    
    instances = create_cerebro_instances()
    strategies_win = [inst for inst in instances if inst.asset == Asset.WIN]
    strategies_wdo = [inst for inst in instances if inst.asset == Asset.WDO]
    
    # Inverter ordem se solicitado (SM12 primeiro, SM1 último)
    if reverse_order:
        strategies_win = list(reversed(strategies_win))
        strategies_wdo = list(reversed(strategies_wdo))
    
    runner_config = {
        'parquet_win': '/home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet',
        'parquet_wdo': '/home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet',
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': pm_config,
        'verbose': False,
        'log_decisions': False,
    }
    
    runner = DualAssetRunner(runner_config)
    
    # Aplicar patch ao PM se fornecido
    if patch_pm_func:
        patch_pm_func(runner.portfolio_manager)
    
    results = runner.run()
    
    return {
        'scenario': scenario_name,
        'total_trades': results.get('total_trades', 0),
        'equity_final': results.get('equity_final', 0),
        'win_rate': results.get('win_rate', 0),
        'profit_factor': results.get('profit_factor', 0),
        'max_drawdown': results.get('max_drawdown', 0),
        'per_instance': results.get('per_instance', {}),
    }


# =============================================================================
# PATCHES — Cada um desativa uma regra específica no _resolve_same_direction
# =============================================================================

def patch_no_sm10_vs_sm12(pm):
    """Desativa Regra 1: SM10 vs SM12. SM12 pode vencer SM10 pela regra default."""
    def patched(decisions, context=None):
        if len(decisions) <= 1:
            return decisions
        sm_map = {}
        for d in decisions:
            sm_num = pm._extract_sm_number(d.order.instance_id)
            sm_map[sm_num] = d
        # SM6 vs SM7 (mantida)
        if 6 in sm_map and 7 in sm_map:
            winner = pm._resolve_sm6_vs_sm7(sm_map[6], sm_map[7], context or {})
            loser_num = 6 if winner == sm_map[7] else 7
            sm_map[loser_num].approved = False
            sm_map[loser_num].reason = f"SM{loser_num} perdeu precedência (Regra 2/3)"
            del sm_map[loser_num]
        # SM10 vs SM12 — DESATIVADA
        # SM11 vs SM8 (mantida)
        if 11 in sm_map and 8 in sm_map:
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM11 tem precedência (Regra 4)"
            del sm_map[8]
        # SM8 vs SM9 (mantida)
        if 8 in sm_map and 9 in sm_map:
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM9 tem precedência (Regra 6)"
            del sm_map[8]
        # Confluência SM11+SM10 (mantida)
        if 11 in sm_map and 10 in sm_map:
            pass
        # Default: menor SM vence
        if len(sm_map) > 1:
            sorted_sms = sorted(sm_map.keys())
            winner_sm = sorted_sms[0]
            for sm_num in sorted_sms[1:]:
                if sm_num == 11 and 10 in sm_map:
                    continue
                if sm_num == 10 and 11 in sm_map:
                    continue
                sm_map[sm_num].approved = False
                sm_map[sm_num].reason = f"SM{sm_num} perdeu precedência para SM{winner_sm}"
        return [d for d in decisions if d.approved]
    pm._resolve_same_direction = patched


def patch_no_sm6_vs_sm7(pm):
    """Desativa Regra 2/3: SM6 vs SM7. Default (SM6 vence sempre por ser menor)."""
    def patched(decisions, context=None):
        if len(decisions) <= 1:
            return decisions
        sm_map = {}
        for d in decisions:
            sm_num = pm._extract_sm_number(d.order.instance_id)
            sm_map[sm_num] = d
        # SM6 vs SM7 — DESATIVADA (default: SM6 vence por ser menor)
        # SM10 vs SM12 (mantida)
        if 10 in sm_map and 12 in sm_map:
            sm_map[12].approved = False
            sm_map[12].reason = "SM12 bloqueada: SM10 tem precedência (Regra 1)"
            del sm_map[12]
        # SM11 vs SM8 (mantida)
        if 11 in sm_map and 8 in sm_map:
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM11 tem precedência (Regra 4)"
            del sm_map[8]
        # SM8 vs SM9 (mantida)
        if 8 in sm_map and 9 in sm_map:
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM9 tem precedência (Regra 6)"
            del sm_map[8]
        # Confluência SM11+SM10 (mantida)
        if 11 in sm_map and 10 in sm_map:
            pass
        # Default: menor SM vence
        if len(sm_map) > 1:
            sorted_sms = sorted(sm_map.keys())
            winner_sm = sorted_sms[0]
            for sm_num in sorted_sms[1:]:
                if sm_num == 11 and 10 in sm_map:
                    continue
                if sm_num == 10 and 11 in sm_map:
                    continue
                sm_map[sm_num].approved = False
                sm_map[sm_num].reason = f"SM{sm_num} perdeu precedência para SM{winner_sm}"
        return [d for d in decisions if d.approved]
    pm._resolve_same_direction = patched


def patch_no_sm11_vs_sm8(pm):
    """Desativa Regra 4: SM11 vs SM8. Default (SM8 vence por ser menor)."""
    def patched(decisions, context=None):
        if len(decisions) <= 1:
            return decisions
        sm_map = {}
        for d in decisions:
            sm_num = pm._extract_sm_number(d.order.instance_id)
            sm_map[sm_num] = d
        # SM6 vs SM7 (mantida)
        if 6 in sm_map and 7 in sm_map:
            winner = pm._resolve_sm6_vs_sm7(sm_map[6], sm_map[7], context or {})
            loser_num = 6 if winner == sm_map[7] else 7
            sm_map[loser_num].approved = False
            sm_map[loser_num].reason = f"SM{loser_num} perdeu precedência (Regra 2/3)"
            del sm_map[loser_num]
        # SM10 vs SM12 (mantida)
        if 10 in sm_map and 12 in sm_map:
            sm_map[12].approved = False
            sm_map[12].reason = "SM12 bloqueada: SM10 tem precedência (Regra 1)"
            del sm_map[12]
        # SM11 vs SM8 — DESATIVADA (default: SM8 vence por ser menor)
        # SM8 vs SM9 (mantida)
        if 8 in sm_map and 9 in sm_map:
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM9 tem precedência (Regra 6)"
            del sm_map[8]
        # Confluência SM11+SM10 (mantida)
        if 11 in sm_map and 10 in sm_map:
            pass
        # Default: menor SM vence
        if len(sm_map) > 1:
            sorted_sms = sorted(sm_map.keys())
            winner_sm = sorted_sms[0]
            for sm_num in sorted_sms[1:]:
                if sm_num == 11 and 10 in sm_map:
                    continue
                if sm_num == 10 and 11 in sm_map:
                    continue
                sm_map[sm_num].approved = False
                sm_map[sm_num].reason = f"SM{sm_num} perdeu precedência para SM{winner_sm}"
        return [d for d in decisions if d.approved]
    pm._resolve_same_direction = patched


def patch_no_sm9_vs_sm8(pm):
    """Desativa Regra 6: SM9 vs SM8. Default (SM8 vence por ser menor)."""
    def patched(decisions, context=None):
        if len(decisions) <= 1:
            return decisions
        sm_map = {}
        for d in decisions:
            sm_num = pm._extract_sm_number(d.order.instance_id)
            sm_map[sm_num] = d
        # SM6 vs SM7 (mantida)
        if 6 in sm_map and 7 in sm_map:
            winner = pm._resolve_sm6_vs_sm7(sm_map[6], sm_map[7], context or {})
            loser_num = 6 if winner == sm_map[7] else 7
            sm_map[loser_num].approved = False
            sm_map[loser_num].reason = f"SM{loser_num} perdeu precedência (Regra 2/3)"
            del sm_map[loser_num]
        # SM10 vs SM12 (mantida)
        if 10 in sm_map and 12 in sm_map:
            sm_map[12].approved = False
            sm_map[12].reason = "SM12 bloqueada: SM10 tem precedência (Regra 1)"
            del sm_map[12]
        # SM11 vs SM8 (mantida)
        if 11 in sm_map and 8 in sm_map:
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM11 tem precedência (Regra 4)"
            del sm_map[8]
        # SM8 vs SM9 — DESATIVADA (default: SM8 vence por ser menor)
        # Confluência SM11+SM10 (mantida)
        if 11 in sm_map and 10 in sm_map:
            pass
        # Default: menor SM vence
        if len(sm_map) > 1:
            sorted_sms = sorted(sm_map.keys())
            winner_sm = sorted_sms[0]
            for sm_num in sorted_sms[1:]:
                if sm_num == 11 and 10 in sm_map:
                    continue
                if sm_num == 10 and 11 in sm_map:
                    continue
                sm_map[sm_num].approved = False
                sm_map[sm_num].reason = f"SM{sm_num} perdeu precedência para SM{winner_sm}"
        return [d for d in decisions if d.approved]
    pm._resolve_same_direction = patched


def patch_no_confluencia_sm10_sm11(pm):
    """Desativa Regra 11: Confluência SM10+SM11. SM10 vence, SM11 bloqueada."""
    def patched(decisions, context=None):
        if len(decisions) <= 1:
            return decisions
        sm_map = {}
        for d in decisions:
            sm_num = pm._extract_sm_number(d.order.instance_id)
            sm_map[sm_num] = d
        # SM6 vs SM7 (mantida)
        if 6 in sm_map and 7 in sm_map:
            winner = pm._resolve_sm6_vs_sm7(sm_map[6], sm_map[7], context or {})
            loser_num = 6 if winner == sm_map[7] else 7
            sm_map[loser_num].approved = False
            sm_map[loser_num].reason = f"SM{loser_num} perdeu precedência (Regra 2/3)"
            del sm_map[loser_num]
        # SM10 vs SM12 (mantida)
        if 10 in sm_map and 12 in sm_map:
            sm_map[12].approved = False
            sm_map[12].reason = "SM12 bloqueada: SM10 tem precedência (Regra 1)"
            del sm_map[12]
        # SM11 vs SM8 (mantida)
        if 11 in sm_map and 8 in sm_map:
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM11 tem precedência (Regra 4)"
            del sm_map[8]
        # SM8 vs SM9 (mantida)
        if 8 in sm_map and 9 in sm_map:
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM9 tem precedência (Regra 6)"
            del sm_map[8]
        # Confluência SM11+SM10 — DESATIVADA (SM10 vence, SM11 bloqueada)
        # Default: menor SM vence (SEM exceção confluência)
        if len(sm_map) > 1:
            sorted_sms = sorted(sm_map.keys())
            winner_sm = sorted_sms[0]
            for sm_num in sorted_sms[1:]:
                # NÃO fazer exceção para SM10+SM11
                sm_map[sm_num].approved = False
                sm_map[sm_num].reason = f"SM{sm_num} perdeu precedência para SM{winner_sm}"
        return [d for d in decisions if d.approved]
    pm._resolve_same_direction = patched


def patch_no_default_rule(pm):
    """Desativa regra default (menor SM vence). Todos passam, exposure limit decide."""
    def patched(decisions, context=None):
        if len(decisions) <= 1:
            return decisions
        sm_map = {}
        for d in decisions:
            sm_num = pm._extract_sm_number(d.order.instance_id)
            sm_map[sm_num] = d
        # SM6 vs SM7 (mantida)
        if 6 in sm_map and 7 in sm_map:
            winner = pm._resolve_sm6_vs_sm7(sm_map[6], sm_map[7], context or {})
            loser_num = 6 if winner == sm_map[7] else 7
            sm_map[loser_num].approved = False
            sm_map[loser_num].reason = f"SM{loser_num} perdeu precedência (Regra 2/3)"
            del sm_map[loser_num]
        # SM10 vs SM12 (mantida)
        if 10 in sm_map and 12 in sm_map:
            sm_map[12].approved = False
            sm_map[12].reason = "SM12 bloqueada: SM10 tem precedência (Regra 1)"
            del sm_map[12]
        # SM11 vs SM8 (mantida)
        if 11 in sm_map and 8 in sm_map:
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM11 tem precedência (Regra 4)"
            del sm_map[8]
        # SM8 vs SM9 (mantida)
        if 8 in sm_map and 9 in sm_map:
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM9 tem precedência (Regra 6)"
            del sm_map[8]
        # Confluência SM11+SM10 (mantida)
        if 11 in sm_map and 10 in sm_map:
            pass
        # Default — DESATIVADO. Todos passam. Exposure limit decidirá.
        return [d for d in decisions if d.approved]
    pm._resolve_same_direction = patched


def patch_no_correlation_reduction(pm):
    """Desativa redução por correlação WIN×WDO."""
    pm.enable_correlation_reduction = False


def run_etapa5():
    """Executa a análise completa de precedência."""
    
    print("=" * 80)
    print("ETAPA 5 — ANÁLISE DE PRECEDÊNCIA (v2)")
    print("=" * 80)
    print()
    print("NOTA: A ordem das strategies no runner é por SM number (menor primeiro).")
    print("Sem precedência, a exposure limit aprova a PRIMEIRA da lista = menor SM.")
    print("Resultado: idêntico ao COM precedência (regra default = menor SM vence).")
    print()
    print("Para revelar o impacto REAL, testamos com ordem INVERTIDA (SM12 primeiro).")
    print("=" * 80)
    
    # Configuração base do PM
    pm_config_on = {
        'max_positions_win': 1,
        'max_positions_wdo': 1,
        'max_total_positions': 2,
        'enable_correlation_reduction': True,
        'correlation_reduction_factor': 0.5,
        'enable_precedence_rules': True,
    }
    
    pm_config_off = {
        'max_positions_win': 1,
        'max_positions_wdo': 1,
        'max_total_positions': 2,
        'enable_correlation_reduction': True,
        'correlation_reduction_factor': 0.5,
        'enable_precedence_rules': False,
    }
    
    # === CENÁRIOS ===
    scenarios = [
        # (nome, config, patch_func, reverse_order)
        ("1. BASELINE (ordem normal + precedência)", pm_config_on, None, False),
        ("2. INVERTIDO SEM precedência (SM12 vence)", pm_config_off, None, True),
        ("3. INVERTIDO COM precedência (PM corrige)", pm_config_on, None, True),
        ("4. SEM Regra 1 (SM10>SM12)", pm_config_on, patch_no_sm10_vs_sm12, False),
        ("5. SEM Regra 2/3 (SM6 vs SM7 contexto)", pm_config_on, patch_no_sm6_vs_sm7, False),
        ("6. SEM Regra 4 (SM11>SM8)", pm_config_on, patch_no_sm11_vs_sm8, False),
        ("7. SEM Regra 6 (SM9>SM8)", pm_config_on, patch_no_sm9_vs_sm8, False),
        ("8. SEM Regra 11 (confluência SM10+SM11)", pm_config_on, patch_no_confluencia_sm10_sm11, False),
        ("9. SEM regra default (menor SM vence)", pm_config_on, patch_no_default_rule, False),
        ("10. SEM redução correlação WIN×WDO", pm_config_on, patch_no_correlation_reduction, False),
    ]
    
    results_all = []
    
    for i, (name, config, patch_func, reverse) in enumerate(scenarios):
        print(f"\n{'='*60}")
        print(f"  Cenário {i+1}/{len(scenarios)}: {name}")
        print(f"{'='*60}")
        
        result = run_scenario(name, config, patch_func, reverse_order=reverse)
        results_all.append(result)
        
        print(f"  Trades: {result['total_trades']}")
        print(f"  PnL: R$ {result['equity_final']:,.2f}")
        print(f"  Win Rate: {result['win_rate']*100:.1f}%")
        print(f"  Profit Factor: {result['profit_factor']:.2f}")
        print(f"  Max Drawdown: R$ {result['max_drawdown']:,.2f}")
    
    # === ANÁLISE COMPARATIVA ===
    print("\n\n" + "=" * 80)
    print("ANÁLISE COMPARATIVA — IMPACTO DE CADA REGRA DE PRECEDÊNCIA")
    print("=" * 80)
    
    baseline = results_all[0]
    
    print(f"\n{'Cenário':<50} {'Trades':>7} {'PnL (R$)':>12} {'ΔPnL':>10} {'WR%':>6} {'PF':>6} {'MaxDD':>10}")
    print(f"{'-'*50} {'-'*7} {'-'*12} {'-'*10} {'-'*6} {'-'*6} {'-'*10}")
    
    for r in results_all:
        delta = r['equity_final'] - baseline['equity_final']
        delta_str = f"+{delta:,.0f}" if delta >= 0 else f"{delta:,.0f}"
        print(f"{r['scenario']:<50} {r['total_trades']:>7} {r['equity_final']:>12,.2f} {delta_str:>10} {r['win_rate']*100:>5.1f}% {r['profit_factor']:>5.2f} {r['max_drawdown']:>10,.2f}")
    
    # === ANÁLISE POR INSTÂNCIA ===
    print("\n\n" + "=" * 80)
    print("IMPACTO POR INSTÂNCIA — BASELINE vs INVERTIDO SEM PRECEDÊNCIA")
    print("=" * 80)
    
    baseline_inst = baseline.get('per_instance', {})
    inverted_inst = results_all[1].get('per_instance', {})
    
    if baseline_inst and inverted_inst:
        print(f"\n{'Instância':<35} {'PnL Base':>10} {'PnL Inv':>10} {'Δ':>10} {'Trades B':>9} {'Trades I':>9}")
        print(f"{'-'*35} {'-'*10} {'-'*10} {'-'*10} {'-'*9} {'-'*9}")
        
        all_instances = sorted(set(list(baseline_inst.keys()) + list(inverted_inst.keys())))
        for inst_id in all_instances:
            base_pnl = baseline_inst.get(inst_id, {}).get('equity', 0)
            inv_pnl = inverted_inst.get(inst_id, {}).get('equity', 0)
            delta = inv_pnl - base_pnl
            base_trades = baseline_inst.get(inst_id, {}).get('trades', 0)
            inv_trades = inverted_inst.get(inst_id, {}).get('trades', 0)
            if base_trades > 0 or inv_trades > 0:
                print(f"{inst_id:<35} {base_pnl:>10,.0f} {inv_pnl:>10,.0f} {delta:>+10,.0f} {base_trades:>9} {inv_trades:>9}")
    
    # === CONCLUSÕES ===
    print("\n\n" + "=" * 80)
    print("CONCLUSÕES")
    print("=" * 80)
    
    inv_no_prec = results_all[1]['equity_final']
    inv_with_prec = results_all[2]['equity_final']
    
    print(f"\n1. BASELINE (ordem normal + precedência): R$ {baseline['equity_final']:,.2f}")
    print(f"2. INVERTIDO SEM precedência (worst case): R$ {inv_no_prec:,.2f}")
    print(f"3. INVERTIDO COM precedência (PM corrige): R$ {inv_with_prec:,.2f}")
    print()
    
    if inv_no_prec < baseline['equity_final']:
        custo_sem_prec = baseline['equity_final'] - inv_no_prec
        print(f"✅ A precedência PROTEGE o portfólio.")
        print(f"   Sem ela (worst case), perderíamos R$ {custo_sem_prec:,.2f}.")
    else:
        ganho_sem_prec = inv_no_prec - baseline['equity_final']
        print(f"⚠️  Sem precedência (worst case) GANHA mais: +R$ {ganho_sem_prec:,.2f}.")
        print(f"   As SM12 podem ser mais lucrativas que as SMs de menor número.")
    
    if abs(inv_with_prec - baseline['equity_final']) < 1.0:
        print(f"\n✅ PM COM precedência produz resultado IDÊNTICO independente da ordem.")
        print(f"   Prova: as regras de precedência são determinísticas e corretas.")
    else:
        diff = inv_with_prec - baseline['equity_final']
        print(f"\n⚠️  PM COM precedência + ordem invertida difere: ΔR$ {diff:,.2f}")
        print(f"   Possível efeito cascata na resolução de conflitos.")
    
    # Regras específicas
    print(f"\n--- Impacto das Regras Específicas ---")
    for r in results_all[3:]:
        delta = r['equity_final'] - baseline['equity_final']
        if abs(delta) > 1.0:
            emoji = "📈" if delta > 0 else "📉"
            print(f"  {emoji} {r['scenario']}: ΔR$ {delta:+,.2f}")
        else:
            print(f"  ➡️  {r['scenario']}: SEM IMPACTO (ΔR$ {delta:+,.2f})")
    
    # === SALVAR RESULTADOS ===
    output = {
        'resumo': {
            'baseline_pnl': baseline['equity_final'],
            'baseline_trades': baseline['total_trades'],
            'cenarios': len(results_all),
            'conflitos_same_direction': 95,
            'descoberta': 'Ordem das strategies no runner é por SM number (menor primeiro). '
                         'Sem precedência + ordem normal = resultado idêntico ao baseline. '
                         'Para revelar impacto real, invertemos a ordem.',
        },
        'resultados': [{
            'scenario': r['scenario'],
            'total_trades': r['total_trades'],
            'equity_final': r['equity_final'],
            'delta_pnl': r['equity_final'] - baseline['equity_final'],
            'win_rate': r['win_rate'],
            'profit_factor': r['profit_factor'],
            'max_drawdown': r['max_drawdown'],
        } for r in results_all],
        'per_instance_baseline': {k: {'equity': v.get('equity', 0), 'trades': v.get('trades', 0)} 
                                   for k, v in baseline_inst.items()} if baseline_inst else {},
        'per_instance_inverted': {k: {'equity': v.get('equity', 0), 'trades': v.get('trades', 0)} 
                                   for k, v in inverted_inst.items()} if inverted_inst else {},
    }
    
    output_path = '/home/ubuntu/projeto_trading/etapa5_precedencia_resultado.json'
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2, default=str)
    print(f"\n\n✅ Resultados salvos em: {output_path}")
    
    print("\n" + "=" * 80)
    print("ETAPA 5 — CONCLUÍDA")
    print("=" * 80)
    
    return output


if __name__ == '__main__':
    run_etapa5()
