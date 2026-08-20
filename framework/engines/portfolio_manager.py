"""
Portfolio Manager — O Árbitro de Conflitos e Risco.
====================================================
Conforme Blueprint V4, Capítulo 6.

Com 68 instâncias rodando simultaneamente sobre os mesmos dados, o Portfolio
Manager (PM) é o árbitro que previne alavancagem suicida e resolve conflitos
lógicos entre instâncias.

Responsabilidades:
1. Avaliar ordens submetidas na mesma barra e aplicar regras de precedência.
2. Limitar exposição total (máx 4 posições: 2 WIN + 2 WDO simultâneas).
3. Reduzir lotes quando há correlação WIN×WDO.
4. Bloquear instâncias que atingiram limites diários.
5. Gerenciar handoffs entre instâncias (SM7 → SM12).
6. Aplicar travas disciplinares (SM4 bloqueada após stop duplo).
"""

import sys
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import date

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Order, Position, Trade, Asset, State, ExitReason, OrderStatus
)
from helpers.regime_classifier import classify_regime, MarketRegime, RegimeResult
from helpers.brooks_state_classifier import classify_brooks_state, BrooksState, is_permitted, PERMISSION_MATRIX
from helpers.macro_context_engine import MacroContextEngine, is_instance_allowed as macro_is_allowed


@dataclass
class PortfolioState:
    """Estado global do portfólio em um dado momento."""
    # Posições ativas por ativo
    win_positions: List[Position] = field(default_factory=list)
    wdo_positions: List[Position] = field(default_factory=list)
    
    # Contadores diários globais
    daily_trades_win: int = 0
    daily_trades_wdo: int = 0
    daily_pnl_win: float = 0.0
    daily_pnl_wdo: float = 0.0
    
    # Flags de bloqueio
    sm4_blocked_today: bool = False  # SM4 bloqueada (SM1+SM4 stoparam)
    
    @property
    def total_positions(self) -> int:
        return len(self.win_positions) + len(self.wdo_positions)
    
    @property
    def has_win_position(self) -> bool:
        return len(self.win_positions) > 0
    
    @property
    def has_wdo_position(self) -> bool:
        return len(self.wdo_positions) > 0


@dataclass
class OrderDecision:
    """Resultado da avaliação de uma ordem pelo PM."""
    order: Order
    approved: bool
    reason: str = ""
    adjusted_qty: int = 0  # Se > 0, o lote foi reduzido
    
    @property
    def final_qty(self) -> int:
        return self.adjusted_qty if self.adjusted_qty > 0 else self.order.qty


