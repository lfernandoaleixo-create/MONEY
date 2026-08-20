"""
Zonas de Briga Engine V2 — Densidade Real de Linhas
=====================================================
O WDO tem linhas a cada 5-10 pontos. Não são apenas max/min diários.
São pontos de reversão intraday, aberturas, fechamentos, gaps, e zonas de volume.

Este módulo identifica TODOS os pontos de referência dos últimos 20 dias:
1. Máximas e mínimas de cada dia
2. Aberturas e fechamentos de cada dia
3. Pontos de reversão intraday (swing highs/lows em M5)
4. VWAP do dia anterior
5. Cada nível é ponderado por:
   - Recência (dias recentes pesam mais)
   - Força (quantas vezes foi testado)
   - Volume no teste (alto volume = mais forte)

Resultado: mapa denso de zonas com peso, gerando 5+ oportunidades/dia.

Autores: Manos e Fernando
Data: 08/08/2026
"""

import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict


# ============================================================
# CONSTANTES
# ============================================================

LOOKBACK_DAYS = 20
ZONE_CLUSTER_PTS = 2.0         # Agrupar níveis dentro de 2 pontos (mais fino que antes)
VOLUME_MEDIAN_WDO = 19_878
BAR_RANGE_MAX_REVERSAO = 5.0
MIN_ZONE_WEIGHT = 0.3          # Peso mínimo para considerar zona operável
RECENCY_DECAY = 0.85           # Peso do dia anterior = 0.85^dias_atras


@dataclass
class ZonaV2:
    """Zona de briga com peso ponderado."""
    price: float               # Preço central
    zone_type: str             # 'support' ou 'resistance'
    weight: float              # Peso total (0 a 1+) — quanto maior, mais forte
    touches: int               # Quantas vezes foi testada
    last_touch_days_ago: int   # Há quantos dias foi testada pela última vez
    upper: float               # Limite superior
    lower: float               # Limite inferior
    
    @property
    def is_strong(self) -> bool:
        """Zona é forte se peso >= threshold."""
        return self.weight >= MIN_ZONE_WEIGHT


@dataclass
class SinalZonaV2:
    """Sinal gerado pelo módulo V2."""
    tipo: str                  # 'REVERSAO_SUPORTE', 'REVERSAO_RESISTENCIA'
    zona: ZonaV2
    direcao: int               # 1 = compra, -1 = venda
    confianca: float
    preco_entrada: float
    stop_loss: float
    take_profit: float


