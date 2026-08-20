"""
ETAPA 1 — AUDITORIA DE PARÂMETROS (Factories vs JSONs de Calibração)
=====================================================================
Este script:
1. Importa cada factory e instancia as estratégias aprovadas
2. Extrai os parâmetros de cada instância (self.params ou atributos)
3. Compara com os parâmetros ótimos dos JSONs de calibração
4. Gera relatório PASS/FAIL para cada instância

Autores: Manos e Fernando
Data: 03/08/2026
"""

import sys, os, json
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from strategies.sm1_a_classica import create_sm1_instances
from strategies.sm2_trade_da_bunda import create_sm2_instances
from strategies.sm3_momentum import create_sm3_instances
from strategies.sm5_segunda_barra import create_sm5_instances
from strategies.sm6_pullback_trend import create_sm6_instances
from strategies.sm7_momentum_breakout import create_sm7_instances
from strategies.sm8_range_fader import create_sm8_instances
from strategies.sm9_breakout_mode import create_sm9_instances
from strategies.sm10_mtr import create_sm10_instances
from strategies.sm11_wedge import create_sm11_instances
from strategies.sm12_spike_channel import create_sm12_bloco_a_instances, create_sm12_bloco_b_instances


def get_instance_params(instance):
    """Extrai os parâmetros de uma instância de estratégia."""
    # Tentar self.params primeiro (dict)
    if hasattr(instance, 'params') and isinstance(instance.params, dict):
        return instance.params.copy()
    # Tentar atributos individuais
    params = {}
    for attr in dir(instance):
        if not attr.startswith('_') and not callable(getattr(instance, attr)):
            val = getattr(instance, attr)
            if isinstance(val, (int, float, str, bool, type(None))):
                params[attr] = val
    return params


