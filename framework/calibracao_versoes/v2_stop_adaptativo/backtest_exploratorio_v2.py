"""
Backtest Exploratório v2 — Stop Adaptativo + Trailing BE
=========================================================
Roda as 4 estratégias (SM1-SM4) com a nova lógica de gestão de posição:
- Stop calculado dinamicamente: max(ATR_10 × mult_atr, range_barra × mult_range)
- Trailing Breakeven: move stop para entrada quando MFE >= trail_trigger × risco
- Sem alvo fixo: saída apenas por trailing BE + time stop

Abordagem: Intercepta as ordens DEPOIS que a estratégia as gera e SOBRESCREVE
o stop_loss com o valor adaptativo. O alvo (take_profit) é removido (set to 0)
para que a saída seja controlada exclusivamente pelo trailing + time stop.

Autor: Manus e Fernando
Data: 21/07/2026
"""

import sys
import time
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset, Bar, Indicators, Order, OrderType, ExitReason, ContractSpecs
from engines.backtest_runner import BacktestRunner
from engines.data_engine import DataEngine
from strategies.sm1_a_classica import SM1Base
from strategies.sm2_trade_da_bunda import SM2Base
from strategies.sm3_momentum import SM3Base
from strategies.sm4_pedala_robinho import SM4Base

# ================================================================
# CONFIGURAÇÃO DO BACKTEST EXPLORATÓRIO
# ================================================================

# Parâmetros do Stop Adaptativo (Opção A — valores default do Manual)
V2_PARAMS = {
    'mult_atr': 1.0,       # Multiplicador do ATR_10
    'mult_range': 0.5,     # Multiplicador do range da barra gatilho
    'trail_trigger': 1.0,  # Trigger do trailing em múltiplos do risco (1R)
    'time_stop_bars': 20,  # Time stop em barras (100 min)
}

# Caminhos dos dados
DATA_PATHS = {
    Asset.WIN: '/home/ubuntu/projeto_trading/dados/m5/WIN_6MESES_REPRESENTATIVOS.parquet',
    Asset.WDO: '/home/ubuntu/projeto_trading/dados/m5/WDO_6MESES_REPRESENTATIVOS.parquet',
}

OUTPUT_DIR = Path('/home/ubuntu/projeto_trading/framework/backtest_exploratorio_v2_resultados')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ================================================================
# DEFINIÇÃO DAS INSTÂNCIAS
# ================================================================

