"""
Market Reader — Módulo Unificado de Leitura de Mercado (3 Camadas)
===================================================================
Este módulo NÃO opera. Ele LÊ o mercado e fornece ao Cérebro (Portfolio Manager)
a informação necessária para decidir quais instâncias liberar ou bloquear.

CAMADA 1 — MACRO (20 dias):
  - Direção predominante (alta, baixa, lateral)
  - Posição da abertura no canal (topo, meio, fundo, breakout)
  - Contexto macro classificado (11 estados possíveis)

CAMADA 2 — ZONAS (20 dias em M5):
  - Mapa de zonas de briga (suportes e resistências com peso)
  - Distância do preço atual à zona mais próxima
  - Tipo da zona mais próxima (suporte ou resistência)
  - Força da zona (peso ponderado por recência e toques)

CAMADA 3 — FLUXO (barra atual):
  - Quem está no controle (comprador ou vendedor) — via delta
  - Pressão acumulada do dia (cum_delta)
  - Nível de atividade (volume vs mediana)
  - Presença institucional (max_single_trade)
  - Posição relativa ao VWAP (acima = comprador, abaixo = vendedor)
  - Absorção detectada (volume alto + sem movimento)

SAÍDA: MarketState — um snapshot completo que o Cérebro usa para decidir.

Autores: Manos e Fernando
Data: 08/08/2026
"""

import numpy as np
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from enum import Enum


# ============================================================
# ENUMS E DATACLASSES DE SAÍDA
# ============================================================

class DirecaoMacro(Enum):
    ALTA = 'ALTA'
    BAIXA = 'BAIXA'
    LATERAL = 'LATERAL'


class PosicaoCanal(Enum):
    BREAKOUT_ALTA = 'BREAKOUT_ALTA'
    TOPO = 'TOPO'
    MEIO = 'MEIO'
    FUNDO = 'FUNDO'
    BREAKOUT_BAIXA = 'BREAKOUT_BAIXA'


class FluxoControle(Enum):
    COMPRADOR_FORTE = 'COMPRADOR_FORTE'
    COMPRADOR_LEVE = 'COMPRADOR_LEVE'
    NEUTRO = 'NEUTRO'
    VENDEDOR_LEVE = 'VENDEDOR_LEVE'
    VENDEDOR_FORTE = 'VENDEDOR_FORTE'


class ProximidadeZona(Enum):
    NA_ZONA_SUPORTE = 'NA_ZONA_SUPORTE'
    PERTO_SUPORTE = 'PERTO_SUPORTE'
    LONGE_DE_ZONA = 'LONGE_DE_ZONA'
    PERTO_RESISTENCIA = 'PERTO_RESISTENCIA'
    NA_ZONA_RESISTENCIA = 'NA_ZONA_RESISTENCIA'


@dataclass
class MarketState:
    """Snapshot completo da leitura de mercado — usado pelo Cérebro para decidir."""
    
    # Camada 1 — Macro
    direcao_macro: DirecaoMacro = DirecaoMacro.LATERAL
    posicao_canal: PosicaoCanal = PosicaoCanal.MEIO
    contexto_macro: str = 'INDEFINIDO'
    
    # Camada 2 — Zonas
    proximidade_zona: ProximidadeZona = ProximidadeZona.LONGE_DE_ZONA
    zona_mais_proxima_preco: float = 0.0
    zona_mais_proxima_tipo: str = 'none'  # 'support' ou 'resistance'
    zona_mais_proxima_peso: float = 0.0
    distancia_zona_pts: float = 999.0
    total_zonas_fortes: int = 0
    
    # Camada 3 — Fluxo
    fluxo_controle: FluxoControle = FluxoControle.NEUTRO
    delta_barra: float = 0.0
    cum_delta_dia: float = 0.0
    volume_relativo: float = 1.0  # volume/mediana (>1 = acima da média)
    acima_vwap: bool = True
    absorcao_detectada: bool = False
    institucional_presente: bool = False


# ============================================================
# CONSTANTES
# ============================================================

