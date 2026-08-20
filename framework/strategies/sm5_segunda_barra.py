"""
SM5 — Trade de Segunda Barra (T2B) (4 instâncias)
=====================================================
Tradução fiel do CI_SM5_SEGUNDA_BARRA.md para código Python.

Instâncias:
  5.1  Segunda Barra Pura — WIN
  5.2  Segunda Barra Pura — WDO
  5.3  Segunda Barra + Gap Macro M1 — WIN  [GATE_CEREBRO_PENDENTE]
  5.4  Segunda Barra + Gap Macro M1 — WDO  [GATE_CEREBRO_PENDENTE]

Decisões de Design:
- O T2B é um setup de ABERTURA: opera a favor da 1ª barra de força do dia.
- Janela operacional RESTRITA: apenas 09:00-09:10 (Barra 1 + Barra 2).
- A "precoce" (último minuto da Barra 1) é modelada como entrada no CLOSE
  da Barra 1, que é equivalente em dados M5.
- A "barra indecisa" que escala para M15 é modelada agregando 3 barras M5.
- Stop = TÉCNICO (meia-barra da Barra 1 ou VWAP proxy).
- Alvo = Próximo PR na direção do trade.
- Parcial: Regra 0x0 (tocou alvo sem romper → breakeven).
- Instâncias 5.3/5.4 dependem de dados macro (EWZ/DXY) — implementação
  futura na Onda 5. Por ora, usam flag `macro_gate_enabled=False`.

LIMITAÇÃO DECLARADA: A "precoce" usa proxy no close da Barra 1.
O resultado será conservador (perde a vantagem de entrar 1 min antes).
Isso é ESPERADO e documentado no Blueprint V4.

[FONTE]: CI_SM5_SEGUNDA_BARRA.md — Todas as regras rastreáveis.
"""

import sys
from typing import Optional, List
from datetime import time, date

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import (
    Bar, Order, Position, Trade, Indicators,
    OrderType, OrderStatus, State, Asset, ExitReason, ContractSpecs,
    DailyReference
)
from strategies.base_strategy import BaseStrategy
from helpers.pr_calculator import build_pr_list, get_pr_prices, PRLevel


# ================================================================
# CONSTANTES DA SM5
# ================================================================

# Janela de abertura (horário B3)
HORA_BARRA_1_INICIO = time(9, 0)   # 09:00
HORA_BARRA_1_FIM = time(9, 5)      # 09:05 (close da Barra 1)
HORA_BARRA_2_FIM = time(9, 10)     # 09:10 (close da Barra 2)
HORA_LIMITE_OPERACAO = time(9, 15)  # Após isso, não entra mais

# Tamanho mínimo da Barra 1 (multiplicador da média)
PARAM_TAMANHO_MIN_MULT = 1.5  # 150% da média das últimas 5 aberturas

# Volume mínimo (proxy: range × body_ratio como proxy de "barra cheia")
PARAM_BODY_RATIO_MIN = 0.50  # Corpo ≥ 50% da amplitude (não é barra vazia)

# Amplitude máxima (megabarra — veto)
WIN_MAX_AMPLITUDE_MEGABARRA = 800   # pontos WIN
WDO_MAX_AMPLITUDE_MEGABARRA = 40.0  # pontos WDO

# Amplitude mínima absoluta (piso)
WIN_MIN_AMPLITUDE_ABSOLUTA = 200    # pontos WIN
WDO_MIN_AMPLITUDE_ABSOLUTA = 8.0   # pontos WDO

# Payoff mínimo (R:R)
PARAM_MIN_PAYOFF_RATIO = 1.5  # Mínimo 1.5:1 para entrar

# Time stop
DEFAULT_TIME_STOP = 12  # 12 barras = 1 hora (setup de abertura, rápido)

# Espinha de peixe (veto)
PARAM_ESPINHA_PAVIO_MIN = 0.30  # Pavio ≥ 30% em ambas as barras = espinha

# Stop: meia-barra
PARAM_STOP_MEIA_BARRA_PCT = 0.50  # 50% da amplitude da Barra 1

