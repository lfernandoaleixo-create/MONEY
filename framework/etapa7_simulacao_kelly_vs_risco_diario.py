"""
Etapa 7 — Simulação Comparativa: Kelly vs Risco Diário Fixo
=============================================================
Objetivo: Mostrar com dados REAIS das 21 instâncias o que aconteceria
se usássemos Kelly puro vs o modelo mental do Fernando (risco diário fixo).

Cenários:
1. BASELINE: Lote fixo 10 minis para todos (como está hoje)
2. KELLY PURO: f = (WR × payoff - (1-WR)) / payoff → lotes proporcionais
3. HALF-KELLY: Kelly / 2 (versão conservadora)
4. FERNANDO: Risco diário fixo (ex: R$ 1.500/dia) + retirada de lucros
5. HÍBRIDO: Lotes por edge + teto diário (melhor dos dois mundos)
"""

import sys
import json
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances
from core.models import Asset


def run_baseline():
    """Roda o backtest padrão e retorna trades por instância e por dia."""
    instances = create_cerebro_instances()
    strategies_win = [s for s in instances if s.asset == Asset.WIN]
    strategies_wdo = [s for s in instances if s.asset == Asset.WDO]
    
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
    runner = DualAssetRunner(runner_config)
    result = runner.run()
    
    # Coletar trades do resultado (lista global com instance_id em cada trade)
    all_trades = result['trades']
    per_instance = result['per_instance']
    
    # Agrupar trades por instance_id
    instance_trades = defaultdict(list)
    for t in all_trades:
        instance_trades[t.instance_id].append(t)
    
    return dict(instance_trades), instances, per_instance


def calc_kelly_fraction(trades):
    """Calcula a fração de Kelly para uma lista de trades."""
    if len(trades) < 10:
        return 0.0  # Amostra insuficiente
    
    wins = [t for t in trades if t.net_pnl > 0]
    losses = [t for t in trades if t.net_pnl <= 0]
    
    if not wins or not losses:
        return 0.0
    
    wr = len(wins) / len(trades)
    avg_win = sum(t.net_pnl for t in wins) / len(wins)
    avg_loss = abs(sum(t.net_pnl for t in losses) / len(losses))
    
    if avg_loss == 0:
        return 0.0
    
    payoff = avg_win / avg_loss  # B = payoff ratio
    
    # Kelly: f = (p*b - (1-p)) / b
    kelly = (wr * payoff - (1 - wr)) / payoff
    
    return max(0, kelly)  # Nunca negativo


def calc_edge_per_trade(trades):
    """Calcula o edge médio por trade (expectativa matemática)."""
    if not trades:
        return 0.0
    return sum(t.net_pnl for t in trades) / len(trades)