LOOKBACK_DAYS = 20
ZONE_CLUSTER_PTS_WDO = 5.0    # Agrupamento de 5 pts (era 2 — gerava zonas demais)
ZONE_CLUSTER_PTS_WIN = 150.0
RECENCY_DECAY = 0.85
MIN_ZONE_WEIGHT = 0.5          # Peso mínimo mais alto (era 0.3 — passava lixo)
PERTO_ZONA_PTS_WDO = 8.0      # "Perto" = dentro de 8 pontos (era 5)
PERTO_ZONA_PTS_WIN = 250.0
NA_ZONA_PTS_WDO = 3.0          # "Na zona" = dentro de 3 pontos (era 2)
NA_ZONA_PTS_WIN = 100.0

# Volume/Delta thresholds (WDO)
VOLUME_MEDIAN_WDO = 19_878
DELTA_FORTE_WDO = 3_000     # Delta > 3000 = controle forte
DELTA_LEVE_WDO = 1_000      # Delta > 1000 = controle leve
MAX_TRADE_INSTITUCIONAL_WDO = 1_000  # > 1000 contratos = institucional
ABSORCAO_VOLUME_MIN_WDO = 20_000     # Volume alto (era 30k — nunca detectava)
ABSORCAO_RANGE_MAX_WDO = 5.0         # Range pequeno (era 3 — muito restritivo)

# Volume/Delta thresholds (WIN)
VOLUME_MEDIAN_WIN = 5_000
DELTA_FORTE_WIN = 2_000
DELTA_LEVE_WIN = 800
MAX_TRADE_INSTITUCIONAL_WIN = 500
ABSORCAO_VOLUME_MIN_WIN = 10_000
ABSORCAO_RANGE_MAX_WIN = 200.0


# ============================================================
# MARKET READER
# ============================================================

