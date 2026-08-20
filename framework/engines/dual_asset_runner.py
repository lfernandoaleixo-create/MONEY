"""
DualAssetRunner — O Cérebro do Sistema de Trading.
====================================================
Motor que sincroniza WIN e WDO barra a barra, permitindo que todas as
instâncias rodem simultaneamente com o Portfolio Manager arbitrando
conflitos em tempo real.

Diferenças em relação ao BacktestRunner:
1. Carrega DOIS DataEngines (WIN + WDO) com seus respectivos parquets.
2. Cria DOIS ExecutionEngines (um para cada ativo).
3. Mantém UM ÚNICO PortfolioManager (que arbitra entre WIN e WDO).
4. Itera barra a barra de forma sincronizada (mesmo índice = mesmo horário).
5. Coleta ordens de TODAS as instâncias e submete ao PM em lote único.

Premissa verificada: Os parquets WIN e WDO têm exatamente os mesmos
timestamps (13.824 barras, 128 dias, zero divergências).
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


class DualAssetRunner:
    """
    Orquestrador central do Cérebro que executa o backtest integrado
    com WIN e WDO simultaneamente.
    """

    def __init__(self, config: dict):
        """
        Args:
            config: Dicionário com:
                - 'parquet_win': str — Caminho para o Parquet M5 do WIN.
                - 'parquet_wdo': str — Caminho para o Parquet M5 do WDO.
                - 'strategies_win': List[BaseStrategy] — Instâncias WIN.
                - 'strategies_wdo': List[BaseStrategy] — Instâncias WDO.
                - 'portfolio_config': dict — Config do Portfolio Manager (opcional).
                - 'verbose': bool — Imprimir progresso (default False).
                - 'log_decisions': bool — Logar decisões do PM (default False).
        """
        # === Configuração ===
        self.parquet_win: str = config['parquet_win']
        self.parquet_wdo: str = config['parquet_wdo']
        self.verbose: bool = config.get('verbose', False)
        self.log_decisions: bool = config.get('log_decisions', False)

        # === Instanciar Engines (um par por ativo) ===
        self.data_engine_win = DataEngine(self.parquet_win, Asset.WIN)
        self.data_engine_wdo = DataEngine(self.parquet_wdo, Asset.WDO)
        self.exec_engine_win = ExecutionEngine(Asset.WIN)
        self.exec_engine_wdo = ExecutionEngine(Asset.WDO)

        # === UM ÚNICO Portfolio Manager (arbitra WIN + WDO) ===
        self.portfolio_manager = PortfolioManager(config.get('portfolio_config', {}))

        # === Registrar Strategies ===
        self.strategies_win: List[BaseStrategy] = config.get('strategies_win', [])
        self.strategies_wdo: List[BaseStrategy] = config.get('strategies_wdo', [])
        self.all_strategies: List[BaseStrategy] = self.strategies_win + self.strategies_wdo

        for strategy in self.strategies_win:
            strategy._set_engine(self.exec_engine_win)
            strategy._set_runner(self)
            self.portfolio_manager.register_strategy(strategy)

        for strategy in self.strategies_wdo:
            strategy._set_engine(self.exec_engine_wdo)
            strategy._set_runner(self)
            self.portfolio_manager.register_strategy(strategy)

        # === Estado do Runner ===
        self._current_bar_win: Optional[Bar] = None
        self._current_bar_wdo: Optional[Bar] = None
        self._current_indicators_win: Optional[Indicators] = None
        self._current_indicators_wdo: Optional[Indicators] = None
        self._current_date: Optional[date] = None
        self._total_bars_processed: int = 0
        self._total_days_processed: int = 0

        # === Buffer de Barras para Classificação de Regime (Etapa 6.5) ===
        self._bars_buffer_win: List[Bar] = []
        self._bars_buffer_wdo: List[Bar] = []
        self._BARS_BUFFER_SIZE: int = 30  # Mínimo para classify_regime

        # === Métricas Globais ===
        self._all_trades: List[Trade] = []
        self._trades_win: List[Trade] = []
        self._trades_wdo: List[Trade] = []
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
        Executa o backtest integrado WIN + WDO.

        Returns:
            Dicionário com métricas finais consolidadas e por ativo.
        """
        self._start_time = time_module.time()

        # Carregar dados
        self.data_engine_win.load()
        self.data_engine_wdo.load()

        if self.verbose:
            print(f"[DualRunner] Dados WIN: {self.parquet_win} ({self.data_engine_win.df.shape[0]} barras)")
            print(f"[DualRunner] Dados WDO: {self.parquet_wdo} ({self.data_engine_wdo.df.shape[0]} barras)")
            print(f"[DualRunner] Estratégias WIN: {len(self.strategies_win)}")
            print(f"[DualRunner] Estratégias WDO: {len(self.strategies_wdo)}")
            print(f"[DualRunner] Total instâncias: {len(self.all_strategies)}")

        # === LOOP PRINCIPAL SINCRONIZADO ===
        win_iterator = self.data_engine_win.iterate_bars()
        wdo_iterator = self.data_engine_wdo.iterate_bars()

        for (bar_win, ind_win, is_day_start_win, is_day_end_win), \
            (bar_wdo, ind_wdo, is_day_start_wdo, is_day_end_wdo) in zip(win_iterator, wdo_iterator):

            self._current_bar_win = bar_win
            self._current_bar_wdo = bar_wdo
            self._current_indicators_win = ind_win
            self._current_indicators_wdo = ind_wdo
            self._total_bars_processed += 1

            # Manter buffer circular de barras para classificação de regime
            self._bars_buffer_win.append(bar_win)
            if len(self._bars_buffer_win) > self._BARS_BUFFER_SIZE:
                self._bars_buffer_win.pop(0)
            self._bars_buffer_wdo.append(bar_wdo)
            if len(self._bars_buffer_wdo) > self._BARS_BUFFER_SIZE:
                self._bars_buffer_wdo.pop(0)

            # --- PASSO 0: Início de Dia ---
            if is_day_start_win:
                self._on_day_start(bar_win.bar_date)

            # --- PASSO 1: Execution Engines resolvem ordens pendentes ---
            trades_closed_win, orders_filled_win = self.exec_engine_win.process_bar(bar_win)
            trades_closed_wdo, orders_filled_wdo = self.exec_engine_wdo.process_bar(bar_wdo)

            # --- PASSO 2: Callbacks para strategies (fills) ---
            self._process_fills(orders_filled_win, self.exec_engine_win)
            self._process_fills(orders_filled_wdo, self.exec_engine_wdo)

            # --- PASSO 3: Callbacks para strategies (trades fechados) ---
            self._process_closed_trades(trades_closed_win, Asset.WIN)
            self._process_closed_trades(trades_closed_wdo, Asset.WDO)

            # --- PASSO 4: Verificar expiração de ordens ---
            self._check_order_expirations(self.exec_engine_win)
            self._check_order_expirations(self.exec_engine_wdo)

            # --- PASSO 5: Atualizar contadores das strategies posicionadas ---
            self._update_positioned_strategies(bar_win, bar_wdo)

            # --- PASSO 6: Chamar on_bar() nas strategies (APENAS se warmup completo) ---
            all_new_orders: List[Order] = []

            if ind_win.warmup_complete:
                for strategy in self.strategies_win:
                    strategy._set_warmup_complete(True)
                    strategy.on_bar(bar_win, ind_win)
                    new_orders = strategy._collect_pending_orders()
                    all_new_orders.extend(new_orders)

            if ind_wdo.warmup_complete:
                for strategy in self.strategies_wdo:
                    strategy._set_warmup_complete(True)
                    strategy.on_bar(bar_wdo, ind_wdo)
                    new_orders = strategy._collect_pending_orders()
                    all_new_orders.extend(new_orders)

            # --- PASSO 7: Portfolio Manager avalia TODAS as ordens juntas ---
            if all_new_orders:
                context = {
                    'current_bar_win': bar_win,
                    'current_bar_wdo': bar_wdo,
                    'indicators_win': ind_win,
                    'indicators_wdo': ind_wdo,
                    'current_bar': bar_win,  # Compatibilidade com PM existente
                    'indicators': ind_win,   # Compatibilidade com PM existente
                    'bars_buffer_win': list(self._bars_buffer_win),
                    'bars_buffer_wdo': list(self._bars_buffer_wdo),
                }
                decisions = self.portfolio_manager.evaluate_orders(all_new_orders, context)

                # Submeter ordens aprovadas ao ExecutionEngine CORRETO
                for decision in decisions:
                    if decision.approved:
                        order = decision.order
                        # Aplicar qty ajustada se houver
                        if decision.adjusted_qty > 0:
                            order.qty = decision.adjusted_qty
                        # Registrar bar de criação
                        order.created_bar = bar_win.bar_number

                        # Determinar qual ExecutionEngine recebe a ordem
                        strategy = self._get_strategy(order.instance_id)
                        if strategy:
                            if strategy.asset == Asset.WIN:
                                self.exec_engine_win.submit_order(order)
                            else:
                                self.exec_engine_wdo.submit_order(order)
                            strategy._active_orders.append(order)
                    else:
                        # Ordem rejeitada — notificar strategy
                        strategy = self._get_strategy(decision.order.instance_id)
                        if strategy and strategy.state == State.ARMED:
                            strategy.state = State.IDLE

                        if self.log_decisions:
                            print(f"  [PM] REJEITADA: {decision.order.instance_id} — {decision.reason}")

            # --- PASSO 8: Fim de Dia ---
            if is_day_end_win:
                self._on_day_end(bar_win, bar_wdo)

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
            target.position = position
            target.position.instance_id = target_id
            target.state = State.POSITIONED
            target._bars_since_entry = source._bars_since_entry
            target._mfe = source._mfe
            target._mae = source._mae

            source.position = None
            source.state = State.IDLE
            source._bars_since_entry = 0

            if self.verbose:
                print(f"  [Handoff] {source_id} → {target_id}")

    # ================================================================
    # MÉTODOS INTERNOS — PROCESSAMENTO DE FILLS E TRADES
    # ================================================================

    def _process_fills(self, orders_filled: List[Order], exec_engine: ExecutionEngine) -> None:
        """Processa ordens preenchidas e notifica strategies.
        
        IMPORTANTE: Verifica limite de exposição ANTES de registrar a posição.
        Se o fill viola o limite (ex: 2 WIN simultâneos), a posição é cancelada
        imediatamente (flat) e a ordem é descartada.
        """
        for order in orders_filled:
            strategy = self._get_strategy(order.instance_id)
            if strategy:
                # Encontrar a posição criada
                position = None
                for pos in exec_engine.active_positions:
                    if pos.order_id == order.id:
                        position = pos
                        break

                if position:
                    # === GATE DE EXPOSIÇÃO: Verificar se o fill viola limites ===
                    pm = self.portfolio_manager
                    if position.asset == Asset.WIN:
                        current_count = len(pm.state.win_positions)
                        max_allowed = pm.max_positions_win
                    else:
                        current_count = len(pm.state.wdo_positions)
                        max_allowed = pm.max_positions_wdo
                    
                    if current_count >= max_allowed:
                        # VIOLAÇÃO: Cancelar posição imediatamente (flat a mercado)
                        exec_engine.active_positions.remove(position)
                        # Cancelar ordens OCO irmãs desta instância
                        for o in exec_engine.pending_orders[:]:
                            if o.instance_id == order.instance_id and o.is_active():
                                o.status = OrderStatus.CANCELLED
                                exec_engine.pending_orders.remove(o)
                        # Resetar strategy para IDLE
                        strategy.position = None
                        strategy.state = State.IDLE
                        strategy._active_orders = [
                            o for o in strategy._active_orders if o.id != order.id
                        ]
                        continue
                    
                    # Fill aprovado — registrar normalmente
                    strategy.position = position
                    strategy.on_order_filled(order, position.entry_price)
                    self.portfolio_manager.on_position_opened(position)

                # Remover da lista de ordens ativas
                strategy._active_orders = [
                    o for o in strategy._active_orders if o.id != order.id
                ]

    def _process_closed_trades(self, trades_closed: List[Trade], asset: Asset) -> None:
        """Processa trades fechados e notifica strategies e PM."""
        for trade in trades_closed:
            strategy = self._get_strategy(trade.instance_id)
            if strategy:
                strategy.on_position_closed(trade)
            self.portfolio_manager.on_trade_closed(trade)
            self._register_trade(trade, asset)

    # ================================================================
    # MÉTODOS INTERNOS — EXPIRAÇÃO E TRAILING
    # ================================================================

    def _check_order_expirations(self, exec_engine: ExecutionEngine) -> None:
        """Verifica e processa expiração de ordens por bars_valid."""
        expired_orders = []
        for order in exec_engine.pending_orders[:]:
            if order.bars_valid > 0:
                order.bars_elapsed += 1
                if order.bars_elapsed >= order.bars_valid:
                    order.status = OrderStatus.EXPIRED
                    expired_orders.append(order)
                    exec_engine.pending_orders.remove(order)

        for order in expired_orders:
            strategy = self._get_strategy(order.instance_id)
            if strategy:
                strategy.on_order_expired(order)
                strategy._active_orders = [
                    o for o in strategy._active_orders if o.id != order.id
                ]

    def _update_positioned_strategies(self, bar_win: Bar, bar_wdo: Bar) -> None:
        """Atualiza contadores e aplica trailing para strategies posicionadas."""
        for strategy in self.all_strategies:
            if strategy.is_positioned():
                strategy._tick_bars_since_entry()

                # Determinar qual bar usar para excursões
                bar = bar_win if strategy.asset == Asset.WIN else bar_wdo
                strategy._update_excursions(bar)

                # Aplicar trailing stop automático
                self._apply_trailing(strategy, bar)

                # Verificar time stop
                if strategy._check_time_stop():
                    self._force_close_strategy(strategy, ExitReason.TIME_STOP)

    def _apply_trailing(self, strategy: BaseStrategy, bar: Bar) -> None:
        """
        Aplica trailing stop automático baseado em R múltiplos.
        Idêntico ao BacktestRunner original.
        """
        pos = strategy.position
        if pos is None:
            return

        trailing_trigger = strategy.parameters.get('trailing_trigger_r', 0)
        if trailing_trigger <= 0:
            return

        original_stop = pos.original_stop_loss
        if original_stop == 0:
            original_stop = pos.stop_loss

        risk_1r = abs(pos.entry_price - original_stop)
        if risk_1r <= 0:
            return

        if pos.direction == 1:
            current_mfe = bar.high - pos.entry_price
        else:
            current_mfe = pos.entry_price - bar.low

        if current_mfe >= risk_1r * trailing_trigger:
            new_stop = pos.entry_price
            exec_engine = self.exec_engine_win if strategy.asset == Asset.WIN else self.exec_engine_wdo

            if pos.direction == 1:
                if new_stop > pos.stop_loss:
                    exec_engine.update_position_stop(strategy.instance_id, new_stop)
                    pos.stop_loss = new_stop
            else:
                if new_stop < pos.stop_loss:
                    exec_engine.update_position_stop(strategy.instance_id, new_stop)
                    pos.stop_loss = new_stop

    def _force_close_strategy(self, strategy: BaseStrategy, reason: ExitReason) -> None:
        """Força o fechamento da posição de uma strategy específica."""
        if strategy.position is None:
            return

        bar = self._current_bar_win if strategy.asset == Asset.WIN else self._current_bar_wdo
        exec_engine = self.exec_engine_win if strategy.asset == Asset.WIN else self.exec_engine_wdo

        if bar is None:
            return

        trade = exec_engine._create_trade(
            strategy.position, bar.close, reason, bar
        )

        if trade:
            exec_engine.active_positions = [
                p for p in exec_engine.active_positions
                if p.instance_id != strategy.instance_id
            ]
            strategy.on_position_closed(trade)
            self.portfolio_manager.on_trade_closed(trade)
            self._register_trade(trade, strategy.asset)

    # ================================================================
    # MÉTODOS INTERNOS — DIA
    # ================================================================

    def _on_day_start(self, current_date: date) -> None:
        """Processa início de dia."""
        self._total_days_processed += 1
        self._current_date = current_date

        # Notificar PM
        self.portfolio_manager.on_day_start(current_date)

        # Notificar strategies
        for strategy in self.all_strategies:
            strategy.on_day_start(current_date)

        # Resetar Execution Engines
        self.exec_engine_win.cancel_all_pending()
        self.exec_engine_wdo.cancel_all_pending()

        if self.verbose and self._total_days_processed % 20 == 0:
            print(f"  [DualRunner] Dia {self._total_days_processed}: {current_date} | "
                  f"Equity: R$ {self._equity:,.2f} | Trades: {len(self._all_trades)}")

    def _on_day_end(self, bar_win: Bar, bar_wdo: Bar) -> None:
        """Processa fim de dia."""
        # Notificar strategies
        for strategy in self.all_strategies:
            strategy.on_day_end(bar_win.bar_date)

        # Coletar ordens de fechamento
        for strategy in self.all_strategies:
            strategy._collect_pending_orders()

        # Forçar fechamento de posições abertas — WIN
        eod_trades_win = self.exec_engine_win.force_close_all(bar_win, ExitReason.END_OF_DAY)
        for trade in eod_trades_win:
            strategy = self._get_strategy(trade.instance_id)
            if strategy:
                strategy.on_position_closed(trade)
            self.portfolio_manager.on_trade_closed(trade)
            self._register_trade(trade, Asset.WIN)

        # Forçar fechamento de posições abertas — WDO
        eod_trades_wdo = self.exec_engine_wdo.force_close_all(bar_wdo, ExitReason.END_OF_DAY)
        for trade in eod_trades_wdo:
            strategy = self._get_strategy(trade.instance_id)
            if strategy:
                strategy.on_position_closed(trade)
            self.portfolio_manager.on_trade_closed(trade)
            self._register_trade(trade, Asset.WDO)

        # Cancelar ordens pendentes
        self.exec_engine_win.cancel_all_pending()
        self.exec_engine_wdo.cancel_all_pending()

        # Limpar ordens ativas das strategies
        for strategy in self.all_strategies:
            strategy._active_orders = []
            if strategy.state == State.ARMED:
                strategy.state = State.IDLE

        # Notificar PM
        self.portfolio_manager.on_day_end(bar_win.bar_date)

    # ================================================================
    # MÉTODOS INTERNOS — UTILITÁRIOS
    # ================================================================

    def _get_strategy(self, instance_id: str) -> Optional[BaseStrategy]:
        """Busca uma strategy pelo instance_id."""
        for strategy in self.all_strategies:
            if strategy.instance_id == instance_id:
                return strategy
        return None

    def _register_trade(self, trade: Trade, asset: Asset) -> None:
        """Registra um trade nas métricas globais."""
        self._all_trades.append(trade)
        if asset == Asset.WIN:
            self._trades_win.append(trade)
        else:
            self._trades_wdo.append(trade)

        self._equity += trade.net_pnl
        self._equity_curve.append(self._equity)

        if self._equity > self._max_equity:
            self._max_equity = self._equity

        dd = self._max_equity - self._equity
        if dd > self._max_drawdown:
            self._max_drawdown = dd

    # ================================================================
    # COMPILAÇÃO DE RESULTADOS
    # ================================================================

    def _compile_results(self) -> dict:
        """Compila todas as métricas finais do backtest integrado."""
        elapsed = self._end_time - self._start_time

        # === Métricas Globais ===
        total_trades = len(self._all_trades)
        wins = [t for t in self._all_trades if t.net_pnl > 0]
        losses = [t for t in self._all_trades if t.net_pnl <= 0]

        win_rate = len(wins) / total_trades if total_trades > 0 else 0.0
        gross_profit = sum(t.net_pnl for t in wins) if wins else 0.0
        gross_loss = abs(sum(t.net_pnl for t in losses)) if losses else 0.0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        avg_trade = self._equity / total_trades if total_trades > 0 else 0.0

        # === Métricas por Ativo ===
        def compute_metrics(trades_list):
            if not trades_list:
                return {'trades': 0, 'equity': 0, 'pf': 0, 'win_rate': 0}
            w = [t for t in trades_list if t.net_pnl > 0]
            l = [t for t in trades_list if t.net_pnl <= 0]
            gp = sum(t.net_pnl for t in w) if w else 0.0
            gl = abs(sum(t.net_pnl for t in l)) if l else 0.0
            return {
                'trades': len(trades_list),
                'equity': sum(t.net_pnl for t in trades_list),
                'pf': gp / gl if gl > 0 else float('inf'),
                'win_rate': len(w) / len(trades_list),
                'wins': len(w),
                'losses': len(l),
                'gross_profit': gp,
                'gross_loss': gl,
            }

        win_metrics = compute_metrics(self._trades_win)
        wdo_metrics = compute_metrics(self._trades_wdo)

        # === Métricas por Instância ===
        per_instance = {}
        for strategy in self.all_strategies:
            inst_trades = [t for t in self._all_trades if t.instance_id == strategy.instance_id]
            if inst_trades:
                per_instance[strategy.instance_id] = compute_metrics(inst_trades)
            else:
                per_instance[strategy.instance_id] = {'trades': 0, 'equity': 0, 'pf': 0, 'win_rate': 0}

        # === Métricas de Drawdown ===
        # Calcular max drawdown em dias consecutivos
        max_consecutive_losses = 0
        current_streak = 0
        for trade in self._all_trades:
            if trade.net_pnl <= 0:
                current_streak += 1
                max_consecutive_losses = max(max_consecutive_losses, current_streak)
            else:
                current_streak = 0

        return {
            # === Consolidado ===
            'total_bars': self._total_bars_processed,
            'total_days': self._total_days_processed,
            'total_trades': total_trades,
            'total_wins': len(wins),
            'total_losses': len(losses),
            'equity_final': self._equity,
            'max_drawdown': self._max_drawdown,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'avg_trade': avg_trade,
            'max_consecutive_losses': max_consecutive_losses,

            # === Por Ativo ===
            'win_metrics': win_metrics,
            'wdo_metrics': wdo_metrics,

            # === Por Instância ===
            'per_instance': per_instance,

            # === Performance ===
            'time_elapsed_s': elapsed,
            'bars_per_second': self._total_bars_processed / elapsed if elapsed > 0 else 0,

            # === Dados Brutos ===
            'trades': self._all_trades,
            'equity_curve': self._equity_curve,
        }

    # ================================================================
    # REPRESENTAÇÃO
    # ================================================================

    def __repr__(self) -> str:
        return (
            f"<DualAssetRunner "
            f"WIN={len(self.strategies_win)} WDO={len(self.strategies_wdo)} "
            f"bars={self._total_bars_processed} trades={len(self._all_trades)}>"
        )
