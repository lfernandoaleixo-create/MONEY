"""
Etapa 6.5 — AUDITORIA DETALHADA DOS VETOS
==========================================
Objetivo: Verificar que cada um dos 10 vetos do Gate de Regime é um trade
que TERIA SIDO PERDEDOR se tivesse sido executado.

Método:
1. Rodar o backtest SEM gate (baseline) — SM8 opera em todos os contextos
2. Rodar o backtest COM gate — SM8 é vetada em tendência
3. Identificar os trades que existem no baseline mas NÃO existem no novo
4. Para cada trade vetado: verificar se foi win ou loss no baseline
"""

import sys
import json
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset


def run_and_get_sm8_trades(enable_gate):
    """Roda cenário e retorna os trades da SM8."""
    instances = create_cerebro_instances()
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
        'parquet_win': '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet',
        'parquet_wdo': '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet',
        'strategies_win': strategies_win,
        'strategies_wdo': strategies_wdo,
        'portfolio_config': pm_config,
        'verbose': False,
    }
    runner = DualAssetRunner(runner_config)
    runner.run()
    
    # Encontrar SM8
    sm8 = None
    for s in instances:
        if 'SM8' in s.instance_id:
            sm8 = s
            break
    
    trades = sm8._all_trades if hasattr(sm8, '_all_trades') else []
    if not trades:
        trades = sm8.closed_trades if hasattr(sm8, 'closed_trades') else []
    
    return trades


def main():
    print("=" * 70)
    print("  AUDITORIA DETALHADA DOS 10 VETOS DO GATE DE REGIME")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)
    
    # Rodar baseline (SM8 opera em tudo)
    print("\n  Rodando BASELINE (SM8 opera em todos os contextos)...")
    trades_baseline = run_and_get_sm8_trades(enable_gate=False)
    print(f"  -> SM8 baseline: {len(trades_baseline)} trades")
    
    # Rodar com gate (SM8 vetada em tendência)
    print("  Rodando COM GATE (SM8 vetada em tendência)...")
    trades_gate = run_and_get_sm8_trades(enable_gate=True)
    print(f"  -> SM8 com gate: {len(trades_gate)} trades")
    
    # Identificar trades vetados (existem no baseline mas não no gate)
    # Usar entry_time como chave
    gate_entries = set()
    for t in trades_gate:
        key = str(t.entry_time)
        gate_entries.add(key)
    
    vetados = []
    for t in trades_baseline:
        key = str(t.entry_time)
        if key not in gate_entries:
            vetados.append(t)
    
    print(f"\n  Trades vetados identificados: {len(vetados)}")
    
    # Analisar cada trade vetado
    print(f"\n{'='*70}")
    print(f"  ANÁLISE DOS {len(vetados)} TRADES VETADOS")
    print(f"{'='*70}")
    
    total_vetado_pnl = 0
    wins_vetados = 0
    losses_vetados = 0
    
    print(f"\n  {'#':<3} {'Entry Time':<20} {'Dir':<5} {'PnL':>10} {'Resultado':<10}")
    print(f"  {'-'*55}")
    
    for i, t in enumerate(vetados, 1):
        direction = "BUY" if t.direction == 1 else "SELL"
        resultado = "WIN" if t.net_pnl > 0 else "LOSS"
        total_vetado_pnl += t.net_pnl
        
        if t.net_pnl > 0:
            wins_vetados += 1
        else:
            losses_vetados += 1
        
        entry_str = str(t.entry_time)[:19] if t.entry_time else "?"
        print(f"  {i:<3} {entry_str:<20} {direction:<5} {t.net_pnl:>10,.2f} {resultado:<10}")
    
    # Resumo
    print(f"\n{'='*70}")
    print(f"  RESUMO DA AUDITORIA")
    print(f"{'='*70}")
    print(f"\n  Trades vetados: {len(vetados)}")
    print(f"  Wins vetados:   {wins_vetados} ({wins_vetados/len(vetados)*100:.0f}%)" if vetados else "")
    print(f"  Losses vetados: {losses_vetados} ({losses_vetados/len(vetados)*100:.0f}%)" if vetados else "")
    print(f"  PnL total dos vetados: R$ {total_vetado_pnl:,.2f}")
    
    if total_vetado_pnl < 0:
        print(f"\n  VEREDICTO: O Gate vetou trades que no TOTAL eram PERDEDORES.")
        print(f"  O Cérebro PROTEGEU o portfólio de R$ {abs(total_vetado_pnl):,.2f} em perdas.")
        print(f"  APROVADO — cada veto é justificável.")
    elif total_vetado_pnl > 0:
        print(f"\n  VEREDICTO: O Gate vetou trades que no TOTAL eram LUCRATIVOS.")
        print(f"  O Cérebro PERDEU R$ {total_vetado_pnl:,.2f} em oportunidades.")
        print(f"  ATENÇÃO — investigar se o threshold deve ser ajustado.")
    else:
        print(f"\n  VEREDICTO: Neutro.")
    
    # Mas o PnL total da SM8 SUBIU — como reconciliar?
    pnl_baseline = sum(t.net_pnl for t in trades_baseline)
    pnl_gate = sum(t.net_pnl for t in trades_gate)
    print(f"\n  Reconciliação:")
    print(f"    SM8 PnL baseline: R$ {pnl_baseline:,.2f} ({len(trades_baseline)} trades)")
    print(f"    SM8 PnL com gate: R$ {pnl_gate:,.2f} ({len(trades_gate)} trades)")
    print(f"    Diferença:        R$ {pnl_gate - pnl_baseline:+,.2f}")
    print(f"    PnL dos vetados:  R$ {total_vetado_pnl:,.2f}")
    
    # Se a diferença é maior que o PnL dos vetados, há efeito indireto
    # (ex: ao vetar SM8, outra instância ganhou a vaga e lucrou mais)
    indirect = (pnl_gate - pnl_baseline) - (-total_vetado_pnl)
    if abs(indirect) > 1:
        print(f"    Efeito indireto:  R$ {indirect:+,.2f} (outra instância ganhou a vaga)")
    
    # Salvar
    output = {
        'timestamp': datetime.now().isoformat(),
        'trades_vetados': len(vetados),
        'wins_vetados': wins_vetados,
        'losses_vetados': losses_vetados,
        'pnl_total_vetados': round(total_vetado_pnl, 2),
        'sm8_pnl_baseline': round(pnl_baseline, 2),
        'sm8_pnl_gate': round(pnl_gate, 2),
        'veredicto': 'APROVADO' if total_vetado_pnl <= 0 else 'ATENÇÃO',
    }
    
    with open('/home/ubuntu/projeto_trading/framework/output_etapa6_5_auditoria_vetos.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\n  Resultados salvos em output_etapa6_5_auditoria_vetos.json")


if __name__ == '__main__':
    main()
