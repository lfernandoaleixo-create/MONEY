"""
Simulação Completa para Relatório Atualizado — 21 Instâncias
=============================================================
Extrai dados mês a mês de todas as 21 instâncias com 10 minis
(exceto SM5 WDO: 8 minis) para gerar o relatório atualizado.

Modo de execução:
- SM1-SM11: contínuo (6 meses inteiros), depois split por mês via entry_time
- SM12: mês a mês com reset (idêntico ao relatório oficial)

Output: JSON com todos os dados necessários para o relatório.

Autores: Manos e Fernando
"""

import sys
import json
from datetime import datetime, date
from copy import deepcopy

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset, Trade
from engines.backtest_runner import BacktestRunner
from engines.data_engine import DataEngine
from engines.dual_asset_runner import DualAssetRunner
from strategies.cerebro_factory import create_cerebro_instances, get_sm12_configs

# Caminhos dos dados
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'

# Meses do relatório
MESES = [
    ('Mai/2024', '2024-05-01', '2024-05-31'),
    ('Ago/2024', '2024-08-01', '2024-08-31'),
    ('Out/2024', '2024-10-01', '2024-10-31'),
    ('Dez/2024', '2024-12-01', '2024-12-31'),
    ('Fev/2025', '2025-02-01', '2025-02-28'),
    ('Jul/2025', '2025-07-01', '2025-07-31'),
]

# Mapeamento de instance_id para nome curto e ativo
INSTANCE_MAP = {
    'SM1_1_CLASSICA_TREND_WIN': {'nome': 'SM1 — A Clássica', 'ativo': 'WIN', 'lotes': 10},
    'SM1_2_CLASSICA_TREND_WDO': {'nome': 'SM1 — A Clássica', 'ativo': 'WDO', 'lotes': 10},
    'SM2_1_TDB_TREND_WIN': {'nome': 'SM2 — Trade da Bunda', 'ativo': 'WIN', 'lotes': 10},
    'SM2_2_TDB_TREND_WDO': {'nome': 'SM2 — Trade da Bunda', 'ativo': 'WDO', 'lotes': 10},
    'SM3_2_MOMENTUM_VOLTADINHA_WDO': {'nome': 'SM3 — Momentum', 'ativo': 'WDO', 'lotes': 10},
    'SM5_1_SEGUNDA_BARRA_WIN': {'nome': 'SM5 — Segunda Barra', 'ativo': 'WIN', 'lotes': 10},
    'SM5_2_SEGUNDA_BARRA_WDO': {'nome': 'SM5 — Segunda Barra', 'ativo': 'WDO', 'lotes': 8},
    'SM6_1_PULLBACK_TREND_WIN': {'nome': 'SM6 — Pullback Trend', 'ativo': 'WIN', 'lotes': 10},
    'SM7_1_MOMENTUM_BREAKOUT_WIN': {'nome': 'SM7 — Momentum Breakout', 'ativo': 'WIN', 'lotes': 10},
    'SM8_1_RANGE_FADER_WDO': {'nome': 'SM8 — Range Fader', 'ativo': 'WDO', 'lotes': 10},
    'SM9_1_BREAKOUT_MODE_WIN': {'nome': 'SM9 — Breakout Mode', 'ativo': 'WIN', 'lotes': 10},
    'SM9_2_BREAKOUT_MODE_WDO': {'nome': 'SM9 — Breakout Mode', 'ativo': 'WDO', 'lotes': 10},
    'SM10_1_MTR_WIN': {'nome': 'SM10 — MTR', 'ativo': 'WIN', 'lotes': 10},
    'SM11_1_WEDGE_WIN': {'nome': 'SM11 — Wedge', 'ativo': 'WIN', 'lotes': 10},
    'SM12_1_TFO_WIN': {'nome': 'SM12.1 — Trend From Open', 'ativo': 'WIN', 'lotes': 10},
    'SM12_1_TFO_WDO': {'nome': 'SM12.1 — Trend From Open', 'ativo': 'WDO', 'lotes': 10},
    'SM12_3_SC_WIN': {'nome': 'SM12.3 — Spike & Channel', 'ativo': 'WIN', 'lotes': 10},
    'SM12_3_SC_WDO': {'nome': 'SM12.3 — Spike & Channel', 'ativo': 'WDO', 'lotes': 10},
    'SM12_6_RO_WIN': {'nome': 'SM12.6 — Retorno à Origem', 'ativo': 'WIN', 'lotes': 10},
    'SM12_2_MC_WIN': {'nome': 'SM12.2 — Micro Canal', 'ativo': 'WIN', 'lotes': 10},
    'SM12_4_DL_WDO': {'nome': 'SM12.4 — Dueling Lines', 'ativo': 'WDO', 'lotes': 10},
}

