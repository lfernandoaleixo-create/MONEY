"""
Execution Engine — Simulador da B3
====================================
Conforme Blueprint V4, Capítulo 5.

Responsabilidades:
1. Preencher ordens com base no OHLC da barra (MARKET, LIMIT, STOP, STOP_LIMIT).
2. Aplicar slippage pessimista de 1 tick para ordens que cruzam o book.
3. Aplicar custos operacionais (emolumentos + corretagem).
4. Resolver ambiguidade intra-barra com heurística OHLC pessimista.
5. Gerenciar ordens OCO (One-Cancels-the-Other).
6. Tratar gaps de abertura.
7. Expirar ordens após N barras.
8. Gerenciar posições abertas (stop, alvo, time_stop).
"""

from typing import List, Optional, Dict, Tuple
from datetime import datetime

try:
    from ..core.models import (
        Bar, Order, Position, Trade,
        OrderType, OrderStatus, Asset, ExitReason, ContractSpecs, State
    )
except ImportError:
    from core.models import (
        Bar, Order, Position, Trade,
        OrderType, OrderStatus, Asset, ExitReason, ContractSpecs, State
    )


class ExecutionEngine:
    """
    Motor de execução do Framework de Backtest.
    Processa ordens pendentes e posições abertas contra cada barra M5.
    """

    def __init__(self, asset: Asset):
        """
        Inicializa o Execution Engine.
        
        Args:
            asset: Ativo sendo operado (WIN ou WDO).
        """
        self.asset = asset
        self.specs = ContractSpecs.get_specs(asset)
        self.tick_size: float = self.specs['tick_size']
        self.point_value: float = self.specs['point_value']
        self.cost_rt: float = self.specs['cost_rt']
        self.slippage_points: float = self.specs['slippage_points']

        # Estado
        self.pending_orders: List[Order] = []
        self.active_positions: List[Position] = []
        self.closed_trades: List[Trade] = []

        # OCO tracking: {oco_link_id: [order1, order2]}
        self._oco_groups: Dict[str, List[Order]] = {}

    def submit_order(self, order: Order) -> bool:
        """
        Recebe uma ordem do Portfolio Manager e a registra como pendente.
        
        Args:
            order: Ordem a ser registrada.
            
        Returns:
            True se a ordem foi aceita.
        """
        self.pending_orders.append(order)

        # Registrar OCO se aplicável
        if order.oco_link_id:
            if order.oco_link_id not in self._oco_groups:
                self._oco_groups[order.oco_link_id] = []
            self._oco_groups[order.oco_link_id].append(order)

        return True

    def process_bar(self, bar: Bar) -> Tuple[List[Trade], List[Order]]:
        """
        Processa uma barra contra todas as ordens pendentes e posições ativas.
        
        Ordem de processamento (Blueprint V4, Cap. 3):
        1. Verificar expiração de ordens.
        2. Tentar preencher ordens pendentes.
        3. Atualizar posições ativas (stop, alvo, excursões).
        
        Args:
            bar: Barra M5 atual.
            
        Returns:
            Tupla (trades_fechados, ordens_preenchidas) nesta barra.
        """
        filled_orders: List[Order] = []
        closed_trades: List[Trade] = []

        # === PASSO 1: Expirar ordens ===
        self._expire_orders(bar)

        # === PASSO 2: Preencher ordens pendentes ===
        orders_to_process = [o for o in self.pending_orders if o.is_active()]
        for order in orders_to_process:
            fill_result = self._try_fill_order(order, bar)
            if fill_result is not None:
                fill_price = fill_result
                order.status = OrderStatus.FILLED
                filled_orders.append(order)

                # Cancelar ordens OCO vinculadas
                self._cancel_oco_siblings(order)

                # Criar posição
                position = Position(
                    instance_id=order.instance_id,
                    direction=order.direction,
                    qty=order.qty,
                    entry_price=fill_price,
                    entry_time=datetime.combine(bar.bar_date, bar.time_start),
                    stop_loss=order.stop_loss,
                    take_profit=order.take_profit,
                    asset=self.asset,
                    order_id=order.id,
                    original_stop_loss=order.stop_loss,
                )
                self.active_positions.append(position)

        # Limpar ordens preenchidas/canceladas/expiradas da lista
        self.pending_orders = [o for o in self.pending_orders if o.is_active()]

        # === PASSO 3: Gerenciar posições ativas ===
        # Identificar posições recém-criadas nesta barra (proteção de 1 barra)
        newly_filled_ids = {order.instance_id for order in filled_orders}
        
        positions_to_close = []
        for pos in self.active_positions:
            pos.bars_held += 1
            pos.update_excursions(bar.close)

            # PROTEÇÃO DE 1 BARRA: posições recém-preenchidas nesta barra
            # não são verificadas para stop/alvo. Na vida real, o stop não
            # é atingido no mesmo instante do fill — o preço precisa VOLTAR
            # ao stop DEPOIS do preenchimento.
            # Exceção: ordens MARKET (entrada na abertura) SÃO verificadas
            # normalmente pois o preço já se moveu durante a barra.
            if pos.bars_held == 1 and pos.instance_id in newly_filled_ids:
                # Posição acabou de ser criada nesta barra via LIMIT/STOP
                # Só verificar stop/alvo se a ordem era MARKET
                was_market = any(
                    o.instance_id == pos.instance_id and o.order_type == OrderType.MARKET
                    for o in filled_orders
                )
                if not was_market:
                    continue  # Pular verificação de stop/alvo nesta barra

            # Verificar stop e alvo com heurística OHLC
            exit_result = self._check_position_exit(pos, bar)
            if exit_result is not None:
                exit_price, exit_reason = exit_result
                trade = self._close_position(pos, exit_price, exit_reason, bar)
                closed_trades.append(trade)
                positions_to_close.append(pos)

        # Remover posições fechadas
        for pos in positions_to_close:
            if pos in self.active_positions:
                self.active_positions.remove(pos)

        self.closed_trades.extend(closed_trades)
        return closed_trades, filled_orders

    def force_close_all(self, bar: Bar, reason: ExitReason = ExitReason.END_OF_DAY) -> List[Trade]:
        """
        Força o encerramento de todas as posições abertas (fim de dia).
        
        Args:
            bar: Última barra do dia.
            reason: Motivo do encerramento.
            
        Returns:
            Lista de trades fechados.
        """
        closed_trades = []
        for pos in self.active_positions:
            trade = self._close_position(pos, bar.close, reason, bar)
            closed_trades.append(trade)

        self.active_positions = []
        self.closed_trades.extend(closed_trades)
        return closed_trades

    def cancel_all_pending(self) -> int:
        """
        Cancela todas as ordens pendentes (fim de dia).
        
        Returns:
            Número de ordens canceladas.
        """
        count = 0
        for order in self.pending_orders:
            if order.is_active():
                order.status = OrderStatus.CANCELLED
                count += 1
        self.pending_orders = []
        self._oco_groups = {}
        return count

    def update_position_stop(self, instance_id: str, new_stop: float) -> bool:
        """
        Atualiza o stop de uma posição (trailing).
        O stop só pode apertar (nunca afrouxar).
        
        Args:
            instance_id: ID da instância dona da posição.
            new_stop: Novo preço de stop.
            
        Returns:
            True se o stop foi atualizado.
        """
        for pos in self.active_positions:
            if pos.instance_id == instance_id:
                if pos.direction == 1:  # Long
                    # Stop só pode subir (apertar)
                    if new_stop > pos.stop_loss:
                        pos.stop_loss = new_stop
                        return True
                else:  # Short
                    # Stop só pode descer (apertar)
                    if new_stop < pos.stop_loss:
                        pos.stop_loss = new_stop
                        return True
        return False

    def update_position_target(self, instance_id: str, new_target: float) -> bool:
        """
        Atualiza o alvo de uma posição.
        
        Args:
            instance_id: ID da instância dona da posição.
            new_target: Novo preço alvo.
            
        Returns:
            True se o alvo foi atualizado.
        """
        for pos in self.active_positions:
            if pos.instance_id == instance_id:
                pos.take_profit = new_target
                return True
        return False

    def close_partial(self, instance_id: str, qty: int, bar: Bar, reason: str = "PARTIAL") -> Optional[Trade]:
        """
        Fecha parcialmente uma posição (scale-out).
        
        Args:
            instance_id: ID da instância.
            qty: Quantidade a fechar.
            bar: Barra atual.
            reason: Motivo.
            
        Returns:
            Trade parcial fechado, ou None se não encontrou posição.
        """
        for pos in self.active_positions:
            if pos.instance_id == instance_id and pos.qty > qty:
                # Criar trade parcial
                partial_trade = self._create_trade(
                    pos, bar.close, ExitReason.TARGET, bar, qty_override=qty
                )
                pos.qty -= qty
                self.closed_trades.append(partial_trade)
                return partial_trade
        return None

    def reverse_position(self, instance_id: str, new_qty: int, new_direction: int,
                         bar: Bar, new_stop: float, new_target: float) -> Tuple[Optional[Trade], Optional[Position]]:
        """
        Stop-and-Reverse: fecha posição atual e abre na direção oposta.
        
        Args:
            instance_id: ID da instância.
            new_qty: Quantidade da nova posição.
            new_direction: Direção da nova posição (1 ou -1).
            bar: Barra atual.
            new_stop: Stop da nova posição.
            new_target: Alvo da nova posição.
            
        Returns:
            Tupla (trade_fechado, nova_posição).
        """
        # Fechar posição existente
        closed_trade = None
        for pos in self.active_positions:
            if pos.instance_id == instance_id:
                closed_trade = self._close_position(pos, bar.close, ExitReason.REVERSAL, bar)
                self.active_positions.remove(pos)
                self.closed_trades.append(closed_trade)
                break

        # Abrir nova posição na direção oposta
        fill_price = bar.close + (self.slippage_points * new_direction)
        new_position = Position(
            instance_id=instance_id,
            direction=new_direction,
            qty=new_qty,
            entry_price=fill_price,
            entry_time=datetime.combine(bar.bar_date, bar.time_start),
            stop_loss=new_stop,
            take_profit=new_target,
            asset=self.asset,
            order_id="REVERSAL",
        )
        self.active_positions.append(new_position)

        return closed_trade, new_position

    # ================================================================
    # MÉTODOS PRIVADOS
    # ================================================================

    def _try_fill_order(self, order: Order, bar: Bar) -> Optional[float]:
        """
        Tenta preencher uma ordem com base no OHLC da barra.
        
        Returns:
            Preço de preenchimento (com slippage), ou None se não preencheu.
        """
        if order.order_type == OrderType.MARKET:
            # MARKET: executa na abertura da barra atual (próxima barra disponível)
            fill_price = bar.open + (self.slippage_points * order.direction)
            return fill_price

        elif order.order_type == OrderType.LIMIT:
            if order.direction == 1:  # Compra LIMIT
                if bar.low <= order.price:
                    return order.price  # Sem slippage em LIMIT
            else:  # Venda LIMIT
                if bar.high >= order.price:
                    return order.price  # Sem slippage em LIMIT

        elif order.order_type == OrderType.STOP:
            if order.direction == 1:  # Compra STOP
                if bar.high >= order.price:
                    # Gap check: se Open já está acima do stop
                    if bar.open >= order.price:
                        return bar.open + self.slippage_points
                    return order.price + self.slippage_points
            else:  # Venda STOP
                if bar.low <= order.price:
                    # Gap check: se Open já está abaixo do stop
                    if bar.open <= order.price:
                        return bar.open - self.slippage_points
                    return order.price - self.slippage_points

        elif order.order_type == OrderType.STOP_LIMIT:
            if order.direction == 1:  # Compra STOP_LIMIT
                if bar.high >= order.price:
                    # Ativou o stop — verificar se o preço ficou dentro do limite
                    if bar.open >= order.price:
                        # Gap: Open acima do stop
                        if bar.open <= order.limit_price:
                            return bar.open  # Preenche no Open (dentro do limite)
                        else:
                            return None  # Gap além do limite — não preenche
                    else:
                        # Preço atingiu o stop normalmente
                        if order.price <= order.limit_price:
                            return order.price  # Sem slippage (é LIMIT após ativação)
                        else:
                            return None
            else:  # Venda STOP_LIMIT
                if bar.low <= order.price:
                    if bar.open <= order.price:
                        if bar.open >= order.limit_price:
                            return bar.open
                        else:
                            return None
                    else:
                        if order.price >= order.limit_price:
                            return order.price
                        else:
                            return None

        return None

    def _check_position_exit(self, pos: Position, bar: Bar) -> Optional[Tuple[float, ExitReason]]:
        """
        Verifica se uma posição deve ser encerrada (stop ou alvo atingido).
        Usa a HEURÍSTICA OHLC PESSIMISTA: em caso de ambiguidade, assume que o stop
        foi atingido ANTES do alvo.
        
        Returns:
            Tupla (exit_price, exit_reason), ou None se a posição continua.
        """
        if pos.direction == 1:  # LONG
            stop_hit = bar.low <= pos.stop_loss
            target_hit = bar.high >= pos.take_profit if pos.take_profit > 0 else False

            if stop_hit and target_hit:
                # AMBIGUIDADE: Heurística OHLC Pessimista
                # Se Open está mais perto do stop, assume stop primeiro
                # Regra: SEMPRE assume stop primeiro (pessimista)
                return (pos.stop_loss - self.slippage_points, ExitReason.STOP)
            elif stop_hit:
                return (pos.stop_loss - self.slippage_points, ExitReason.STOP)
            elif target_hit:
                return (pos.take_profit, ExitReason.TARGET)  # LIMIT no alvo, sem slippage

        else:  # SHORT
            stop_hit = bar.high >= pos.stop_loss
            target_hit = bar.low <= pos.take_profit if pos.take_profit > 0 else False

            if stop_hit and target_hit:
                # AMBIGUIDADE: Heurística OHLC Pessimista
                return (pos.stop_loss + self.slippage_points, ExitReason.STOP)
            elif stop_hit:
                return (pos.stop_loss + self.slippage_points, ExitReason.STOP)
            elif target_hit:
                return (pos.take_profit, ExitReason.TARGET)

        return None

    def _close_position(self, pos: Position, exit_price: float,
                        reason: ExitReason, bar: Bar,
                        qty_override: Optional[int] = None) -> Trade:
        """
        Encerra uma posição e cria o Trade correspondente.
        
        Args:
            pos: Posição a encerrar.
            exit_price: Preço de saída.
            reason: Motivo do encerramento.
            bar: Barra atual.
            qty_override: Se fornecido, usa esta quantidade (para parciais).
            
        Returns:
            Objeto Trade com PnL calculado.
        """
        qty = qty_override if qty_override else pos.qty
        return self._create_trade(pos, exit_price, reason, bar, qty_override=qty)

    def _create_trade(self, pos: Position, exit_price: float,
                      reason: ExitReason, bar: Bar,
                      qty_override: Optional[int] = None) -> Trade:
        """Cria um objeto Trade a partir de uma posição."""
        qty = qty_override if qty_override else pos.qty

        # Calcular PnL
        points_diff = (exit_price - pos.entry_price) * pos.direction
        gross_pnl = points_diff * self.point_value * qty

        # Custos
        commission = self.cost_rt * qty
        slippage_cost = self.slippage_points * self.point_value * qty  # Já embutido no fill

        net_pnl = gross_pnl - commission

        return Trade(
            instance_id=pos.instance_id,
            asset=self.asset,
            direction=pos.direction,
            entry_time=pos.entry_time,
            entry_price=pos.entry_price,
            exit_time=datetime.combine(bar.bar_date, bar.time_start),
            exit_price=exit_price,
            qty=qty,
            gross_pnl=gross_pnl,
            net_pnl=net_pnl,
            exit_reason=reason,
            max_favorable_excursion=pos.max_favorable_excursion,
            max_adverse_excursion=pos.max_adverse_excursion,
            bars_held=pos.bars_held,
            commission=commission,
            slippage_cost=slippage_cost,
        )

    def _expire_orders(self, bar: Bar):
        """Expira ordens que excederam bars_valid."""
        for order in self.pending_orders:
            if order.is_active() and order.bars_valid > 0:
                order.bars_elapsed += 1
                if order.bars_elapsed >= order.bars_valid:
                    order.status = OrderStatus.EXPIRED
                    self._cancel_oco_siblings(order)

    def _cancel_oco_siblings(self, filled_order: Order):
        """Cancela todas as ordens OCO vinculadas à ordem preenchida."""
        if filled_order.oco_link_id and filled_order.oco_link_id in self._oco_groups:
            for sibling in self._oco_groups[filled_order.oco_link_id]:
                if sibling.id != filled_order.id and sibling.is_active():
                    sibling.status = OrderStatus.CANCELLED
            # Limpar grupo
            del self._oco_groups[filled_order.oco_link_id]

    def get_position_by_instance(self, instance_id: str) -> Optional[Position]:
        """Retorna a posição ativa de uma instância, se existir."""
        for pos in self.active_positions:
            if pos.instance_id == instance_id:
                return pos
        return None

    def has_pending_order(self, instance_id: str) -> bool:
        """Verifica se uma instância tem ordens pendentes."""
        return any(o.instance_id == instance_id and o.is_active() for o in self.pending_orders)
