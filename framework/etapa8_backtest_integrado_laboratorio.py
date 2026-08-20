"""
Etapa 8 — Backtest Integrado no Laboratório (6 meses)
======================================================
Roda o Cérebro completo (PM + Gate de Regime, 21 instâncias, 10 minis fixo)
nos 6 meses representativos.

Critérios de Aceite:
  - PF Global >= 1.30
  - 5/6 meses positivos

Entregável: RESULTADO_LABORATORIO.json
"""

import sys
import json
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset


def main():
    print("=" * 70)
    print("  ETAPA 8 — BACKTEST INTEGRADO NO LABORATÓRIO")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("  Configuração: PM + Gate de Regime, 21 instâncias, 10 minis fixo")
    print("=" * 70)
    
    # --- Setup ---
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
    print(f"\n  Instâncias WIN: {len(strategies_win)}")
    print(f"  Instâncias WDO: {len(strategies_wdo)}")
    print(f"  Total: {len(instances)}")
    
    pm_config = {
        'max_positions_win': 1,
        'max_positions_wdo': 1,
        'max_total_positions': 2,
        'enable_correlation_reduction': True,
        'enable_precedence_rules': True,
        'enable_regime_gate': True,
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
    
    # --- Execução ---
    print(f"\n  Rodando backtest...")
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    
    # --- Métricas Globais ---
    print(f"\n{'='*70}")
    print("  MÉTRICAS GLOBAIS DO PORTFÓLIO")
    print(f"{'='*70}")
    
    total_trades = result['total_trades']
    total_wins = result['total_wins']
    total_losses = result['total_losses']
    equity_final = result['equity_final']
    max_drawdown = result['max_drawdown']
    gross_profit = result['gross_profit']
    gross_loss = result['gross_loss']
    win_rate = result['win_rate']
    profit_factor = result['profit_factor']
    avg_trade = result['avg_trade']
    max_consec_losses = result['max_consecutive_losses']
    
    print(f"\n  Total de Trades:          {total_trades}")
    print(f"  Wins:                     {total_wins}")
    print(f"  Losses:                   {total_losses}")
    print(f"  Win Rate:                 {win_rate*100:.1f}%")
    print(f"  Profit Factor:            {profit_factor:.2f}")
    print(f"  PnL Total (Equity):       R$ {equity_final:,.2f}")
    print(f"  Lucro Bruto:              R$ {gross_profit:,.2f}")
    print(f"  Perda Bruta:              R$ {abs(gross_loss):,.2f}")
    print(f"  Média por Trade:          R$ {avg_trade:,.2f}")
    print(f"  Max Drawdown:             R$ {max_drawdown:,.2f}")
    print(f"  Max Perdas Consecutivas:  {max_consec_losses}")
    
    # --- Métricas por Ativo ---
    print(f"\n{'='*70}")
    print("  MÉTRICAS POR ATIVO")
    print(f"{'='*70}")
    
    win_m = result.get('win_metrics', {})
    wdo_m = result.get('wdo_metrics', {})
    
    print(f"\n  {'Ativo':<8} {'Trades':>7} {'WR':>7} {'PF':>7} {'PnL':>12} {'Max DD':>10}")
    print(f"  {'-'*52}")
    if win_m:
        w_pnl = f"R$ {win_m.get('equity',0):,.0f}"
        w_dd = f"R$ {win_m.get('max_dd',0):,.0f}"
        print(f"  {'WIN':<8} {win_m.get('trades',0):>7} {win_m.get('win_rate',0)*100:>6.1f}% {win_m.get('pf',0):>6.2f} {w_pnl:>12} {w_dd:>10}")
    if wdo_m:
        d_pnl = f"R$ {wdo_m.get('equity',0):,.0f}"
        d_dd = f"R$ {wdo_m.get('max_dd',0):,.0f}"
        print(f"  {'WDO':<8} {wdo_m.get('trades',0):>7} {wdo_m.get('win_rate',0)*100:>6.1f}% {wdo_m.get('pf',0):>6.2f} {d_pnl:>12} {d_dd:>10}")
    
    # --- Métricas por Instância ---
    print(f"\n{'='*70}")
    print("  MÉTRICAS POR INSTÂNCIA")
    print(f"{'='*70}")
    
    per_instance = result['per_instance']
    print(f"\n  {'Instância':<32} {'Trades':>6} {'WR':>6} {'PF':>6} {'PnL':>10}")
    print(f"  {'-'*62}")
    
    for inst_id in sorted(per_instance.keys()):
        pi = per_instance[inst_id]
        wr = pi.get('win_rate', 0) * 100
        pf = pi.get('pf', 0)
        pnl = pi.get('equity', 0)
        trades = pi.get('trades', 0)
        print(f"  {inst_id:<32} {trades:>6} {wr:>5.1f}% {pf:>5.2f} {'R$ '+f'{pnl:,.0f}':>10}")
    
    # --- Análise Mensal ---
    print(f"\n{'='*70}")
    print("  ANÁLISE MENSAL (Critério: 5/6 meses positivos)")
    print(f"{'='*70}")
    
    # Agrupar trades por mês
    all_trades = result['trades']
    monthly_pnl = defaultdict(float)
    monthly_trades = defaultdict(int)
    
    for t in all_trades:
        if t.entry_time:
            month_key = t.entry_time.strftime('%Y-%m')
            monthly_pnl[month_key] += t.net_pnl
            monthly_trades[month_key] += 1
    
    print(f"\n  {'Mês':<10} {'Trades':>7} {'PnL':>12} {'Status':>10}")
    print(f"  {'-'*42}")
    
    meses_positivos = 0
    meses_negativos = 0
    
    for month in sorted(monthly_pnl.keys()):
        pnl = monthly_pnl[month]
        trades = monthly_trades[month]
        status = "POSITIVO" if pnl > 0 else "NEGATIVO"
        if pnl > 0:
            meses_positivos += 1
        else:
            meses_negativos += 1
        print(f"  {month:<10} {trades:>7} {'R$ '+f'{pnl:,.2f}':>12} {status:>10}")
    
    total_meses = meses_positivos + meses_negativos
    print(f"\n  Meses Positivos: {meses_positivos}/{total_meses}")
    print(f"  Meses Negativos: {meses_negativos}/{total_meses}")
    
    # --- Análise Diária ---
    print(f"\n{'='*70}")
    print("  ANÁLISE DIÁRIA")
    print(f"{'='*70}")
    
    daily_pnl = defaultdict(float)
    for t in all_trades:
        if t.entry_time:
            day_key = t.entry_time.strftime('%Y-%m-%d')
            daily_pnl[day_key] += t.net_pnl
    
    dias_positivos = sum(1 for v in daily_pnl.values() if v > 0)
    dias_negativos = sum(1 for v in daily_pnl.values() if v <= 0)
    total_dias = len(daily_pnl)
    melhor_dia = max(daily_pnl.values()) if daily_pnl else 0
    pior_dia = min(daily_pnl.values()) if daily_pnl else 0
    media_dia = sum(daily_pnl.values()) / total_dias if total_dias > 0 else 0
    
    print(f"\n  Total de dias operados: {total_dias}")
    print(f"  Dias positivos: {dias_positivos} ({dias_positivos/total_dias*100:.0f}%)")
    print(f"  Dias negativos: {dias_negativos} ({dias_negativos/total_dias*100:.0f}%)")
    print(f"  Melhor dia: R$ {melhor_dia:,.2f}")
    print(f"  Pior dia: R$ {pior_dia:,.2f}")
    print(f"  Média diária: R$ {media_dia:,.2f}")
    
    # --- Equity Curve (dados para gráfico) ---
    equity_curve = result.get('equity_curve', [])
    
    # --- VALIDAÇÃO DOS CRITÉRIOS DE ACEITE ---
    print(f"\n{'='*70}")
    print("  VALIDAÇÃO DOS CRITÉRIOS DE ACEITE")
    print(f"{'='*70}")
    
    criterio_pf = profit_factor >= 1.30
    criterio_meses = meses_positivos >= 5
    
    print(f"\n  Critério 1: PF Global >= 1.30")
    print(f"    Resultado: PF = {profit_factor:.2f}")
    print(f"    Status: {'APROVADO' if criterio_pf else 'REPROVADO'}")
    
    print(f"\n  Critério 2: 5/6 meses positivos")
    print(f"    Resultado: {meses_positivos}/{total_meses} meses positivos")
    print(f"    Status: {'APROVADO' if criterio_meses else 'REPROVADO'}")
    
    aprovado = criterio_pf and criterio_meses
    print(f"\n  {'='*40}")
    print(f"  VEREDICTO FINAL: {'APROVADO' if aprovado else 'REPROVADO'}")
    print(f"  {'='*40}")
    
    # --- Salvar resultado ---
    output = {
        'timestamp': datetime.now().isoformat(),
        'config': {
            'instances': len(instances),
            'instances_win': len(strategies_win),
            'instances_wdo': len(strategies_wdo),
            'lote_fixo': 10,
            'pm_config': pm_config,
        },
        'metricas_globais': {
            'total_trades': total_trades,
            'total_wins': total_wins,
            'total_losses': total_losses,
            'win_rate': round(win_rate, 4),
            'profit_factor': round(profit_factor, 4),
            'equity_final': round(equity_final, 2),
            'gross_profit': round(gross_profit, 2),
            'gross_loss': round(gross_loss, 2),
            'avg_trade': round(avg_trade, 2),
            'max_drawdown': round(max_drawdown, 2),
            'max_consecutive_losses': max_consec_losses,
        },
        'metricas_por_ativo': {
            'win': win_m,
            'wdo': wdo_m,
        },
        'metricas_por_instancia': per_instance,
        'analise_mensal': {
            'meses': {k: {'pnl': round(v, 2), 'trades': monthly_trades[k]} for k, v in sorted(monthly_pnl.items())},
            'meses_positivos': meses_positivos,
            'meses_negativos': meses_negativos,
            'total_meses': total_meses,
        },
        'analise_diaria': {
            'total_dias': total_dias,
            'dias_positivos': dias_positivos,
            'dias_negativos': dias_negativos,
            'melhor_dia': round(melhor_dia, 2),
            'pior_dia': round(pior_dia, 2),
            'media_dia': round(media_dia, 2),
        },
        'criterios_aceite': {
            'pf_global_minimo': 1.30,
            'pf_global_obtido': round(profit_factor, 4),
            'pf_aprovado': criterio_pf,
            'meses_positivos_minimo': 5,
            'meses_positivos_obtido': meses_positivos,
            'meses_aprovado': criterio_meses,
            'veredicto': 'APROVADO' if aprovado else 'REPROVADO',
        },
        'equity_curve_daily': {k: round(v, 2) for k, v in sorted(daily_pnl.items())},
    }
    
    output_path = '/home/ubuntu/projeto_trading/framework/RESULTADO_LABORATORIO.json'
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\n  Resultado salvo em: {output_path}")
    print(f"\n  Tempo de execução: {result.get('time_elapsed_s', 0):.1f}s")


if __name__ == '__main__':
    main()
