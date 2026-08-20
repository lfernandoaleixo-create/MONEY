"""
Zone Engine M1 — Motor de Zonas Preciso para Timeframe de 1 Minuto
===================================================================
Identifica zonas de suporte e resistência baseadas em ONDE O MERCADO
REALMENTE BRIGOU — reversões com volume significativo.

CONCEITO:
Uma zona real = preço onde houve REJEIÇÃO com VOLUME.
- Swing high/low no M1 com volume >= threshold
- Delta confirma a rejeição (comprador no fundo, vendedor no topo)
- Retestes que respeitaram a zona aumentam o peso
- Cluster de 2 pts (precisão para o WDO que anda de 0.5 em 0.5)
- Recência: peso decai exponencialmente com o tempo

SAÍDA: Lista de zonas com preço, tipo (support/resistance), peso, toques.

Autores: Manos e Fernando
Data: 09/08/2026
"""

import numpy as np
from typing import List, Dict, Optional
from collections import defaultdict
from dataclasses import dataclass


# ============================================================
# CONFIGURAÇÃO
# ============================================================

CLUSTER_PTS = 2.0           # Agrupamento de 2 pts (preciso para WDO)
RADAR_RANGE = 40.0          # ±40 pts do preço atual
RECENCY_DECAY = 0.92        # Decaimento por dia (mais suave que 0.85)
MIN_ZONE_WEIGHT = 1.0       # Peso mínimo para considerar zona válida
SWING_LOOKBACK = 2          # Barras antes/depois para confirmar swing
VOL_THRESHOLD_MULT = 1.3    # Volume >= 1.3x mediana para swing significativo
DELTA_BONUS = 0.5           # Bônus de peso se delta confirma a rejeição
RETEST_BONUS = 0.8          # Bônus por cada reteste respeitado
RETEST_TOLERANCE = 2.0      # Tolerância para considerar reteste (2 pts)
NA_ZONA_PTS = 2.0           # "Na zona" = dentro de 2 pts
PERTO_ZONA_PTS = 6.0        # "Perto" = dentro de 6 pts


# ============================================================
# ZONE ENGINE
# ============================================================

