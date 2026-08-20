"""
Teste de Integração — Sprint 1
================================
Valida que Data Engine + Execution Engine funcionam end-to-end
contra dados REAIS (Parquets M5 de WIN e WDO).

Estratégia Dummy:
- Compra na barra 10 de cada dia (STOP no high da barra 9).
- Stop: 200 pts abaixo da entrada (WIN) ou 10 pts (WDO).
- Alvo: 400 pts acima da entrada (WIN) ou 20 pts (WDO).
- Se não saiu por stop/alvo, fecha no fim do dia.

O objetivo NÃO é lucrar — é validar que:
1. O Data Engine lê TODOS os Parquets sem crashar.
2. Os indicadores são calculados sem NaN/Inf/erros.
3. O Execution Engine processa ordens corretamente.
4. O PnL final é consistente (soma dos trades = equity final).
5. Nenhuma posição fica "órfã" (aberta entre dias).
"""

import sys
import time as time_module
from datetime import date, time, datetime
from pathlib import Path

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, Asset, ExitReason, ContractSpecs
)
from engines.data_engine import DataEngine
from engines.execution_engine import ExecutionEngine


def run_integration_test(parquet_path: str, asset: Asset) -> dict:
    """
    Executa o teste de integração completo para um Parquet.
    
    Returns:
        Dicionário com métricas e diagnósticos.
    """
    print(f"\n{'='*70}")
    print(f"  TESTE DE INTEGRAÇÃO: {Path(parquet_path).name} ({asset.name})")
    print(f"{'='*70}")

    specs = ContractSpecs.get_specs(asset)
    stop_distance = 200.0 if asset == Asset.WIN else 10.0
    target_distance = 400.0 if asset == Asset.WIN else 20.0

    # Inicializar engines
    start_time = time_module.time()
    data_engine = DataEngine(parquet_path, asset)
    data_engine.load()
    load_time = time_module.time() - start_time
    print(f"  [OK] Data Engine carregou em {load_time:.2f}s")

    exec_engine = ExecutionEngine(asset)

    # Contadores
    total_bars = 0
    total_days = 0
    total_trades = 0
    total_orders_submitted = 0
    total_orders_filled = 0
    total_orders_expired = 0
    orphan_positions = 0
    indicator_errors = 0
    nan_inf_count = 0
    equity = 0.0
    max_equity = 0.0
    max_drawdown = 0.0
    day_bar_count = 0
    current_day = None
    order_submitted_today = False
    warmup_bar = None

    # Iterar sobre todas as barras
    process_start = time_module.time()

    for bar, indicators, is_day_start, is_day_end in data_engine.iterate_bars():
        total_bars += 1

        # === Validar indicadores (sem NaN/Inf) ===
        if indicators.warmup_complete:
            if warmup_bar is None:
                warmup_bar = total_bars
            for field_name in ['ema_9', 'ema_20', 'ema_21', 'ema_220', 'atr_14',
                               'bollinger_upper', 'bollinger_middle', 'bollinger_lower']:
                val = getattr(indicators, field_name)
                if val != 0.0:
                    import math
                    if math.isnan(val) or math.isinf(val):
                        nan_inf_count += 1
                        indicator_errors += 1

        # === Início de dia ===
        if is_day_start:
            total_days += 1
            day_bar_count = 0
            order_submitted_today = False
            current_day = bar.bar_date

        day_bar_count += 1

        # === Estratégia Dummy: submeter ordem na barra 9 ===
        if day_bar_count == 9 and indicators.warmup_complete and not order_submitted_today:
            # Compra STOP no high da barra 9
            entry_price = bar.high + specs['tick_size']
            stop_loss = entry_price - stop_distance
            take_profit = entry_price + target_distance

            order = Order(
                instance_id="DUMMY_LONG",
                direction=1,
                order_type=OrderType.STOP,
                qty=1,
                price=entry_price,
                limit_price=0.0,
                stop_loss=stop_loss,
                take_profit=take_profit,
                bars_valid=5,  # Expira em 5 barras se não preencher
                oco_link_id=None,
            )
            exec_engine.submit_order(order)
            total_orders_submitted += 1
            order_submitted_today = True

        # === Processar barra no Execution Engine ===
        trades, filled = exec_engine.process_bar(bar)
        total_orders_filled += len(filled)
        total_trades += len(trades)

        for trade in trades:
            equity += trade.net_pnl
            if equity > max_equity:
                max_equity = equity
            dd = max_equity - equity
            if dd > max_drawdown:
                max_drawdown = dd

        # === Fim de dia: fechar tudo ===
        if is_day_end:
            # Fechar posições abertas
            eod_trades = exec_engine.force_close_all(bar, ExitReason.END_OF_DAY)
            for trade in eod_trades:
                total_trades += 1
                equity += trade.net_pnl
                if equity > max_equity:
                    max_equity = equity
                dd = max_equity - equity
                if dd > max_drawdown:
                    max_drawdown = dd

            # Cancelar ordens pendentes
            cancelled = exec_engine.cancel_all_pending()
            total_orders_expired += cancelled

            # Verificar posições órfãs
            if len(exec_engine.active_positions) > 0:
                orphan_positions += len(exec_engine.active_positions)
                exec_engine.active_positions = []

    process_time = time_module.time() - process_start

    # === Validação final ===
    # Verificar que equity = soma de todos os trades
    equity_check = sum(t.net_pnl for t in exec_engine.closed_trades)
    equity_mismatch = abs(equity - equity_check) > 0.01

    # Resultados
    results = {
        'parquet': Path(parquet_path).name,
        'asset': asset.name,
        'total_bars': total_bars,
        'total_days': total_days,
        'warmup_bar': warmup_bar,
        'total_orders_submitted': total_orders_submitted,
        'total_orders_filled': total_orders_filled,
        'total_orders_expired': total_orders_expired,
        'total_trades': total_trades,
        'equity_final': equity,
        'max_drawdown': max_drawdown,
        'orphan_positions': orphan_positions,
        'indicator_errors': indicator_errors,
        'nan_inf_count': nan_inf_count,
        'equity_mismatch': equity_mismatch,
        'load_time_s': load_time,
        'process_time_s': process_time,
        'bars_per_second': total_bars / process_time if process_time > 0 else 0,
    }

    # === Imprimir resultados ===
    print(f"  [OK] Processamento concluído em {process_time:.2f}s")
    print(f"  [OK] Barras processadas: {total_bars:,}")
    print(f"  [OK] Dias processados: {total_days}")
    print(f"  [OK] Warm-up completo na barra: {warmup_bar}")
    print(f"  [OK] Velocidade: {results['bars_per_second']:,.0f} barras/segundo")
    print(f"  ---")
    print(f"  Ordens submetidas: {total_orders_submitted}")
    print(f"  Ordens preenchidas: {total_orders_filled}")
    print(f"  Ordens expiradas/canceladas: {total_orders_expired}")
    print(f"  Trades fechados: {total_trades}")
    print(f"  ---")
    print(f"  Equity final: R$ {equity:,.2f}")
    print(f"  Max Drawdown: R$ {max_drawdown:,.2f}")
    print(f"  ---")

    # === Verificações de integridade ===
    checks_passed = 0
    checks_total = 5

    if orphan_positions == 0:
        print(f"  ✅ CHECK 1/5: Nenhuma posição órfã")
        checks_passed += 1
    else:
        print(f"  ❌ CHECK 1/5: {orphan_positions} posições órfãs detectadas!")

    if nan_inf_count == 0:
        print(f"  ✅ CHECK 2/5: Nenhum NaN/Inf nos indicadores")
        checks_passed += 1
    else:
        print(f"  ❌ CHECK 2/5: {nan_inf_count} valores NaN/Inf detectados!")

    if not equity_mismatch:
        print(f"  ✅ CHECK 3/5: Equity = soma dos trades (consistência)")
        checks_passed += 1
    else:
        print(f"  ❌ CHECK 3/5: Equity inconsistente! ({equity:.2f} vs {equity_check:.2f})")

    if total_trades > 0:
        print(f"  ✅ CHECK 4/5: Trades foram gerados ({total_trades})")
        checks_passed += 1
    else:
        print(f"  ❌ CHECK 4/5: Nenhum trade gerado!")

    if total_bars > 0 and total_days > 0:
        avg_bars_per_day = total_bars / total_days
        if 50 <= avg_bars_per_day <= 120:
            print(f"  ✅ CHECK 5/5: Média de barras/dia plausível ({avg_bars_per_day:.1f})")
            checks_passed += 1
        else:
            print(f"  ❌ CHECK 5/5: Média de barras/dia suspeita ({avg_bars_per_day:.1f})")
    else:
        print(f"  ❌ CHECK 5/5: Sem barras ou dias!")

    print(f"\n  RESULTADO: {checks_passed}/{checks_total} checks passaram")
    results['checks_passed'] = checks_passed
    results['checks_total'] = checks_total

    return results