# Ordem das instâncias no relatório (idêntica ao oficial)
ORDEM_RELATORIO = [
    'SM1_1_CLASSICA_TREND_WIN',
    'SM1_2_CLASSICA_TREND_WDO',
    'SM2_1_TDB_TREND_WIN',
    'SM2_2_TDB_TREND_WDO',
    'SM3_2_MOMENTUM_VOLTADINHA_WDO',
    'SM5_1_SEGUNDA_BARRA_WIN',
    'SM5_2_SEGUNDA_BARRA_WDO',
    'SM6_1_PULLBACK_TREND_WIN',
    'SM7_1_MOMENTUM_BREAKOUT_WIN',
    'SM8_1_RANGE_FADER_WDO',
    'SM9_1_BREAKOUT_MODE_WIN',
    'SM9_2_BREAKOUT_MODE_WDO',
    'SM10_1_MTR_WIN',
    'SM11_1_WEDGE_WIN',
    'SM12_1_TFO_WIN',
    'SM12_1_TFO_WDO',
    'SM12_3_SC_WIN',
    'SM12_3_SC_WDO',
    'SM12_6_RO_WIN',
    'SM12_2_MC_WIN',
    'SM12_4_DL_WDO',
]


def get_month_key(entry_time) -> str:
    """Converte entry_time para chave de mês do relatório."""
    if isinstance(entry_time, str):
        dt = datetime.fromisoformat(entry_time)
    elif isinstance(entry_time, datetime):
        dt = entry_time
    else:
        dt = entry_time
    
    month_map = {
        (2024, 5): 'Mai/2024',
        (2024, 8): 'Ago/2024',
        (2024, 10): 'Out/2024',
        (2024, 12): 'Dez/2024',
        (2025, 2): 'Fev/2025',
        (2025, 7): 'Jul/2025',
    }
    return month_map.get((dt.year, dt.month), None)


def calc_max_dd(pnl_list):
    """Calcula max drawdown a partir de lista de PnL por trade."""
    equity = 0
    max_eq = 0
    max_dd = 0
    for pnl in pnl_list:
        equity += pnl
        if equity > max_eq:
            max_eq = equity
        dd = max_eq - equity
        if dd > max_dd:
            max_dd = dd
    return max_dd


def run_sm1_sm11():
    """Roda SM1-SM11 em modo contínuo e retorna trades por instância."""
    print("=" * 70)
    print("[SIMULAÇÃO] FASE 1: SM1-SM11 via DualAssetRunner (contínuo)")
    print("=" * 70)
    
    all_instances = create_cerebro_instances()
    sm1_sm11 = [i for i in all_instances if not i.instance_id.startswith('SM12')]
    
    # Aplicar lot_size conforme mapa
    for inst in sm1_sm11:
        inst_info = INSTANCE_MAP.get(inst.instance_id, {})
        lotes = inst_info.get('lotes', 10)
        inst.lot_size = lotes
    
    # Separar por ativo
    win_strats = [i for i in sm1_sm11 if i.asset == Asset.WIN]
    wdo_strats = [i for i in sm1_sm11 if i.asset == Asset.WDO]
    
    config = {
        'parquet_win': PARQUET_WIN,
        'parquet_wdo': PARQUET_WDO,
        'strategies_win': win_strats,
        'strategies_wdo': wdo_strats,
        'verbose': True,
        'log_decisions': False,
    }
    
    runner = DualAssetRunner(config)
    result = runner.run()
    
    print(f"  → SM1-SM11: {result['total_trades']} trades, "
          f"Equity: R$ {result['equity_final']:,.2f}")
    
    return result