ALL_INSTANCES = [
    # SM1 — A Clássica
    {'strategy_class': SM1Base, 'id': 'SM1_1_CLASSICA_TREND_WIN', 'name': 'SM1 Classica Trend WIN',
     'asset': Asset.WIN, 'params': {'regime_type': 'trend', 'gate_macro': False, 'gate_fluxo': False, 'emendada': False}},
    {'strategy_class': SM1Base, 'id': 'SM1_2_CLASSICA_TREND_WDO', 'name': 'SM1 Classica Trend WDO',
     'asset': Asset.WDO, 'params': {'regime_type': 'trend', 'gate_macro': False, 'gate_fluxo': False, 'emendada': False}},
    {'strategy_class': SM1Base, 'id': 'SM1_3_CLASSICA_CONSOL_WIN', 'name': 'SM1 Classica Range WIN',
     'asset': Asset.WIN, 'params': {'regime_type': 'consolidation', 'gate_macro': False, 'gate_fluxo': False, 'emendada': False}},
    {'strategy_class': SM1Base, 'id': 'SM1_4_CLASSICA_CONSOL_WDO', 'name': 'SM1 Classica Range WDO',
     'asset': Asset.WDO, 'params': {'regime_type': 'consolidation', 'gate_macro': False, 'gate_fluxo': False, 'emendada': False}},
    {'strategy_class': SM1Base, 'id': 'SM1_9_CLASSICA_EMENDADA_WIN', 'name': 'SM1 Emendada WIN',
     'asset': Asset.WIN, 'params': {'regime_type': 'trend', 'gate_macro': False, 'gate_fluxo': False, 'emendada': True}},
    {'strategy_class': SM1Base, 'id': 'SM1_10_CLASSICA_EMENDADA_WDO', 'name': 'SM1 Emendada WDO',
     'asset': Asset.WDO, 'params': {'regime_type': 'trend', 'gate_macro': False, 'gate_fluxo': False, 'emendada': True}},
    
    # SM2 — Trade da Bunda
    {'strategy_class': SM2Base, 'id': 'SM2_1_TDB_TREND_WIN', 'name': 'SM2 TDB Trend WIN',
     'asset': Asset.WIN, 'params': {'regime_type': 'trend'}},
    {'strategy_class': SM2Base, 'id': 'SM2_2_TDB_TREND_WDO', 'name': 'SM2 TDB Trend WDO',
     'asset': Asset.WDO, 'params': {'regime_type': 'trend'}},
    {'strategy_class': SM2Base, 'id': 'SM2_3_TDB_CONSOL_WIN', 'name': 'SM2 TDB Consol WIN',
     'asset': Asset.WIN, 'params': {'regime_type': 'consolidation'}},
    {'strategy_class': SM2Base, 'id': 'SM2_4_TDB_CONSOL_WDO', 'name': 'SM2 TDB Consol WDO',
     'asset': Asset.WDO, 'params': {'regime_type': 'consolidation'}},
    
    # SM3 — Momentum
    {'strategy_class': SM3Base, 'id': 'SM3_1_MOMENTUM_VOLTADINHA_WIN', 'name': 'SM3 Voltadinha WIN',
     'asset': Asset.WIN, 'params': {'entry_type': 'voltadinha', 'lotes_clonados': False}},
    {'strategy_class': SM3Base, 'id': 'SM3_2_MOMENTUM_VOLTADINHA_WDO', 'name': 'SM3 Voltadinha WDO',
     'asset': Asset.WDO, 'params': {'entry_type': 'voltadinha', 'lotes_clonados': False}},
    {'strategy_class': SM3Base, 'id': 'SM3_3_MOMENTUM_SUSTO_WIN', 'name': 'SM3 Susto WIN',
     'asset': Asset.WIN, 'params': {'entry_type': 'susto', 'lotes_clonados': False}},
    {'strategy_class': SM3Base, 'id': 'SM3_4_MOMENTUM_SUSTO_WDO', 'name': 'SM3 Susto WDO',
     'asset': Asset.WDO, 'params': {'entry_type': 'susto', 'lotes_clonados': False}},
    {'strategy_class': SM3Base, 'id': 'SM3_5_MOMENTUM_CLONADOS_WIN', 'name': 'SM3 Clonados WIN',
     'asset': Asset.WIN, 'params': {'entry_type': 'susto', 'lotes_clonados': True}},
    
    # SM4 — Pedala Robinho
    {'strategy_class': SM4Base, 'id': 'SM4_1_PEDALA_RANGE_WIN', 'name': 'SM4 Pedala Range WIN',
     'asset': Asset.WIN, 'params': {'gate_absorcao': False}},
    {'strategy_class': SM4Base, 'id': 'SM4_2_PEDALA_RANGE_WDO', 'name': 'SM4 Pedala Range WDO',
     'asset': Asset.WDO, 'params': {'gate_absorcao': False}},
    {'strategy_class': SM4Base, 'id': 'SM4_3_PEDALA_ABSORCAO_WIN', 'name': 'SM4 Pedala Absorcao WIN',
     'asset': Asset.WIN, 'params': {'gate_absorcao': True}},
    {'strategy_class': SM4Base, 'id': 'SM4_4_PEDALA_ABSORCAO_WDO', 'name': 'SM4 Pedala Absorcao WDO',
     'asset': Asset.WDO, 'params': {'gate_absorcao': True}},
]


# ================================================================
# CLASSE: BacktestRunnerV2 (Wrapper com Stop Adaptativo)
# ================================================================

