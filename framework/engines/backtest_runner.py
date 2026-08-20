"""
BacktestRunner — O Orquestrador Central do Framework.
======================================================
Conforme Blueprint V4, Capítulo 3 (Fluxo de Execução Barra a Barra).

O BacktestRunner é o maestro que coordena todos os componentes:
1. Data Engine → fornece barras e indicadores.
2. Strategies → recebem on_bar() e emitem ordens.
3. Portfolio Manager → avalia e aprova/rejeita ordens.
4. Execution Engine → preenche ordens aprovadas e gerencia posições.

Sequência EXATA por barra (conforme Blueprint):
1. Data Engine atualiza Bar + Indicadores.
2. Execution Engine resolve ordens pendentes (fills, stops, alvos).
3. Callbacks são disparados para as strategies (on_order_filled, on_position_closed).
4. Strategies recebem on_bar() e emitem novas ordens.
5. Portfolio Manager avalia as novas ordens.
6. Ordens aprovadas entram na fila PENDING para a próxima barra.
"""

import sys
import time as time_module
from typing import List, Dict, Optional, Tuple
from datetime import date, time, datetime
from pathlib import Path

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason, ContractSpecs
)
from engines.data_engine import DataEngine
from engines.execution_engine import ExecutionEngine
from engines.portfolio_manager import PortfolioManager, OrderDecision
from strategies.base_strategy import BaseStrategy


