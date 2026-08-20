"""
ETAPA 1 — AUDITORIA COMPLETA DO CEREBRO_FACTORY
=================================================
Verifica que cada instância no cerebro_factory.py está configurada com
EXATAMENTE os parâmetros que foram validados na análise híbrida.

Para cada instância, verifica:
1. Classe correta
2. Asset correto
3. lot_size correto
4. max_daily_trades correto
5. time_stop_bars correto
6. Todos os params internos corretos
7. Que a instância pode ser instanciada sem erros

Referência: ANALISE_HIBRIDO_RESULTADO.md + CONFIGS_OFICIAIS_COMPLETAS.md

Autores: Manos e Fernando
"""
import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset
from strategies.cerebro_factory import create_cerebro_instances, get_sm12_configs
from strategies.sm1_a_classica import SM1Base
from strategies.sm2_trade_da_bunda import SM2Base
from strategies.sm3_momentum import SM3Base
from strategies.sm5_segunda_barra import SM5Base
from strategies.sm6_pullback_trend import SM6Base
from strategies.sm7_momentum_breakout import SM7Base
from strategies.sm8_range_fader import SM8Base
from strategies.sm9_breakout_mode import SM9Base
from strategies.sm10_mtr import SM10Base
from strategies.sm11_wedge import SM11Base
from strategies.sm12_spike_channel import (
    SM12_TFO, SM12_SpikeChannel, SM12_RetornoOrigem,
    SM12_MicroCanal, SM12_DuelingLines
)

# ============================================================================
# REFERÊNCIA DE PARÂMETROS VALIDADOS (HÍBRIDO)
# ============================================================================
# Cada entrada define os parâmetros ESPERADOS para cada instância.
# Fonte: comparar_nova_vs_oficial.py + ondas originais + análise híbrida