def simulate_scenarios(instance_trades, instances, per_instance):
    """Simula os 5 cenários de sizing."""
    
    print("=" * 70)
    print("  SIMULAÇÃO: KELLY vs RISCO DIÁRIO FIXO")
    print(f"  Data: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)
    
    # --- Dados por instância ---
    print(f"\n{'='*70}")
    print("  MÉTRICAS POR INSTÂNCIA (base para sizing)")
    print(f"{'='*70}")
    print(f"\n  {'Instância':<25} {'Trades':>6} {'WR':>6} {'PF':>6} {'Edge/Trade':>12} {'Kelly%':>8} {'Half-K%':>8}")
    print(f"  {'-'*75}")
    
    kelly_fractions = {}
    edges = {}
    
    for inst_id, trades in sorted(instance_trades.items()):
        if not trades:
            continue
        
        wins = [t for t in trades if t.net_pnl > 0]
        losses = [t for t in trades if t.net_pnl <= 0]
        wr = len(wins) / len(trades) * 100 if trades else 0
        total_pnl = sum(t.net_pnl for t in trades)
        total_loss = abs(sum(t.net_pnl for t in losses)) if losses else 1
        pf = sum(t.net_pnl for t in wins) / total_loss if total_loss > 0 else 0
        
        kelly = calc_kelly_fraction(trades)
        edge = calc_edge_per_trade(trades)
        
        kelly_fractions[inst_id] = kelly
        edges[inst_id] = edge
        
        print(f"  {inst_id:<25} {len(trades):>6} {wr:>5.1f}% {pf:>5.2f} {edge:>11,.2f} {kelly*100:>7.1f}% {kelly*50:>7.1f}%")
    
    # --- Cenário 1: Baseline (10 minis fixo) ---
    print(f"\n{'='*70}")
    print("  CENÁRIO 1: BASELINE (10 minis fixo para todos)")
    print(f"{'='*70}")
    
    total_pnl_baseline = 0
    total_trades = 0
    for inst_id, trades in instance_trades.items():
        pnl = sum(t.net_pnl for t in trades)
        total_pnl_baseline += pnl
        total_trades += len(trades)
    
    print(f"  PnL Total: R$ {total_pnl_baseline:,.2f}")
    print(f"  Trades: {total_trades}")
    print(f"  Lotes: 10 minis para todos (uniforme)")
    
    # --- Cenário 2: Kelly Puro ---
    print(f"\n{'='*70}")
    print("  CENÁRIO 2: KELLY PURO (lotes proporcionais à fração de Kelly)")
    print(f"{'='*70}")
    
    # Normalizar Kelly para que a soma = budget total de lotes
    # Se temos 21 instâncias × 10 minis = 210 minis de "budget"
    # Mas na prática só 1 WIN + 1 WDO operam por vez, então budget = 20 minis
    budget_total = 20  # 10 WIN + 10 WDO (máximo simultâneo)
    
    # Kelly diz: alocar f% do capital para cada instância
    # Problema: Kelly pode dar >100% (alavancagem!) ou <0 (não operar)
    total_kelly = sum(kelly_fractions.values())
    
    print(f"\n  Soma das frações Kelly: {total_kelly*100:.1f}%")
    print(f"  (Se >100%, Kelly sugere ALAVANCAGEM — perigoso!)")
    
    # Converter Kelly em lotes (proporcional, limitado a 5-20 minis)
    kelly_lotes = {}
    for inst_id, k in kelly_fractions.items():
        if total_kelly > 0:
            lotes = max(1, min(20, round(k / total_kelly * budget_total)))
        else:
            lotes = 5
        kelly_lotes[inst_id] = lotes
    
    # Simular PnL com Kelly (escalar trades proporcionalmente)
    total_pnl_kelly = 0
    for inst_id, trades in instance_trades.items():
        if not trades:
            continue
        lotes_kelly = kelly_lotes.get(inst_id, 10)
        fator = lotes_kelly / 10.0  # Escalar PnL proporcionalmente
        pnl = sum(t.net_pnl * fator for t in trades)
        total_pnl_kelly += pnl
    
    print(f"\n  PnL Total (Kelly puro): R$ {total_pnl_kelly:,.2f}")
    print(f"  Delta vs Baseline: R$ {total_pnl_kelly - total_pnl_baseline:+,.2f}")
    
    print(f"\n  Lotes por instância (Kelly):")
    for inst_id, lotes in sorted(kelly_lotes.items()):
        print(f"    {inst_id:<25} → {lotes} minis")
    
    # --- Cenário 3: Half-Kelly ---
    print(f"\n{'='*70}")
    print("  CENÁRIO 3: HALF-KELLY (Kelly / 2)")
    print(f"{'='*70}")
    
    half_kelly_lotes = {}
    for inst_id, k in kelly_fractions.items():
        half_k = k / 2
        if total_kelly > 0:
            lotes = max(1, min(15, round(half_k / (total_kelly/2) * budget_total)))
        else:
            lotes = 5
        half_kelly_lotes[inst_id] = lotes
    
    total_pnl_half_kelly = 0
    for inst_id, trades in instance_trades.items():
        if not trades:
            continue
        lotes_hk = half_kelly_lotes.get(inst_id, 10)
        fator = lotes_hk / 10.0
        pnl = sum(t.net_pnl * fator for t in trades)
        total_pnl_half_kelly += pnl
    
    print(f"  PnL Total (Half-Kelly): R$ {total_pnl_half_kelly:,.2f}")
    print(f"  Delta vs Baseline: R$ {total_pnl_half_kelly - total_pnl_baseline:+,.2f}")
    
    # --- Cenário 4: Modelo Fernando (Risco Diário Fixo) ---
    print(f"\n{'='*70}")
    print("  CENÁRIO 4: MODELO FERNANDO (Risco Diário Fixo)")
    print(f"{'='*70}")
    
    # Parâmetros do modelo Fernando:
    capital_inicial = 50000  # R$ 50k
    risco_diario_pct = 0.03  # 3% do capital = R$ 1.500/dia
    meta_retirada_diaria = 0.02  # Retira 2% do capital quando positivo
    
    print(f"  Capital inicial: R$ {capital_inicial:,.2f}")
    print(f"  Risco diário máximo: {risco_diario_pct*100:.0f}% = R$ {capital_inicial*risco_diario_pct:,.2f}")
    print(f"  Retirada diária (quando positivo): {meta_retirada_diaria*100:.0f}%")
    
    # Agrupar trades por dia
    trades_por_dia = defaultdict(list)
    for inst_id, trades in instance_trades.items():
        for t in trades:
            if t.entry_time:
                dia = t.entry_time.date()
                trades_por_dia[dia].append(t)
    
    # Simular dia a dia
    capital = capital_inicial
    poupanca = 0
    dias_positivos = 0
    dias_negativos = 0
    max_dd_dia = 0
    dias_cortados = 0  # Dias onde bateu o loss limit
    
    for dia in sorted(trades_por_dia.keys()):
        risco_max_dia = capital * risco_diario_pct
        pnl_dia = 0
        cortou = False
        
        for t in trades_por_dia[dia]:
            if cortou:
                break  # Parou de operar
            pnl_dia += t.net_pnl
            if pnl_dia <= -risco_max_dia:
                cortou = True
                dias_cortados += 1
        
        if pnl_dia > 0:
            # Retira parte do lucro para poupança
            retirada = min(pnl_dia * 0.5, capital * meta_retirada_diaria)
            poupanca += retirada
            capital += (pnl_dia - retirada)
            dias_positivos += 1
        else:
            capital += pnl_dia
            dias_negativos += 1
            max_dd_dia = min(max_dd_dia, pnl_dia)
    
    print(f"\n  Resultado após 6 meses:")
    print(f"    Capital final: R$ {capital:,.2f}")
    print(f"    Poupança acumulada: R$ {poupanca:,.2f}")
    print(f"    Total (capital + poupança): R$ {capital + poupanca:,.2f}")
    print(f"    Lucro total: R$ {capital + poupanca - capital_inicial:,.2f}")
    print(f"    Dias positivos: {dias_positivos}")
    print(f"    Dias negativos: {dias_negativos}")
    print(f"    Dias cortados (loss limit): {dias_cortados}")
    print(f"    Pior dia: R$ {max_dd_dia:,.2f}")
    
    # --- Cenário 5: Híbrido (Edge + Teto Diário) ---
    print(f"\n{'='*70}")
    print("  CENÁRIO 5: HÍBRIDO (Lotes por Edge + Teto Diário)")
    print(f"{'='*70}")
    
    # Alocar lotes por edge (instâncias melhores = mais lotes)
    # Mas com teto diário de perda
    max_edge = max(edges.values()) if edges else 1
    min_edge = min(e for e in edges.values() if e > 0) if any(e > 0 for e in edges.values()) else 1
    
    edge_lotes = {}
    for inst_id, edge in edges.items():
        if edge <= 0:
            lotes = 5  # Mínimo para instâncias com edge negativo/zero
        else:
            # Escalar de 5 a 15 minis baseado no edge relativo
            ratio = (edge - min_edge) / (max_edge - min_edge) if max_edge > min_edge else 0.5
            lotes = round(5 + ratio * 10)  # 5 a 15 minis
        edge_lotes[inst_id] = lotes
    
    print(f"\n  Lotes por instância (Edge-based):")
    for inst_id, lotes in sorted(edge_lotes.items()):
        edge_val = edges.get(inst_id, 0)
        print(f"    {inst_id:<25} → {lotes:>2} minis (edge: R$ {edge_val:,.2f}/trade)")
    
    # Simular com lotes por edge + teto diário
    capital_h = capital_inicial
    poupanca_h = 0
    risco_max_h = capital_inicial * risco_diario_pct
    dias_cortados_h = 0
    
    for dia in sorted(trades_por_dia.keys()):
        risco_max_h = capital_h * risco_diario_pct
        pnl_dia = 0
        cortou = False
        
        for t in trades_por_dia[dia]:
            if cortou:
                break
            inst_id = t.instance_id if hasattr(t, 'instance_id') else None
            fator = edge_lotes.get(inst_id, 10) / 10.0 if inst_id else 1.0
            pnl_dia += t.net_pnl * fator
            if pnl_dia <= -risco_max_h:
                cortou = True
                dias_cortados_h += 1
        
        if pnl_dia > 0:
            retirada = min(pnl_dia * 0.5, capital_h * meta_retirada_diaria)
            poupanca_h += retirada
            capital_h += (pnl_dia - retirada)
        else:
            capital_h += pnl_dia
    
    total_hibrido = capital_h + poupanca_h
    print(f"\n  Resultado Híbrido após 6 meses:")
    print(f"    Capital final: R$ {capital_h:,.2f}")
    print(f"    Poupança acumulada: R$ {poupanca_h:,.2f}")
    print(f"    Total: R$ {total_hibrido:,.2f}")
    print(f"    Lucro total: R$ {total_hibrido - capital_inicial:,.2f}")
    print(f"    Dias cortados: {dias_cortados_h}")
    
    # --- RESUMO COMPARATIVO ---
    print(f"\n{'='*70}")
    print("  RESUMO COMPARATIVO FINAL")
    print(f"{'='*70}")
    print(f"\n  {'Cenário':<30} {'PnL Total':>12} {'vs Baseline':>12}")
    print(f"  {'-'*55}")
    print(f"  {'1. Baseline (10 fixo)':<30} {'R$ '+f'{total_pnl_baseline:,.0f}':>12} {'—':>12}")
    print(f"  {'2. Kelly Puro':<30} {'R$ '+f'{total_pnl_kelly:,.0f}':>12} {'R$ '+f'{total_pnl_kelly-total_pnl_baseline:+,.0f}':>12}")
    print(f"  {'3. Half-Kelly':<30} {'R$ '+f'{total_pnl_half_kelly:,.0f}':>12} {'R$ '+f'{total_pnl_half_kelly-total_pnl_baseline:+,.0f}':>12}")
    lucro_fernando = capital + poupanca - capital_inicial
    print(f"  {'4. Fernando (Risco Diário)':<30} {'R$ '+f'{lucro_fernando:,.0f}':>12} {'R$ '+f'{lucro_fernando-total_pnl_baseline:+,.0f}':>12}")
    lucro_hibrido = total_hibrido - capital_inicial
    print(f"  {'5. Híbrido (Edge + Teto)':<30} {'R$ '+f'{lucro_hibrido:,.0f}':>12} {'R$ '+f'{lucro_hibrido-total_pnl_baseline:+,.0f}':>12}")
    
    # Salvar resultados
    output = {
        'timestamp': datetime.now().isoformat(),
        'cenarios': {
            'baseline': {'pnl': round(total_pnl_baseline, 2), 'trades': total_trades},
            'kelly_puro': {'pnl': round(total_pnl_kelly, 2)},
            'half_kelly': {'pnl': round(total_pnl_half_kelly, 2)},
            'fernando_risco_diario': {
                'pnl': round(lucro_fernando, 2),
                'capital_final': round(capital, 2),
                'poupanca': round(poupanca, 2),
                'dias_cortados': dias_cortados,
            },
            'hibrido': {
                'pnl': round(lucro_hibrido, 2),
                'capital_final': round(capital_h, 2),
                'poupanca': round(poupanca_h, 2),
                'dias_cortados': dias_cortados_h,
            },
        },
        'kelly_fractions': {k: round(v, 4) for k, v in kelly_fractions.items()},
        'edge_lotes': edge_lotes,
    }
    
    with open('/home/ubuntu/projeto_trading/framework/output_etapa7_simulacao.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\n  Resultados salvos em output_etapa7_simulacao.json")


def main():
    print("  Rodando backtest baseline para coletar trades...")
    instance_trades, instances, per_instance = run_baseline()
    simulate_scenarios(instance_trades, instances, per_instance)


if __name__ == '__main__':
    main()