def main():
    """Executa o teste de integração contra todos os Parquets disponíveis."""
    print("=" * 70)
    print("  TESTE DE INTEGRAÇÃO — SPRINT 1 FRAMEWORK DE BACKTEST")
    print("  Data Engine + Execution Engine vs Dados Reais")
    print("=" * 70)

    parquets = [
        ('/home/ubuntu/projeto_trading/dados/m5/WIN_2024_M5.parquet', Asset.WIN),
        ('/home/ubuntu/projeto_trading/dados/m5/WDO_2024_M5.parquet', Asset.WDO),
        ('/home/ubuntu/projeto_trading/dados/m5/WIN_2023_M5.parquet', Asset.WIN),
        ('/home/ubuntu/projeto_trading/dados/m5/WDO_2023_M5.parquet', Asset.WDO),
        ('/home/ubuntu/projeto_trading/dados/m5/WIN_2025_M5.parquet', Asset.WIN),
        ('/home/ubuntu/projeto_trading/dados/m5/WDO_2025_M5.parquet', Asset.WDO),
        ('/home/ubuntu/projeto_trading/dados/m5/WIN_2026_M5.parquet', Asset.WIN),
        ('/home/ubuntu/projeto_trading/dados/m5/WDO_2026_M5.parquet', Asset.WDO),
    ]

    all_results = []
    total_checks_passed = 0
    total_checks = 0

    for parquet_path, asset in parquets:
        if Path(parquet_path).exists():
            result = run_integration_test(parquet_path, asset)
            all_results.append(result)
            total_checks_passed += result['checks_passed']
            total_checks += result['checks_total']
        else:
            print(f"\n  ⚠️  SKIP: {parquet_path} não encontrado")

    # === Resumo Final ===
    print(f"\n\n{'='*70}")
    print(f"  RESUMO FINAL")
    print(f"{'='*70}")
    print(f"  Parquets testados: {len(all_results)}")
    print(f"  Total de barras processadas: {sum(r['total_bars'] for r in all_results):,}")
    print(f"  Total de dias processados: {sum(r['total_days'] for r in all_results)}")
    print(f"  Total de trades gerados: {sum(r['total_trades'] for r in all_results)}")
    print(f"  Checks passaram: {total_checks_passed}/{total_checks}")
    print(f"  Tempo total: {sum(r['process_time_s'] for r in all_results):.2f}s")
    print(f"{'='*70}")

    if total_checks_passed == total_checks:
        print(f"\n  🎯 TODOS OS CHECKS PASSARAM — SPRINT 1 VALIDADO!")
    else:
        print(f"\n  ⚠️  ATENÇÃO: {total_checks - total_checks_passed} checks falharam!")

    return all_results


if __name__ == "__main__":
    results = main()
