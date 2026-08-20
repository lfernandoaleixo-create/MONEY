"""
Diagnóstico SM2 Detalhado — Contar exatamente por que 573 de 579 ARMEDs abortam.
Categorias de aborto:
A) Demorou demais (> max_candles_bandeira)
B) Violação 50% (verificação redundante na SM2 linhas 283-292)
C) is_bandeira() retorna fail (profundidade ou ordenação)
D) Payoff insuficiente
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.models import Asset, Bar, Indicators, State
from strategies.sm2_trade_da_bunda import SM2Base
from engines.backtest_runner import BacktestRunner
from helpers.pattern_detection import is_bandeira

# Contadores detalhados
abort_reasons = {
    'timeout': 0,           # > max_candles_bandeira
    'violation_50pct': 0,   # Verificação redundante na SM2
    'bandeira_fail': 0,     # is_bandeira() retorna fail (profundidade/ordenação)
    'payoff_fail': 0,       # Payoff < min_payoff
    'success': 0,           # Trade submetido
}

config = {
    'id': 'SM2_1_TDB_TREND_WIN',
    'asset': Asset.WIN,
    'lot_size': 1,
    'max_daily_trades': 2,
    'time_stop_bars': 20,
    'allowed_directions': [1, -1],
    'description': 'SM2.1 — Trade da Bunda Tendência (WIN)',
    'params': {
        'regime_type': 'trend',
        'gate_macro': False,
        'min_payoff': 1.0,
        'max_candles_bandeira': 4,
        'max_depth_pct': 0.50,
        'min_range_forca': 150,
    },
}

strategy = SM2Base(config)

# Monkey-patch _process_armed para contar razões de aborto
original_process_armed = strategy._process_armed

def patched_process_armed(bar, indicators):
    if strategy._candle_forca_bar is None:
        return
    
    # Acumular barra
    strategy._recuo_bars.append(bar)
    
    # Veto timeout
    if len(strategy._recuo_bars) > strategy.max_candles_bandeira:
        abort_reasons['timeout'] += 1
        strategy._abort_setup()
        return
    
    # Verificar bandeira
    bandeira = is_bandeira(
        bars_after_force=strategy._recuo_bars,
        force_bar=strategy._candle_forca_bar,
        force_direction=strategy._candle_forca_direction,
        max_candles=strategy.max_candles_bandeira,
        max_depth_pct=strategy.max_depth_pct,
    )
    
    if not bandeira.is_valid:
        # Verificar se é a violação de 50%
        if strategy._candle_forca_direction == 1:
            invalidation = strategy._candle_forca_bar.low + (strategy._candle_forca_bar.range_size * 0.50)
            if bar.low < invalidation:
                abort_reasons['violation_50pct'] += 1
                strategy._abort_setup()
                return
        else:
            invalidation = strategy._candle_forca_bar.high - (strategy._candle_forca_bar.range_size * 0.50)
            if bar.high > invalidation:
                abort_reasons['violation_50pct'] += 1
                strategy._abort_setup()
                return
        
        # Bandeira não formou ainda mas não violou — continua esperando
        # Se esta é a última barra permitida, será abortada no próximo ciclo por timeout
        return
    
    # Bandeira formou! Verificar payoff
    from helpers.pr_calculator import find_target_pr, build_pr_list, get_pr_prices
    
    stop_price = bandeira.base_level
    entry_price = bandeira.trendline_break
    
    risco = abs(entry_price - stop_price)
    if risco <= 0:
        abort_reasons['payoff_fail'] += 1
        strategy._abort_setup()
        return
    
    # Calcular alvo
    prs_list = build_pr_list(bar, indicators)
    target_pr = find_target_pr(prs_list, entry_price, strategy._candle_forca_direction, min_distance=0)
    
    if target_pr is None:
        if strategy._candle_forca_direction == 1:
            alvo = entry_price + strategy._candle_forca_bar.range_size
        else:
            alvo = entry_price - strategy._candle_forca_bar.range_size
    else:
        alvo = target_pr.price
    
    retorno = abs(alvo - entry_price)
    payoff = retorno / risco
    
    if payoff < strategy.min_payoff:
        abort_reasons['payoff_fail'] += 1
        strategy._abort_setup()
        return
    
    # Sucesso!
    abort_reasons['success'] += 1
    # Chamar o original para submeter a ordem
    # Resetar recuo_bars para o original processar corretamente
    strategy._recuo_bars = strategy._recuo_bars  # já está correto
    
    # Na verdade, vamos apenas contar — não precisamos do trade real
    strategy._abort_setup()  # Simplificar — só queremos contar

strategy._process_armed = patched_process_armed

# Run
runner = BacktestRunner({
    'parquet_path': '/tmp/IS_WIN_concat.parquet',
    'asset': Asset.WIN,
    'strategies': [strategy],
})
results = runner.run()

print("=" * 60)
print("  DIAGNÓSTICO SM2.1 — Razões de Aborto (579 ARMEDs)")
print("=" * 60)
total = sum(abort_reasons.values())
for reason, count in abort_reasons.items():
    pct = count / total * 100 if total > 0 else 0
    print(f"  {reason:<20}: {count:>5} ({pct:>5.1f}%)")
print(f"  {'TOTAL':<20}: {total:>5}")
print()
print("  Trades reais gerados pelo runner:", results['total_trades'])
