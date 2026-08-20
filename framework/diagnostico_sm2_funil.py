"""
Diagnóstico SM2 — Funil Detalhado
===================================
Instrumenta a SM2 para contar EXATAMENTE onde cada armação morre:
1. Quantas vezes arma (detecta candle de força)
2. Quantas abortam por timeout (> max_candles)
3. Quantas abortam por violação de profundidade
4. Quantas formam bandeira válida
5. Quantas passam no payoff
6. Quantas geram trade
"""

import sys
sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

import pandas as pd
from core.models import Bar, Indicators, Asset, State, OrderType
from strategies.sm2_trade_da_bunda import SM2Base
from helpers.pattern_detection import is_bandeira, is_candle_forca
from engines.data_engine import DataEngine

# Usar dataset de 6 meses WIN
PARQUET_WIN = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WIN_6MESES_REPRESENTATIVOS.parquet'
PARQUET_WDO = '/home/ubuntu/projeto_trading/framework/calibracao_dados/WDO_6MESES_REPRESENTATIVOS.parquet'


def diagnosticar_sm2(parquet_path, asset, label):
    """Roda a SM2 com instrumentação completa do funil."""
    
    print(f"\n{'='*70}")
    print(f"  DIAGNÓSTICO SM2 — {label} ({asset.value})")
    print(f"{'='*70}")
    
    # Contadores do funil
    counters = {
        'barras_total': 0,
        'can_trade': 0,
        'regime_valido': 0,
        'regime_invalido_veto': 0,
        'candle_forca_detectado': 0,
        'direcao_vetada': 0,
        'gate_macro_vetado': 0,
        'horario_vetado': 0,
        'armado': 0,
        # Dentro do ARMED:
        'aborto_timeout': 0,
        'aborto_profundidade': 0,
        'bandeira_formada': 0,
        'bandeira_nao_formada_final': 0,
        'rompimento_detectado': 0,
        'payoff_vetado': 0,
        'ordem_submetida': 0,
        'trade_gerado': 0,
    }
    
    # Detalhes dos abortos
    aborto_details = []
    bandeira_details = []
    
    # Config da instância Trend
    config = {
        'id': f'SM2_diag_{asset.value}',
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 5,  # Aumentar para não limitar
        'time_stop_bars': 15,
        'allowed_directions': [1, -1],
        'description': f'SM2 Diag {label}',
        'params': {
            'regime_type': 'trend',
            'gate_macro': False,
            'max_candles_bandeira': 4,
            'max_depth_pct': 0.50,
            'min_payoff': 1.0,
        },
    }
    
    strategy = SM2Base(config)
    
    # Carregar dados
    de = DataEngine(parquet_path, asset)
    de.load()
    
    # Monitorar o estado manualmente
    armed_count = 0
    current_armed_bars = 0
    armed_force_bar = None
    armed_direction = 0
    
    for bar, indicators, is_day_start, is_day_end in de.iterate_bars():
        counters['barras_total'] += 1
        
        if is_day_start:
            strategy.on_day_start(bar.bar_date)
        
        # Salvar estado antes
        state_before = strategy.state
        recuo_before = len(strategy._recuo_bars) if hasattr(strategy, '_recuo_bars') else 0
        
        # Chamar on_bar
        strategy.on_bar(bar, indicators)
        
        # Detectar transições
        state_after = strategy.state
        
        # IDLE → ARMED (armou)
        if state_before == State.IDLE and state_after == State.ARMED:
            counters['armado'] += 1
            armed_force_bar = strategy._candle_forca_bar
            armed_direction = strategy._candle_forca_direction
            current_armed_bars = 0
        
        # ARMED → IDLE (abortou)
        elif state_before == State.ARMED and state_after == State.IDLE:
            recuo_count = len(strategy._recuo_bars) if hasattr(strategy, '_recuo_bars') else 0
            
            # Determinar motivo do aborto
            if recuo_count > config['params']['max_candles_bandeira']:
                counters['aborto_timeout'] += 1
                aborto_details.append({'motivo': 'timeout', 'barras_recuo': recuo_count})
            else:
                counters['aborto_profundidade'] += 1
                aborto_details.append({'motivo': 'profundidade', 'barras_recuo': recuo_count})
        
        # ARMED → POSITIONED (trade gerado!)
        elif state_before == State.ARMED and state_after == State.POSITIONED:
            counters['trade_gerado'] += 1
        
        # Contar barras enquanto ARMED
        if state_after == State.ARMED:
            current_armed_bars += 1
    
    # Agora vamos fazer uma segunda passada mais detalhada para contar bandeiras
    # Vamos instrumentar is_bandeira diretamente
    print(f"\n  --- FUNIL DE CONVERSÃO ---")
    print(f"  Barras processadas:        {counters['barras_total']:>6}")
    print(f"  Candles de força (armados): {counters['armado']:>6}")
    print(f"  Aborto por timeout:         {counters['aborto_timeout']:>6}")
    print(f"  Aborto por profundidade:    {counters['aborto_profundidade']:>6}")
    print(f"  Trades gerados:             {counters['trade_gerado']:>6}")
    
    total_abortos = counters['aborto_timeout'] + counters['aborto_profundidade']
    nao_contabilizado = counters['armado'] - total_abortos - counters['trade_gerado']
    print(f"  Não contabilizado:          {nao_contabilizado:>6} (pode ser bandeira formada mas sem rompimento)")
    
    # Taxa de conversão
    if counters['armado'] > 0:
        conv = counters['trade_gerado'] / counters['armado'] * 100
        print(f"\n  TAXA DE CONVERSÃO: {conv:.1f}% (armados → trades)")
        print(f"  Aborto por timeout: {counters['aborto_timeout']/counters['armado']*100:.1f}%")
        print(f"  Aborto por profundidade: {counters['aborto_profundidade']/counters['armado']*100:.1f}%")
    
    return counters