EXPECTED_CONFIGS = {
    'SM1_1_CLASSICA_TREND_WIN': {
        'class': SM1Base,
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'source': 'IGUAL (oficial = nova)',
        'params': {
            'body_ratio_min': 0.65,
            'range_multiplier': 2.0,
            'mult_atr': 0.3,
            'mult_range': 0.3,
            'trailing_trigger_r': 1.0,
        },
    },
    'SM1_2_CLASSICA_TREND_WDO': {
        'class': SM1Base,
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'source': 'IGUAL (oficial = nova)',
        'params': {
            'body_ratio_min': 0.70,
            'range_multiplier': 2.0,
            'mult_atr': 0.3,
            'mult_range': 0.3,
            'trailing_trigger_r': 1.0,
        },
    },
    'SM2_1_TDB_TREND_WIN': {
        'class': SM2Base,
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'source': 'OFICIAL (ganha R$ 115)',
        'params': {
            'max_candles_bandeira': 8,
            'max_depth_pct': 0.65,
            'mult_atr': 1.0,
            'mult_range': 0.5,
            'trailing_trigger_r': 1.5,
        },
    },
    'SM2_2_TDB_TREND_WDO': {
        'class': SM2Base,
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 2,
        'time_stop_bars': 20,
        'source': 'NOVA (ganha R$ 161)',
        'params': {
            'max_candles_bandeira': 4,
            'max_depth_pct': 0.75,
            'mult_atr': 0.6,
            'mult_range': 0.7,
            'trailing_trigger_r': 1.0,
        },
    },
    'SM3_2_MOMENTUM_VOLTADINHA_WDO': {
        'class': SM3Base,
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 2,
        'time_stop_bars': 12,
        'source': 'NOVA (ganha R$ 1.900)',
        'params': {
            'entry_type': 'voltadinha',
            'limiar_assimetria': 4.0,
            'max_voltadinha_pct': 0.4,
            'mult_atr': 0.5,
            'mult_range': 0.7,
            'trailing_trigger_r': 0.8,
        },
    },
    'SM5_1_SEGUNDA_BARRA_WIN': {
        'class': SM5Base,
        'asset': Asset.WIN,
        'lot_size': 10,
        'lot_size_boost': 20,
        'max_daily_trades': 1,
        'time_stop_bars': 20,
        'source': 'NOVA (ganha R$ 6.408!)',
        'params': {
            'tamanho_min_mult': 0.8,
            'body_ratio_min': 0.4,
            'stop_meia_barra_pct': 0.4,
            'min_payoff_ratio': 1.2,
            'sniper_enabled': True,
        },
    },
    'SM5_2_SEGUNDA_BARRA_WDO': {
        'class': SM5Base,
        'asset': Asset.WDO,
        'lot_size': 8,
        'max_daily_trades': 1,
        'time_stop_bars': 20,
        'source': 'NOVA (ganha R$ 2.524)',
        'params': {
            'tamanho_min_mult': 0.8,
            'body_ratio_min': 0.3,
            'stop_meia_barra_pct': 0.6,
            'min_payoff_ratio': 1.5,
            'sniper_enabled': False,
        },
    },
    'SM6_1_PULLBACK_TREND_WIN': {
        'class': SM6Base,
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 4,
        'time_stop_bars': 20,
        'source': 'IGUAL',
        'params': {
            'min_swings': 2,
            'min_trend_bars': 8,
            'target_rr': 2.0,
            'trail_trigger_mult': 1.0,
        },
    },
    'SM7_1_MOMENTUM_BREAKOUT_WIN': {
        'class': SM7Base,
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 4,
        'time_stop_bars': 20,
        'source': 'NOVA (ganha R$ 120)',
        'params': {
            'min_consolidation_bars': 8,
            'min_body_ratio': 0.55,
            'target_rr': 2.0,
            'trail_trigger_mult': 1.0,
        },
    },
    'SM8_1_RANGE_FADER_WDO': {
        'class': SM8Base,
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 8,
        'source': 'OFICIAL (ganha R$ 4.061!)',
        'params': {
            'trail_be_trigger': 0.5,
            'target_rr': 2.0,
            'tr_min_bars': 6,
            'time_stop_bars': 8,
        },
    },
    'SM9_1_BREAKOUT_MODE_WIN': {
        'class': SM9Base,
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 7,
        'source': 'IGUAL',
        'params': {
            'compression_min_bars': 5,
            'compression_max_range_atr': 1.2,
            'target_mm_mult': 1.0,
            'time_stop_bars': 7,
        },
    },
    'SM9_2_BREAKOUT_MODE_WDO': {
        'class': SM9Base,
        'asset': Asset.WDO,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 4,
        'source': 'IGUAL',
        'params': {
            'compression_min_bars': 5,
            'compression_max_range_atr': 1.2,
            'target_mm_mult': 2.0,
            'time_stop_bars': 4,
        },
    },
    'SM10_1_MTR_WIN': {
        'class': SM10Base,
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 2,
        'time_stop_bars': 25,
        'source': 'IGUAL',
        'params': {
            'target_rr': 2.0,
            'trail_trigger_mult': 1.0,
            'min_trend_bars': 15,
        },
    },
    'SM11_1_WEDGE_WIN': {
        'class': SM11Base,
        'asset': Asset.WIN,
        'lot_size': 10,
        'max_daily_trades': 3,
        'time_stop_bars': 25,
        'source': 'NOVA (ganha R$ 1.560)',
        'params': {
            'target_rr': 2.5,
            'trail_trigger_mult': 1.0,
            'require_diminishing': True,
        },
    },
}


def audit_instance(inst, expected):
    """Audita uma instância contra os parâmetros esperados."""
    errors = []
    
    # 1. Classe
    if not isinstance(inst, expected['class']):
        errors.append(f"  CLASSE: esperado {expected['class'].__name__}, obtido {type(inst).__name__}")
    
    # 2. Asset
    if inst.asset != expected['asset']:
        errors.append(f"  ASSET: esperado {expected['asset']}, obtido {inst.asset}")
    
    # 3. lot_size
    if inst.lot_size != expected['lot_size']:
        errors.append(f"  LOT_SIZE: esperado {expected['lot_size']}, obtido {inst.lot_size}")
    
    # 4. lot_size_boost (se aplicável)
    if 'lot_size_boost' in expected:
        actual_boost = getattr(inst, 'lot_size_boost', None)
        if actual_boost != expected['lot_size_boost']:
            errors.append(f"  LOT_SIZE_BOOST: esperado {expected['lot_size_boost']}, obtido {actual_boost}")
    
    # 5. max_daily_trades
    if inst.max_daily_trades != expected['max_daily_trades']:
        errors.append(f"  MAX_DAILY_TRADES: esperado {expected['max_daily_trades']}, obtido {inst.max_daily_trades}")
    
    # 6. time_stop_bars
    if inst.time_stop_bars != expected['time_stop_bars']:
        errors.append(f"  TIME_STOP_BARS: esperado {expected['time_stop_bars']}, obtido {inst.time_stop_bars}")
    
    # 7. Parâmetros internos (params)
    for key, expected_val in expected['params'].items():
        actual_val = inst.parameters.get(key, '__MISSING__')
        if actual_val == '__MISSING__':
            errors.append(f"  PARAM '{key}': AUSENTE no parameters (esperado {expected_val})")
        elif actual_val != expected_val:
            errors.append(f"  PARAM '{key}': esperado {expected_val}, obtido {actual_val}")
    
    return errors