def run_sm12_monthly():
    """Roda SM12 mês a mês com reset e retorna trades por instância/mês."""
    print("\n" + "=" * 70)
    print("[SIMULAÇÃO] FASE 2: SM12 via simulação mês a mês (com reset)")
    print("=" * 70)
    
    sm12_configs = get_sm12_configs()
    
    # Carregar DataFrames completos
    de_win = DataEngine(PARQUET_WIN, Asset.WIN)
    de_win.load()
    df_win_full = de_win.df.copy()
    
    de_wdo = DataEngine(PARQUET_WDO, Asset.WDO)
    de_wdo.load()
    df_wdo_full = de_wdo.df.copy()
    
    # Determinar coluna de data
    date_col_win = 'date' if 'date' in df_win_full.columns else df_win_full.columns[0]
    date_col_wdo = 'date' if 'date' in df_wdo_full.columns else df_wdo_full.columns[0]
    
    # Resultado por instância
    sm12_results = {}
    
    for sm12_cfg in sm12_configs:
        inst_id = sm12_cfg['id']
        inst_class = sm12_cfg['class']
        inst_config = sm12_cfg['config']
        inst_asset = sm12_cfg['asset']
        lotes = INSTANCE_MAP.get(inst_id, {}).get('lotes', 10)
        
        print(f"  [SM12 Mensal] {inst_id} ({inst_asset.name}, {lotes} minis)...")
        
        inst_trades_all = []
        monthly_data = {}
        
        for mes_name, start, end in MESES:
            # Filtrar dados do mês
            if inst_asset == Asset.WIN:
                mask = (df_win_full[date_col_win] >= start) & (df_win_full[date_col_win] <= end)
                df_mes = df_win_full[mask].copy()
                parquet_path = PARQUET_WIN
            else:
                mask = (df_wdo_full[date_col_wdo] >= start) & (df_wdo_full[date_col_wdo] <= end)
                df_mes = df_wdo_full[mask].copy()
                parquet_path = PARQUET_WDO
            
            if len(df_mes) == 0:
                monthly_data[mes_name] = {'trades': 0, 'resultado': 0, 'acertos': '0%'}
                continue
            
            # Criar NOVA instância (reset completo)
            new_config = deepcopy(inst_config)
            new_config['lot_size'] = lotes
            strategy = inst_class(new_config)
            
            # Configurar BacktestRunner
            runner_config = {
                'parquet_path': parquet_path,
                'asset': inst_asset,
                'strategies': [strategy],
                'verbose': False,
            }
            runner = BacktestRunner(runner_config)
            
            # Monkey-patch para usar apenas dados do mês
            runner.data_engine.df = df_mes
            
            # Executar
            result = runner.run()
            trade_list = result.get('trades', [])
            
            # Calcular métricas do mês
            n_trades = len(trade_list)
            resultado = sum(t.net_pnl for t in trade_list)
            wins = sum(1 for t in trade_list if t.net_pnl > 0)
            acertos = f"{int(wins/n_trades*100)}%" if n_trades > 0 else "0%"
            
            monthly_data[mes_name] = {
                'trades': n_trades,
                'resultado': resultado,
                'acertos': acertos,
            }
            
            inst_trades_all.extend(trade_list)
        
        # Métricas totais da instância
        total_trades = len(inst_trades_all)
        total_resultado = sum(t.net_pnl for t in inst_trades_all)
        total_wins = sum(1 for t in inst_trades_all if t.net_pnl > 0)
        total_acertos = f"{int(total_wins/total_trades*100)}%" if total_trades > 0 else "0%"
        max_dd = calc_max_dd([t.net_pnl for t in inst_trades_all])
        
        sm12_results[inst_id] = {
            'monthly': monthly_data,
            'total_trades': total_trades,
            'total_resultado': total_resultado,
            'total_acertos': total_acertos,
            'max_dd': max_dd,
            'trades_raw': inst_trades_all,  # para cálculos adicionais
        }
        
        print(f"    → {inst_id}: {total_trades} trades, "
              f"R$ {total_resultado:,.0f}, MaxDD=R$ {max_dd:,.0f}")
    
    return sm12_results


def split_trades_by_month(trades, instance_id):
    """Divide trades de uma instância SM1-SM11 por mês."""
    monthly_data = {}
    
    for mes_name, start, end in MESES:
        start_dt = datetime.strptime(start, '%Y-%m-%d')
        end_dt = datetime.strptime(end + ' 23:59:59', '%Y-%m-%d %H:%M:%S')
        
        mes_trades = []
        for t in trades:
            entry = t.entry_time
            if isinstance(entry, str):
                entry = datetime.fromisoformat(entry)
            if start_dt <= entry <= end_dt:
                mes_trades.append(t)
        
        n_trades = len(mes_trades)
        resultado = sum(t.net_pnl for t in mes_trades)
        wins = sum(1 for t in mes_trades if t.net_pnl > 0)
        acertos = f"{int(wins/n_trades*100)}%" if n_trades > 0 else "0%"
        
        monthly_data[mes_name] = {
            'trades': n_trades,
            'resultado': resultado,
            'acertos': acertos,
        }
    
    return monthly_data