class BacktestRunnerV2(BacktestRunner):
    """
    Extensão do BacktestRunner que intercepta ordens e aplica:
    1. Stop Adaptativo (sobrescreve o stop da estratégia)
    2. Trailing BE automático (sem alvo fixo)
    
    A estratégia continua gerando sinais normalmente — apenas a gestão
    de posição é substituída pela lógica v2.
    """
    
    def __init__(self, config: dict, v2_params: dict):
        super().__init__(config)
        self.mult_atr = v2_params['mult_atr']
        self.mult_range = v2_params['mult_range']
        self.trail_trigger = v2_params['trail_trigger']
        self.v2_time_stop = v2_params['time_stop_bars']
        
        # Sobrescrever time_stop nas strategies
        for strategy in self.strategies:
            strategy.time_stop_bars = self.v2_time_stop
            # Injetar trailing_trigger_r nos params para o _apply_trailing existente
            strategy.parameters['trailing_trigger_r'] = self.trail_trigger
    
    def run(self) -> dict:
        """
        Executa o backtest com interceptação de ordens.
        Sobrescreve o run() para adicionar o hook de interceptação.
        """
        import time as time_module
        from core.models import State
        
        self._start_time = time_module.time()
        
        # Carregar dados
        self.data_engine.load()
        
        # === LOOP PRINCIPAL ===
        for bar, indicators, is_day_start, is_day_end in self.data_engine.iterate_bars():
            self._current_bar = bar
            self._current_indicators = indicators
            self._total_bars_processed += 1
            
            # --- PASSO 0: Início de Dia ---
            if is_day_start:
                self._on_day_start(bar.bar_date)
            
            # --- PASSO 1: Execution Engine resolve ordens pendentes ---
            trades_closed, orders_filled = self.exec_engine.process_bar(bar)
            
            # --- PASSO 2: Callbacks para strategies (fills) ---
            for order in orders_filled:
                strategy = self._get_strategy(order.instance_id)
                if strategy:
                    position = self._find_position_for_order(order)
                    if position:
                        strategy.position = position
                        strategy.on_order_filled(order, position.entry_price)
                        self.portfolio_manager.on_position_opened(position)
                    strategy._active_orders = [
                        o for o in strategy._active_orders if o.id != order.id
                    ]
            
            # --- PASSO 3: Callbacks para strategies (trades fechados) ---
            for trade in trades_closed:
                strategy = self._get_strategy(trade.instance_id)
                if strategy:
                    strategy.on_position_closed(trade)
                self.portfolio_manager.on_trade_closed(trade)
                self._register_trade(trade)
            
            # --- PASSO 4: Verificar expiração de ordens ---
            self._check_order_expirations()
            
            # --- PASSO 5: Atualizar contadores + TRAILING BE ---
            for strategy in self.strategies:
                if strategy.is_positioned():
                    strategy._tick_bars_since_entry()
                    strategy._update_excursions(bar)
                    
                    # TRAILING BE (v2) — usa o método existente do runner
                    self._apply_trailing(strategy, bar)
                    
                    # TIME STOP
                    if strategy._check_time_stop():
                        self._force_close_strategy(strategy, ExitReason.TIME_STOP)
            
            # --- PASSO 6: Chamar on_bar() + INTERCEPTAR ORDENS ---
            if indicators.warmup_complete:
                for strategy in self.strategies:
                    strategy._set_warmup_complete(True)
                
                all_new_orders = []
                for strategy in self.strategies:
                    strategy.on_bar(bar, indicators)
                    new_orders = strategy._collect_pending_orders()
                    
                    # === INTERCEPTAÇÃO v2: Sobrescrever stop e remover alvo ===
                    for order in new_orders:
                        # Só interceptar ordens de ENTRADA (não ordens de close)
                        if hasattr(order, '_exit_reason'):
                            continue  # É uma ordem de fechamento, não interceptar
                        
                        # Calcular stop adaptativo
                        stop_adaptativo = self._calc_stop_v2(bar, indicators)
                        
                        # Aplicar stop adaptativo
                        if order.direction == 1:  # Long
                            # Stop abaixo da entrada
                            if order.order_type == OrderType.MARKET:
                                # MARKET: entrada no close da barra
                                ref_price = bar.close
                            else:
                                # LIMIT/STOP: entrada no price da ordem
                                ref_price = order.price
                            order.stop_loss = ref_price - stop_adaptativo
                        else:  # Short
                            if order.order_type == OrderType.MARKET:
                                ref_price = bar.close
                            else:
                                ref_price = order.price
                            order.stop_loss = ref_price + stop_adaptativo
                        
                        # Remover alvo fixo — saída será por trailing + time stop
                        order.take_profit = 0.0
                    
                    all_new_orders.extend(new_orders)
                
                # --- PASSO 7: Portfolio Manager avalia ordens ---
                if all_new_orders:
                    context = {'current_bar': bar, 'indicators': indicators}
                    decisions = self.portfolio_manager.evaluate_orders(all_new_orders, context)
                    
                    for decision in decisions:
                        if decision.approved:
                            order = decision.order
                            if decision.adjusted_qty > 0:
                                order.qty = decision.adjusted_qty
                            order.created_bar = bar.bar_number
                            self.exec_engine.submit_order(order)
                            strategy = self._get_strategy(order.instance_id)
                            if strategy:
                                strategy._active_orders.append(order)
                        else:
                            strategy = self._get_strategy(decision.order.instance_id)
                            if strategy and strategy.state == State.ARMED:
                                strategy.state = State.IDLE
            
            # --- PASSO 8: Fim de Dia ---
            if is_day_end:
                self._on_day_end(bar)
        
        # === FIM DO LOOP ===
        self._end_time = time_module.time()
        return self._compile_results()
    
    def _calc_stop_v2(self, bar: Bar, indicators: Indicators) -> float:
        """Calcula o stop adaptativo usando a fórmula v2."""
        # Componente 1: ATR_10
        atr_value = indicators.atr_10 if indicators.atr_10 > 0 else indicators.atr_14
        stop_atr = atr_value * self.mult_atr
        
        # Componente 2: Range da barra gatilho
        range_gatilho = bar.high - bar.low
        stop_range = range_gatilho * self.mult_range
        
        # Stop = max dos dois
        stop_pts = max(stop_atr, stop_range)
        
        # Arredondar para tick size
        tick = ContractSpecs.get_specs(self.asset)['tick_size']
        stop_pts = round(stop_pts / tick) * tick
        
        # Garantir mínimo
        if stop_pts < tick:
            stop_pts = tick
        
        return stop_pts


