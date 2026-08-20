"""
Comparação detalhada mês a mês: Relatório Oficial vs Simulação Atual
=====================================================================
Identifica discrepâncias por instância e por mês.
"""

import json

# Dados OFICIAIS extraídos do PDF (relatório aprovado)
OFICIAL = {
    'SM1_1_CLASSICA_TREND_WIN': {
        'nome': 'SM1 — A Clássica', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 5, 'resultado': 832},
            'Ago/2024': {'trades': 7, 'resultado': -764},
            'Out/2024': {'trades': 4, 'resultado': 289},
            'Dez/2024': {'trades': 3, 'resultado': -174},
            'Fev/2025': {'trades': 8, 'resultado': 753},
            'Jul/2025': {'trades': 8, 'resultado': 547},
        },
        'total_trades': 35, 'total_resultado': 1483, 'max_dd': 1124,
    },
    'SM1_2_CLASSICA_TREND_WDO': {
        'nome': 'SM1 — A Clássica', 'ativo': 'WDO',
        'monthly': {
            'Mai/2024': {'trades': 1, 'resultado': -174},
            'Ago/2024': {'trades': 8, 'resultado': -906},
            'Out/2024': {'trades': 5, 'resultado': -208},
            'Dez/2024': {'trades': 6, 'resultado': 5106},
            'Fev/2025': {'trades': 5, 'resultado': 3627},
            'Jul/2025': {'trades': 4, 'resultado': -1301},
        },
        'total_trades': 29, 'total_resultado': 6145, 'max_dd': 2097,
    },
    'SM2_1_TDB_TREND_WIN': {
        'nome': 'SM2 — Trade da Bunda', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 1, 'resultado': 562},
            'Ago/2024': {'trades': 2, 'resultado': 1360},
            'Out/2024': {'trades': 3, 'resultado': 878},
            'Dez/2024': {'trades': 1, 'resultado': -695},
            'Fev/2025': {'trades': 3, 'resultado': -625},
            'Jul/2025': {'trades': 2, 'resultado': 276},
        },
        'total_trades': 12, 'total_resultado': 1756, 'max_dd': 2268,
    },
    'SM2_2_TDB_TREND_WDO': {
        'nome': 'SM2 — Trade da Bunda', 'ativo': 'WDO',
        'monthly': {
            'Mai/2024': {'trades': 2, 'resultado': -1848},
            'Ago/2024': {'trades': 1, 'resultado': -1124},
            'Out/2024': {'trades': 2, 'resultado': 319},
            'Dez/2024': {'trades': 3, 'resultado': 4395},
            'Fev/2025': {'trades': 1, 'resultado': 926},
            'Jul/2025': {'trades': 1, 'resultado': -874},
        },
        'total_trades': 10, 'total_resultado': 1793, 'max_dd': 5127,
    },
    'SM3_2_MOMENTUM_VOLTADINHA_WDO': {
        'nome': 'SM3 — Momentum', 'ativo': 'WDO',
        'monthly': {
            'Mai/2024': {'trades': 1, 'resultado': -1174},
            'Ago/2024': {'trades': 3, 'resultado': 1878},
            'Out/2024': {'trades': 1, 'resultado': 1276},
            'Dez/2024': {'trades': 2, 'resultado': -2198},
            'Fev/2025': {'trades': 1, 'resultado': 1876},
            'Jul/2025': {'trades': 5, 'resultado': 480},
        },
        'total_trades': 13, 'total_resultado': 2138, 'max_dd': 2298,
    },
    'SM5_1_SEGUNDA_BARRA_WIN': {
        'nome': 'SM5 — Segunda Barra', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 1, 'resultado': 555},
            'Ago/2024': {'trades': 4, 'resultado': 1063},
            'Out/2024': {'trades': 10, 'resultado': 2937},
            'Dez/2024': {'trades': 4, 'resultado': -1036},
            'Fev/2025': {'trades': 2, 'resultado': -578},
            'Jul/2025': {'trades': 4, 'resultado': -654},
        },
        'total_trades': 25, 'total_resultado': 2286, 'max_dd': 2673,
    },
    'SM5_2_SEGUNDA_BARRA_WDO': {
        'nome': 'SM5 — Segunda Barra', 'ativo': 'WDO',
        'monthly': {
            'Mai/2024': {'trades': 7, 'resultado': 788},
            'Ago/2024': {'trades': 8, 'resultado': 6174},
            'Out/2024': {'trades': 6, 'resultado': -115},
            'Dez/2024': {'trades': 5, 'resultado': -2968},
            'Fev/2025': {'trades': 1, 'resultado': -251},
            'Jul/2025': {'trades': 3, 'resultado': -2882},
        },
        'total_trades': 30, 'total_resultado': 746, 'max_dd': 7005,
    },
    'SM6_1_PULLBACK_TREND_WIN': {
        'nome': 'SM6 — Pullback Trend', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 6, 'resultado': 270},
            'Ago/2024': {'trades': 8, 'resultado': 190},
            'Out/2024': {'trades': 5, 'resultado': 1515},
            'Dez/2024': {'trades': 10, 'resultado': -530},
            'Fev/2025': {'trades': 9, 'resultado': 3305},
            'Jul/2025': {'trades': 9, 'resultado': -415},
        },
        'total_trades': 47, 'total_resultado': 4335, 'max_dd': 1780,
    },
    'SM7_1_MOMENTUM_BREAKOUT_WIN': {
        'nome': 'SM7 — Momentum Breakout', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 3, 'resultado': 35},
            'Ago/2024': {'trades': 2, 'resultado': -430},
            'Out/2024': {'trades': 4, 'resultado': -340},
            'Dez/2024': {'trades': 6, 'resultado': 1310},
            'Fev/2025': {'trades': 5, 'resultado': 335},
            'Jul/2025': {'trades': 9, 'resultado': 5},
        },
        'total_trades': 29, 'total_resultado': 915, 'max_dd': 960,
    },
    'SM8_1_RANGE_FADER_WDO': {
        'nome': 'SM8 — Range Fader', 'ativo': 'WDO',
        'monthly': {
            'Mai/2024': {'trades': 4, 'resultado': 154},
            'Ago/2024': {'trades': 12, 'resultado': 10626},
            'Out/2024': {'trades': 5, 'resultado': 859},
            'Dez/2024': {'trades': 6, 'resultado': 2936},
            'Fev/2025': {'trades': 11, 'resultado': -4626},
            'Jul/2025': {'trades': 7, 'resultado': 598},
        },
        'total_trades': 45, 'total_resultado': 10547, 'max_dd': 6380,
    },
    'SM9_1_BREAKOUT_MODE_WIN': {
        'nome': 'SM9 — Breakout Mode', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 3, 'resultado': -359},
            'Ago/2024': {'trades': 4, 'resultado': 1390},
            'Out/2024': {'trades': 8, 'resultado': 1560},
            'Dez/2024': {'trades': 6, 'resultado': -1966},
            'Fev/2025': {'trades': 7, 'resultado': 1705},
            'Jul/2025': {'trades': 11, 'resultado': 1116},
        },
        'total_trades': 39, 'total_resultado': 3446, 'max_dd': 1966,
    },
    'SM9_2_BREAKOUT_MODE_WDO': {
        'nome': 'SM9 — Breakout Mode', 'ativo': 'WDO',
        'monthly': {
            'Mai/2024': {'trades': 1, 'resultado': 776},
            'Ago/2024': {'trades': 9, 'resultado': -216},
            'Out/2024': {'trades': 8, 'resultado': 4058},
            'Dez/2024': {'trades': 14, 'resultado': 5462},
            'Fev/2025': {'trades': 11, 'resultado': 1436},
            'Jul/2025': {'trades': 7, 'resultado': -18},
        },
        'total_trades': 50, 'total_resultado': 11498, 'max_dd': 2716,
    },
    'SM10_1_MTR_WIN': {
        'nome': 'SM10 — MTR', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 6, 'resultado': 600},
            'Ago/2024': {'trades': 7, 'resultado': 1045},
            'Out/2024': {'trades': 12, 'resultado': 1970},
            'Dez/2024': {'trades': 7, 'resultado': -1205},
            'Fev/2025': {'trades': 7, 'resultado': 1975},
            'Jul/2025': {'trades': 9, 'resultado': 125},
        },
        'total_trades': 48, 'total_resultado': 4510, 'max_dd': 2855,
    },
    'SM11_1_WEDGE_WIN': {
        'nome': 'SM11 — Wedge', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 13, 'resultado': 825},
            'Ago/2024': {'trades': 15, 'resultado': -275},
            'Out/2024': {'trades': 13, 'resultado': 675},
            'Dez/2024': {'trades': 10, 'resultado': 1980},
            'Fev/2025': {'trades': 11, 'resultado': 4665},
            'Jul/2025': {'trades': 9, 'resultado': 735},
        },
        'total_trades': 71, 'total_resultado': 8605, 'max_dd': 2695,
    },
    'SM12_1_TFO_WIN': {
        'nome': 'SM12.1 — Trend From Open', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 4, 'resultado': 1000},
            'Ago/2024': {'trades': 6, 'resultado': -1030},
            'Out/2024': {'trades': 5, 'resultado': 1815},
            'Dez/2024': {'trades': 3, 'resultado': 1045},
            'Fev/2025': {'trades': 0, 'resultado': 0},
            'Jul/2025': {'trades': 3, 'resultado': -305},
        },
        'total_trades': 21, 'total_resultado': 2525, 'max_dd': 2465,
    },
    'SM12_1_TFO_WDO': {
        'nome': 'SM12.1 — Trend From Open', 'ativo': 'WDO',
        'monthly': {
            'Mai/2024': {'trades': 4, 'resultado': 1754},
            'Ago/2024': {'trades': 4, 'resultado': 4104},
            'Out/2024': {'trades': 2, 'resultado': -348},
            'Dez/2024': {'trades': 1, 'resultado': -2124},
            'Fev/2025': {'trades': 3, 'resultado': 2678},
            'Jul/2025': {'trades': 1, 'resultado': -574},
        },
        'total_trades': 15, 'total_resultado': 5490, 'max_dd': 2124,
    },
    'SM12_3_SC_WIN': {
        'nome': 'SM12.3 — Spike & Channel', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 2, 'resultado': -610},
            'Ago/2024': {'trades': 3, 'resultado': 935},
            'Out/2024': {'trades': 8, 'resultado': -350},
            'Dez/2024': {'trades': 2, 'resultado': 1450},
            'Fev/2025': {'trades': 3, 'resultado': 2485},
            'Jul/2025': {'trades': 4, 'resultado': 1570},
        },
        'total_trades': 22, 'total_resultado': 5480, 'max_dd': 1775,
    },
    'SM12_3_SC_WDO': {
        'nome': 'SM12.3 — Spike & Channel', 'ativo': 'WDO',
        'monthly': {
            'Mai/2024': {'trades': 2, 'resultado': -1098},
            'Ago/2024': {'trades': 1, 'resultado': 2676},
            'Out/2024': {'trades': 5, 'resultado': 1830},
            'Dez/2024': {'trades': 6, 'resultado': 6456},
            'Fev/2025': {'trades': 3, 'resultado': 228},
            'Jul/2025': {'trades': 1, 'resultado': 126},
        },
        'total_trades': 18, 'total_resultado': 10218, 'max_dd': 1798,
    },
    'SM12_6_RO_WIN': {
        'nome': 'SM12.6 — Retorno à Origem', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 31, 'resultado': 7065},
            'Ago/2024': {'trades': 24, 'resultado': 290},
            'Out/2024': {'trades': 23, 'resultado': 1465},
            'Dez/2024': {'trades': 26, 'resultado': -780},
            'Fev/2025': {'trades': 20, 'resultado': 340},
            'Jul/2025': {'trades': 22, 'resultado': 7610},
        },
        'total_trades': 146, 'total_resultado': 15990, 'max_dd': 4680,
    },
    'SM12_2_MC_WIN': {
        'nome': 'SM12.2 — Micro Canal', 'ativo': 'WIN',
        'monthly': {
            'Mai/2024': {'trades': 28, 'resultado': 3520},
            'Ago/2024': {'trades': 32, 'resultado': -500},
            'Out/2024': {'trades': 32, 'resultado': -2630},
            'Dez/2024': {'trades': 22, 'resultado': 6620},
            'Fev/2025': {'trades': 28, 'resultado': 3750},
            'Jul/2025': {'trades': 34, 'resultado': -1520},
        },
        'total_trades': 176, 'total_resultado': 9240, 'max_dd': 4215,
    },
    'SM12_4_DL_WDO': {
        'nome': 'SM12.4 — Dueling Lines', 'ativo': 'WDO',
        'monthly': {
            'Mai/2024': {'trades': 7, 'resultado': -3268},
            'Ago/2024': {'trades': 12, 'resultado': 62},
            'Out/2024': {'trades': 9, 'resultado': 1634},
            'Dez/2024': {'trades': 13, 'resultado': 5838},
            'Fev/2025': {'trades': 12, 'resultado': 762},
            'Jul/2025': {'trades': 14, 'resultado': 7764},
        },
        'total_trades': 67, 'total_resultado': 12792, 'max_dd': 4044,
    },
}