def diagnosticar_is_bandeira_isolado(parquet_path, asset, label):
    """
    Testa is_bandeira() isoladamente para entender por que falha tanto.
    Simula o fluxo: detecta candle de força, pega as 4 barras seguintes,
    e testa is_bandeira com diferentes parâmetros.
    """
    print(f"\n{'='*70}")
    print(f"  TESTE ISOLADO is_bandeira() — {label}")
    print(f"{'='*70}")
    
    de = DataEngine(parquet_path, asset)
    de.load()
    
    from helpers.pattern_detection import is_candle_forca, CandleForceResult
    
    last_5_ranges = []
    all_bars = []
    force_bars_idx = []
    
    # Coletar todas as barras e detectar candles de força
    for bar, indicators, is_day_start, is_day_end in de.iterate_bars():
        all_bars.append(bar)
        last_5_ranges.append(bar.range_size)
        if len(last_5_ranges) > 6:
            last_5_ranges.pop(0)
        
        recent = last_5_ranges[:-1] if len(last_5_ranges) > 1 else []
        
        min_range = 150 if asset == Asset.WIN else 7.0
        result = is_candle_forca(
            bar=bar,
            recent_ranges=recent,
            prs_list=[],  # Sem PRs para simplificar
            min_body_pct=0.70,
            range_multiplier=1.50,
            min_range_pts=min_range,
        )
        
        if result.is_valid:
            force_bars_idx.append(len(all_bars) - 1)
    
    print(f"  Total barras: {len(all_bars)}")
    print(f"  Candles de força: {len(force_bars_idx)}")
    
    # Para cada candle de força, testar is_bandeira com as barras seguintes
    bandeira_ok = 0
    bandeira_fail_reasons = {
        'sem_barras_suficientes': 0,
        'extensao_significativa': 0,
        'recuo_insuficiente': 0,
        'profundidade_violada': 0,
        'sem_recuo_real': 0,
    }
    
    for idx in force_bars_idx:
        force_bar = all_bars[idx]
        # Pegar as 4 barras seguintes
        bars_after = all_bars[idx+1:idx+5]
        
        if len(bars_after) < 2:
            bandeira_fail_reasons['sem_barras_suficientes'] += 1
            continue
        
        # Determinar direção
        direction = 1 if force_bar.close > force_bar.open else -1
        
        # Testar is_bandeira
        result = is_bandeira(
            bars_after_force=bars_after,
            force_bar=force_bar,
            force_direction=direction,
            max_candles=4,
            max_depth_pct=0.50,
        )
        
        if result.is_valid:
            bandeira_ok += 1
        else:
            # Diagnosticar POR QUE falhou
            extension_tolerance = force_bar.range_size * 0.20
            
            if direction == 1:
                depth_limit = force_bar.low + (force_bar.range_size * 0.50)
                recuo_bars = []
                extensao = False
                for b in bars_after[:4]:
                    if b.high <= force_bar.high + extension_tolerance:
                        recuo_bars.append(b)
                    else:
                        extensao = True
                        break
                
                if extensao and len(recuo_bars) < 2:
                    bandeira_fail_reasons['extensao_significativa'] += 1
                elif len(recuo_bars) < 2:
                    bandeira_fail_reasons['recuo_insuficiente'] += 1
                elif min(b.low for b in recuo_bars) < depth_limit:
                    bandeira_fail_reasons['profundidade_violada'] += 1
                else:
                    has_pullback = any(b.close < force_bar.close for b in recuo_bars)
                    if not has_pullback:
                        bandeira_fail_reasons['sem_recuo_real'] += 1
                    else:
                        bandeira_fail_reasons['recuo_insuficiente'] += 1  # Outro motivo
            else:
                depth_limit = force_bar.high - (force_bar.range_size * 0.50)
                recuo_bars = []
                extensao = False
                for b in bars_after[:4]:
                    if b.low >= force_bar.low - extension_tolerance:
                        recuo_bars.append(b)
                    else:
                        extensao = True
                        break
                
                if extensao and len(recuo_bars) < 2:
                    bandeira_fail_reasons['extensao_significativa'] += 1
                elif len(recuo_bars) < 2:
                    bandeira_fail_reasons['recuo_insuficiente'] += 1
                elif max(b.high for b in recuo_bars) > depth_limit:
                    bandeira_fail_reasons['profundidade_violada'] += 1
                else:
                    has_pullback = any(b.close > force_bar.close for b in recuo_bars)
                    if not has_pullback:
                        bandeira_fail_reasons['sem_recuo_real'] += 1
                    else:
                        bandeira_fail_reasons['recuo_insuficiente'] += 1
    
    print(f"\n  --- RESULTADO is_bandeira() ISOLADO ---")
    print(f"  Bandeiras válidas:         {bandeira_ok:>5} ({bandeira_ok/max(len(force_bars_idx),1)*100:.1f}%)")
    print(f"  Falhas por extensão:       {bandeira_fail_reasons['extensao_significativa']:>5} (barra seguinte já rompeu)")
    print(f"  Falhas por recuo < 2:      {bandeira_fail_reasons['recuo_insuficiente']:>5} (menos de 2 barras recuaram)")
    print(f"  Falhas por profundidade:   {bandeira_fail_reasons['profundidade_violada']:>5} (recuo > 50% do candle)")
    print(f"  Falhas por sem recuo real: {bandeira_fail_reasons['sem_recuo_real']:>5} (nenhum close contra)")
    print(f"  Sem barras suficientes:    {bandeira_fail_reasons['sem_barras_suficientes']:>5}")
    
    return bandeira_ok, bandeira_fail_reasons


if __name__ == '__main__':
    # SM2 no WIN
    c_win = diagnosticar_sm2(PARQUET_WIN, Asset.WIN, "WIN Trend")
    
    # SM2 no WDO
    c_wdo = diagnosticar_sm2(PARQUET_WDO, Asset.WDO, "WDO Trend")
    
    # Teste isolado de is_bandeira
    ok_win, fail_win = diagnosticar_is_bandeira_isolado(PARQUET_WIN, Asset.WIN, "WIN")
    ok_wdo, fail_wdo = diagnosticar_is_bandeira_isolado(PARQUET_WDO, Asset.WDO, "WDO")
    
    print(f"\n\n{'='*70}")
    print("  RESUMO FINAL")
    print(f"{'='*70}")
    print(f"  WIN: {c_win['armado']} armados → {c_win['trade_gerado']} trades")
    print(f"  WDO: {c_wdo['armado']} armados → {c_wdo['trade_gerado']} trades")
    print(f"  is_bandeira WIN: {ok_win} válidas de {c_win['armado']} tentativas")
    print(f"  is_bandeira WDO: {ok_wdo} válidas de {c_wdo['armado']} tentativas")
