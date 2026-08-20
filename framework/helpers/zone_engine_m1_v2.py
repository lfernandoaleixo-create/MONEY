"""
Zone Engine M1 V2 — Motor de Zonas SELETIVO para WDO
=====================================================
Identifica APENAS zonas fortes de verdade:
- Cluster de 4 pts (agrupa melhor, menos zonas)
- Exige toques em pelo menos 2 dias diferentes
- Peso baseado em confluência real (volume × dias × retestes)

Meta: 5-7 zonas no radar de ±40 pts (distância média ~11-16 pts entre zonas)

Autores: Manos e Fernando
Data: 09/08/2026
"""

import numpy as np
from typing import List, Dict, Optional
from collections import defaultdict


# ============================================================
# CONFIGURAÇÃO
# ============================================================

CLUSTER_PTS = 4.0           # Agrupamento de 4 pts (mais seletivo)
RADAR_RANGE = 40.0          # ±40 pts do preço atual
LOOKBACK_DAYS = 20          # Últimos 20 dias
RECENCY_DECAY = 0.92        # Decaimento por dia
MIN_ZONE_WEIGHT = 2.0       # Peso mínimo mais alto
MIN_DAYS = 2                # Mínimo de dias diferentes com toque
SWING_LOOKBACK = 2          # Barras antes/depois para confirmar swing
VOL_THRESHOLD_MULT = 1.3    # Volume >= 1.3x mediana para swing significativo
NA_ZONA_PTS = 2.5           # "Na zona" = dentro de 2.5 pts
PERTO_ZONA_PTS = 6.0        # "Perto" = dentro de 6 pts


# ============================================================
# ZONE ENGINE V2
# ============================================================