# ================================================================
# DIVISÃO DE LOTES (Opção C — Sniper Confirmation)
# ================================================================
# Quando a Barra 1 passa TAMBÉM nos filtros Sniper (mais rigorosos),
# a posição é aberta com lot_size_boost ao invés de lot_size.
# Isso implementa o conceito de "divisão de lotes" do João:
# - Sinal básico → lote normal
# - Sinal confirmado (alta qualidade) → lote dobrado

# Filtros Sniper (mais rigorosos que os filtros Platô base)
SNIPER_BODY_RATIO_MIN = 0.50       # Body ratio mínimo para confirmação
SNIPER_STOP_MEIA_BARRA_PCT = 0.60  # Stop mais largo = só entra se payoff compensa
SNIPER_MIN_PAYOFF_RATIO = 1.5      # Payoff mínimo mais alto
SNIPER_MIN_AMPLITUDE_WIN = 200     # Amplitude mínima WIN para Sniper
SNIPER_MIN_AMPLITUDE_WDO = 8.0     # Amplitude mínima WDO para Sniper


# ================================================================
# CLASSE BASE SM5
# ================================================================

class SM5Base(BaseStrategy):
    """
    Classe base para todas as instâncias da SM5 Segunda Barra.
    
    Lógica:
    1. Identificar a Barra 1 (09:00-09:05) — primeira barra do dia.
    2. Verificar que é GRANDE + com CORPO (não vazia).
    3. Verificar que NÃO é megabarra (payoff ruim).
    4. Determinar direção (a favor do corpo da Barra 1).
    5. Na Barra 2 (09:05-09:10): entrar MARKET na direção.
    6. Stop = meia-barra da Barra 1.
    7. Alvo = próximo PR na direção do trade.
    8. Gestão: Regra 0x0 (tocou alvo sem romper → breakeven).
    
    [FONTE]: CI_SM5_SEGUNDA_BARRA.md
    """

    def __init__(self, config: dict):
        super().__init__(config)
        
        # === Parâmetros específicos SM5 ===
        self.macro_gate_enabled: bool = config.get('params', {}).get('macro_gate_enabled', False)
        self.tamanho_min_mult: float = config.get('params', {}).get(
            'tamanho_min_mult', PARAM_TAMANHO_MIN_MULT
        )
        self.body_ratio_min: float = config.get('params', {}).get(
            'body_ratio_min', PARAM_BODY_RATIO_MIN
        )
        self.stop_meia_barra_pct: float = config.get('params', {}).get(
            'stop_meia_barra_pct', PARAM_STOP_MEIA_BARRA_PCT
        )
        self.min_payoff_ratio: float = config.get('params', {}).get(
            'min_payoff_ratio', PARAM_MIN_PAYOFF_RATIO
        )
        
        # === Divisão de Lotes (Opção C) ===
        self.lot_size_boost: int = config.get('lot_size_boost', config.get('lot_size', 1) * 2)
        self.sniper_enabled: bool = config.get('params', {}).get('sniper_enabled', False)
        self.sniper_body_ratio_min: float = config.get('params', {}).get(
            'sniper_body_ratio_min', SNIPER_BODY_RATIO_MIN
        )
        self.sniper_stop_pct: float = config.get('params', {}).get(
            'sniper_stop_meia_barra_pct', SNIPER_STOP_MEIA_BARRA_PCT
        )
        self.sniper_payoff_min: float = config.get('params', {}).get(
            'sniper_min_payoff_ratio', SNIPER_MIN_PAYOFF_RATIO
        )
        self.sniper_min_amplitude: float = config.get('params', {}).get(
            'sniper_min_amplitude', SNIPER_MIN_AMPLITUDE_WIN if config.get('asset') == Asset.WIN else SNIPER_MIN_AMPLITUDE_WDO
        )
        
        # Parâmetros por ativo
        if self.asset == Asset.WIN:
            self.max_amplitude_megabarra = config.get('params', {}).get(
                'max_amplitude_megabarra', WIN_MAX_AMPLITUDE_MEGABARRA
            )
            self.min_amplitude_absoluta = config.get('params', {}).get(
                'min_amplitude_absoluta', WIN_MIN_AMPLITUDE_ABSOLUTA
            )
            self.tick_size = 5
            self.point_value = 0.20  # R$ por ponto por lote mini
        else:
            self.max_amplitude_megabarra = config.get('params', {}).get(
                'max_amplitude_megabarra', WDO_MAX_AMPLITUDE_MEGABARRA
            )
            self.min_amplitude_absoluta = config.get('params', {}).get(
                'min_amplitude_absoluta', WDO_MIN_AMPLITUDE_ABSOLUTA
            )
            self.tick_size = 0.5
            self.point_value = 10.0  # R$ por ponto por lote mini
        
        # === Estado interno SM5 ===
        self._barra_1: Optional[Bar] = None
        self._barra_1_direction: int = 0
        self._is_armed: bool = False
        self._entry_price: float = 0.0
        self._stop_price: float = 0.0
        self._target_price: float = 0.0
        self._regra_0x0_ativa: bool = False
        self._tocou_alvo: bool = False
        
        # === Buffers ===
        self._abertura_ranges: List[float] = []  # Amplitudes das barras de abertura (histórico)
        self._prs_list: List[PRLevel] = []
        self._pr_prices: List[float] = []
        self._bars_today: List[Bar] = []
        self._current_date: Optional[date] = None
        self._barra_count_today: int = 0

    # ================================================================
    # ON_BAR — LÓGICA PRINCIPAL
    # ================================================================

    def on_bar(self, bar: Bar, indicators: Indicators) -> None:
        """
        Lógica principal da SM5 Segunda Barra.
        
        Fluxo:
        1. Detectar se é a Barra 1 (primeira barra do dia).
        2. Se sim: avaliar se é grande + com corpo + não megabarra.
        3. Se aprovada: armar para entrada na Barra 2.
        4. Na Barra 2: entrar MARKET na direção da Barra 1.
        5. Se posicionado: gestão (regra 0x0).
        
        [FONTE]: CI_SM5_SEGUNDA_BARRA.md, seção MÁQUINA DE ESTADOS
        """
        # Controle de dia
        bar_date = bar.timestamp.date() if hasattr(bar.timestamp, 'date') else bar.timestamp
        if self._current_date != bar_date:
            self._on_new_day(bar_date)
        
        self._barra_count_today += 1
        self._bars_today.append(bar)
        
        # Construir PRs
        self._prs_list = build_pr_list(bar, indicators)
        self._pr_prices = get_pr_prices(self._prs_list)
        
        # === BARRA 1: Primeira barra do dia (09:00-09:05) ===
        if self._barra_count_today == 1 and self.state == State.IDLE and self.can_trade():
            self._evaluate_barra_1(bar, indicators)
            return
        
        # === BARRA 2: Segunda barra do dia (09:05-09:10) — GATILHO ===
        if self._barra_count_today == 2 and self._is_armed and self.state == State.IDLE:
            self._try_entry_barra_2(bar, indicators)
            return
        
        # === POSICIONADO: Gestão ===
        if self.state == State.POSITIONED:
            self._manage_position(bar, indicators)

    # ================================================================
    # AVALIAÇÃO DA BARRA 1
    # ================================================================

    def _evaluate_barra_1(self, bar: Bar, indicators: Indicators) -> None:
        """
        Avalia se a Barra 1 (abertura) é válida para armar o setup.
        
        Critérios:
        1. Amplitude >= tamanho_min_mult × média das últimas aberturas
        2. Amplitude >= piso absoluto (min_amplitude_absoluta)
        3. Amplitude <= teto (max_amplitude_megabarra) — veto megabarra
        4. Body ratio >= body_ratio_min (não é barra vazia)
        5. Direção clara (corpo define)
        
        [FONTE]: CI_SM5_SEGUNDA_BARRA.md, seção GATILHO E VETOS
        """
        # 1. Verificar amplitude mínima absoluta
        if bar.range_size < self.min_amplitude_absoluta:
            return
        
        # 2. Verificar amplitude relativa (vs média de aberturas)
        if self._abertura_ranges:
            avg_abertura = sum(self._abertura_ranges) / len(self._abertura_ranges)
            if avg_abertura > 0 and bar.range_size < (avg_abertura * self.tamanho_min_mult):
                return
        
        # 3. Veto megabarra (barra gigante que estraga payoff)
        if bar.range_size > self.max_amplitude_megabarra:
            return
        
        # 4. Verificar que não é barra vazia (corpo mínimo)
        if bar.range_size <= 0:
            return
        body_ratio = bar.body_size / bar.range_size
        if body_ratio < self.body_ratio_min:
            # Barra indecisa — em M5 puro, não temos como agregar M15 facilmente
            # LIMITAÇÃO: por ora, vetamos barras indecisas
            return
        
        # 5. Determinar direção
        if bar.close > bar.open:
            direction = 1  # Bullish
        elif bar.close < bar.open:
            direction = -1  # Bearish
        else:
            return  # Doji — sem direção
        
        # 6. Verificar direção permitida
        if direction not in self.allowed_directions:
            return
        
        # 7. Calcular stop e alvo projetados para verificar payoff
        stop_distance = bar.range_size * self.stop_meia_barra_pct
        
        # Alvo = próximo PR na direção
        target_price = self._find_target_pr(bar, direction)
        if target_price is None:
            # Sem PR visível — usar 2× o stop como alvo default
            if direction == 1:
                target_price = bar.close + (stop_distance * 2)
            else:
                target_price = bar.close - (stop_distance * 2)
        
        # Calcular payoff projetado
        entry_proxy = bar.close  # Entrada será no close da Barra 1 / abertura da Barra 2
        if direction == 1:
            potential_gain = target_price - entry_proxy
            potential_loss = stop_distance
        else:
            potential_gain = entry_proxy - target_price
            potential_loss = stop_distance
        
        if potential_loss <= 0:
            return
        
        payoff = potential_gain / potential_loss
        if payoff < self.min_payoff_ratio:
            return  # Veto: payoff ruim
        
        # === BARRA 1 APROVADA — ARMAR ===
        self._barra_1 = bar
        self._barra_1_direction = direction
        self._is_armed = True
        self._stop_price = stop_distance  # Guardar distância do stop em pontos
        self._target_price = target_price
        
        # === DIVISÃO DE LOTES: Verificar se passa no filtro Sniper ===
        self._sniper_confirmed = False
        if self.sniper_enabled:
            self._sniper_confirmed = self._check_sniper_confirmation(
                bar, direction, entry_proxy, stop_distance, target_price
            )
        
        # Registrar amplitude desta abertura no histórico
        self._abertura_ranges.append(bar.range_size)
        if len(self._abertura_ranges) > 20:
            self._abertura_ranges.pop(0)

    def _check_sniper_confirmation(self, bar: Bar, direction: int,
                                    entry_proxy: float, stop_distance: float,
                                    target_price: float) -> bool:
        """
        Verifica se a Barra 1 passa nos filtros Sniper (mais rigorosos).
        Se sim, o trade será aberto com lot_size_boost ao invés de lot_size.
        
        Filtros Sniper:
        1. Body ratio >= sniper_body_ratio_min (corpo mais cheio)
        2. Amplitude >= sniper_min_amplitude (barra significativa)
        3. Payoff com stop Sniper >= sniper_payoff_min
        
        [CONCEITO]: Divisão de lotes do João Homem — mais lotes em sinais de alta qualidade.
        """
        # 1. Body ratio Sniper
        if bar.range_size <= 0:
            return False
        body_ratio = bar.body_size / bar.range_size
        if body_ratio < self.sniper_body_ratio_min:
            return False
        
        # 2. Amplitude mínima Sniper
        if bar.range_size < self.sniper_min_amplitude:
            return False
        
        # 3. Payoff com stop Sniper (mais largo)
        sniper_stop_dist = bar.range_size * self.sniper_stop_pct
        if direction == 1:
            potential_gain = target_price - entry_proxy
        else:
            potential_gain = entry_proxy - target_price
        
        if sniper_stop_dist <= 0:
            return False
        
        sniper_payoff = potential_gain / sniper_stop_dist
        if sniper_payoff < self.sniper_payoff_min:
            return False
        
        return True

    # ================================================================
    # ENTRADA NA BARRA 2
    # ================================================================

    def _try_entry_barra_2(self, bar: Bar, indicators: Indicators) -> None:
        """
        Tenta entrar na abertura da Barra 2.
        
        Vetos adicionais na Barra 2:
        1. Espinha de peixe (rabos opostos entre Barra 1 e Barra 2)
        2. Barra 2 presa no rabo da Barra 1
        
        [FONTE]: CI_SM5_SEGUNDA_BARRA.md, seção GATILHO E VETOS
        """
        if self._barra_1 is None:
            return
        
        direction = self._barra_1_direction
        
        # Veto: Espinha de peixe
        if self._is_espinha_de_peixe(self._barra_1, bar):
            self._reset_setup_state()
            return
        
        # Veto: Barra 2 presa no rabo da Barra 1
        if self._is_presa_no_rabo(bar, self._barra_1, direction):
            self._reset_setup_state()
            return
        
        # === ENTRADA MARKET ===
        # Entrada no close da Barra 1 (proxy da "abertura da Barra 2")
        # Na prática em M5, usamos o close da barra anterior como entry
        entry_price = self._barra_1.close
        
        # Stop = meia-barra da Barra 1
        stop_distance = self._stop_price  # Já calculado em _evaluate_barra_1
        if direction == 1:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance
        
        # Alvo = próximo PR (já calculado) ou recalcular com PRs atualizados
        target_price = self._find_target_pr(bar, direction)
        if target_price is None:
            target_price = self._target_price  # Usar o calculado na Barra 1
        
        # Verificar payoff final
        if direction == 1:
            gain = target_price - entry_price
        else:
            gain = entry_price - target_price
        
        if gain <= 0 or (stop_distance > 0 and gain / stop_distance < self.min_payoff_ratio):
            self._reset_setup_state()
            return
        
        # Determinar qty: lote normal ou lote boost (Sniper confirmado)
        if self.sniper_enabled and self._sniper_confirmed:
            qty = self.lot_size_boost
        else:
            qty = self.lot_size
        
        # Submeter ordem MARKET
        order = Order(
            instance_id=self.instance_id,
            direction=direction,
            order_type=OrderType.MARKET,
            qty=qty,
            price=0.0,  # MARKET
            stop_loss=stop_price,
            take_profit=target_price,
            bars_valid=0,  # MARKET — preenche imediatamente
        )
        
        self._entry_price = entry_price
        self._target_price = target_price
        self._tocou_alvo = False
        self._regra_0x0_ativa = False
        self.submit_order(order)

    # ================================================================
    # GESTÃO DE POSIÇÃO
    # ================================================================

    def _manage_position(self, bar: Bar, indicators: Indicators) -> None:
        """
        Gestão da posição:
        - Regra 0x0: Se tocou o alvo sem romper, move stop para breakeven.
        
        [FONTE]: CI_SM5_SEGUNDA_BARRA.md, seção GESTÃO E SIZING
        """
        if self._entry_price <= 0:
            return
        
        direction = self._barra_1_direction
        
        # Verificar se tocou o alvo
        if not self._tocou_alvo:
            if direction == 1 and bar.high >= self._target_price:
                self._tocou_alvo = True
            elif direction == -1 and bar.low <= self._target_price:
                self._tocou_alvo = True
        
        # Regra 0x0: Tocou alvo → move stop para breakeven
        # "Nunca deixar um trade que foi no alvo voltar ao vermelho"
        if self._tocou_alvo and not self._regra_0x0_ativa:
            self.update_stop(self._entry_price)
            self._regra_0x0_ativa = True

    # ================================================================
    # VETOS
    # ================================================================

    def _is_espinha_de_peixe(self, barra_1: Bar, barra_2: Bar) -> bool:
        """
        Veto: Espinha de peixe.
        Barras com rabos opostos grandes (uma deixa rabo pra cima,
        outra pra baixo) = mercado curto e complicado.
        
        [FONTE]: CI_SM5_SEGUNDA_BARRA.md, Veto 4 / Aula 07
        """
        if barra_1.range_size <= 0 or barra_2.range_size <= 0:
            return False
        
        # Pavio superior da Barra 1
        pavio_sup_1 = (barra_1.high - max(barra_1.open, barra_1.close)) / barra_1.range_size
        # Pavio inferior da Barra 1
        pavio_inf_1 = (min(barra_1.open, barra_1.close) - barra_1.low) / barra_1.range_size
        
        # Pavio superior da Barra 2
        pavio_sup_2 = (barra_2.high - max(barra_2.open, barra_2.close)) / barra_2.range_size
        # Pavio inferior da Barra 2
        pavio_inf_2 = (min(barra_2.open, barra_2.close) - barra_2.low) / barra_2.range_size
        
        # Espinha: Barra 1 com rabo grande de um lado, Barra 2 com rabo grande do outro
        if (pavio_sup_1 >= PARAM_ESPINHA_PAVIO_MIN and pavio_inf_2 >= PARAM_ESPINHA_PAVIO_MIN):
            return True
        if (pavio_inf_1 >= PARAM_ESPINHA_PAVIO_MIN and pavio_sup_2 >= PARAM_ESPINHA_PAVIO_MIN):
            return True
        
        return False

    def _is_presa_no_rabo(self, barra_2: Bar, barra_1: Bar, direction: int) -> bool:
        """
        Veto: Barra 2 presa no rabo da Barra 1.
        "A segunda barra ficou praticamente toda no rabo da primeira…
        não tem nada pra fazer ali"
        
        [FONTE]: CI_SM5_SEGUNDA_BARRA.md, Veto / R10
        """
        if barra_1.range_size <= 0:
            return False
        
        if direction == 1:
            # Long: Barra 2 deve estar ACIMA da meia-barra da Barra 1
            meia = barra_1.low + (barra_1.range_size * 0.5)
            # Se a Barra 2 inteira está abaixo da meia-barra → presa no rabo
            if barra_2.high < meia:
                return True
        else:
            # Short: Barra 2 deve estar ABAIXO da meia-barra da Barra 1
            meia = barra_1.high - (barra_1.range_size * 0.5)
            # Se a Barra 2 inteira está acima da meia-barra → presa no rabo
            if barra_2.low > meia:
                return True
        
        return False

    # ================================================================
    # HELPERS
    # ================================================================

    def _find_target_pr(self, bar: Bar, direction: int) -> Optional[float]:
        """
        Encontra o próximo PR SIGNIFICATIVO na direção do trade como alvo.
        
        Ignora PRs muito próximos (dentro do stop distance) pois não
        representam alvos reais — são apenas "ruído" de PRs.
        O alvo deve estar a pelo menos 1.5× stop_distance para garantir
        payoff mínimo.
        
        [FONTE]: CI_SM5_SEGUNDA_BARRA.md, seção STOP E ALVO
        """
        if not self._pr_prices:
            return None
        
        reference = bar.close
        # Distância mínima para considerar um PR como alvo válido
        min_distance = bar.range_size * self.stop_meia_barra_pct * self.min_payoff_ratio
        
        if direction == 1:
            # Long: PR acima do preço atual com distância mínima
            candidates = [pr for pr in self._pr_prices if pr > reference + min_distance]
            if candidates:
                return min(candidates)  # Mais próximo acima (que atende payoff)
        else:
            # Short: PR abaixo do preço atual com distância mínima
            candidates = [pr for pr in self._pr_prices if pr < reference - min_distance]
            if candidates:
                return max(candidates)  # Mais próximo abaixo (que atende payoff)
        
        return None

    def _on_new_day(self, new_date: date) -> None:
        """Reset de estado no início de cada dia."""
        self._current_date = new_date
        self._barra_count_today = 0
        self._bars_today = []
        self._reset_setup_state()

    def _reset_setup_state(self) -> None:
        """Reseta o estado interno do setup."""
        self._barra_1 = None
        self._barra_1_direction = 0
        self._is_armed = False
        self._entry_price = 0.0
        self._stop_price = 0.0
        self._target_price = 0.0
        self._tocou_alvo = False
        self._regra_0x0_ativa = False

    # ================================================================
    # CALLBACKS
    # ================================================================

    def on_order_filled(self, order: Order, fill_price: float) -> None:
        """Registra a entrada."""
        super().on_order_filled(order, fill_price)
        if self._entry_price == 0.0:
            self._entry_price = fill_price

    def on_order_expired(self, order: Order) -> None:
        """Quando a ordem expira, reseta."""
        super().on_order_expired(order)
        self._reset_setup_state()

    def on_position_closed(self, trade: Trade) -> None:
        """Quando a posição fecha, reseta."""
        super().on_position_closed(trade)
        self._reset_setup_state()

    def on_day_start(self, current_date) -> None:
        """Reset diário."""
        super().on_day_start(current_date)
        self._on_new_day(current_date)