# Portfólio oficial mês a mês (da imagem do Fernando)
PORTFOLIO_OFICIAL = {
    'Mai/2024': {'trades': 139, 'resultado': 10387},
    'Ago/2024': {'trades': 172, 'resultado': 27764},
    'Out/2024': {'trades': 170, 'resultado': 19089},
    'Dez/2024': {'trades': 156, 'resultado': 31853},
    'Fev/2025': {'trades': 161, 'resultado': 26366},
    'Jul/2025': {'trades': 172, 'resultado': 10488},
}

def main():
    # Carregar dados atuais
    with open('/home/ubuntu/projeto_trading/sim_relatorio_resultado.json') as f:
        atual = json.load(f)
    totais_atual = atual.pop('_totals')
    
    meses = ['Mai/2024', 'Ago/2024', 'Out/2024', 'Dez/2024', 'Fev/2025', 'Jul/2025']
    
    output = []
    output.append("=" * 100)
    output.append("COMPARAÇÃO DETALHADA: RELATÓRIO OFICIAL vs SIMULAÇÃO ATUAL")
    output.append("=" * 100)
    output.append("")
    
    # 1. Comparação do Portfólio Combinado mês a mês
    output.append("=" * 100)
    output.append("PORTFÓLIO COMBINADO — MÊS A MÊS")
    output.append("=" * 100)
    output.append(f"{'Mês':<12} | {'Trades OF':>10} | {'Trades AT':>10} | {'Δ Trades':>8} | {'Result OF':>12} | {'Result AT':>12} | {'Δ Result':>12} | {'Δ %':>8}")
    output.append("-" * 100)
    
    total_delta_res = 0
    total_delta_trades = 0
    
    # Calcular portfólio atual mês a mês
    port_atual = {m: {'trades': 0, 'resultado': 0} for m in meses}
    for inst_id, d in atual.items():
        for m in meses:
            port_atual[m]['trades'] += d['monthly'][m]['trades']
            port_atual[m]['resultado'] += d['monthly'][m]['resultado']
    
    for m in meses:
        of_t = PORTFOLIO_OFICIAL[m]['trades']
        of_r = PORTFOLIO_OFICIAL[m]['resultado']
        at_t = port_atual[m]['trades']
        at_r = int(port_atual[m]['resultado'])
        dt = at_t - of_t
        dr = at_r - of_r
        pct = f"{(dr/of_r*100):.0f}%" if of_r != 0 else "N/A"
        total_delta_res += dr
        total_delta_trades += dt
        flag = " ⚠️" if abs(dr) > 3000 else ""
        output.append(f"{m:<12} | {of_t:>10} | {at_t:>10} | {dt:>+8} | R$ {of_r:>+10,} | R$ {at_r:>+10,} | R$ {dr:>+10,} | {pct:>8}{flag}")
    
    output.append("-" * 100)
    output.append(f"{'TOTAL':<12} | {948:>10} | {totais_atual['total_trades']:>10} | {total_delta_trades:>+8} | R$ {121938:>+10,} | R$ {int(totais_atual['total_resultado']):>+10,} | R$ {total_delta_res:>+10,} |")
    output.append("")
    
    # 2. Comparação por instância (totais)
    output.append("=" * 100)
    output.append("COMPARAÇÃO POR INSTÂNCIA — TOTAIS")
    output.append("=" * 100)
    output.append(f"{'Instância':<35} | {'Ativo':>4} | {'Trades OF':>9} | {'Trades AT':>9} | {'Result OF':>10} | {'Result AT':>10} | {'Δ Result':>10} | {'Flag':>6}")
    output.append("-" * 100)
    
    discrepancias = []
    
    for inst_id in OFICIAL:
        of = OFICIAL[inst_id]
        at = atual[inst_id]
        dr = int(at['total_resultado']) - of['total_resultado']
        dt = at['total_trades'] - of['total_trades']
        flag = ""
        if abs(dr) > 1500:
            flag = "⚠️ ALTO"
            discrepancias.append((inst_id, of, at, dr, dt))
        elif abs(dr) > 500:
            flag = "⚡ MED"
        
        output.append(f"{of['nome'] + ' ' + of['ativo']:<35} | {of['ativo']:>4} | {of['total_trades']:>9} | {at['total_trades']:>9} | R$ {of['total_resultado']:>+8,} | R$ {int(at['total_resultado']):>+8,} | R$ {dr:>+8,} | {flag}")
    
    output.append("")
    
    # 3. Detalhamento das instâncias com discrepâncias altas
    output.append("=" * 100)
    output.append("DETALHAMENTO DAS INSTÂNCIAS COM DISCREPÂNCIAS ALTAS (|Δ| > R$ 1.500)")
    output.append("=" * 100)
    output.append("")
    
    for inst_id, of, at, dr, dt in sorted(discrepancias, key=lambda x: abs(x[3]), reverse=True):
        output.append(f"--- {of['nome']} ({of['ativo']}) --- Δ Total = R$ {dr:+,} | Δ Trades = {dt:+}")
        output.append(f"  {'Mês':<12} | {'Trades OF':>9} | {'Trades AT':>9} | {'Result OF':>10} | {'Result AT':>10} | {'Δ Result':>10}")
        output.append(f"  {'-'*80}")
        
        for m in meses:
            of_m = of['monthly'][m]
            at_m = at['monthly'][m]
            dr_m = int(at_m['resultado']) - of_m['resultado']
            dt_m = at_m['trades'] - of_m['trades']
            flag_m = " <<<" if abs(dr_m) > 1000 else ""
            output.append(f"  {m:<12} | {of_m['trades']:>9} | {at_m['trades']:>9} | R$ {of_m['resultado']:>+8,} | R$ {int(at_m['resultado']):>+8,} | R$ {dr_m:>+8,}{flag_m}")
        
        output.append("")
    
    # 4. Resumo final
    output.append("=" * 100)
    output.append("RESUMO DAS DISCREPÂNCIAS")
    output.append("=" * 100)
    output.append(f"Total de instâncias com |Δ| > R$ 1.500: {len(discrepancias)}")
    output.append(f"Diferença total no portfólio: R$ {total_delta_res:+,}")
    output.append(f"Diferença total em trades: {total_delta_trades:+}")
    output.append("")
    output.append("Instâncias mais problemáticas (ordenadas por |Δ|):")
    for inst_id, of, at, dr, dt in sorted(discrepancias, key=lambda x: abs(x[3]), reverse=True):
        output.append(f"  {of['nome']:30s} {of['ativo']:4s} | Δ = R$ {dr:>+8,} | ΔTrades = {dt:>+3}")
    
    # Salvar
    result_text = '\n'.join(output)
    with open('/home/ubuntu/projeto_trading/COMPARACAO_OFICIAL_VS_ATUAL.txt', 'w') as f:
        f.write(result_text)
    
    print(result_text)


if __name__ == '__main__':
    main()