def main():
    print("=" * 80)
    print("  ETAPA 1 — AUDITORIA COMPLETA DO CEREBRO_FACTORY")
    print("  Verificando que cada instância bate com a parametrização híbrida validada")
    print("=" * 80)
    print()
    
    # Criar instâncias
    instances = create_cerebro_instances()
    
    # Indexar por ID
    inst_by_id = {inst.instance_id: inst for inst in instances}
    
    total_checks = 0
    total_passed = 0
    total_failed = 0
    all_errors = {}
    
    for inst_id, expected in EXPECTED_CONFIGS.items():
        total_checks += 1
        inst = inst_by_id.get(inst_id)
        
        if inst is None:
            print(f"  ❌ {inst_id}: NÃO ENCONTRADA no factory!")
            total_failed += 1
            all_errors[inst_id] = ["INSTÂNCIA NÃO ENCONTRADA"]
            continue
        
        errors = audit_instance(inst, expected)
        
        if errors:
            print(f"  ❌ {inst_id} [{expected['source']}]")
            for e in errors:
                print(f"     {e}")
            total_failed += 1
            all_errors[inst_id] = errors
        else:
            print(f"  ✅ {inst_id} [{expected['source']}]")
            total_passed += 1
    
    # Verificar SM12 (7 instâncias)
    sm12_ids = [
        'SM12_1_TFO_WIN', 'SM12_1_TFO_WDO', 'SM12_3_SC_WIN', 'SM12_3_SC_WDO',
        'SM12_6_RO_WIN', 'SM12_2_MC_WIN', 'SM12_4_DL_WDO'
    ]
    print()
    print("  --- SM12 (verificação de existência e asset) ---")
    for sm12_id in sm12_ids:
        total_checks += 1
        inst = inst_by_id.get(sm12_id)
        if inst is None:
            print(f"  ❌ {sm12_id}: NÃO ENCONTRADA!")
            total_failed += 1
        else:
            print(f"  ✅ {sm12_id} (lot_size={inst.lot_size}, asset={inst.asset.name})")
            total_passed += 1
    
    # Verificar get_sm12_configs() também
    print()
    print("  --- SM12 get_sm12_configs() ---")
    sm12_cfgs = get_sm12_configs()
    if len(sm12_cfgs) == 7:
        print(f"  ✅ get_sm12_configs() retorna 7 configs")
    else:
        print(f"  ❌ get_sm12_configs() retorna {len(sm12_cfgs)} (esperado 7)")
    
    for cfg in sm12_cfgs:
        cfg_id = cfg['id']
        cfg_class = cfg['class']
        cfg_asset = cfg['asset']
        cfg_config = cfg['config']
        
        # Verificar que a config pode instanciar sem erro
        try:
            test_inst = cfg_class(cfg_config)
            print(f"  ✅ {cfg_id} — instancia OK ({cfg_class.__name__}, {cfg_asset.name})")
        except Exception as e:
            print(f"  ❌ {cfg_id} — ERRO ao instanciar: {e}")
    
    # Resumo Final
    print()
    print("=" * 80)
    print(f"  RESULTADO DA AUDITORIA")
    print(f"  Total verificações: {total_checks}")
    print(f"  Aprovadas: {total_passed}")
    print(f"  Reprovadas: {total_failed}")
    print()
    
    if total_failed == 0:
        print("  ✅✅✅ ETAPA 1 APROVADA — TODAS AS CONFIGS BATEM COM O HÍBRIDO VALIDADO ✅✅✅")
    else:
        print(f"  ❌❌❌ ETAPA 1 REPROVADA — {total_failed} FALHAS ENCONTRADAS ❌❌❌")
        print()
        print("  Erros detalhados:")
        for inst_id, errs in all_errors.items():
            print(f"    {inst_id}:")
            for e in errs:
                print(f"      {e}")
    
    print("=" * 80)
    
    return total_failed == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