class PortfolioManager:
    """
    Árbitro central que avalia todas as ordens submetidas em cada barra
    e decide quais são aprovadas, reduzidas ou rejeitadas.
    """

    def __init__(self, config: dict = None):
        """
        Args:
            config: Configuração opcional com overrides:
                - 'max_positions_win': int (default 2)
                - 'max_positions_wdo': int (default 2)
                - 'max_total_positions': int (default 4)
                - 'enable_correlation_reduction': bool (default True)
                - 'correlation_reduction_factor': float (default 0.5)
                - 'enable_precedence_rules': bool (default True)
        """
        config = config or {}
        
        # === Limites de Exposição ===
        self.max_positions_win: int = config.get('max_positions_win', 2)
        self.max_positions_wdo: int = config.get('max_positions_wdo', 2)
        self.max_total_positions: int = config.get('max_total_positions', 4)
        
        # === Correlação WIN×WDO ===
        self.enable_correlation_reduction: bool = config.get('enable_correlation_reduction', True)
        self.correlation_reduction_factor: float = config.get('correlation_reduction_factor', 0.5)
        
        # === Regras de Precedência ===
        self.enable_precedence_rules: bool = config.get('enable_precedence_rules', True)
        
        # === Gate de Regime Contextual (Etapa 6.5) ===
        self.enable_regime_gate: bool = config.get('enable_regime_gate', True)
        self.regime_gate_min_confidence: float = config.get('regime_gate_min_confidence', 0.3)
        
        # === Estado ===
        self.state = PortfolioState()
        self._strategies: Dict[str, 'BaseStrategy'] = {}  # Referência às instâncias
        
        # === Regime Atual (atualizado a cada evaluate_orders) ===
        self._current_regime_win: Optional[RegimeResult] = None
        self._current_regime_wdo: Optional[RegimeResult] = None
        
        # === Estado Brooks V4 (Matriz de Permissão - Etapa 9) ===
        self._current_brooks_state_win: BrooksState = BrooksState.TRANSICAO
        self._current_brooks_state_wdo: BrooksState = BrooksState.TRANSICAO
        
        # === Contexto Macro 20D (Etapa 9 — Visão Fernando/Brooks) ===
        self.enable_macro_context: bool = config.get('enable_macro_context', False)
        self._macro_engine_win = MacroContextEngine()
        self._macro_engine_wdo = MacroContextEngine()
        self._macro_context_win: str = 'INDEFINIDO'
        self._macro_context_wdo: str = 'INDEFINIDO'
        self._macro_gate_rejections: int = 0
        
        # === Log de decisões (para auditoria) ===
        self._decision_log: List[OrderDecision] = []  # Log diário (resetado a cada dia)
        self._regime_gate_rejections: int = 0  # Contador total de vetos por regime
        self._regime_veto_log: List[Dict] = []  # Log COMPLETO de vetos (nunca resetado)

    # ================================================================
    # INTERFACE PÚBLICA
    # ================================================================

    def register_strategy(self, strategy) -> None:
        """Registra uma instância de estratégia no PM."""
        self._strategies[strategy.instance_id] = strategy

    def evaluate_orders(self, orders: List[Order], context: dict = None) -> List[OrderDecision]:
        """
        Avalia um lote de ordens submetidas na mesma barra.
        
        Args:
            orders: Lista de ordens submetidas por todas as instâncias nesta barra.
            context: Contexto adicional (ex: indicadores, bar atual).
        
        Returns:
            Lista de OrderDecision (uma por ordem), indicando aprovação/rejeição.
        """
        if not orders:
            return []
        
        context = context or {}
        decisions = []
        
        # === CLASSIFICAR REGIME ATUAL (antes de tudo) ===
        self._classify_current_regime(context)
        
        # === FASE 1: Filtros individuais (limites de exposição, bloqueios) ===
        pre_filtered = self._apply_individual_filters(orders)
        
        # === FASE 1.5: Gate de Regime Contextual (Etapa 6.5) ===
        if self.enable_regime_gate:
            pre_filtered = self._apply_regime_gate(pre_filtered)
        
        # === FASE 1.6: Gate de Contexto Macro 20D (Etapa 9) ===
        if self.enable_macro_context:
            pre_filtered = self._apply_macro_context_gate(pre_filtered)
        
        # === FASE 2: Resolução de conflitos entre instâncias (com prioridade dinâmica) ===
        if self.enable_precedence_rules:
            resolved = self._apply_precedence_rules(pre_filtered, context)
        else:
            resolved = pre_filtered
        
        # === FASE 3: Redução por correlação WIN×WDO ===
        if self.enable_correlation_reduction:
            resolved = self._apply_correlation_reduction(resolved)
        
        # === FASE 4: Limite de exposição total ===
        final = self._apply_exposure_limits(resolved)
        
        # Registrar no log
        self._decision_log.extend(final)
        
        return final

    def on_trade_closed(self, trade: Trade) -> None:
        """
        Notifica o PM que um trade foi fechado.
        Atualiza contadores e verifica travas disciplinares.
        """
        # Atualizar contadores
        if trade.asset == Asset.WIN:
            self.state.daily_trades_win += 1
            self.state.daily_pnl_win += trade.net_pnl
        else:
            self.state.daily_trades_wdo += 1
            self.state.daily_pnl_wdo += trade.net_pnl
        
        # === Trava Disciplinar SM4 ===
        # Se SM1 E SM4 tomaram stop no mesmo dia, SM4 é bloqueada
        if trade.exit_reason == ExitReason.STOP:
            self._check_sm4_discipline(trade)
        
        # Remover posição do estado
        self._remove_position(trade)

    def on_position_opened(self, position: Position) -> None:
        """Notifica o PM que uma nova posição foi aberta."""
        if position.asset == Asset.WIN:
            self.state.win_positions.append(position)
        else:
            self.state.wdo_positions.append(position)

    def on_day_start(self, current_date: date) -> None:
        """Reset diário do estado do portfólio."""
        self.state = PortfolioState()
        self._decision_log = []  # Reset diário (normal)
        # NOTA: _regime_veto_log e _regime_gate_rejections NÃO são resetados
        # para manter auditoria completa do semestre

    def on_day_end(self, current_date: date) -> None:
        """Limpeza de fim de dia."""
        pass  # As posições já foram fechadas pelo Runner

    # ================================================================
    # FASE 1: FILTROS INDIVIDUAIS
    # ================================================================

    def _apply_individual_filters(self, orders: List[Order]) -> List[OrderDecision]:
        """
        Filtra ordens individualmente (sem considerar conflitos entre elas).
        Rejeita ordens de instâncias bloqueadas ou que excedem limites.
        """
        decisions = []
        
        for order in orders:
            instance_id = order.instance_id
            strategy = self._strategies.get(instance_id)
            
            # Verificar se a instância existe
            if strategy is None:
                decisions.append(OrderDecision(
                    order=order, approved=False,
                    reason=f"Instância {instance_id} não registrada no PM"
                ))
                continue
            
            # Verificar bloqueio da instância
            if strategy._is_blocked:
                decisions.append(OrderDecision(
                    order=order, approved=False,
                    reason=f"Instância bloqueada: {strategy._block_reason}"
                ))
                continue
            
            # Verificar limite diário de trades
            if strategy.max_daily_trades > 0:
                if strategy._daily_trades >= strategy.max_daily_trades:
                    decisions.append(OrderDecision(
                        order=order, approved=False,
                        reason=f"Limite diário atingido ({strategy.max_daily_trades})"
                    ))
                    continue
            
            # Verificar se já tem posição aberta (1 posição por instância)
            if strategy.is_positioned():
                decisions.append(OrderDecision(
                    order=order, approved=False,
                    reason="Instância já posicionada"
                ))
                continue
            
            # Verificar se já tem ordens pendentes no mercado (OCO, stop orders)
            # Impede que SM9 (e outras) re-armem enquanto já têm ordens ativas
            if strategy.has_pending_orders():
                decisions.append(OrderDecision(
                    order=order, approved=False,
                    reason="Instância já tem ordens pendentes no mercado"
                ))
                continue
            
            # Verificar trava SM4
            if self.state.sm4_blocked_today and 'SM4' in instance_id:
                decisions.append(OrderDecision(
                    order=order, approved=False,
                    reason="SM4 bloqueada (SM1+SM4 stoparam hoje)"
                ))
                continue
            
            # Passou nos filtros individuais
            decisions.append(OrderDecision(order=order, approved=True))
        
        return decisions

    # ================================================================
    # CLASSIFICAÇÃO DE REGIME (Etapa 6.5)
    # ================================================================

    def _classify_current_regime(self, context: dict) -> None:
        """
        Classifica o regime de mercado atual para WIN e WDO.
        Usa o bars_buffer passado pelo DualAssetRunner no context.
        
        ATUALIZAÇÃO V4 (Etapa 9): Agora também classifica o estado Brooks
        para uso na Matriz de Permissão.
        """
        bars_win = context.get('bars_buffer_win', [])
        bars_wdo = context.get('bars_buffer_wdo', [])
        indicators_win = context.get('indicators_win')
        indicators_wdo = context.get('indicators_wdo')
        
        # Classificar regime WIN (legacy)
        if bars_win and indicators_win and len(bars_win) >= 10:
            self._current_regime_win = classify_regime(bars_win, indicators_win)
        else:
            self._current_regime_win = RegimeResult(
                regime=MarketRegime.TRANSITION,
                confidence=0.0, trend_direction=0,
                amplitude_atr=0.0, ema_slope=0.0, bars_in_regime=0
            )
        
        # Classificar regime WDO (legacy)
        if bars_wdo and indicators_wdo and len(bars_wdo) >= 10:
            self._current_regime_wdo = classify_regime(bars_wdo, indicators_wdo)
        else:
            self._current_regime_wdo = RegimeResult(
                regime=MarketRegime.TRANSITION,
                confidence=0.0, trend_direction=0,
                amplitude_atr=0.0, ema_slope=0.0, bars_in_regime=0
            )
        
        # === NOVO: Classificar estado Brooks V4 (Matriz de Permissão) ===
        from core.models import Asset as AssetEnum
        if bars_win and indicators_win and len(bars_win) >= 25:
            self._current_brooks_state_win = classify_brooks_state(bars_win, indicators_win, AssetEnum.WIN)
        else:
            self._current_brooks_state_win = BrooksState.TRANSICAO
        
        if bars_wdo and indicators_wdo and len(bars_wdo) >= 25:
            self._current_brooks_state_wdo = classify_brooks_state(bars_wdo, indicators_wdo, AssetEnum.WDO)
        else:
            self._current_brooks_state_wdo = BrooksState.TRANSICAO

    # ================================================================
    # FASE 1.5: GATE DE REGIME CONTEXTUAL (Etapa 6.5)
    # ================================================================

    def _apply_regime_gate(self, decisions: List[OrderDecision]) -> List[OrderDecision]:
        """
        Veta instâncias usando a MATRIZ DE PERMISSÃO BROOKS V4.
        
        ATUALIZAÇÃO Etapa 9:
        Substitui o gate genérico (trend/consolidation) pela Matriz de Permissão
        baseada nos 7 estados do Al Brooks, validada em 18 meses de dados.
        
        Lógica:
        1. Classifica o estado Brooks atual (já feito em _classify_current_regime)
        2. Consulta a Matriz: a instância tem permissão para operar neste estado?
        3. Se NÃO: veta a ordem.
        4. Se SIM: aprova.
        
        Fail-open: Se a instância não está na Matriz, PERMITE (segurança).
        
        [FONTE]: Etapa 9, Análise de 2.610 trades x 7 estados Brooks.
        """
        result = []
        
        for d in decisions:
            if not d.approved:
                result.append(d)
                continue
            
            instance_id = d.order.instance_id
            
            # Determinar qual estado Brooks usar (baseado no ativo da instância)
            asset = self._get_asset(d)
            if asset == Asset.WIN:
                brooks_state = self._current_brooks_state_win
            else:
                brooks_state = self._current_brooks_state_wdo
            
            # === VETO POR REGIME INVALID (legacy, mantido como segurança) ===
            regime_result = self._current_regime_win if asset == Asset.WIN else self._current_regime_wdo
            if regime_result and regime_result.regime == MarketRegime.INVALID:
                d.approved = False
                d.reason = "Regime INVÁLIDO (spike violento) — todas as instâncias vetadas"
                self._regime_gate_rejections += 1
                self._regime_veto_log.append({
                    'instance_id': instance_id,
                    'regime': 'INVALID',
                    'brooks_state': brooks_state.value,
                    'reason': d.reason,
                })
                result.append(d)
                continue
            
            # === MATRIZ DE PERMISSÃO BROOKS V4 ===
            if not is_permitted(instance_id, brooks_state):
                d.approved = False
                d.reason = f"Matriz Brooks: {instance_id} vetada em {brooks_state.value}"
                self._regime_gate_rejections += 1
                self._regime_veto_log.append({
                    'instance_id': instance_id,
                    'brooks_state': brooks_state.value,
                    'reason': d.reason,
                })
                result.append(d)
                continue
            
            # Passou na Matriz de Permissão
            result.append(d)
        
        return result

    def _get_regime_priority_group(self, instance_id: str) -> int:
        """
        Retorna o grupo de prioridade da instância baseado no regime atual.
        Grupo 0 = prioridade máxima (compatível com regime)
        Grupo 1 = prioridade rebaixada (incompatível com regime)
        
        Usado na FASE 2 para prioridade dinâmica.
        
        IMPORTANTE (Correção Etapa 6.5 v2): Só rebaixa prioridade se a confiança
        do classificador de regime for >= regime_gate_min_confidence.
        Se a confiança é baixa, TODOS ficam no Grupo 0 (sem rebaixamento).
        Isso garante consistência com o Gate de Regime (que também usa o threshold).
        """
        strategy = self._strategies.get(instance_id)
        if strategy is None:
            return 0  # Sem info = prioridade normal (não penalizar)
        
        regime_filter = strategy.parameters.get('regime_filter', None)
        if regime_filter is None:
            return 0  # Sem filtro = prioridade normal
        
        if regime_filter == 'both':
            return 0  # Sempre prioridade máxima
        
        # Determinar regime atual do ativo
        asset = strategy.asset
        regime_result = self._current_regime_win if asset == Asset.WIN else self._current_regime_wdo
        
        if regime_result is None:
            return 0  # Sem dados de regime = não penalizar
        
        current_regime = regime_result.regime
        confidence = regime_result.confidence
        
        # === CORREÇÃO CRÍTICA: Só rebaixar se confiança é suficiente ===
        # Se o classificador não tem certeza, todos ficam iguais (menor SM vence)
        if confidence < self.regime_gate_min_confidence:
            return 0  # Confiança baixa = não rebaixar ninguém
        
        is_trend = current_regime in (MarketRegime.TREND_BULL, MarketRegime.TREND_BEAR)
        is_consolidation = current_regime == MarketRegime.CONSOLIDATION
        
        if regime_filter == 'trend':
            return 0 if is_trend else 1
        elif regime_filter == 'consolidation':
            return 0 if is_consolidation else 1
        
        return 0

    # ================================================================
    # FASE 2: REGRAS DE PRECEDÊNCIA (CONFLITOS LÓGICOS)
    # ================================================================

    def _apply_precedence_rules(self, decisions: List[OrderDecision], context: dict) -> List[OrderDecision]:
        """
        Resolve conflitos entre instâncias que querem operar na mesma barra.
        Implementa as 12 regras do Blueprint V4, Seção 6.2.
        """
        # Separar aprovadas das rejeitadas
        approved = [d for d in decisions if d.approved]
        rejected = [d for d in decisions if not d.approved]
        
        if len(approved) <= 1:
            return decisions  # Sem conflito possível
        
        # Agrupar por ativo e direção
        win_longs = [d for d in approved if self._get_asset(d) == Asset.WIN and d.order.direction == 1]
        win_shorts = [d for d in approved if self._get_asset(d) == Asset.WIN and d.order.direction == -1]
        wdo_longs = [d for d in approved if self._get_asset(d) == Asset.WDO and d.order.direction == 1]
        wdo_shorts = [d for d in approved if self._get_asset(d) == Asset.WDO and d.order.direction == -1]
        
        # Resolver conflitos intra-ativo (mesma direção — escolher a melhor)
        final_approved = []
        final_approved.extend(self._resolve_same_direction(win_longs, context))
        final_approved.extend(self._resolve_same_direction(win_shorts, context))
        final_approved.extend(self._resolve_same_direction(wdo_longs, context))
        final_approved.extend(self._resolve_same_direction(wdo_shorts, context))
        
        # Resolver conflitos de direção oposta no mesmo ativo
        # (ex: SM6 quer comprar WIN, SM8 quer vender WIN)
        final_approved = self._resolve_opposite_directions(final_approved, context)
        
        # Combinar com as já rejeitadas
        final_approved_ids = {d.order.id for d in final_approved}
        for d in approved:
            if d.order.id not in final_approved_ids:
                d.approved = False
                d.reason = "Perdeu precedência para outra instância"
                rejected.append(d)
        
        return final_approved + rejected

    def _resolve_same_direction(self, decisions: List[OrderDecision], context: dict) -> List[OrderDecision]:
        """
        Quando múltiplas instâncias querem operar na mesma direção no mesmo ativo,
        aplica regras de precedência para escolher apenas UMA.
        
        Regra geral: Menor número de SM tem precedência (SM1 > SM2 > ... > SM12),
        EXCETO quando regras específicas se aplicam.
        """
        if len(decisions) <= 1:
            return decisions
        
        # Extrair SM numbers para aplicar regras específicas
        sm_map = {}
        for d in decisions:
            sm_num = self._extract_sm_number(d.order.instance_id)
            sm_map[sm_num] = d
        
        # === Regra 2/3: SM6 vs SM7 ===
        if 6 in sm_map and 7 in sm_map:
            # Contexto determina precedência
            # Se spike vertical com volume → SM7 vence
            # Se pullback em canal amplo → SM6 vence
            # Default: SM7 vence (spike é mais urgente)
            winner = self._resolve_sm6_vs_sm7(sm_map[6], sm_map[7], context)
            loser_num = 6 if winner == sm_map[7] else 7
            sm_map[loser_num].approved = False
            sm_map[loser_num].reason = f"SM{loser_num} perdeu precedência para SM{13-loser_num} (Regra 2/3)"
            del sm_map[loser_num]
        
        # === Regra 1: SM10 vs SM12 ===
        if 10 in sm_map and 12 in sm_map:
            # SM10 (MTR) SEMPRE tem precedência sobre SM12
            sm_map[12].approved = False
            sm_map[12].reason = "SM12 bloqueada: SM10 (MTR) tem precedência (Regra 1)"
            del sm_map[12]
        
        # === Regra 4: SM11 vs SM8 ===
        if 11 in sm_map and 8 in sm_map:
            # SM11 (Wedge) tem precedência sobre SM8 (Range Fader)
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM11 (Wedge) tem precedência (Regra 4)"
            del sm_map[8]
        
        # === Regra 6: SM8 vs SM9 ===
        if 8 in sm_map and 9 in sm_map:
            # SM9 tem precedência se origem do padrão é boa
            sm_map[8].approved = False
            sm_map[8].reason = "SM8 bloqueada: SM9 (Breakout) tem precedência (Regra 6)"
            del sm_map[8]
        
        # === Regra 11: SM11 + SM10 (Confluência) ===
        if 11 in sm_map and 10 in sm_map:
            # Ambos aprovados — confluência máxima (wedge + MTR)
            # Lote somado (tratado no nível de exposição)
            pass
        
        # Se ainda há mais de 1, aplicar PRIORIDADE DINÂMICA (Etapa 6.5):
        # Grupo 0 (compatível com regime) tem precedência sobre Grupo 1 (incompatível).
        # Dentro do mesmo grupo, menor SM vence.
        if len(sm_map) > 1:
            # Calcular grupo de prioridade para cada SM
            sm_priorities = []
            for sm_num, d in sm_map.items():
                priority_group = self._get_regime_priority_group(d.order.instance_id)
                sm_priorities.append((priority_group, sm_num, d))
            
            # Ordenar: primeiro por grupo (0 antes de 1), depois por SM number
            sm_priorities.sort(key=lambda x: (x[0], x[1]))
            
            winner_group, winner_sm, _ = sm_priorities[0]
            for priority_group, sm_num, d in sm_priorities[1:]:
                # Exceção: SM11 + SM10 são confluência (ambos passam)
                if sm_num == 11 and 10 in sm_map:
                    continue
                if sm_num == 10 and 11 in sm_map:
                    continue
                sm_map[sm_num].approved = False
                if priority_group > winner_group:
                    sm_map[sm_num].reason = f"SM{sm_num} perdeu precedência para SM{winner_sm} (regime favorável)"
                else:
                    sm_map[sm_num].reason = f"SM{sm_num} perdeu precedência para SM{winner_sm} (menor número)"
        
        return [d for d in decisions if d.approved]

    def _resolve_opposite_directions(self, decisions: List[OrderDecision], context: dict) -> List[OrderDecision]:
        """
        Resolve conflitos quando instâncias querem operar em direções opostas
        no mesmo ativo (ex: SM6 quer comprar WIN, SM8 quer vender WIN).
        
        Regra: A que acionar gatilho primeiro vence (FIFO temporal).
        Como estamos na mesma barra, aplica-se a regra de precedência por SM number.
        """
        # Agrupar por ativo
        win_decisions = [d for d in decisions if d.approved and self._get_asset(d) == Asset.WIN]
        wdo_decisions = [d for d in decisions if d.approved and self._get_asset(d) == Asset.WDO]
        
        # Verificar conflito de direção em WIN
        self._resolve_direction_conflict(win_decisions)
        # Verificar conflito de direção em WDO
        self._resolve_direction_conflict(wdo_decisions)
        
        return [d for d in decisions if d.approved]

    def _resolve_direction_conflict(self, decisions: List[OrderDecision]) -> None:
        """Se há ordens em direções opostas no mesmo ativo, a de menor SM vence."""
        if len(decisions) < 2:
            return
        
        longs = [d for d in decisions if d.order.direction == 1]
        shorts = [d for d in decisions if d.order.direction == -1]
        
        if not longs or not shorts:
            return  # Sem conflito de direção
        
        # Há conflito: escolher a de menor SM
        all_conflicting = longs + shorts
        sm_numbers = [(self._extract_sm_number(d.order.instance_id), d) for d in all_conflicting]
        sm_numbers.sort(key=lambda x: x[0])
        
        # O primeiro (menor SM) vence, os outros são rejeitados
        winner = sm_numbers[0][1]
        for sm_num, d in sm_numbers[1:]:
            if d.order.direction != winner.order.direction:
                d.approved = False
                d.reason = f"Conflito de direção: SM{sm_numbers[0][0]} tem precedência"

    # ================================================================
    # FASE 3: REDUÇÃO POR CORRELAÇÃO WIN×WDO
    # ================================================================

    def _apply_correlation_reduction(self, decisions: List[OrderDecision]) -> List[OrderDecision]:
        """
        Se há ordens aprovadas na mesma direção macro para WIN e WDO
        simultaneamente, reduz o lote de ambas pela metade.
        
        Exceção: SM8 (scalps curtos) pode operar WIN e WDO simultaneamente
        sem redução.
        """
        approved = [d for d in decisions if d.approved]
        
        win_approved = [d for d in approved if self._get_asset(d) == Asset.WIN]
        wdo_approved = [d for d in approved if self._get_asset(d) == Asset.WDO]
        
        if not win_approved or not wdo_approved:
            return decisions  # Sem correlação
        
        # Verificar se são na mesma direção macro
        win_dir = win_approved[0].order.direction if win_approved else 0
        wdo_dir = wdo_approved[0].order.direction if wdo_approved else 0
        
        if win_dir == wdo_dir and win_dir != 0:
            # Mesma direção — aplicar redução
            for d in approved:
                # Exceção: SM8 não sofre redução
                if 'SM8' in d.order.instance_id:
                    continue
                
                reduced_qty = max(1, int(d.order.qty * self.correlation_reduction_factor))
                if reduced_qty < d.order.qty:
                    d.adjusted_qty = reduced_qty
                    d.reason = f"Lote reduzido por correlação WIN×WDO ({d.order.qty} → {reduced_qty})"
        
        return decisions

    # ================================================================
    # FASE 4: LIMITES DE EXPOSIÇÃO
    # ================================================================

    def _apply_exposure_limits(self, decisions: List[OrderDecision]) -> List[OrderDecision]:
        """
        Garante que o total de posições não exceda os limites configurados.
        """
        approved = [d for d in decisions if d.approved]
        rejected = [d for d in decisions if not d.approved]
        
        # Contar posições atuais
        current_win = len(self.state.win_positions)
        current_wdo = len(self.state.wdo_positions)
        current_total = current_win + current_wdo
        
        final_approved = []
        
        for d in approved:
            asset = self._get_asset(d)
            
            # Verificar limite por ativo
            if asset == Asset.WIN:
                if current_win >= self.max_positions_win:
                    d.approved = False
                    d.reason = f"Limite de posições WIN atingido ({self.max_positions_win})"
                    rejected.append(d)
                    continue
                current_win += 1
            else:
                if current_wdo >= self.max_positions_wdo:
                    d.approved = False
                    d.reason = f"Limite de posições WDO atingido ({self.max_positions_wdo})"
                    rejected.append(d)
                    continue
                current_wdo += 1
            
            # Verificar limite total
            current_total += 1
            if current_total > self.max_total_positions:
                d.approved = False
                d.reason = f"Limite total de posições atingido ({self.max_total_positions})"
                rejected.append(d)
                current_total -= 1
                if asset == Asset.WIN:
                    current_win -= 1
                else:
                    current_wdo -= 1
                continue
            
            final_approved.append(d)
        
        return final_approved + rejected

    # ================================================================
    # REGRAS ESPECÍFICAS
    # ================================================================

    def _resolve_sm6_vs_sm7(self, sm6_decision: OrderDecision, sm7_decision: OrderDecision, context: dict) -> OrderDecision:
        """
        Regra 2/3: SM6 (Pullback) vs SM7 (Momentum).
        - Se spike vertical com volume → SM7 vence.
        - Se pullback profundo em canal amplo → SM6 vence.
        
        Heurística: Usa o ATR e delta da barra para inferir contexto.
        Se delta > 2×ATR → spike → SM7.
        Caso contrário → pullback → SM6.
        """
        # Tentar extrair contexto da barra atual
        bar = context.get('current_bar')
        indicators = context.get('indicators')
        
        if bar and indicators and indicators.atr_14 > 0:
            bar_range = bar.high - bar.low
            # Se a barra atual tem range > 2×ATR e delta forte → spike
            if bar_range > 2 * indicators.atr_14 and abs(bar.delta) > bar.volume * 0.3:
                return sm7_decision  # SM7 vence (spike)
            else:
                return sm6_decision  # SM6 vence (pullback)
        
        # Default: SM7 vence (spike é mais urgente e raro)
        return sm7_decision

    def _check_sm4_discipline(self, trade: Trade) -> None:
        """
        Trava Disciplinar SM4: Se SM1 E SM4 tomaram stop no mesmo dia,
        SM4 é bloqueada até meia-noite.
        """
        if 'SM1' in trade.instance_id or 'SM4' in trade.instance_id:
            # Verificar se ambas SM1 e SM4 já stoparam hoje
            sm1_stopped = any(
                'SM1' in t.instance_id and t.exit_reason == ExitReason.STOP
                for t in self._get_today_trades()
            )
            sm4_stopped = any(
                'SM4' in t.instance_id and t.exit_reason == ExitReason.STOP
                for t in self._get_today_trades()
            )
            
            # Incluir o trade atual na verificação
            if 'SM1' in trade.instance_id:
                sm1_stopped = True
            if 'SM4' in trade.instance_id:
                sm4_stopped = True
            
            if sm1_stopped and sm4_stopped:
                self.state.sm4_blocked_today = True
                # Bloquear a instância SM4
                for sid, strategy in self._strategies.items():
                    if 'SM4' in sid:
                        strategy._block("SM1+SM4 stoparam no mesmo dia")

    # ================================================================
    # HELPERS
    # ================================================================

    def _get_asset(self, decision: OrderDecision) -> Asset:
        """Determina o ativo de uma ordem pela instância."""
        strategy = self._strategies.get(decision.order.instance_id)
        if strategy:
            return strategy.asset
        # Fallback: inferir do instance_id
        if 'WIN' in decision.order.instance_id:
            return Asset.WIN
        return Asset.WDO

    def _extract_sm_number(self, instance_id: str) -> int:
        """Extrai o número do SM do instance_id (ex: 'SM7_MOMENTUM_LONG' → 7)."""
        try:
            # Formato esperado: SM{N}_...
            parts = instance_id.split('_')
            for part in parts:
                if part.startswith('SM') and part[2:].isdigit():
                    return int(part[2:])
            # Fallback: tentar extrair qualquer número após SM
            import re
            match = re.search(r'SM(\d+)', instance_id)
            if match:
                return int(match.group(1))
        except (ValueError, IndexError):
            pass
        return 99  # Número alto = baixa precedência

    def _remove_position(self, trade: Trade) -> None:
        """Remove uma posição do estado baseado no trade fechado."""
        if trade.asset == Asset.WIN:
            self.state.win_positions = [
                p for p in self.state.win_positions
                if p.instance_id != trade.instance_id
            ]
        else:
            self.state.wdo_positions = [
                p for p in self.state.wdo_positions
                if p.instance_id != trade.instance_id
            ]

    def _get_today_trades(self) -> List[Trade]:
        """Retorna todos os trades fechados hoje (de todas as instâncias)."""
        trades = []
        for strategy in self._strategies.values():
            trades.extend(strategy._trades_today)
        return trades

    # ================================================================
    # REPRESENTAÇÃO E DIAGNÓSTICO
    # ================================================================

    def get_status(self) -> dict:
        """Retorna o status atual do PM para diagnóstico."""
        return {
            'win_positions': len(self.state.win_positions),
            'wdo_positions': len(self.state.wdo_positions),
            'total_positions': self.state.total_positions,
            'daily_trades_win': self.state.daily_trades_win,
            'daily_trades_wdo': self.state.daily_trades_wdo,
            'daily_pnl_win': self.state.daily_pnl_win,
            'daily_pnl_wdo': self.state.daily_pnl_wdo,
            'sm4_blocked': self.state.sm4_blocked_today,
            'decisions_today': len(self._decision_log),
            'approved_today': sum(1 for d in self._decision_log if d.approved),
            'rejected_today': sum(1 for d in self._decision_log if not d.approved),
        }

    def __repr__(self) -> str:
        return (
            f"<PortfolioManager positions={self.state.total_positions} "
            f"strategies={len(self._strategies)}>"
        )

    # ================================================================
    # CONTEXTO MACRO 20D (Etapa 9 — Visão Fernando/Brooks)
    # ================================================================

    def update_macro_context(self, day_data_win: Dict, day_data_wdo: Dict, 
                             today_open_win: float, today_open_wdo: float) -> None:
        """
        Atualiza o contexto macro com os dados do dia anterior (chamado no on_day_start).
        
        Args:
            day_data_win: {date, open, high, low, close} do dia anterior (WIN)
            day_data_wdo: {date, open, high, low, close} do dia anterior (WDO)
            today_open_win: Preço de abertura de hoje (WIN)
            today_open_wdo: Preço de abertura de hoje (WDO)
        """
        if day_data_win:
            self._macro_engine_win.update_day(day_data_win)
            self._macro_context_win = self._macro_engine_win.classify_context(today_open_win)
        
        if day_data_wdo:
            self._macro_engine_wdo.update_day(day_data_wdo)
            self._macro_context_wdo = self._macro_engine_wdo.classify_context(today_open_wdo)

    def _apply_macro_context_gate(self, decisions: List['OrderDecision']) -> List['OrderDecision']:
        """
        Fase 1.6: Veta ordens de instâncias que NÃO têm permissão para operar
        no contexto macro atual (baseado na Matriz de Permissão 20D).
        """
        filtered = []
        
        for decision in decisions:
            if not decision.approved:
                filtered.append(decision)
                continue
            
            instance_id = decision.order.instance_id
            is_win = 'WIN' in instance_id
            
            # Determinar contexto macro do ativo
            macro_ctx = self._macro_context_win if is_win else self._macro_context_wdo
            
            # Se contexto é INDEFINIDO, permite (fail-open)
            if macro_ctx == 'INDEFINIDO':
                filtered.append(decision)
                continue
            
            # Verificar permissão na Matriz
            if macro_is_allowed(instance_id, macro_ctx):
                filtered.append(decision)
            else:
                # Vetar
                decision.approved = False
                decision.reason = f"MACRO_GATE: {instance_id} vetado em contexto {macro_ctx}"
                self._macro_gate_rejections += 1
                filtered.append(decision)
        
        return filtered

    @property
    def macro_context_win(self) -> str:
        return self._macro_context_win
    
    @property
    def macro_context_wdo(self) -> str:
        return self._macro_context_wdo