class MarketReader:
    """
    Leitor unificado de mercado. Mantém estado e fornece MarketState a cada barra.
    """
    
    def __init__(self, asset: str = 'WDO'):
        self.asset = asset
        
        # Buffers
        self._daily_buffer: List[Dict] = []     # Últimos 20 dias {date, open, high, low, close}
        self._bars_buffer: List[Dict] = []      # Barras M5 dos últimos 20 dias
        self._zones: List[Dict] = []            # Zonas calculadas
        
        # Estado macro
        self._direcao_macro = DirecaoMacro.LATERAL
        self._posicao_canal = PosicaoCanal.MEIO
        self._contexto_macro = 'INDEFINIDO'
        self._channel_info: Optional[Dict] = None
        
        # Thresholds por ativo
        if asset == 'WDO':
            self.zone_cluster = ZONE_CLUSTER_PTS_WDO
            self.perto_zona_pts = PERTO_ZONA_PTS_WDO
            self.na_zona_pts = NA_ZONA_PTS_WDO
            self.volume_median = VOLUME_MEDIAN_WDO
            self.delta_forte = DELTA_FORTE_WDO
            self.delta_leve = DELTA_LEVE_WDO
            self.max_trade_inst = MAX_TRADE_INSTITUCIONAL_WDO
            self.absorcao_vol_min = ABSORCAO_VOLUME_MIN_WDO
            self.absorcao_range_max = ABSORCAO_RANGE_MAX_WDO
        else:
            self.zone_cluster = ZONE_CLUSTER_PTS_WIN
            self.perto_zona_pts = PERTO_ZONA_PTS_WIN
            self.na_zona_pts = NA_ZONA_PTS_WIN
            self.volume_median = VOLUME_MEDIAN_WIN
            self.delta_forte = DELTA_FORTE_WIN
            self.delta_leve = DELTA_LEVE_WIN
            self.max_trade_inst = MAX_TRADE_INSTITUCIONAL_WIN
            self.absorcao_vol_min = ABSORCAO_VOLUME_MIN_WIN
            self.absorcao_range_max = ABSORCAO_RANGE_MAX_WIN
    
    # ================================================================
    # INTERFACE PÚBLICA
    # ================================================================
    
    def on_new_day(self, day_data: Dict, day_bars: List[Dict], today_open: float) -> None:
        """
        Chamado no início de cada dia. Atualiza Camada 1 (Macro) e Camada 2 (Zonas).
        
        Args:
            day_data: OHLC do dia anterior {date, open, high, low, close}
            day_bars: Barras M5 do dia anterior (para swing detection)
            today_open: Preço de abertura de hoje
        """
        # Atualizar buffers
        self._daily_buffer.append(day_data)
        self._bars_buffer.extend(day_bars)
        
        if len(self._daily_buffer) > LOOKBACK_DAYS:
            bars_to_remove = len(day_bars)  # Aproximação
            self._bars_buffer = self._bars_buffer[bars_to_remove:]
            self._daily_buffer = self._daily_buffer[-LOOKBACK_DAYS:]
        
        # Recalcular Camada 1 — Macro
        self._update_macro(today_open)
        
        # Recalcular Camada 2 — Zonas (usar abertura de hoje como referência S/R)
        self._today_open = today_open
        self._update_zones(reference_price=today_open)
    
    def read(self, bar: Dict) -> MarketState:
        """
        Lê o estado do mercado na barra atual. Retorna MarketState completo.
        
        Args:
            bar: {open, high, low, close, volume, delta, cum_delta, 
                  vwap_cumulative, max_single_trade, trades_count}
        """
        state = MarketState()
        
        # Camada 1 — Macro (já calculado no on_new_day)
        state.direcao_macro = self._direcao_macro
        state.posicao_canal = self._posicao_canal
        state.contexto_macro = self._contexto_macro
        
        # Camada 2 — Zonas (proximidade)
        self._read_zones(bar, state)
        
        # Camada 3 — Fluxo (tempo real)
        self._read_fluxo(bar, state)
        
        return state
    
    # ================================================================
    # CAMADA 1 — MACRO
    # ================================================================
    
    def _update_macro(self, today_open: float) -> None:
        """Atualiza a leitura macro com base nos 20 dias."""
        if len(self._daily_buffer) < 5:
            return
        
        closes = np.array([d['close'] for d in self._daily_buffer])
        highs = np.array([d['high'] for d in self._daily_buffer])
        lows = np.array([d['low'] for d in self._daily_buffer])
        n = len(closes)
        
        # Regressão linear
        x = np.arange(n)
        slope, intercept = np.polyfit(x, closes, 1)
        trend_line = slope * x + intercept
        
        # Canal
        upper_dist = np.max(highs - trend_line)
        lower_dist = np.max(trend_line - lows)
        channel_upper = trend_line[-1] + upper_dist
        channel_lower = trend_line[-1] - lower_dist
        channel_width = channel_upper - channel_lower
        
        # Direção
        total_move = closes[-1] - closes[0]
        amplitude = max(highs) - min(lows)
        
        if amplitude > 0 and abs(total_move) > amplitude * 0.30:
            self._direcao_macro = DirecaoMacro.ALTA if total_move > 0 else DirecaoMacro.BAIXA
        else:
            self._direcao_macro = DirecaoMacro.LATERAL
        
        # Posição no canal
        if channel_width > 0:
            position = (today_open - channel_lower) / channel_width
        else:
            position = 0.5
        
        high_20d = max(highs)
        low_20d = min(lows)
        
        if today_open > high_20d:
            self._posicao_canal = PosicaoCanal.BREAKOUT_ALTA
        elif today_open < low_20d:
            self._posicao_canal = PosicaoCanal.BREAKOUT_BAIXA
        elif position > 0.75:
            self._posicao_canal = PosicaoCanal.TOPO
        elif position < 0.25:
            self._posicao_canal = PosicaoCanal.FUNDO
        else:
            self._posicao_canal = PosicaoCanal.MEIO
        
        # Contexto macro combinado
        dir_str = self._direcao_macro.value
        pos_str = self._posicao_canal.value
        
        if self._posicao_canal in (PosicaoCanal.BREAKOUT_ALTA, PosicaoCanal.BREAKOUT_BAIXA):
            self._contexto_macro = pos_str
        elif self._direcao_macro == DirecaoMacro.ALTA:
            if self._posicao_canal == PosicaoCanal.TOPO:
                self._contexto_macro = 'CONTINUACAO_ALTA'
            elif self._posicao_canal == PosicaoCanal.FUNDO:
                self._contexto_macro = 'CORRECAO_ALTA'
            else:
                self._contexto_macro = 'MEIO_TENDENCIA_ALTA'
        elif self._direcao_macro == DirecaoMacro.BAIXA:
            if self._posicao_canal == PosicaoCanal.FUNDO:
                self._contexto_macro = 'CONTINUACAO_BAIXA'
            elif self._posicao_canal == PosicaoCanal.TOPO:
                self._contexto_macro = 'CORRECAO_BAIXA'
            else:
                self._contexto_macro = 'MEIO_TENDENCIA_BAIXA'
        else:
            if self._posicao_canal == PosicaoCanal.TOPO:
                self._contexto_macro = 'RESISTENCIA_LATERAL'
            elif self._posicao_canal == PosicaoCanal.FUNDO:
                self._contexto_macro = 'SUPORTE_LATERAL'
            else:
                self._contexto_macro = 'MEIO_LATERAL'
    
    # ================================================================
    # CAMADA 2 — ZONAS (Radar Dinâmico)
    # ================================================================
    
    def _update_zones(self, reference_price: float = None) -> None:
        """
        Recalcula o banco de TODAS as linhas do histórico.
        Não filtra por distância aqui — isso é feito no _read_zones (radar).
        
        Cada linha tem:
        - price: preço exato
        - weight: força (recência + toques)
        - source: de onde veio (daily_high, daily_low, swing, etc.)
        """
        if len(self._daily_buffer) < 3:
            self._all_levels = []
            self._zones = []
            return
        
        levels_with_weight = []
        n_days = len(self._daily_buffer)
        
        # 1. Max/min/open/close de cada dia (peso forte para max/min)
        for i, day in enumerate(self._daily_buffer):
            days_ago = n_days - i
            recency = RECENCY_DECAY ** days_ago
            
            levels_with_weight.append((day['high'], 1.2 * recency))   # Max do dia = forte
            levels_with_weight.append((day['low'], 1.2 * recency))    # Min do dia = forte
            levels_with_weight.append((day['open'], 0.5 * recency))   # Abertura = médio
            levels_with_weight.append((day['close'], 0.6 * recency))  # Fechamento = médio
        
        # 2. Swing highs/lows intraday (pontos de reversão)
        bars = self._bars_buffer
        if len(bars) >= 5:
            for i in range(2, len(bars) - 2):
                b = bars[i]
                # Peso baseado em recência (mais recente = mais peso)
                pos_ratio = i / len(bars)
                swing_weight = 0.6 * (0.2 + pos_ratio * 0.8)
                
                # Swing high (topo local)
                if (b['high'] > bars[i-1]['high'] and b['high'] > bars[i-2]['high'] and
                    b['high'] > bars[i+1]['high'] and b['high'] > bars[i+2]['high']):
                    levels_with_weight.append((b['high'], swing_weight))
                
                # Swing low (fundo local)
                if (b['low'] < bars[i-1]['low'] and b['low'] < bars[i-2]['low'] and
                    b['low'] < bars[i+1]['low'] and b['low'] < bars[i+2]['low']):
                    levels_with_weight.append((b['low'], swing_weight))
        
        # Guardar todas as linhas brutas (sem filtro de distância)
        self._all_levels = levels_with_weight
    
    def _build_radar_zones(self, current_price: float) -> List[Dict]:
        """
        RADAR DINÂMICO: Filtra e agrupa linhas dentro de ±40 pts do preço atual.
        Chamado a cada barra com o preço atual.
        
        Returns:
            Lista de zonas dentro do radar, ordenadas por força.
        """
        RADAR_RANGE = 40.0  # ±40 pontos do preço atual
        
        if not hasattr(self, '_all_levels') or not self._all_levels:
            return []
        
        # Filtrar apenas linhas dentro do radar
        in_radar = [(p, w) for p, w in self._all_levels 
                    if abs(p - current_price) <= RADAR_RANGE]
        
        if not in_radar:
            return []
        
        # Agrupar em zonas (cluster de 5 pts)
        in_radar.sort(key=lambda x: x[0])
        zones = []
        used = [False] * len(in_radar)
        
        for i in range(len(in_radar)):
            if used[i]:
                continue
            price_i, w_i = in_radar[i]
            cluster_p = [price_i]
            cluster_w = [w_i]
            used[i] = True
            
            for j in range(i + 1, len(in_radar)):
                if used[j]:
                    continue
                price_j, w_j = in_radar[j]
                if price_j - price_i <= self.zone_cluster:
                    cluster_p.append(price_j)
                    cluster_w.append(w_j)
                    used[j] = True
                else:
                    break
            
            # Zona precisa de pelo menos 2 toques para ter relevância
            if len(cluster_p) >= 2:
                avg_price = np.mean(cluster_p)
                total_weight = sum(cluster_w)
                z_type = 'support' if avg_price < current_price else 'resistance'
                
                zones.append({
                    'price': avg_price,
                    'type': z_type,
                    'weight': total_weight,
                    'touches': len(cluster_p),
                    'dist': abs(avg_price - current_price),
                })
        
        # Filtrar por peso mínimo e ordenar por força
        zones = [z for z in zones if z['weight'] >= MIN_ZONE_WEIGHT]
        zones.sort(key=lambda z: z['weight'], reverse=True)
        return zones
    
    def _read_zones(self, bar: Dict, state: MarketState) -> None:
        """
        RADAR DINÂMICO: A cada barra, recalcula as zonas visíveis
        dentro de ±40 pts do preço atual.
        """
        bar_close = bar['close']
        
        # Recalcular radar centrado no preço atual
        self._zones = self._build_radar_zones(bar_close)
        
        if not self._zones:
            state.proximidade_zona = ProximidadeZona.LONGE_DE_ZONA
            state.total_zonas_fortes = 0
            return
        
        state.total_zonas_fortes = len(self._zones)
        
        # Encontrar zona mais próxima
        min_dist = float('inf')
        closest_zone = None
        
        for z in self._zones:
            if z['dist'] < min_dist:
                min_dist = z['dist']
                closest_zone = z
        
        if closest_zone is None:
            state.proximidade_zona = ProximidadeZona.LONGE_DE_ZONA
            return
        
        state.zona_mais_proxima_preco = closest_zone['price']
        state.zona_mais_proxima_tipo = closest_zone['type']
        state.zona_mais_proxima_peso = closest_zone['weight']
        state.distancia_zona_pts = min_dist
        
        # Classificar proximidade
        if min_dist <= self.na_zona_pts:
            if closest_zone['type'] == 'support':
                state.proximidade_zona = ProximidadeZona.NA_ZONA_SUPORTE
            else:
                state.proximidade_zona = ProximidadeZona.NA_ZONA_RESISTENCIA
        elif min_dist <= self.perto_zona_pts:
            if closest_zone['type'] == 'support':
                state.proximidade_zona = ProximidadeZona.PERTO_SUPORTE
            else:
                state.proximidade_zona = ProximidadeZona.PERTO_RESISTENCIA
        else:
            state.proximidade_zona = ProximidadeZona.LONGE_DE_ZONA
    
    # ================================================================
    # CAMADA 3 — FLUXO
    # ================================================================
    
    def _read_fluxo(self, bar: Dict, state: MarketState) -> None:
        """Lê o fluxo em tempo real da barra atual."""
        delta = bar.get('delta', 0)
        volume = bar.get('volume', 0)
        cum_delta = bar.get('cum_delta', 0)
        vwap = bar.get('vwap_cumulative', bar['close'])
        max_trade = bar.get('max_single_trade', 0)
        bar_range = bar['high'] - bar['low']
        
        state.delta_barra = delta
        state.cum_delta_dia = cum_delta
        
        # Controle (quem está agredindo)
        if delta > self.delta_forte:
            state.fluxo_controle = FluxoControle.COMPRADOR_FORTE
        elif delta > self.delta_leve:
            state.fluxo_controle = FluxoControle.COMPRADOR_LEVE
        elif delta < -self.delta_forte:
            state.fluxo_controle = FluxoControle.VENDEDOR_FORTE
        elif delta < -self.delta_leve:
            state.fluxo_controle = FluxoControle.VENDEDOR_LEVE
        else:
            state.fluxo_controle = FluxoControle.NEUTRO
        
        # Volume relativo
        state.volume_relativo = volume / self.volume_median if self.volume_median > 0 else 1.0
        
        # VWAP
        state.acima_vwap = bar['close'] > vwap
        
        # Institucional
        state.institucional_presente = max_trade >= self.max_trade_inst
        
        # Absorção (volume alto + range pequeno = alguém segurando)
        state.absorcao_detectada = (volume >= self.absorcao_vol_min and 
                                    bar_range <= self.absorcao_range_max)