# ================================================================
# EXECUÇÃO PRINCIPAL
# ================================================================

def run_single_instance(instance_cfg: dict, v2_params: dict) -> dict:
    """Roda um backtest v2 para uma única instância."""
    asset = instance_cfg['asset']
    parquet_path = DATA_PATHS[asset]
    
    # Criar strategy
    strategy_class = instance_cfg['strategy_class']
    config = {
        'id': instance_cfg['id'],
        'asset': asset,
        'lot_size': 1,
        'max_daily_trades': 3 if instance_cfg['params'].get('emendada', False) else 2,
        'time_stop_bars': v2_params['time_stop_bars'],
        'allowed_directions': [1, -1],
        'description': instance_cfg['name'],
        'params': {**instance_cfg['params'], 'trailing_trigger_r': v2_params['trail_trigger']},
    }
    
    strategy = strategy_class(config)
    
    # Criar runner v2
    runner_config = {
        'parquet_path': parquet_path,
        'asset': asset,
        'strategies': [strategy],
        'verbose': False,
    }
    
    runner = BacktestRunnerV2(runner_config, v2_params)
    
    # Rodar
    t0 = time.time()
    results = runner.run()
    elapsed = time.time() - t0
    
    return {
        'instance_id': instance_cfg['id'],
        'name': instance_cfg['name'],
        'asset': asset.value,
        'profit_factor': results.get('profit_factor', 0),
        'total_trades': results.get('total_trades', 0),
        'win_rate': results.get('win_rate', 0),
        'equity_final': results.get('equity_final', 0),
        'avg_win': results.get('avg_win', 0),
        'avg_loss': results.get('avg_loss', 0),
        'max_drawdown': results.get('max_drawdown', 0),
        'elapsed_s': round(elapsed, 1),
    }