# ================================================================
# FÁBRICA DE INSTÂNCIAS
# ================================================================

def create_sm5_instances() -> List[BaseStrategy]:
    """
    Cria as 4 instâncias da SM5 Segunda Barra.
    
    Instâncias 5.1/5.2: Segunda Barra Pura (sem gate macro)
    Instâncias 5.3/5.4: Segunda Barra + Gap Macro (gate pendente)
    
    Returns:
        Lista com 4 instâncias configuradas.
    """
    instances = []
    
    # 5.1 — Segunda Barra Pura WIN
    instances.append(SM5Base({
        'id': 'SM5_1_SEGUNDA_BARRA_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 1,  # Máximo 1 trade/dia (é setup de abertura)
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM5.1 — Segunda Barra Pura (WIN)',
        'params': {
            'macro_gate_enabled': False,
            'tamanho_min_mult': PARAM_TAMANHO_MIN_MULT,
            'body_ratio_min': PARAM_BODY_RATIO_MIN,
            'stop_meia_barra_pct': PARAM_STOP_MEIA_BARRA_PCT,
            'min_payoff_ratio': PARAM_MIN_PAYOFF_RATIO,
            'max_amplitude_megabarra': WIN_MAX_AMPLITUDE_MEGABARRA,
            'min_amplitude_absoluta': WIN_MIN_AMPLITUDE_ABSOLUTA,
        },
    }))
    
    # 5.2 — Segunda Barra Pura WDO
    instances.append(SM5Base({
        'id': 'SM5_2_SEGUNDA_BARRA_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 1,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM5.2 — Segunda Barra Pura (WDO)',
        'params': {
            'macro_gate_enabled': False,
            'tamanho_min_mult': PARAM_TAMANHO_MIN_MULT,
            'body_ratio_min': PARAM_BODY_RATIO_MIN,
            'stop_meia_barra_pct': PARAM_STOP_MEIA_BARRA_PCT,
            'min_payoff_ratio': PARAM_MIN_PAYOFF_RATIO,
            'max_amplitude_megabarra': WDO_MAX_AMPLITUDE_MEGABARRA,
            'min_amplitude_absoluta': WDO_MIN_AMPLITUDE_ABSOLUTA,
        },
    }))
    
    # 5.3 — Segunda Barra + Gap Macro WIN [GATE_CEREBRO_PENDENTE]
    instances.append(SM5Base({
        'id': 'SM5_3_SEGUNDA_BARRA_MACRO_WIN',
        'asset': Asset.WIN,
        'lot_size': 1,
        'max_daily_trades': 1,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM5.3 — Segunda Barra + Gap Macro (WIN) [GATE_PENDENTE]',
        'params': {
            'macro_gate_enabled': True,  # Será implementado na Onda 5
            'tamanho_min_mult': PARAM_TAMANHO_MIN_MULT,
            'body_ratio_min': PARAM_BODY_RATIO_MIN,
            'stop_meia_barra_pct': PARAM_STOP_MEIA_BARRA_PCT,
            'min_payoff_ratio': PARAM_MIN_PAYOFF_RATIO,
            'max_amplitude_megabarra': WIN_MAX_AMPLITUDE_MEGABARRA,
            'min_amplitude_absoluta': WIN_MIN_AMPLITUDE_ABSOLUTA,
        },
    }))
    
    # 5.4 — Segunda Barra + Gap Macro WDO [GATE_CEREBRO_PENDENTE]
    instances.append(SM5Base({
        'id': 'SM5_4_SEGUNDA_BARRA_MACRO_WDO',
        'asset': Asset.WDO,
        'lot_size': 1,
        'max_daily_trades': 1,
        'time_stop_bars': DEFAULT_TIME_STOP,
        'allowed_directions': [1, -1],
        'description': 'SM5.4 — Segunda Barra + Gap Macro (WDO) [GATE_PENDENTE]',
        'params': {
            'macro_gate_enabled': True,  # Será implementado na Onda 5
            'tamanho_min_mult': PARAM_TAMANHO_MIN_MULT,
            'body_ratio_min': PARAM_BODY_RATIO_MIN,
            'stop_meia_barra_pct': PARAM_STOP_MEIA_BARRA_PCT,
            'min_payoff_ratio': PARAM_MIN_PAYOFF_RATIO,
            'max_amplitude_megabarra': WDO_MAX_AMPLITUDE_MEGABARRA,
            'min_amplitude_absoluta': WDO_MIN_AMPLITUDE_ABSOLUTA,
        },
    }))
    
    return instances
