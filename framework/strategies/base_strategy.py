"""
BaseStrategy — Classe Abstrata para todas as 68 instâncias.
=============================================================
Conforme Blueprint V4, Capítulo 4.

Toda instância de trading herda desta classe e implementa APENAS o método
`on_bar()`. O restante da infraestrutura (callbacks, queries, ações, máquina
de estados) é fornecido pela BaseStrategy e pelo BacktestRunner.

Regra fundamental: A instância NUNCA acessa o mercado diretamente.
Toda comunicação passa pelo engine via métodos de ação (submit_order,
update_stop, etc.), e o engine notifica a instância via callbacks
(on_order_filled, on_position_closed, etc.).
"""

import sys
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from datetime import date, time, datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason, ContractSpecs
)


class BaseStrategy(ABC):
    """
    Classe abstrata que todas as 68 instâncias herdarão.
    
    Responsabilidades:
    - Manter a máquina de estados (IDLE → ARMED → POSITIONED → FINISHED)
    - Fornecer métodos de ação (submit_order, update_stop, etc.)
    - Fornecer queries de estado (get_bars_since_entry, get_daily_pnl, etc.)
    - Receber callbacks do engine (on_order_filled, on_position_closed, etc.)
    
    A subclasse DEVE implementar:
    - on_bar(bar, indicators): Lógica principal de decisão.
    
    A subclasse PODE sobrescrever:
    - on_order_filled(): Para lógica pós-entrada.
    - on_order_expired(): Para rearme automático.
    - on_position_closed(): Para stop-and-reverse ou reentrada.
    - on_day_start(): Para reset de contadores customizados.
    - on_day_end(): Para lógica de fim de dia customizada.
    """

    def __init__(self, config: dict):
        """
        Inicializa a instância com configuração.
        
        Args:
            config: Dicionário com:
                - 'id': str — Identificador único (ex: "SM1_CLASSICA_LONG_TREND")
                - 'asset': Asset — WIN ou WDO
                - 'params': dict — Parâmetros moduláveis (stop_pts, target_pts, etc.)
                - 'max_daily_trades': int — Limite de trades por dia (0 = ilimitado)
                - 'time_stop_bars': int — Barras máximas posicionado (0 = sem time stop)
                - 'allowed_directions': list — [1], [-1], ou [1, -1]
                - 'lot_size': int — Lote padrão
                - 'description': str — Descrição humana da instância
        """
        # === Identificação ===
        self.instance_id: str = config['id']
        self.asset: Asset = config['asset']
        self.description: str = config.get('description', '')
        
        # === Parâmetros Moduláveis ===
        self.parameters: dict = config.get('params', {})
        self.lot_size: int = config.get('lot_size', 1)
        self.max_daily_trades: int = config.get('max_daily_trades', 0)
        self.time_stop_bars: int = config.get('time_stop_bars', 0)
        self.allowed_directions: list = config.get('allowed_directions', [1, -1])
        
        # === Máquina de Estados ===
        self.state: State = State.IDLE
        
        # === Estado Interno (gerenciado pelo engine) ===
        self.position: Optional[Position] = None
        self._pending_orders: List[Order] = []  # Ordens submetidas nesta barra
        self._active_orders: List[Order] = []   # Ordens pendentes no mercado
        
        # === Contadores Diários ===
        self._daily_trades: int = 0
        self._daily_pnl: float = 0.0
        self._daily_wins: int = 0
        self._daily_losses: int = 0
        
        # === Contadores de Posição ===
        self._bars_since_entry: int = 0
        self._mae: float = 0.0  # Max Adverse Excursion (pontos)
        self._mfe: float = 0.0  # Max Favorable Excursion (pontos)
        
        # === Histórico ===
        self._trades_today: List[Trade] = []
        self._all_trades: List[Trade] = []
        
        # === Referência ao Engine (injetada pelo BacktestRunner) ===
        self._engine = None  # Será setado pelo Runner
        self._runner = None  # Será setado pelo Runner
        
        # === Flags de Controle ===
        self._is_blocked: bool = False  # Bloqueado pelo Portfolio Manager
        self._block_reason: str = ""
        self._warmup_complete: bool = False
        self._parcial_1_1_executada: bool = False  # Controle da parcial 1:1
        
        # === Specs do contrato (para cálculos internos) ===
        self._specs: dict = ContractSpecs.get_specs(self.asset)

    # ================================================================
    # MÉTODO ABSTRATO (DEVE ser implementado pela subclasse)
    # ================================================================

    @abstractmethod
    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Lógica principal de decisão. Chamada a cada nova barra APÓS warm-up.
        
        A subclasse deve:
        1. Avaliar classificadores (contexto, padrão, gatilho).
        2. Atualizar self.state conforme a máquina de estados.
        3. Chamar self.submit_order() se quiser entrar.
        4. Chamar self.update_stop() se quiser ajustar trailing.
        5. Chamar self.close_position() se quiser sair manualmente.
        
        Args:
            bar: Barra M5 atual (com todos os 21 campos).
            indicators: Indicadores calculados (EMA, ATR, Bollinger, etc.).
        """
        pass

    # ================================================================
    # CALLBACKS (chamados pelo Engine — podem ser sobrescritos)
    # ================================================================

    def on_order_filled(self, order: Order, fill_price: float) -> None:
        """
        Chamado quando uma ordem pendente é preenchida.
        
        Comportamento padrão: Transita para POSITIONED.
        Subclasses podem sobrescrever para:
        - Registrar preço de entrada para cálculos internos.
        - Iniciar contadores de trailing.
        """
        self.state = State.POSITIONED
        self._bars_since_entry = 0
        self._mae = 0.0
        self._mfe = 0.0

    def on_order_expired(self, order: Order) -> None:
        """
        Chamado quando uma ordem expira (bars_valid atingido sem preencher).
        
        Comportamento padrão: Volta para IDLE.
        Subclasses podem sobrescrever para:
        - Implementar REARME AUTOMÁTICO (SM6, SM10): Re-submeter a ordem
          se a premissa ainda for válida.
        """
        self.state = State.IDLE

    def on_position_closed(self, trade: Trade) -> None:
        """
        Chamado quando a posição é encerrada (stop, alvo, time_stop, EOD).
        
        Comportamento padrão: Transita para FINISHED, registra trade.
        Subclasses podem sobrescrever para:
        - Implementar STOP-AND-REVERSE (SM8, SM9, SM11).
        - Implementar REENTRADA (SM6, SM10).
        - Implementar lógica de "se stopou, bloquear até amanhã" (SM4).
        """
        self.state = State.FINISHED
        self._daily_trades += 1
        self._daily_pnl += trade.net_pnl
        self._trades_today.append(trade)
        self._all_trades.append(trade)
        if trade.net_pnl >= 0:
            self._daily_wins += 1
        else:
            self._daily_losses += 1
        self.position = None
        self._parcial_1_1_executada = False  # Reset para próximo trade

    def on_day_start(self, current_date: date) -> None:
        """
        Chamado na primeira barra de cada dia. Reset de contadores diários.
        
        Comportamento padrão: Zera contadores.
        Subclasses podem sobrescrever para:
        - Recalcular referências diárias (abertura, range D-1).
        - Resetar flags de bloqueio intraday.
        """
        self._daily_trades = 0
        self._daily_pnl = 0.0
        self._daily_wins = 0
        self._daily_losses = 0
        self._trades_today = []
        self._is_blocked = False
        self._block_reason = ""
        
        # Resetar estado se ficou em FINISHED do dia anterior
        if self.state == State.FINISHED:
            self.state = State.IDLE

    def on_day_end(self, current_date: date) -> None:
        """
        Chamado na última barra do dia. Força encerramento.
        
        Comportamento padrão: Fecha posição aberta com motivo END_OF_DAY.
        Subclasses podem sobrescrever para lógica customizada de fim de dia.
        """
        if self.position is not None:
            self.close_position(reason=ExitReason.END_OF_DAY)

    # ================================================================
    # QUERIES (somente leitura — usadas pela subclasse para decisões)
    # ================================================================

    def get_bars_since_entry(self) -> int:
        """Retorna quantas barras se passaram desde a entrada. Usado para TIME_STOP."""
        return self._bars_since_entry

    def get_daily_pnl(self) -> float:
        """Retorna o PnL líquido acumulado no dia atual. Usado para travas disciplinares."""
        return self._daily_pnl

    def get_daily_trades_count(self) -> int:
        """Retorna quantos trades foram fechados hoje."""
        return self._daily_trades

    def get_position_unrealized_pnl(self, current_price: float) -> float:
        """Retorna o PnL não-realizado da posição aberta (em R$)."""
        if self.position is None:
            return 0.0
        pnl_points = (current_price - self.position.entry_price) * self.position.direction
        return pnl_points * self._specs['point_value'] * self.position.qty

    def get_max_adverse_excursion(self) -> float:
        """Retorna o pior ponto atingido contra a posição (MAE em pontos)."""
        return self._mae

    def get_max_favorable_excursion(self) -> float:
        """Retorna o melhor ponto atingido a favor da posição (MFE em pontos)."""
        return self._mfe

    def is_positioned(self) -> bool:
        """Retorna True se a instância tem posição aberta."""
        return self.position is not None

    def is_armed(self) -> bool:
        """Retorna True se a instância tem ordem pendente no mercado."""
        return self.state == State.ARMED

    def is_idle(self) -> bool:
        """Retorna True se a instância está aguardando setup."""
        return self.state == State.IDLE

    def can_trade(self) -> bool:
        """
        Retorna True se a instância está habilitada a operar.
        Verifica:
        - Não está bloqueada pelo PM.
        - Não atingiu o limite diário de trades.
        - Warm-up está completo.
        """
        if self._is_blocked:
            return False
        if not self._warmup_complete:
            return False
        if self.max_daily_trades > 0 and self._daily_trades >= self.max_daily_trades:
            return False
        return True

    def has_pending_orders(self) -> bool:
        """Retorna True se há ordens pendentes no mercado para esta instância."""
        return len(self._active_orders) > 0

    # ================================================================
    # AÇÕES (modificam estado — chamadas pela subclasse)
    # ================================================================

    def submit_order(self, order: Order) -> None:
        """
        Submete uma ordem para aprovação pelo Portfolio Manager.
        
        A ordem NÃO vai diretamente para o Execution Engine.
        Ela é colocada na fila de pendentes e será avaliada pelo PM
        no final do ciclo da barra atual.
        
        Args:
            order: Objeto Order preenchido pela subclasse.
        
        Regras:
        - A instância só pode submeter ordens se can_trade() == True.
        - O instance_id da ordem é automaticamente preenchido.
        - A ordem é adicionada à fila _pending_orders.
        """
        if not self.can_trade():
            return
        
        # Garantir que o instance_id está correto
        order.instance_id = self.instance_id
        
        # Adicionar à fila de ordens pendentes (será processada pelo Runner)
        self._pending_orders.append(order)
        
        # Transitar para ARMED se estava IDLE
        if self.state == State.IDLE:
            self.state = State.ARMED

    def update_stop(self, new_stop: float) -> None:
        """
        Atualiza o stop loss da posição ativa (Trailing Stop).
        
        O engine NUNCA permite mover o stop para longe da entrada (só aperta).
        - Long: new_stop deve ser MAIOR que o stop atual.
        - Short: new_stop deve ser MENOR que o stop atual.
        
        Args:
            new_stop: Novo preço de stop loss.
        """
        if self.position is None:
            return
        
        # Validar que o stop só aperta (nunca afasta)
        if self.position.direction == 1:  # Long
            if new_stop <= self.position.stop_loss:
                return  # Ignorar — não pode afastar o stop
        else:  # Short
            if new_stop >= self.position.stop_loss:
                return  # Ignorar — não pode afastar o stop
        
        # Delegar ao engine
        if self._engine:
            self._engine.update_position_stop(self.instance_id, new_stop)
        self.position.stop_loss = new_stop

    def update_target(self, new_target: float) -> None:
        """
        Atualiza o alvo da posição ativa.
        Pode ser usado para rebaixar de swing para scalp, ou expandir.
        
        Args:
            new_target: Novo preço de take profit.
        """
        if self.position is None:
            return
        
        if self._engine:
            self._engine.update_position_target(self.instance_id, new_target)
        self.position.take_profit = new_target

    def close_partial(self, qty: int, reason: ExitReason = ExitReason.TARGET) -> None:
        """
        Fecha uma parcela da posição (Scale-Out).
        O engine recalcula o lote remanescente.
        
        Args:
            qty: Quantidade de contratos a fechar.
            reason: Motivo do fechamento parcial.
        """
        if self.position is None:
            return
        if qty >= self.position.qty:
            # Se qty >= total, fecha tudo
            self.close_position(reason=reason)
            return
        
        if self._engine and hasattr(self._engine, '_current_bar'):
            self._engine.close_partial(self.instance_id, qty, self._engine._current_bar, str(reason))
            # Atualizar qty local
            self.position.qty -= qty
        elif self._engine:
            # Fallback sem barra (smoke tests sem engine completo)
            self.position.qty -= qty

    def add_to_position(self, qty: int, price: float) -> None:
        """
        Adiciona lote à posição existente (Scale-In).
        O engine recalcula preço médio e stop médio.
        
        Args:
            qty: Quantidade de contratos a adicionar.
            price: Preço de entrada do lote adicional.
        """
        if self.position is None:
            return
        
        # Recalcular preço médio
        total_qty = self.position.qty + qty
        avg_price = (
            (self.position.entry_price * self.position.qty + price * qty) / total_qty
        )
        self.position.entry_price = avg_price
        self.position.qty = total_qty

    def close_position(self, reason: ExitReason = ExitReason.MANUAL) -> None:
        """
        Envia ordem a mercado para fechar a posição atual inteira.
        
        Args:
            reason: Motivo do encerramento.
        """
        if self.position is None:
            return
        
        # Criar ordem MARKET na direção oposta
        close_order = Order(
            instance_id=self.instance_id,
            direction=-self.position.direction,
            order_type=OrderType.MARKET,
            qty=self.position.qty,
            price=0.0,
            stop_loss=0.0,
            take_profit=0.0,
            bars_valid=0,
        )
        close_order._exit_reason = reason  # Metadata para o engine
        self._pending_orders.append(close_order)

    def reverse_position(self, new_qty: int = 0) -> None:
        """
        STOP-AND-REVERSE: Fecha a posição atual e abre na direção oposta.
        Usado por SM8, SM9, SM11 (Failed Wedge).
        
        Args:
            new_qty: Lote da nova posição. Se 0, usa o mesmo lote da posição fechada.
        """
        if self.position is None:
            return
        
        if new_qty == 0:
            new_qty = self.position.qty
        
        # A reversão é tratada como um evento especial pelo engine
        if self._engine:
            self._engine.reverse_position(self.position, new_qty)

    def cancel_pending_orders(self) -> None:
        """Cancela todas as ordens pendentes desta instância."""
        for order in self._active_orders:
            order.status = OrderStatus.CANCELLED
        self._active_orders = []
        
        if self.state == State.ARMED:
            self.state = State.IDLE

    def handoff_to(self, target_instance_id: str) -> None:
        """
        Transfere a gestão da posição atual para outra instância.
        Usado no mecanismo SM7 → SM12 (spike → channel).
        
        Args:
            target_instance_id: ID da instância que receberá a posição.
        """
        if self.position is None:
            return
        
        # O Runner cuidará da transferência real
        if self._runner:
            self._runner.execute_handoff(self.instance_id, target_instance_id, self.position)
        
        # Limpar estado local
        self.position = None
        self.state = State.IDLE

    # ================================================================
    # STOP ADAPTATIVO + TRAILING BE (Calibração v2)
    # ================================================================

    def _calcular_stop_adaptativo(self, bar: Bar, indicators: Indicators,
                                   mult_atr: float = 1.0,
                                   mult_range: float = 0.5) -> float:
        """
        Calcula o stop dinâmico baseado no regime atual do mercado.
        
        Fórmula: stop = max(ATR_10 × mult_atr, range_barra_gatilho × mult_range)
        
        Args:
            bar: Barra gatilho (a que gerou o sinal)
            indicators: Indicadores com ATR calculado
            mult_atr: Multiplicador do ATR (default 1.0)
            mult_range: Multiplicador do range da barra (default 0.5)
        
        Returns:
            stop_pts: Stop em pontos, adaptado à volatilidade atual
        """
        # Componente 1: ATR das últimas 10 barras
        atr_value = indicators.atr_10 if indicators.atr_10 > 0 else indicators.atr_14
        stop_atr = atr_value * mult_atr
        
        # Componente 2: Range da barra gatilho
        range_gatilho = bar.high - bar.low
        stop_range = range_gatilho * mult_range
        
        # Stop final: o MAIOR dos dois (garante proteção em ambos os cenários)
        stop_pts = max(stop_atr, stop_range)
        
        # Arredondar para o tick size do ativo
        tick = self._specs['tick_size']
        stop_pts = round(stop_pts / tick) * tick
        
        # Garantir stop mínimo (1 tick)
        if stop_pts < tick:
            stop_pts = tick
        
        return stop_pts

    def _aplicar_parcial_1_1(self, bar: Bar, parcial_pct: float = 0.50) -> bool:
        """
        Aplica a Parcial 1:1: quando o trade atinge 1× o risco original a favor,
        realiza parcial_pct do lote (default 50%) e move o stop para breakeven.
        
        DEVE ser chamado dentro do on_bar() quando a estratégia está POSITIONED.
        Retorna True se a parcial foi executada nesta barra (para controle da subclasse).
        
        Regra dos Mestres (João Homem + Al Brooks):
        - Bateu 1:1, realiza metade e protege o resto no zero a zero.
        - Isso transforma trades que "quase deram certo" em lucro parcial
          em vez de perda total.
        
        Args:
            bar: Barra atual
            parcial_pct: Fração do lote a realizar (default 0.50 = 50%)
        
        Returns:
            True se a parcial foi executada, False caso contrário.
        
        [FONTE]: CI_SM3_MOMENTUM.md seção GESTÃO E SIZING;
                 CI_SM6_PULLBACK_TREND.md seção SCALE OUT;
                 Man Strategy — "Bateu no alvo, não deixa voltar."
        """
        if self.position is None:
            return False
        
        # Verificar se já executou parcial (evitar repetição)
        if hasattr(self, '_parcial_1_1_executada') and self._parcial_1_1_executada:
            return False
        
        # Calcular o risco original (distância entry → stop original)
        if not hasattr(self.position, 'original_stop_loss'):
            return False
        
        risco_original = abs(self.position.entry_price - self.position.original_stop_loss)
        if risco_original <= 0:
            return False
        
        # Verificar se o preço atingiu 1:1 nesta barra
        if self.position.direction == 1:  # Long
            alvo_parcial = self.position.entry_price + risco_original
            atingiu = bar.high >= alvo_parcial
        else:  # Short
            alvo_parcial = self.position.entry_price - risco_original
            atingiu = bar.low <= alvo_parcial
        
        if not atingiu:
            return False
        
        # === EXECUTAR PARCIAL ===
        # Calcular qty a fechar (arredondado para baixo)
        qty_parcial = int(self.position.qty * parcial_pct)
        if qty_parcial < 1:
            qty_parcial = 1
        if qty_parcial >= self.position.qty:
            # Não fechar tudo — deixar pelo menos 1 contrato como runner
            qty_parcial = self.position.qty - 1
            if qty_parcial < 1:
                # Posição de 1 contrato: não faz parcial, apenas move stop para BE
                self.update_stop(self.position.entry_price)
                self._parcial_1_1_executada = True
                return True
        
        # Fechar a parcela
        self.close_partial(qty_parcial, reason=ExitReason.TARGET)
        
        # Mover stop para breakeven (proteger o restante)
        self.update_stop(self.position.entry_price)
        
        # Marcar como executada
        self._parcial_1_1_executada = True
        
        return True

    def _reset_parcial_state(self) -> None:
        """
        Reseta o estado da parcial. Deve ser chamado em on_day_start()
        ou quando a posição é fechada.
        """
        self._parcial_1_1_executada = False

    def _aplicar_trailing_be(self, bar: Bar, trail_trigger_mult: float = 1.0) -> None:
        """
        Aplica o Trailing Breakeven: quando o trade anda N× o risco a favor,
        move o stop para o preço de entrada (breakeven).
        
        Deve ser chamado dentro do on_bar() quando a estratégia está POSITIONED.
        
        Args:
            bar: Barra atual
            trail_trigger_mult: Multiplicador do risco para ativar trailing (default 1.0 = 1R)
        """
        if self.position is None:
            return
        
        # Calcular o risco original (distância entry → stop original)
        risco_original = abs(self.position.entry_price - self.position.original_stop_loss)
        if risco_original <= 0:
            return
        
        # Calcular excursão máxima a favor nesta barra
        if self.position.direction == 1:  # Long
            max_favorable = bar.high - self.position.entry_price
        else:  # Short
            max_favorable = self.position.entry_price - bar.low
        
        # Verificar se atingiu o trigger
        trigger_pts = risco_original * trail_trigger_mult
        
        if max_favorable >= trigger_pts:
            # Mover stop para breakeven (preço de entrada)
            new_stop = self.position.entry_price
            self.update_stop(new_stop)

    # ================================================================
    # MÉTODOS INTERNOS (chamados pelo BacktestRunner — NÃO pela subclasse)
    # ================================================================

    def _tick_bars_since_entry(self) -> None:
        """Incrementa o contador de barras desde a entrada."""
        if self.position is not None:
            self._bars_since_entry += 1
            self.position.bars_held += 1

    def _update_excursions(self, bar: Bar) -> None:
        """Atualiza MAE e MFE com base nos extremos da barra atual."""
        if self.position is None:
            return
        
        if self.position.direction == 1:  # Long
            # MFE = máximo favorável = high - entry
            favorable = bar.high - self.position.entry_price
            # MAE = máximo adverso = entry - low (negativo)
            adverse = self.position.entry_price - bar.low
        else:  # Short
            # MFE = máximo favorável = entry - low
            favorable = self.position.entry_price - bar.low
            # MAE = máximo adverso = high - entry (negativo)
            adverse = bar.high - self.position.entry_price
        
        if favorable > self._mfe:
            self._mfe = favorable
        if adverse > self._mae:
            self._mae = adverse
        
        # Atualizar também no objeto Position
        self.position.update_excursions(bar.high)
        self.position.update_excursions(bar.low)

    def _check_time_stop(self) -> bool:
        """
        Verifica se o time stop foi atingido.
        Retorna True se deve fechar a posição.
        """
        if self.time_stop_bars <= 0:
            return False
        if self.position is None:
            return False
        return self._bars_since_entry >= self.time_stop_bars

    def _collect_pending_orders(self) -> List[Order]:
        """
        Coleta e limpa as ordens pendentes submetidas nesta barra.
        Chamado pelo Runner após on_bar().
        """
        orders = self._pending_orders.copy()
        self._pending_orders = []
        return orders

    def _set_engine(self, engine) -> None:
        """Injeta referência ao Execution Engine."""
        self._engine = engine

    def _set_runner(self, runner) -> None:
        """Injeta referência ao BacktestRunner."""
        self._runner = runner

    def _set_warmup_complete(self, complete: bool) -> None:
        """Seta o flag de warm-up."""
        self._warmup_complete = complete

    def _block(self, reason: str) -> None:
        """Bloqueia a instância (chamado pelo Portfolio Manager)."""
        self._is_blocked = True
        self._block_reason = reason

    def _unblock(self) -> None:
        """Desbloqueia a instância."""
        self._is_blocked = False
        self._block_reason = ""

    # ================================================================
    # REPRESENTAÇÃO
    # ================================================================

    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} id={self.instance_id} "
            f"state={self.state.value} asset={self.asset.value} "
            f"daily_trades={self._daily_trades}>"
        )