class BacktestRunner:
    """
    Orquestrador central que executa o backtest completo.
    
    Conecta:
    - DataEngine (dados e indicadores)
    - ExecutionEngine (ordens e posições)
    - PortfolioManager (arbitragem)
    - Strategies (lógica de trading)
    """

    def __init__(self, config: dict):
        """
        Args:
            config: Dicionário com:
                - 'parquet_path': str — Caminho para o Parquet M5.
                - 'asset': Asset — WIN ou WDO.
                - 'strategies': List[BaseStrategy] — Instâncias de estratégia.
                - 'portfolio_config': dict — Config do Portfolio Manager (opcional).
                - 'verbose': bool — Imprimir progresso (default False).
                - 'log_decisions': bool — Logar decisões do PM (default False).
        """
        # === Configuração ===
        self.parquet_path: str = config['parquet_path']
        self.asset: Asset = config['asset']
        self.verbose: bool = config.get('verbose', False)
        self.log_decisions: bool = config.get('log_decisions', False)
        
        # === Instanciar Engines ===
        self.data_engine = DataEngine(self.parquet_path, self.asset)
        self.exec_engine = ExecutionEngine(self.asset)
        self.portfolio_manager = PortfolioManager(config.get('portfolio_config', {}))
        
        # === Registrar Strategies ===
        self.strategies: List[BaseStrategy] = config.get('strategies', [])
        for strategy in self.strategies:
            strategy._set_engine(self.exec_engine)
            strategy._set_runner(self)
            self.portfolio_manager.register_strategy(strategy)
        
        # === Estado do Runner ===
        self._current_bar: Optional[Bar] = None
        self._current_indicators: Optional[Indicators] = None
        self._current_date: Optional[date] = None
        self._total_bars_processed: int = 0
        self._total_days_processed: int = 0
        
        # === Métricas Globais ===
        self._all_trades: List[Trade] = []
        self._equity_curve: List[float] = []
        self._equity: float = 0.0
        self._max_equity: float = 0.0
        self._max_drawdown: float = 0.0
        
        # === Performance ===
        self._start_time: float = 0.0
        self._end_time: float = 0.0

    # ================================================================
    # INTERFACE PÚBLICA
    # ================================================================

    def run(self) -> dict:
        """
        Executa o backtest completo.
        
        Returns:
            Dicionário com métricas finais:
            - total_bars, total_days, total_trades
            - equity_final, max_drawdown
            - win_rate, profit_factor, avg_trade
            - time_elapsed_s, bars_per_second
        """
        self._start_time = time_module.time()
        
        # Carregar dados
        self.data_engine.load()
        
        if self.verbose:
            print(f"[Runner] Dados carregados: {self.parquet_path}")
            print(f"[Runner] Estratégias registradas: {len(self.strategies)}")
        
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
                    # Criar Position e atribuir à strategy
                    position = self._find_position_for_order(order)
                    if position:
                        strategy.position = position
                        strategy.on_order_filled(order, position.entry_price)
                        # Notificar PM
                        self.portfolio_manager.on_position_opened(position)
                    # Remover da lista de ordens ativas da strategy
                    strategy._active_orders = [
                        o for o in strategy._active_orders if o.id != order.id
                    ]
            
            # --- PASSO 3: Callbacks para strategies (trades fechados) ---
            for trade in trades_closed:
                strategy = self._get_strategy(trade.instance_id)
                if strategy:
                    strategy.on_position_closed(trade)
                # Notificar PM
                self.portfolio_manager.on_trade_closed(trade)
                # Registrar no Runner
                self._register_trade(trade)
            
            # --- PASSO 4: Verificar expiração de ordens ---
            self._check_order_expirations()
            
            # --- PASSO 5: Atualizar contadores das strategies posicionadas ---
            for strategy in self.strategies:
                if strategy.is_positioned():
                    strategy._tick_bars_since_entry()
                    strategy._update_excursions(bar)
                    
                    # Aplicar trailing stop automático (se configurado)
                    self._apply_trailing(strategy, bar)
                    
                    # Verificar time stop
                    if strategy._check_time_stop():
                        self._force_close_strategy(strategy, ExitReason.TIME_STOP)
            
            # --- PASSO 6: Chamar on_bar() nas strategies (APENAS se warmup completo) ---
            if indicators.warmup_complete:
                # Setar flag de warmup em todas as strategies
                for strategy in self.strategies:
                    strategy._set_warmup_complete(True)
                
                # Coletar ordens de todas as strategies
                all_new_orders: List[Order] = []
                
                for strategy in self.strategies:
                    strategy.on_bar(bar, indicators)
                    new_orders = strategy._collect_pending_orders()
                    all_new_orders.extend(new_orders)
                
                # --- PASSO 7: Portfolio Manager avalia ordens ---
                if all_new_orders:
                    context = {
                        'current_bar': bar,
                        'indicators': indicators,
                    }
                    decisions = self.portfolio_manager.evaluate_orders(all_new_orders, context)
                    
                    # Submeter ordens aprovadas ao Execution Engine
                    for decision in decisions:
                        if decision.approved:
                            order = decision.order
                            # Aplicar qty ajustada se houver
                            if decision.adjusted_qty > 0:
                                order.qty = decision.adjusted_qty
                            # Registrar bar de criação
                            order.created_bar = bar.bar_number
                            # Submeter ao Execution Engine
                            self.exec_engine.submit_order(order)
                            # Registrar na strategy
                            strategy = self._get_strategy(order.instance_id)
                            if strategy:
                                strategy._active_orders.append(order)
                        else:
                            # Ordem rejeitada — notificar strategy
                            strategy = self._get_strategy(decision.order.instance_id)
                            if strategy and strategy.state == State.ARMED:
                                strategy.state = State.IDLE
                            
                            if self.log_decisions:
                                print(f"  [PM] REJEITADA: {decision.order.instance_id} — {decision.reason}")
            
            # --- PASSO 8: Fim de Dia ---
            if is_day_end:
                self._on_day_end(bar)
        
        # === FIM DO LOOP ===
        self._end_time = time_module.time()
        
        return self._compile_results()

    def execute_handoff(self, source_id: str, target_id: str, position: Position) -> None:
        """
        Executa a transferência de posição de uma instância para outra.
        Usado no mecanismo SM7 → SM12.
        """
        source = self._get_strategy(source_id)
        target = self._get_strategy(target_id)
        
        if source and target:
            # Transferir posição
            target.position = position
            target.position.instance_id = target_id
            target.state = State.POSITIONED
            target._bars_since_entry = source._bars_since_entry
            target._mfe = source._mfe
            target._mae = source._mae
            
            # Limpar source
            source.position = None
            source.state = State.IDLE
            source._bars_since_entry = 0
            
            if self.verbose:
                print(f"  [Handoff] {source_id} → {target_id}")

    # ================================================================
    # MÉTODOS INTERNOS
    # ================================================================

    def _on_day_start(self, current_date: date) -> None:
        """Processa início de dia."""
        self._total_days_processed += 1
        self._current_date = current_date
        
        # Notificar PM
        self.portfolio_manager.on_day_start(current_date)
        
        # Notificar strategies
        for strategy in self.strategies:
            strategy.on_day_start(current_date)
        
        # Resetar Execution Engine (cancelar ordens pendentes do dia anterior)
        self.exec_engine.cancel_all_pending()
        
        if self.verbose and self._total_days_processed % 50 == 0:
            print(f"  [Runner] Dia {self._total_days_processed}: {current_date} | Equity: R$ {self._equity:,.2f}")

    def _on_day_end(self, bar: Bar) -> None:
        """Processa fim de dia."""
        # Notificar strategies (que vão chamar close_position se necessário)
        for strategy in self.strategies:
            strategy.on_day_end(bar.bar_date)
        
        # Coletar ordens de fechamento geradas pelas strategies
        close_orders = []
        for strategy in self.strategies:
            close_orders.extend(strategy._collect_pending_orders())
        
        # Forçar fechamento de posições que ainda estão abertas
        eod_trades = self.exec_engine.force_close_all(bar, ExitReason.END_OF_DAY)
        for trade in eod_trades:
            strategy = self._get_strategy(trade.instance_id)
            if strategy:
                strategy.on_position_closed(trade)
            self.portfolio_manager.on_trade_closed(trade)
            self._register_trade(trade)
        
        # Cancelar ordens pendentes
        self.exec_engine.cancel_all_pending()
        
        # Limpar ordens ativas das strategies
        for strategy in self.strategies:
            strategy._active_orders = []
            if strategy.state == State.ARMED:
                strategy.state = State.IDLE
        
        # Notificar PM
        self.portfolio_manager.on_day_end(bar.bar_date)

    def _check_order_expirations(self) -> None:
        """Verifica e processa expiração de ordens por bars_valid."""
        expired_orders = []
        for order in self.exec_engine.pending_orders[:]:
            if order.bars_valid > 0:
                order.bars_elapsed += 1
                if order.bars_elapsed >= order.bars_valid:
                    order.status = OrderStatus.EXPIRED
                    expired_orders.append(order)
                    self.exec_engine.pending_orders.remove(order)
        
        # Notificar strategies
        for order in expired_orders:
            strategy = self._get_strategy(order.instance_id)
            if strategy:
                strategy.on_order_expired(order)
                strategy._active_orders = [
                    o for o in strategy._active_orders if o.id != order.id
                ]

    def _force_close_strategy(self, strategy: BaseStrategy, reason: ExitReason) -> None:
        """Força o fechamento da posição de uma strategy específica."""
        if strategy.position is None:
            return
        
        bar = self._current_bar
        if bar is None:
            return
        
        # Criar trade de fechamento
        trade = self.exec_engine._create_trade(
            strategy.position, bar.close, reason, bar
        )
        
        if trade:
            # Remover posição do exec engine
            self.exec_engine.active_positions = [
                p for p in self.exec_engine.active_positions
                if p.instance_id != strategy.instance_id
            ]
            
            # Notificar strategy
            strategy.on_position_closed(trade)
            
            # Notificar PM
            self.portfolio_manager.on_trade_closed(trade)
            
            # Registrar
            self._register_trade(trade)

    def _find_position_for_order(self, order: Order) -> Optional[Position]:
        """Encontra a posição criada pelo Execution Engine para uma ordem preenchida."""
        for pos in self.exec_engine.active_positions:
            if pos.order_id == order.id:
                return pos
        return None

    def _get_strategy(self, instance_id: str) -> Optional[BaseStrategy]:
        """Busca uma strategy pelo instance_id."""
        for strategy in self.strategies:
            if strategy.instance_id == instance_id:
                return strategy
        return None

    def _register_trade(self, trade: Trade) -> None:
        """Registra um trade nas métricas globais."""
        self._all_trades.append(trade)
        self._equity += trade.net_pnl
        self._equity_curve.append(self._equity)
        
        if self._equity > self._max_equity:
            self._max_equity = self._equity
        
        dd = self._max_equity - self._equity
        if dd > self._max_drawdown:
            self._max_drawdown = dd

    def _apply_trailing(self, strategy: BaseStrategy, bar: Bar) -> None:
        """
        Aplica trailing stop automático baseado em R múltiplos.
        
        Quando o preço atinge N×R a favor (onde R = risco inicial = |entry - stop_original|),
        move o stop para breakeven (entry_price).
        
        O parâmetro 'trailing_trigger_r' vem do config da strategy:
        - 0 = trailing desligado
        - 1.0 = move stop para breakeven quando MFE >= 1R
        - 1.5 = move stop para breakeven quando MFE >= 1.5R
        - 2.0 = move stop para breakeven quando MFE >= 2R
        """
        pos = strategy.position
        if pos is None:
            return
        
        # Obter parâmetro de trailing do config da strategy
        trailing_trigger = strategy.parameters.get('trailing_trigger_r', 0)
        if trailing_trigger <= 0:
            return
        
        # Calcular risco inicial (1R)
        original_stop = pos.original_stop_loss
        if original_stop == 0:
            original_stop = pos.stop_loss  # Fallback
        
        risk_1r = abs(pos.entry_price - original_stop)
        if risk_1r <= 0:
            return
        
        # Calcular MFE atual em pontos
        if pos.direction == 1:  # Long
            current_mfe = bar.high - pos.entry_price
        else:  # Short
            current_mfe = pos.entry_price - bar.low
        
        # Verificar se atingiu o trigger
        if current_mfe >= risk_1r * trailing_trigger:
            # Mover stop para breakeven (entry_price)
            new_stop = pos.entry_price
            
            # Só mover se for um aperto (não afastar)
            if pos.direction == 1:  # Long
                if new_stop > pos.stop_loss:
                    self.exec_engine.update_position_stop(strategy.instance_id, new_stop)
                    pos.stop_loss = new_stop
            else:  # Short
                if new_stop < pos.stop_loss:
                    self.exec_engine.update_position_stop(strategy.instance_id, new_stop)
                    pos.stop_loss = new_stop

    # ================================================================
    # COMPILAÇÃO DE RESULTADOS
    # ================================================================

    def _compile_results(self) -> dict:
        """Compila todas as métricas finais do backtest."""
        elapsed = self._end_time - self._start_time
        
        # Métricas básicas
        total_trades = len(self._all_trades)
        wins = [t for t in self._all_trades if t.net_pnl > 0]
        losses = [t for t in self._all_trades if t.net_pnl <= 0]
        
        win_rate = len(wins) / total_trades if total_trades > 0 else 0.0
        
        gross_profit = sum(t.net_pnl for t in wins) if wins else 0.0
        gross_loss = abs(sum(t.net_pnl for t in losses)) if losses else 0.0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        avg_trade = self._equity / total_trades if total_trades > 0 else 0.0
        avg_win = gross_profit / len(wins) if wins else 0.0
        avg_loss = gross_loss / len(losses) if losses else 0.0
        payoff = avg_win / avg_loss if avg_loss > 0 else float('inf')
        
        return {
            # Contadores
            'total_bars': self._total_bars_processed,
            'total_days': self._total_days_processed,
            'total_trades': total_trades,
            'total_wins': len(wins),
            'total_losses': len(losses),
            
            # PnL
            'equity_final': self._equity,
            'max_drawdown': self._max_drawdown,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            
            # Métricas
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'avg_trade': avg_trade,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'payoff_ratio': payoff,
            
            # Performance
            'time_elapsed_s': elapsed,
            'bars_per_second': self._total_bars_processed / elapsed if elapsed > 0 else 0,
            
            # Dados brutos
            'trades': self._all_trades,
            'equity_curve': self._equity_curve,
        }

    # ================================================================
    # REPRESENTAÇÃO
    # ================================================================

    def __repr__(self) -> str:
        return (
            f"<BacktestRunner asset={self.asset.value} "
            f"strategies={len(self.strategies)} "
            f"bars={self._total_bars_processed}>"
        )