class ZoneEngineM1V2:
    """
    Motor de zonas seletivo para M1.
    Mantém histórico de swings POR DIA e exige confluência multi-dia.
    """
    
    def __init__(self, lookback_days: int = LOOKBACK_DAYS, cluster_pts: float = CLUSTER_PTS,
                 min_days: int = MIN_DAYS, min_weight: float = MIN_ZONE_WEIGHT):
        self.lookback_days = lookback_days
        self.cluster_pts = cluster_pts
        self.min_days = min_days
        self.min_weight = min_weight
        
        # Histórico: lista de swings com metadata
        # Cada swing: {price, type, vol_ratio, delta_confirms, day_date, days_ago}
        self._swing_history: List[Dict] = []
        self._vol_median: float = 3573
        self._current_zones: List[Dict] = []
        self._days_processed: int = 0
    
    def on_new_day(self, day_bars: List[Dict], day_date=None) -> None:
        """
        Processa um dia completo de barras M1.
        Detecta swings significativos e adiciona ao histórico.
        """
        if not day_bars:
            return
        
        self._days_processed += 1
        
        # Atualizar mediana de volume
        volumes = [b['volume'] for b in day_bars if b.get('volume', 0) > 0]
        if volumes:
            day_median = np.median(volumes)
            self._vol_median = 0.9 * self._vol_median + 0.1 * day_median
        
        # Detectar swings do dia
        swings = self._detect_swings(day_bars)
        
        # Adicionar ao histórico com data
        for swing in swings:
            swing['day_date'] = day_date
            swing['days_ago'] = 0
            self._swing_history.append(swing)
        
        # Envelhecer swings existentes
        for s in self._swing_history:
            if s.get('day_date') != day_date:
                s['days_ago'] += 1
        
        # Remover swings muito antigos
        self._swing_history = [s for s in self._swing_history 
                               if s['days_ago'] <= self.lookback_days]
    
    def get_zones(self, current_price: float) -> List[Dict]:
        """
        Retorna zonas ativas dentro do radar (±40 pts).
        Aplica filtros de qualidade: multi-dia + peso mínimo.
        """
        if not self._swing_history:
            self._current_zones = []
            return []
        
        # Filtrar swings dentro do radar
        in_radar = [s for s in self._swing_history 
                    if abs(s['price'] - current_price) <= RADAR_RANGE]
        
        if not in_radar:
            self._current_zones = []
            return []
        
        # Agrupar em clusters de 4 pts
        zones = self._cluster_and_filter(in_radar, current_price)
        
        self._current_zones = zones
        return zones
    
    def get_closest_zone(self, current_price: float) -> Optional[Dict]:
        """Retorna a zona mais próxima."""
        zones = self.get_zones(current_price)
        if not zones:
            return None
        return min(zones, key=lambda z: z['dist'])
    
    def classify_proximity(self, current_price: float) -> tuple:
        """
        Classifica proximidade do preço à zona mais próxima.
        Returns: (proximidade_str, zona_dict ou None)
        """
        closest = self.get_closest_zone(current_price)
        if closest is None:
            return ('longe', None)
        
        dist = closest['dist']
        z_type = closest['type']
        
        if dist <= NA_ZONA_PTS:
            if z_type == 'support':
                return ('na_zona_suporte', closest)
            else:
                return ('na_zona_resistencia', closest)
        elif dist <= PERTO_ZONA_PTS:
            if z_type == 'support':
                return ('perto_suporte', closest)
            else:
                return ('perto_resistencia', closest)
        else:
            return ('longe', closest)
    
    # ================================================================
    # MÉTODOS INTERNOS
    # ================================================================
    
    def _detect_swings(self, bars: List[Dict]) -> List[Dict]:
        """Detecta swing highs/lows significativos."""
        swings = []
        n = len(bars)
        lb = SWING_LOOKBACK
        vol_threshold = self._vol_median * VOL_THRESHOLD_MULT
        
        for i in range(lb, n - lb):
            b = bars[i]
            vol = b.get('volume', 0)
            delta = b.get('delta', 0)
            
            # Swing High
            is_high = all(bars[i-j]['high'] < b['high'] for j in range(1, lb+1)) and \
                      all(bars[i+j]['high'] < b['high'] for j in range(1, lb+1))
            
            if is_high and (vol >= vol_threshold or (b['high'] - b['low']) >= 2.0):
                swings.append({
                    'price': b['high'],
                    'type': 'resistance',
                    'vol_ratio': vol / self._vol_median if self._vol_median > 0 else 1.0,
                    'delta_confirms': delta < 0,
                    'volume': vol,
                })
            
            # Swing Low
            is_low = all(bars[i-j]['low'] > b['low'] for j in range(1, lb+1)) and \
                     all(bars[i+j]['low'] > b['low'] for j in range(1, lb+1))
            
            if is_low and (vol >= vol_threshold or (b['high'] - b['low']) >= 2.0):
                swings.append({
                    'price': b['low'],
                    'type': 'support',
                    'vol_ratio': vol / self._vol_median if self._vol_median > 0 else 1.0,
                    'delta_confirms': delta > 0,
                    'volume': vol,
                })
        
        return swings
    
    def _cluster_and_filter(self, swings: List[Dict], current_price: float) -> List[Dict]:
        """
        Agrupa swings em clusters de 4 pts e aplica filtros de qualidade.
        Exige: mínimo de N dias diferentes com toque.
        """
        if not swings:
            return []
        
        # Ordenar por preço
        sorted_swings = sorted(swings, key=lambda x: x['price'])
        
        # Agrupar em clusters
        clusters = []
        used = [False] * len(sorted_swings)
        
        for i in range(len(sorted_swings)):
            if used[i]:
                continue
            
            cluster = [sorted_swings[i]]
            used[i] = True
            
            for j in range(i + 1, len(sorted_swings)):
                if used[j]:
                    continue
                if sorted_swings[j]['price'] - sorted_swings[i]['price'] <= self.cluster_pts:
                    cluster.append(sorted_swings[j])
                    used[j] = True
                else:
                    break
            
            clusters.append(cluster)
        
        # Avaliar cada cluster
        zones = []
        for cluster in clusters:
            # Contar dias diferentes
            days_set = set()
            for s in cluster:
                d = s.get('day_date')
                if d is not None:
                    days_set.add(d)
            
            n_days = len(days_set)
            
            # FILTRO: exigir mínimo de dias
            if n_days < self.min_days:
                continue
            
            # Calcular peso baseado em confluência real
            # Peso = (dias diferentes) × (volume médio relativo) × (recência)
            vol_ratios = [s.get('vol_ratio', 1.0) for s in cluster]
            avg_vol_ratio = np.mean(vol_ratios)
            
            # Recência: média ponderada dos days_ago
            days_ago_list = [s.get('days_ago', 10) for s in cluster]
            avg_recency = RECENCY_DECAY ** np.mean(days_ago_list)
            
            # Bônus por delta confirmar
            delta_confirms = sum(1 for s in cluster if s.get('delta_confirms', False))
            delta_ratio = delta_confirms / len(cluster)
            
            # Peso final
            weight = n_days * min(avg_vol_ratio, 3.0) * avg_recency * (1 + 0.3 * delta_ratio)
            
            # FILTRO: peso mínimo
            if weight < self.min_weight:
                continue
            
            # Preço da zona: média ponderada pelo volume
            total_vol = sum(s.get('volume', 1) for s in cluster)
            if total_vol > 0:
                avg_price = sum(s['price'] * s.get('volume', 1) for s in cluster) / total_vol
            else:
                avg_price = np.mean([s['price'] for s in cluster])
            
            # Arredondar para 0.5 (tick WDO)
            avg_price = round(avg_price * 2) / 2
            
            # Tipo baseado na posição relativa
            z_type = 'support' if avg_price < current_price else 'resistance'
            
            zones.append({
                'price': avg_price,
                'type': z_type,
                'weight': weight,
                'touches': len(cluster),
                'days': n_days,
                'dist': abs(avg_price - current_price),
                'avg_vol_ratio': avg_vol_ratio,
            })
        
        # Ordenar por peso
        zones.sort(key=lambda z: z['weight'], reverse=True)
        return zones
    
    @property
    def zones(self) -> List[Dict]:
        return self._current_zones
    
    @property
    def total_swings(self) -> int:
        return len(self._swing_history)