class ZonasBrigaEngineV2:
    """
    Motor de Zonas de Briga V2. Captura a densidade real de linhas do WDO.
    """
    
    def __init__(self, asset: str = 'WDO'):
        self.asset = asset
        
        # Buffer de barras M5 dos últimos 20 dias (para swing detection)
        self._bars_buffer: List[Dict] = []  # Todas as barras dos últimos 20 dias
        self._daily_buffer: List[Dict] = []  # Dados diários
        self._zones: List[ZonaV2] = []
        self._current_day_idx: int = 0
        
        # Thresholds por ativo
        if asset == 'WDO':
            self.zone_cluster = ZONE_CLUSTER_PTS
            self.volume_median = VOLUME_MEDIAN_WDO
            self.bar_range_max = BAR_RANGE_MAX_REVERSAO
            self.alvo_pts = 7.0
            self.stop_pts = 4.5
        else:
            self.zone_cluster = 100.0
            self.volume_median = 5_000
            self.bar_range_max = 300.0
            self.alvo_pts = 400.0
            self.stop_pts = 250.0
    
    def update_day_bars(self, day_bars: List[Dict], day_data: Dict) -> None:
        """
        Adiciona as barras de um dia completo ao buffer e recalcula zonas.
        
        Args:
            day_bars: Lista de barras M5 do dia [{open, high, low, close, volume, delta, ...}]
            day_data: Resumo do dia {date, open, high, low, close}
        """
        self._daily_buffer.append(day_data)
        self._bars_buffer.extend(day_bars)
        self._current_day_idx += 1
        
        # Manter apenas últimos 20 dias
        if len(self._daily_buffer) > LOOKBACK_DAYS:
            # Remover barras do dia mais antigo
            bars_per_day = len(self._bars_buffer) // len(self._daily_buffer)
            self._bars_buffer = self._bars_buffer[bars_per_day:]
            self._daily_buffer = self._daily_buffer[-LOOKBACK_DAYS:]
        
        # Recalcular zonas
        self._recalculate_zones()
    
    def check_signal(self, bar: Dict) -> Optional[SinalZonaV2]:
        """
        Verifica se a barra atual está numa zona e se há confirmação.
        """
        if not self._zones:
            return None
        
        bar_high = bar['high']
        bar_low = bar['low']
        bar_close = bar['close']
        bar_open = bar['open']
        bar_volume = bar.get('volume', 0)
        bar_delta = bar.get('delta', 0)
        bar_range = bar_high - bar_low
        
        # Verificar cada zona forte
        best_signal = None
        best_weight = 0
        
        for zona in self._zones:
            if not zona.is_strong:
                continue
            
            # Preço tocou a zona?
            touched_support = (zona.zone_type == 'support' and 
                             bar_low <= zona.upper and bar_low >= zona.lower - 1.0)
            touched_resistance = (zona.zone_type == 'resistance' and 
                                bar_high >= zona.lower and bar_high <= zona.upper + 1.0)
            
            if not (touched_support or touched_resistance):
                continue
            
            # Confirmação de fluxo
            volume_ok = bar_volume <= self.volume_median
            range_ok = bar_range < self.bar_range_max
            
            if touched_support:
                delta_ok = bar_delta >= 0  # Comprador presente
                # Barra deve ter fechado acima da zona (rejeição)
                rejection = bar_close > zona.price
                
                if volume_ok and (delta_ok or range_ok) and rejection:
                    confianca = 0.5 + zona.weight * 0.3
                    if delta_ok:
                        confianca += 0.1
                    if range_ok:
                        confianca += 0.05
                    confianca = min(confianca, 0.95)
                    
                    if zona.weight > best_weight:
                        best_weight = zona.weight
                        best_signal = SinalZonaV2(
                            tipo='REVERSAO_SUPORTE',
                            zona=zona,
                            direcao=1,
                            confianca=confianca,
                            preco_entrada=bar_close,
                            stop_loss=zona.lower - self.stop_pts,
                            take_profit=bar_close + self.alvo_pts,
                        )
            
            elif touched_resistance:
                delta_ok = bar_delta <= 0  # Vendedor presente
                # Barra deve ter fechado abaixo da zona (rejeição)
                rejection = bar_close < zona.price
                
                if volume_ok and (delta_ok or range_ok) and rejection:
                    confianca = 0.5 + zona.weight * 0.3
                    if delta_ok:
                        confianca += 0.1
                    if range_ok:
                        confianca += 0.05
                    confianca = min(confianca, 0.95)
                    
                    if zona.weight > best_weight:
                        best_weight = zona.weight
                        best_signal = SinalZonaV2(
                            tipo='REVERSAO_RESISTENCIA',
                            zona=zona,
                            direcao=-1,
                            confianca=confianca,
                            preco_entrada=bar_close,
                            stop_loss=zona.upper + self.stop_pts,
                            take_profit=bar_close - self.alvo_pts,
                        )
        
        return best_signal
    
    def _recalculate_zones(self) -> None:
        """
        Recalcula zonas usando TODOS os pontos de referência:
        1. Max/min de cada dia
        2. Open/close de cada dia
        3. Swing highs/lows intraday (pontos de reversão M5)
        4. Ponderados por recência
        """
        if len(self._daily_buffer) < 3:
            self._zones = []
            return
        
        # Coletar TODOS os níveis de referência com peso
        levels_with_weight = []  # [(price, weight)]
        
        n_days = len(self._daily_buffer)
        
        for i, day in enumerate(self._daily_buffer):
            days_ago = n_days - i  # 1 = ontem, 20 = mais antigo
            recency_weight = RECENCY_DECAY ** days_ago
            
            # Max e min do dia (peso 1.0 × recência)
            levels_with_weight.append((day['high'], 1.0 * recency_weight))
            levels_with_weight.append((day['low'], 1.0 * recency_weight))
            
            # Open e close (peso 0.7 × recência)
            levels_with_weight.append((day['open'], 0.7 * recency_weight))
            levels_with_weight.append((day['close'], 0.7 * recency_weight))
        
        # Swing highs/lows das barras M5 (pontos de reversão intraday)
        bars = self._bars_buffer
        if len(bars) >= 5:
            # Detectar swing highs (barra com high maior que 2 barras antes e depois)
            for i in range(2, len(bars) - 2):
                bar = bars[i]
                # Swing high
                if (bar['high'] > bars[i-1]['high'] and bar['high'] > bars[i-2]['high'] and
                    bar['high'] > bars[i+1]['high'] and bar['high'] > bars[i+2]['high']):
                    # Peso baseado na posição (mais recente = mais peso)
                    pos_weight = (i / len(bars)) * 0.5  # 0 a 0.5
                    levels_with_weight.append((bar['high'], 0.5 * (0.3 + pos_weight)))
                
                # Swing low
                if (bar['low'] < bars[i-1]['low'] and bar['low'] < bars[i-2]['low'] and
                    bar['low'] < bars[i+1]['low'] and bar['low'] < bars[i+2]['low']):
                    pos_weight = (i / len(bars)) * 0.5
                    levels_with_weight.append((bar['low'], 0.5 * (0.3 + pos_weight)))
        
        # Agrupar níveis próximos em zonas
        if not levels_with_weight:
            self._zones = []
            return
        
        # Ordenar por preço
        levels_with_weight.sort(key=lambda x: x[0])
        
        zones = []
        used = [False] * len(levels_with_weight)
        
        for i in range(len(levels_with_weight)):
            if used[i]:
                continue
            
            price_i, weight_i = levels_with_weight[i]
            cluster_prices = [price_i]
            cluster_weights = [weight_i]
            used[i] = True
            
            for j in range(i + 1, len(levels_with_weight)):
                if used[j]:
                    continue
                price_j, weight_j = levels_with_weight[j]
                if price_j - price_i <= self.zone_cluster:
                    cluster_prices.append(price_j)
                    cluster_weights.append(weight_j)
                    used[j] = True
                else:
                    break
            
            # Zona válida se tem pelo menos 2 referências
            if len(cluster_prices) >= 2:
                avg_price = np.mean(cluster_prices)
                total_weight = sum(cluster_weights)
                touches = len(cluster_prices)
                
                # Determinar tipo (suporte ou resistência)
                # Baseado na posição relativa ao preço atual (último close)
                last_close = self._daily_buffer[-1]['close']
                zone_type = 'support' if avg_price < last_close else 'resistance'
                
                zones.append(ZonaV2(
                    price=avg_price,
                    zone_type=zone_type,
                    weight=total_weight,
                    touches=touches,
                    last_touch_days_ago=1,  # Simplificado
                    upper=avg_price + self.zone_cluster / 2,
                    lower=avg_price - self.zone_cluster / 2,
                ))
        
        # Ordenar por peso (mais fortes primeiro)
        zones.sort(key=lambda z: z.weight, reverse=True)
        
        self._zones = zones
    
    @property
    def zones(self) -> List[ZonaV2]:
        return self._zones
    
    @property
    def strong_zones(self) -> List[ZonaV2]:
        return [z for z in self._zones if z.is_strong]
    
    @property
    def zone_count(self) -> int:
        return len(self.strong_zones)