def main():
    print("=" * 70)
    print("SIMULAÇÃO COMPLETA — RELATÓRIO ATUALIZADO (21 INSTÂNCIAS)")
    print("=" * 70)
    print()
    
    # === FASE 1: SM1-SM11 ===
    result_sm1_sm11 = run_sm1_sm11()
    
    # Extrair trades por instância do DualAssetRunner
    all_trades_sm1_sm11 = result_sm1_sm11.get('trades', [])
    
    # Agrupar por instance_id
    trades_by_instance = {}
    for t in all_trades_sm1_sm11:
        iid = t.instance_id
        if iid not in trades_by_instance:
            trades_by_instance[iid] = []
        trades_by_instance[iid].append(t)
    
    # === FASE 2: SM12 ===
    sm12_results = run_sm12_monthly()
    
    # === FASE 3: Compilar resultado final ===
    print("\n" + "=" * 70)
    print("[COMPILAÇÃO] Gerando dados para o relatório...")
    print("=" * 70)
    
    final_data = {}
    
    # SM1-SM11: split por mês
    for inst_id in ORDEM_RELATORIO:
        if inst_id.startswith('SM12'):
            continue
        
        inst_trades = trades_by_instance.get(inst_id, [])
        lotes = INSTANCE_MAP[inst_id]['lotes']
        
        # Aplicar multiplicador de lotes ao PnL
        # O runner já rodou com lot_size correto, então net_pnl já está correto
        monthly = split_trades_by_month(inst_trades, inst_id)
        
        total_trades = len(inst_trades)
        total_resultado = sum(t.net_pnl for t in inst_trades)
        total_wins = sum(1 for t in inst_trades if t.net_pnl > 0)
        total_acertos = f"{int(total_wins/total_trades*100)}%" if total_trades > 0 else "0%"
        max_dd = calc_max_dd([t.net_pnl for t in inst_trades])
        
        final_data[inst_id] = {
            'nome': INSTANCE_MAP[inst_id]['nome'],
            'ativo': INSTANCE_MAP[inst_id]['ativo'],
            'lotes': lotes,
            'monthly': monthly,
            'total_trades': total_trades,
            'total_resultado': total_resultado,
            'total_acertos': total_acertos,
            'max_dd': max_dd,
            'media_mes': total_resultado / 6 if total_resultado else 0,
        }
    
    # SM12: já tem dados mensais
    for inst_id in ORDEM_RELATORIO:
        if not inst_id.startswith('SM12'):
            continue
        
        sm12_data = sm12_results[inst_id]
        lotes = INSTANCE_MAP[inst_id]['lotes']
        
        final_data[inst_id] = {
            'nome': INSTANCE_MAP[inst_id]['nome'],
            'ativo': INSTANCE_MAP[inst_id]['ativo'],
            'lotes': lotes,
            'monthly': sm12_data['monthly'],
            'total_trades': sm12_data['total_trades'],
            'total_resultado': sm12_data['total_resultado'],
            'total_acertos': sm12_data['total_acertos'],
            'max_dd': sm12_data['max_dd'],
            'media_mes': sm12_data['total_resultado'] / 6 if sm12_data['total_resultado'] else 0,
        }
    
    # === RESUMO FINAL ===
    print("\n" + "=" * 70)
    print("RESUMO FINAL")
    print("=" * 70)
    
    total_trades_all = 0
    total_resultado_all = 0
    
    for inst_id in ORDEM_RELATORIO:
        d = final_data[inst_id]
        total_trades_all += d['total_trades']
        total_resultado_all += d['total_resultado']
        print(f"  {d['nome']:30s} {d['ativo']:4s} | "
              f"Trades={d['total_trades']:4d} | "
              f"Resultado=R$ {d['total_resultado']:>10,.0f} | "
              f"MaxDD=R$ {d['max_dd']:>8,.0f} | "
              f"Acertos={d['total_acertos']}")
    
    print(f"\n  {'TOTAL PORTFÓLIO':30s} {'':4s} | "
          f"Trades={total_trades_all:4d} | "
          f"Resultado=R$ {total_resultado_all:>10,.0f}")
    
    # === SALVAR JSON ===
    # Converter para JSON-serializable
    json_data = {}
    for inst_id in ORDEM_RELATORIO:
        d = final_data[inst_id]
        json_data[inst_id] = {
            'nome': d['nome'],
            'ativo': d['ativo'],
            'lotes': d['lotes'],
            'monthly': d['monthly'],
            'total_trades': d['total_trades'],
            'total_resultado': float(d['total_resultado']),
            'total_acertos': d['total_acertos'],
            'max_dd': float(d['max_dd']),
            'media_mes': float(d['media_mes']),
        }
    
    json_data['_totals'] = {
        'total_trades': total_trades_all,
        'total_resultado': float(total_resultado_all),
        'media_mensal': float(total_resultado_all / 6),
        'projecao_anual': float(total_resultado_all * 2),
    }
    
    output_path = '/home/ubuntu/projeto_trading/sim_relatorio_resultado.json'
    with open(output_path, 'w') as f:
        json.dump(json_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n  Resultado salvo em: {output_path}")
    print("=" * 70)
    
    return final_data


if __name__ == '__main__':
    main()