def load_json_params():
    """Carrega os parâmetros ótimos de cada JSON de calibração."""
    base = '/home/ubuntu/projeto_trading/framework'
    expected = {}
    
    # SM1 WIN — Clássica Trend WIN
    with open(f'{base}/calibracao_resultados_sm1_v2/SM1_1_CLASSICA_TREND_WIN_v2.json') as f:
        d = json.load(f)
    best = d['fase2_top10'][0]
    expected['SM1_WIN'] = {k:v for k,v in best.items() 
                           if k not in ('profit_factor','total_trades','win_rate','pnl_total','avg_win','avg_loss','max_drawdown')}
    
    # SM1 WDO — Clássica Trend WDO
    with open(f'{base}/calibracao_resultados_sm1_v2/SM1_2_CLASSICA_TREND_WDO_v2.json') as f:
        d = json.load(f)
    best = d['fase2_top10'][0]
    expected['SM1_WDO'] = {k:v for k,v in best.items() 
                           if k not in ('profit_factor','total_trades','win_rate','pnl_total','avg_win','avg_loss','max_drawdown')}
    
    # SM2 WIN — TDB Trend WIN
    with open(f'{base}/calibracao_resultados_sm2_v2/SM2_1_TDB_TREND_WIN_v2.json') as f:
        d = json.load(f)
    best = d['fase2_top10'][0]
    expected['SM2_WIN'] = {k:v for k,v in best.items() 
                           if k not in ('profit_factor','total_trades','win_rate','pnl_total','avg_win','avg_loss','max_drawdown')}
    
    # SM2 WDO — TDB Trend WDO
    with open(f'{base}/calibracao_resultados_sm2_v2/SM2_2_TDB_TREND_WDO_v2.json') as f:
        d = json.load(f)
    best = d['fase2_top10'][0]
    expected['SM2_WDO'] = {k:v for k,v in best.items() 
                           if k not in ('profit_factor','total_trades','win_rate','pnl_total','avg_win','avg_loss','max_drawdown')}
    
    # SM3 WDO — Voltadinha WDO
    with open(f'{base}/calibracao_sm3_v4_resultados.json') as f:
        d = json.load(f)
    best = d['SM3_VOLTADINHA_WDO']['best']
    expected['SM3_WDO'] = {k:v for k,v in best.items() 
                           if k not in ('pf','trades','wr','pnl')}
    
    # SM5 WIN
    with open(f'{base}/calibracao_sm5_resultados.json') as f:
        d = json.load(f)
    best = d['WIN']['top_10_pf'][0]
    expected['SM5_WIN'] = {k:v for k,v in best.items() 
                           if k not in ('profit_factor','total_trades','win_rate','pf','trades','wr','equity','pnl')}
    
    # SM5 WDO
    best = d['WDO']['top_10_pf'][0]
    expected['SM5_WDO'] = {k:v for k,v in best.items() 
                           if k not in ('profit_factor','total_trades','win_rate','pf','trades','wr','equity','pnl')}
    
    # SM6 WIN
    with open(f'{base}/calibracao_sm6_consolidado.json') as f:
        d = json.load(f)
    expected['SM6_WIN'] = d['WIN']['final_params']
    
    # SM7 WIN
    with open(f'{base}/calibracao_sm7_resultados.json') as f:
        d = json.load(f)
    expected['SM7_WIN'] = d['WIN']['final_params']
    
    # SM8 WDO
    with open(f'{base}/calibracao_onda3_resultado.json') as f:
        d = json.load(f)
    expected['SM8_WDO'] = d['sm8_wdo']['approved'][0]['params']
    
    # SM9 WIN
    expected['SM9_WIN'] = d['sm9_win']['approved'][0]['params']
    
    # SM9 WDO
    expected['SM9_WDO'] = d['sm9_wdo']['approved'][0]['params']
    
    # SM10 WIN
    with open(f'{base}/calibracao_onda4_resultado.json') as f:
        d = json.load(f)
    expected['SM10_WIN'] = d['SM10_WIN']['best']['params']
    
    # SM11 WIN
    expected['SM11_WIN'] = d['SM11_WIN']['best']['params']
    
    # SM12.1 TFO WIN
    with open(f'{base}/calibracao_sm12_bloco_a_resultado.json') as f:
        d = json.load(f)
    expected['SM12_1_TFO_WIN'] = d['SM12_1_TFO_WIN']['top_5'][0]['params']
    
    # SM12.1 TFO WDO
    expected['SM12_1_TFO_WDO'] = d['SM12_1_TFO_WDO']['top_5'][0]['params']
    
    # SM12.3 SC WIN
    expected['SM12_3_SC_WIN'] = d['SM12_3_SC_WIN']['top_5'][0]['params']
    
    # SM12.3 SC WDO
    expected['SM12_3_SC_WDO'] = d['SM12_3_SC_WDO']['top_5'][0]['params']
    
    # SM12.6 RO WIN
    expected['SM12_6_RO_WIN'] = d['SM12_6_RO_WIN']['top_5'][0]['params']
    
    # SM12.2 MC WIN
    with open(f'{base}/cal_bloco_b_result.json') as f:
        d = json.load(f)
    expected['SM12_2_MC_WIN'] = d['MC_WIN']['best']['params']
    
    # SM12.4 DL WDO
    expected['SM12_4_DL_WDO'] = d['DL_WDO']['best']['params']
    
    return expected