class ZoneEngineM1:
    """
    Motor de zonas preciso para M1.
    Mantém histórico de swings e calcula zonas dinâmicas.
    """
    
    def __init__(self, lookback_days: int = 20):
        self.lookback_days = lookback_days
        self._swing_history: List[Dict] = []  # Todos os swings detectados
        self._daily_bars: List[List[Dict]] = []  # Barras por dia
        self._vol_median: float = 3573  # Mediana M1 WDO (será atualizada)
        self._current_zones: List[Dict] = []  # Zonas ativas no radar
        self._days_processed: int = 0
    
    def on_new_day(self, day_bars: List[Dict], day_date=None) -> None:
        """
        Processa um dia completo de barras M1.
        Detecta swings significativos e atualiza o banco de zonas.
        
        Args:
            day_bars: Lista de dicts com {open, high, low, close, volume, delta, bar_number}
            day_date: Data do dia (para tracking)
        """
        if not day_bars:
            return
        
        self._days_processed += 1
        
        # Atualizar mediana de volume (rolling)
        volumes = [b['volume'] for b in day_bars if b.get('volume', 0) > 0]
        if volumes:
            day_median = np.median(volumes)
            # Média ponderada com histórico
            if self._vol_median > 0:
                self._vol_median = 0.9 * self._vol_median + 0.1 * day_median
            else:
                self._vol_median = day_median
        
        # Detectar swings significativos do dia
        swings = self._detect_swings(day_bars)
        
        # Adicionar ao histórico com metadata
        for swing in swings:
            swing['days_ago'] = 0  # Será incrementado a cada novo dia
            swing['retests'] = 0   # Contagem de retestes
            swing['date'] = day_date
            self._swing_history.append(swing)
        
        # Envelhecer swings existentes
        for s in self._swing_history:
            if s not in swings:  # Não envelhecer os que acabaram de ser criados
                s['days_ago'] += 1
        
        # Remover swings muito antigos
        self._swing_history = [s for s in self._swing_history 
                               if s['days_ago'] <= self.lookback_days]
        
        # Detectar retestes no dia atual
        self._detect_retests(day_bars)
        
        # Guardar barras do dia (para referência)
        self._daily_bars.append(day_bars)
        if len(self._daily_bars) > self.lookback_days:
            self._daily_bars = self._daily_bars[-self.lookback_days:]
    
    def get_zones(self, current_price: float) -> List[Dict]:
        """
        Retorna zonas ativas dentro do radar (±40 pts do preço atual).
        Chamado a cada barra para atualizar o radar.
        
        Returns:
            Lista de zonas: {price, type, weight, touches, dist}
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
        
        # Calcular peso de cada swing
        weighted_swings = []
        for s in in_radar:
            # Peso base: volume relativo na reversão
            vol_ratio = s.get('vol_ratio', 1.0)
            base_weight = min(vol_ratio, 3.0)  # Cap em 3x para não dominar
            
            # Bônus delta (confirmação de rejeição)
            delta_bonus = DELTA_BONUS if s.get('delta_confirms', False) else 0
            
            # Bônus retestes
            retest_weight = s.get('retests', 0) * RETEST_BONUS
            
            # Decaimento por recência
            recency = RECENCY_DECAY ** s['days_ago']
            
            # Peso final
            weight = (base_weight + delta_bonus + retest_weight) * recency
            
            weighted_swings.append({
                'price': s['price'],
                'type': s['type'],
                'weight': weight,
                'raw_weight': base_weight + delta_bonus + retest_weight,
                'days_ago': s['days_ago'],
                'retests': s.get('retests', 0),
            })
        
        # Agrupar em clusters de 2 pts
        zones = self._cluster_zones(weighted_swings, current_price)
        
        # Filtrar por peso mínimo
        zones = [z for z in zones if z['weight'] >= MIN_ZONE_WEIGHT]
        
        # Ordenar por peso (mais forte primeiro)
        zones.sort(key=lambda z: z['weight'], reverse=True)
        
        self._current_zones = zones
        return zones
    
    def get_closest_zone(self, current_price: float) -> Optional[Dict]:
        """Retorna a zona mais próxima do preço atual."""
        zones = self.get_zones(current_price)
        if not zones:
            return None
        
        closest = min(zones, key=lambda z: z['dist'])
        return closest
    
    def classify_proximity(self, current_price: float) -> tuple:
        """
        Classifica a proximidade do preço à zona mais próxima.
        
        Returns:
            (proximidade_str, zona_dict ou None)
            proximidade_str: 'na_zona_suporte', 'na_zona_resistencia', 
                           'perto_suporte', 'perto_resistencia', 'longe'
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
        """
        Detecta swing highs e lows significativos nas barras M1.
        Significativo = volume >= threshold E confirmação de reversão.
        """
        swings = []
        n = len(bars)
        lb = SWING_LOOKBACK
        vol_threshold = self._vol_median * VOL_THRESHOLD_MULT
        
        for i in range(lb, n - lb):
            b = bars[i]
            vol = b.get('volume', 0)
            delta = b.get('delta', 0)
            
            # Swing High (topo local)
            is_swing_high = True
            for j in range(1, lb + 1):
                if bars[i - j]['high'] >= b['high'] or bars[i + j]['high'] >= b['high']:
                    is_swing_high = False
                    break
            
            if is_swing_high:
                # Verificar se é significativo (volume ou range)
                bar_range = b['high'] - b['low']
                vol_significant = vol >= vol_threshold
                range_significant = bar_range >= 2.0  # Barra com range >= 2 pts
                
                if vol_significant or range_significant:
                    vol_ratio = vol / self._vol_median if self._vol_median > 0 else 1.0
                    # Delta negativo no topo = vendedores rejeitando = confirmação
                    delta_confirms = delta < 0
                    
                    swings.append({
                        'price': b['high'],
                        'type': 'resistance',
                        'vol_ratio': vol_ratio,
                        'delta_confirms': delta_confirms,
                        'bar_number': b.get('bar_number', i),
                        'volume': vol,
                        'delta': delta,
                    })
            
            # Swing Low (fundo local)
            is_swing_low = True
            for j in range(1, lb + 1):
                if bars[i - j]['low'] <= b['low'] or bars[i + j]['low'] <= b['low']:
                    is_swing_low = False
                    break
            
            if is_swing_low:
                bar_range = b['high'] - b['low']
                vol_significant = vol >= vol_threshold
                range_significant = bar_range >= 2.0
                
                if vol_significant or range_significant:
                    vol_ratio = vol / self._vol_median if self._vol_median > 0 else 1.0
                    # Delta positivo no fundo = compradores rejeitando = confirmação
                    delta_confirms = delta > 0
                    
                    swings.append({
                        'price': b['low'],
                        'type': 'support',
                        'vol_ratio': vol_ratio,
                        'delta_confirms': delta_confirms,
                        'bar_number': b.get('bar_number', i),
                        'volume': vol,
                        'delta': delta,
                    })
        
        return swings
    
    def _detect_retests(self, bars: List[Dict]) -> None:
        """
        Verifica se algum swing existente foi retestado e respeitado hoje.
        Reteste = preço chegou perto da zona e reverteu (não rompeu).
        """
        for s in self._swing_history:
            if s['days_ago'] == 0:
                continue  # Não contar reteste no mesmo dia que foi criado
            
            zone_price = s['price']
            tested = False
            respected = False
            
            for i in range(len(bars)):
                b = bars[i]
                
                # Verificar se tocou a zona
                if s['type'] == 'support':
                    if b['low'] <= zone_price + RETEST_TOLERANCE:
                        tested = True
                        # Verificar se respeitou (não rompeu com corpo)
                        if b['close'] > zone_price - 1.0:  # Fechou acima
                            respected = True
                elif s['type'] == 'resistance':
                    if b['high'] >= zone_price - RETEST_TOLERANCE:
                        tested = True
                        if b['close'] < zone_price + 1.0:  # Fechou abaixo
                            respected = True
            
            if tested and respected:
                s['retests'] = s.get('retests', 0) + 1
    
    def _cluster_zones(self, weighted_swings: List[Dict], current_price: float) -> List[Dict]:
        """
        Agrupa swings próximos em zonas (cluster de 2 pts).
        """
        if not weighted_swings:
            return []
        
        # Ordenar por preço
        sorted_swings = sorted(weighted_swings, key=lambda x: x['price'])
        
        zones = []
        used = [False] * len(sorted_swings)
        
        for i in range(len(sorted_swings)):
            if used[i]:
                continue
            
            cluster = [sorted_swings[i]]
            used[i] = True
            
            for j in range(i + 1, len(sorted_swings)):
                if used[j]:
                    continue
                if sorted_swings[j]['price'] - sorted_swings[i]['price'] <= CLUSTER_PTS:
                    cluster.append(sorted_swings[j])
                    used[j] = True
                else:
                    break
            
            # Calcular zona do cluster
            # Preço = média ponderada pelo peso
            total_weight = sum(c['weight'] for c in cluster)
            if total_weight > 0:
                avg_price = sum(c['price'] * c['weight'] for c in cluster) / total_weight
            else:
                avg_price = np.mean([c['price'] for c in cluster])
            
            # Tipo: baseado na posição relativa ao preço atual
            z_type = 'support' if avg_price < current_price else 'resistance'
            
            # Toques = número de swings no cluster
            touches = len(cluster)
            
            # Retestes totais
            total_retests = sum(c.get('retests', 0) for c in cluster)
            
            zones.append({
                'price': round(avg_price * 2) / 2,  # Arredondar para 0.5 (tick WDO)
                'type': z_type,
                'weight': total_weight,
                'touches': touches,
                'retests': total_retests,
                'dist': abs(avg_price - current_price),
            })
        
        return zones
    
    @property
    def zones(self) -> List[Dict]:
        """Retorna as zonas atuais do radar."""
        return self._current_zones
    
    @property
    def total_swings(self) -> int:
        """Total de swings no histórico."""
        return len(self._swing_history)