def main():
    print("=" * 70)
    print("BACKTEST EXPLORATÓRIO v2 — STOP ADAPTATIVO + TRAILING BE")
    print("=" * 70)
    print(f"\nParâmetros v2:")
    print(f"  mult_atr = {V2_PARAMS['mult_atr']}")
    print(f"  mult_range = {V2_PARAMS['mult_range']}")
    print(f"  trail_trigger = {V2_PARAMS['trail_trigger']}R")
    print(f"  time_stop = {V2_PARAMS['time_stop_bars']} barras")
    print(f"\nInstâncias: {len(ALL_INSTANCES)}")
    print(f"Início: {datetime.now().strftime('%H:%M:%S')}")
    print("-" * 70, flush=True)
    
    all_results = []
    
    for i, instance in enumerate(ALL_INSTANCES, 1):
        print(f"\n[{i}/{len(ALL_INSTANCES)}] {instance['name']}...", end=" ", flush=True)
        
        try:
            result = run_single_instance(instance, V2_PARAMS)
            all_results.append(result)
            
            pf = result['profit_factor']
            trades = result['total_trades']
            wr = result['win_rate']
            pnl = result['equity_final']
            elapsed = result['elapsed_s']
            
            status = "✓" if pf >= 1.30 and trades >= 15 else "✗"
            print(f"{status} PF={pf:.2f} | Trades={trades} | WR={wr:.1%} | PnL=R${pnl:.0f} | {elapsed}s", flush=True)
            
        except Exception as e:
            print(f"ERRO: {e}", flush=True)
            all_results.append({
                'instance_id': instance['id'],
                'name': instance['name'],
                'asset': instance['asset'].value,
                'error': str(e),
            })
    
    # === SALVAR RESULTADOS ===
    output_file = OUTPUT_DIR / 'resultados_exploratorio_v2.json'
    with open(output_file, 'w') as f:
        json.dump({
            'params': V2_PARAMS,
            'timestamp': datetime.now().isoformat(),
            'results': all_results,
        }, f, indent=2)
    
    # === RESUMO ===
    print("\n" + "=" * 70)
    print("RESUMO — BACKTEST EXPLORATÓRIO v2")
    print("=" * 70)
    
    valid_results = [r for r in all_results if 'error' not in r and r['total_trades'] > 0]
    
    print(f"\n{'Instância':<35} {'PF':>6} {'Trades':>7} {'WR':>7} {'PnL':>10} {'Status':>12}")
    print("-" * 80)
    
    for r in all_results:
        if 'error' in r:
            print(f"{r['name']:<35} {'ERRO':>6}")
            continue
        
        pf = r['profit_factor']
        trades = r['total_trades']
        wr = r['win_rate']
        pnl = r['equity_final']
        
        if trades < 5:
            status = "SEM_TRADES"
        elif pf >= 1.50:
            status = "EXCELENTE"
        elif pf >= 1.30:
            status = "BOM"
        elif pf >= 1.10:
            status = "MARGINAL"
        else:
            status = "RUIM"
        
        print(f"{r['name']:<35} {pf:>6.2f} {trades:>7} {wr:>6.1%} {pnl:>9.0f} {status:>12}")
    
    # Estatísticas gerais
    if valid_results:
        avg_pf = sum(r['profit_factor'] for r in valid_results) / len(valid_results)
        total_trades = sum(r['total_trades'] for r in valid_results)
        total_pnl = sum(r['equity_final'] for r in valid_results)
        aprovadas = len([r for r in valid_results if r['profit_factor'] >= 1.30 and r['total_trades'] >= 15])
        
        print(f"\n{'='*80}")
        print(f"PF Médio: {avg_pf:.2f} | Total Trades: {total_trades} | PnL Total: R${total_pnl:.0f}")
        print(f"Instâncias com PF >= 1.30 e Trades >= 15: {aprovadas}/{len(valid_results)}")
    
    print(f"\nResultados salvos em: {output_file}")
    print(f"Fim: {datetime.now().strftime('%H:%M:%S')}")


if __name__ == '__main__':
    main()