def get_factory_instances():
    """Instancia todas as factories e mapeia instância → parâmetros."""
    factory_map = {}
    
    # SM1
    instances = create_sm1_instances()
    for inst in instances:
        asset = getattr(inst, 'asset', getattr(inst, '_asset', ''))
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        params = get_instance_params(inst)
        if 'WIN' in str(asset).upper() or 'WIN' in str(instance_id).upper():
            factory_map['SM1_WIN'] = {'instance': inst, 'params': params, 'id': instance_id}
        elif 'WDO' in str(asset).upper() or 'WDO' in str(instance_id).upper():
            factory_map['SM1_WDO'] = {'instance': inst, 'params': params, 'id': instance_id}
    
    # SM2
    instances = create_sm2_instances()
    for inst in instances:
        asset = getattr(inst, 'asset', getattr(inst, '_asset', ''))
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        if 'WIN' in str(asset).upper() or 'WIN' in str(instance_id).upper():
            factory_map['SM2_WIN'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
        elif 'WDO' in str(asset).upper() or 'WDO' in str(instance_id).upper():
            factory_map['SM2_WDO'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
    
    # SM3
    instances = create_sm3_instances()
    for inst in instances:
        asset = getattr(inst, 'asset', getattr(inst, '_asset', ''))
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        if 'WDO' in str(asset).upper() or 'WDO' in str(instance_id).upper():
            if 'VOLT' in str(instance_id).upper():
                factory_map['SM3_WDO'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
    
    # SM5
    instances = create_sm5_instances()
    for inst in instances:
        asset = getattr(inst, 'asset', getattr(inst, '_asset', ''))
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        if 'WIN' in str(asset).upper() or 'WIN' in str(instance_id).upper():
            factory_map['SM5_WIN'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
        elif 'WDO' in str(asset).upper() or 'WDO' in str(instance_id).upper():
            factory_map['SM5_WDO'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
    
    # SM6
    instances = create_sm6_instances()
    for inst in instances:
        asset = getattr(inst, 'asset', getattr(inst, '_asset', ''))
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        if 'WIN' in str(asset).upper() or 'WIN' in str(instance_id).upper():
            factory_map['SM6_WIN'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
    
    # SM7
    instances = create_sm7_instances()
    for inst in instances:
        asset = getattr(inst, 'asset', getattr(inst, '_asset', ''))
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        if 'WIN' in str(asset).upper() or 'WIN' in str(instance_id).upper():
            factory_map['SM7_WIN'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
    
    # SM8
    instances = create_sm8_instances()
    for inst in instances:
        asset = getattr(inst, 'asset', getattr(inst, '_asset', ''))
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        if 'WDO' in str(asset).upper() or 'WDO' in str(instance_id).upper():
            factory_map['SM8_WDO'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
    
    # SM9
    instances = create_sm9_instances()
    for inst in instances:
        asset = getattr(inst, 'asset', getattr(inst, '_asset', ''))
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        if 'WIN' in str(asset).upper() or 'WIN' in str(instance_id).upper():
            factory_map['SM9_WIN'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
        elif 'WDO' in str(asset).upper() or 'WDO' in str(instance_id).upper():
            factory_map['SM9_WDO'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
    
    # SM10
    instances = create_sm10_instances()
    for inst in instances:
        asset = getattr(inst, 'asset', getattr(inst, '_asset', ''))
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        if 'WIN' in str(asset).upper() or 'WIN' in str(instance_id).upper():
            factory_map['SM10_WIN'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
    
    # SM11
    instances = create_sm11_instances()
    for inst in instances:
        asset = getattr(inst, 'asset', getattr(inst, '_asset', ''))
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        if 'WIN' in str(asset).upper() or 'WIN' in str(instance_id).upper():
            factory_map['SM11_WIN'] = {'instance': inst, 'params': get_instance_params(inst), 'id': instance_id}
    
    # SM12 Bloco A
    instances = create_sm12_bloco_a_instances()
    for inst in instances:
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        params = get_instance_params(inst)
        if 'TFO' in str(instance_id).upper() and 'WIN' in str(instance_id).upper():
            factory_map['SM12_1_TFO_WIN'] = {'instance': inst, 'params': params, 'id': instance_id}
        elif 'TFO' in str(instance_id).upper() and 'WDO' in str(instance_id).upper():
            factory_map['SM12_1_TFO_WDO'] = {'instance': inst, 'params': params, 'id': instance_id}
        elif 'SC' in str(instance_id).upper() and 'WIN' in str(instance_id).upper():
            factory_map['SM12_3_SC_WIN'] = {'instance': inst, 'params': params, 'id': instance_id}
        elif 'SC' in str(instance_id).upper() and 'WDO' in str(instance_id).upper():
            factory_map['SM12_3_SC_WDO'] = {'instance': inst, 'params': params, 'id': instance_id}
        elif 'RO' in str(instance_id).upper() and 'WIN' in str(instance_id).upper():
            factory_map['SM12_6_RO_WIN'] = {'instance': inst, 'params': params, 'id': instance_id}
    
    # SM12 Bloco B
    instances = create_sm12_bloco_b_instances()
    for inst in instances:
        instance_id = getattr(inst, 'instance_id', getattr(inst, 'name', str(inst)))
        params = get_instance_params(inst)
        if 'MC' in str(instance_id).upper() and 'WIN' in str(instance_id).upper():
            factory_map['SM12_2_MC_WIN'] = {'instance': inst, 'params': params, 'id': instance_id}
        elif 'DL' in str(instance_id).upper() and 'WDO' in str(instance_id).upper():
            factory_map['SM12_4_DL_WDO'] = {'instance': inst, 'params': params, 'id': instance_id}
    
    return factory_map


def compare_params(expected, actual, tolerance=0.001):
    """Compara dois dicts de parâmetros. Retorna lista de divergências."""
    divergences = []
    
    for key, exp_val in expected.items():
        if key not in actual:
            divergences.append(f"  FALTANDO no factory: '{key}' (esperado: {exp_val})")
            continue
        
        act_val = actual[key]
        
        # Comparação numérica com tolerância
        if isinstance(exp_val, float) and isinstance(act_val, float):
            if abs(exp_val - act_val) > tolerance:
                divergences.append(f"  DIVERGE '{key}': JSON={exp_val} vs Factory={act_val}")
        elif exp_val != act_val:
            divergences.append(f"  DIVERGE '{key}': JSON={exp_val} vs Factory={act_val}")
    
    # Parâmetros extras no factory que não estão no JSON (informativo)
    for key in actual:
        if key not in expected:
            # Ignorar atributos internos comuns
            if key in ('instance_id', 'name', 'asset', 'strategy_name', 'state', 
                      'position', 'orders', 'trades', 'equity', 'config'):
                continue
            # Não é divergência, apenas informativo
            pass
    
    return divergences


def main():
    print("=" * 70)
    print("AUDITORIA DE PARÂMETROS — FACTORIES vs JSONs DE CALIBRAÇÃO")
    print("=" * 70)
    print()
    
    # Carregar parâmetros esperados dos JSONs
    print("[1/3] Carregando parâmetros ótimos dos JSONs de calibração...")
    expected_params = load_json_params()
    print(f"      → {len(expected_params)} instâncias mapeadas")
    print()
    
    # Instanciar factories
    print("[2/3] Instanciando factories e extraindo parâmetros...")
    factory_map = get_factory_instances()
    print(f"      → {len(factory_map)} instâncias encontradas nas factories")
    print()
    
    # Comparar
    print("[3/3] Comparando parâmetros...")
    print()
    
    results = []
    total_pass = 0
    total_fail = 0
    total_missing = 0
    
    for key in sorted(expected_params.keys()):
        exp = expected_params[key]
        
        if key not in factory_map:
            print(f"❌ {key}: INSTÂNCIA NÃO ENCONTRADA NA FACTORY")
            results.append({'key': key, 'status': 'MISSING', 'divergences': ['Instância não encontrada']})
            total_missing += 1
            continue
        
        fact = factory_map[key]
        actual_params = fact['params']
        
        divergences = compare_params(exp, actual_params)
        
        if not divergences:
            print(f"✅ {key}: PASS (instance_id={fact['id']})")
            results.append({'key': key, 'status': 'PASS', 'divergences': []})
            total_pass += 1
        else:
            print(f"❌ {key}: FAIL (instance_id={fact['id']})")
            for d in divergences:
                print(f"   {d}")
            results.append({'key': key, 'status': 'FAIL', 'divergences': divergences})
            total_fail += 1
        print()
    
    # Resumo
    print("=" * 70)
    print("RESUMO DA AUDITORIA")
    print("=" * 70)
    total = len(expected_params)
    print(f"  Total de instâncias auditadas: {total}")
    print(f"  ✅ PASS: {total_pass}")
    print(f"  ❌ FAIL: {total_fail}")
    print(f"  ⚠️  MISSING: {total_missing}")
    print()
    
    if total_fail == 0 and total_missing == 0:
        print("  🎯 RESULTADO: TODAS AS INSTÂNCIAS PASSARAM NA AUDITORIA")
    else:
        print("  ⚠️  RESULTADO: EXISTEM DIVERGÊNCIAS QUE PRECISAM SER CORRIGIDAS")
    
    # Salvar resultado em JSON
    output = {
        'total': total,
        'pass': total_pass,
        'fail': total_fail,
        'missing': total_missing,
        'details': results
    }
    with open('/home/ubuntu/projeto_trading/framework/auditoria_resultado.json', 'w') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print()
    print(f"  Resultado salvo em: auditoria_resultado.json")
    
    return total_fail == 0 and total_missing == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
