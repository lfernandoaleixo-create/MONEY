"""
Zonas de Briga Engine — Módulo de Suportes/Resistências com Confirmação de Fluxo
==================================================================================
Identifica zonas de briga dos últimos 20 dias e gera sinais de operação
quando o preço chega numa zona com confirmação de volume/delta.

Baseado em estudo empírico de 18.747 eventos reais no WDO (Jul/2023 - Dez/2024):
- Suporte com volume baixo + delta positivo + barra pequena = segura 70%
- Resistência com volume baixo + delta negativo + barra pequena = segura 66%
- Rompimento com volume alto + delta na direção + barra grande = confirma 55%

Autores: Manos e Fernando
Data: 08/08/2026
"""

import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field


# ============================================================
# CONSTANTES (calibradas empiricamente nos 18 meses de dados)
# ============================================================

ZONE_TOLERANCE_PTS = 3.0       # Zona = faixa de 3 pontos (1.5 para cada lado)
VOLUME_MEDIAN_WDO = 19_878     # Mediana de volume por barra M5 no WDO
VOLUME_P75_WDO = 53_297        # Percentil 75 de volume
BAR_RANGE_MAX_REVERSAO = 5.0   # Barra < 5 pts = hesitação (favorece reversão)
BAR_RANGE_MIN_ROMPIMENTO = 6.0 # Barra > 6 pts = força (favorece rompimento)
MIN_TOUCHES_ZONE = 2           # Mínimo de toques para considerar zona válida
MAX_TOUCHES_ZONE = 5           # Acima de 5 toques, zona enfraquece
LOOKBACK_DAYS = 20             # Janela de 20 dias úteis


@dataclass
class ZonaBriga:
    """Representa uma zona de suporte ou resistência."""
    price: float               # Preço central da zona
    zone_type: str             # 'support' ou 'resistance'
    touches: int               # Quantas vezes foi testada
    strength: float            # Força relativa (0 a 1)
    upper: float               # Limite superior da zona
    lower: float               # Limite inferior da zona
    
    @property
    def is_valid(self) -> bool:
        """Zona é válida se tem 2-5 toques."""
        return MIN_TOUCHES_ZONE <= self.touches <= MAX_TOUCHES_ZONE


@dataclass
class SinalZona:
    """Sinal gerado quando o preço chega numa zona com confirmação."""
    tipo: str                  # 'REVERSAO_SUPORTE', 'REVERSAO_RESISTENCIA', 'ROMPIMENTO'
    zona: ZonaBriga            # A zona que gerou o sinal
    direcao: int               # 1 = compra, -1 = venda
    confianca: float           # 0 a 1 (baseado nos fatores de confirmação)
    preco_entrada: float       # Preço sugerido de entrada
    stop_loss: float           # Stop sugerido
    take_profit: float         # Alvo sugerido
    volume_barra: float        # Volume da barra que confirmou
    delta_barra: float         # Delta da barra que confirmou


class ZonasBrigaEngine:
    """
    Motor de Zonas de Briga. Mantém os últimos 20 dias de dados diários,
    identifica zonas de S/R, e gera sinais quando o preço chega com confirmação.
    """
    
    def __init__(self, asset: str = 'WDO'):
        self.asset = asset
        self._daily_buffer: List[Dict] = []  # {date, open, high, low, close}
        self._zones: List[ZonaBriga] = []
        self._last_recalc_date = None
        
        # Thresholds (podem ser diferentes por ativo no futuro)
        if asset == 'WDO':
            self.volume_median = VOLUME_MEDIAN_WDO
            self.volume_p75 = VOLUME_P75_WDO
            self.bar_range_max_rev = BAR_RANGE_MAX_REVERSAO
            self.bar_range_min_romp = BAR_RANGE_MIN_ROMPIMENTO
            self.zone_tolerance = ZONE_TOLERANCE_PTS
            self.alvo_reversao_pts = 7.5   # Alvo de reversão: 7.5 pontos
            self.stop_reversao_pts = 5.0   # Stop de reversão: 5 pontos
            self.alvo_rompimento_pts = 12.0 # Alvo de rompimento: 12 pontos
            self.stop_rompimento_pts = 6.0  # Stop de rompimento: 6 pontos
        else:
            # WIN (a ser calibrado separadamente)
            self.volume_median = 5_000
            self.volume_p75 = 12_000
            self.bar_range_max_rev = 300.0
            self.bar_range_min_romp = 500.0
            self.zone_tolerance = 150.0
            self.alvo_reversao_pts = 500.0
            self.stop_reversao_pts = 300.0
            self.alvo_rompimento_pts = 800.0
            self.stop_rompimento_pts = 400.0
    
    def update_day(self, day_data: Dict) -> None:
        """
        Adiciona um dia ao buffer e recalcula zonas se necessário.
        day_data: {date, open, high, low, close}
        """
        self._daily_buffer.append(day_data)
        if len(self._daily_buffer) > LOOKBACK_DAYS:
            self._daily_buffer = self._daily_buffer[-LOOKBACK_DAYS:]
        
        # Recalcular zonas
        self._recalculate_zones()
        self._last_recalc_date = day_data.get('date')
    
    def check_signal(self, bar: Dict) -> Optional[SinalZona]:
        """
        Verifica se a barra atual está numa zona de briga e se há confirmação de fluxo.
        
        Args:
            bar: Dict com {open, high, low, close, volume, delta, cum_delta, 
                          trades_count, max_single_trade}
        
        Returns:
            SinalZona se houver sinal confirmado, None caso contrário.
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
        
        # Verificar cada zona
        for zona in self._zones:
            if not zona.is_valid:
                continue
            
            # Preço tocou a zona?
            if bar_low <= zona.upper and bar_high >= zona.lower:
                # === SINAL DE REVERSÃO NO SUPORTE ===
                if zona.zone_type == 'support' and bar_low <= zona.upper:
                    sinal = self._check_reversao_suporte(bar, zona)
                    if sinal:
                        return sinal
                
                # === SINAL DE REVERSÃO NA RESISTÊNCIA ===
                elif zona.zone_type == 'resistance' and bar_high >= zona.lower:
                    sinal = self._check_reversao_resistencia(bar, zona)
                    if sinal:
                        return sinal
        
        return None
    
    def _check_reversao_suporte(self, bar: Dict, zona: ZonaBriga) -> Optional[SinalZona]:
        """
        Verifica se há confirmação para operar reversão no suporte.
        Regras (derivadas dos dados):
        - Volume <= mediana
        - Delta >= 0 (comprador presente/defendendo)
        - Range da barra < 5 pts
        """
        bar_volume = bar.get('volume', 0)
        bar_delta = bar.get('delta', 0)
        bar_range = bar['high'] - bar['low']
        bar_close = bar['close']
        
        # Critérios de confirmação
        volume_ok = bar_volume <= self.volume_median
        delta_ok = bar_delta >= 0  # Comprador presente no suporte
        range_ok = bar_range < self.bar_range_max_rev
        
        # Precisa de pelo menos 2 dos 3 critérios (sendo volume obrigatório)
        if not volume_ok:
            return None
        
        confirmacoes = sum([volume_ok, delta_ok, range_ok])
        if confirmacoes < 2:
            return None
        
        # Calcular confiança
        confianca = 0.5
        if volume_ok:
            confianca += 0.15
        if delta_ok:
            confianca += 0.15
        if range_ok:
            confianca += 0.10
        if zona.touches >= 3:
            confianca += 0.05
        
        confianca = min(confianca, 0.95)
        
        # Gerar sinal de COMPRA (reversão no suporte)
        entrada = bar_close  # Entra no fechamento da barra de confirmação
        stop = zona.lower - self.stop_reversao_pts
        alvo = entrada + self.alvo_reversao_pts
        
        return SinalZona(
            tipo='REVERSAO_SUPORTE',
            zona=zona,
            direcao=1,  # Compra
            confianca=confianca,
            preco_entrada=entrada,
            stop_loss=stop,
            take_profit=alvo,
            volume_barra=bar_volume,
            delta_barra=bar_delta,
        )
    
    def _check_reversao_resistencia(self, bar: Dict, zona: ZonaBriga) -> Optional[SinalZona]:
        """
        Verifica se há confirmação para operar reversão na resistência.
        Regras (derivadas dos dados):
        - Volume <= mediana
        - Delta <= 0 (vendedor presente/defendendo)
        - Range da barra < 5 pts
        """
        bar_volume = bar.get('volume', 0)
        bar_delta = bar.get('delta', 0)
        bar_range = bar['high'] - bar['low']
        bar_close = bar['close']
        
        # Critérios de confirmação
        volume_ok = bar_volume <= self.volume_median
        delta_ok = bar_delta <= 0  # Vendedor presente na resistência
        range_ok = bar_range < self.bar_range_max_rev
        
        # Precisa de pelo menos 2 dos 3 critérios (sendo volume obrigatório)
        if not volume_ok:
            return None
        
        confirmacoes = sum([volume_ok, delta_ok, range_ok])
        if confirmacoes < 2:
            return None
        
        # Calcular confiança
        confianca = 0.5
        if volume_ok:
            confianca += 0.15
        if delta_ok:
            confianca += 0.15
        if range_ok:
            confianca += 0.10
        if zona.touches >= 3:
            confianca += 0.05
        
        confianca = min(confianca, 0.95)
        
        # Gerar sinal de VENDA (reversão na resistência)
        entrada = bar_close
        stop = zona.upper + self.stop_reversao_pts
        alvo = entrada - self.alvo_reversao_pts
        
        return SinalZona(
            tipo='REVERSAO_RESISTENCIA',
            zona=zona,
            direcao=-1,  # Venda
            confianca=confianca,
            preco_entrada=entrada,
            stop_loss=stop,
            take_profit=alvo,
            volume_barra=bar_volume,
            delta_barra=bar_delta,
        )
    
    def _recalculate_zones(self) -> None:
        """Recalcula as zonas de S/R com base nos últimos 20 dias."""
        if len(self._daily_buffer) < 5:
            self._zones = []
            return
        
        highs = [d['high'] for d in self._daily_buffer]
        lows = [d['low'] for d in self._daily_buffer]
        closes = [d['close'] for d in self._daily_buffer]
        
        # Todos os níveis de referência (máximas e mínimas dos dias)
        all_levels = highs + lows
        
        # Agrupar níveis próximos (dentro de zone_tolerance)
        zones = []
        sorted_levels = sorted(all_levels)
        used = [False] * len(sorted_levels)
        
        for i in range(len(sorted_levels)):
            if used[i]:
                continue
            cluster = [sorted_levels[i]]
            used[i] = True
            
            for j in range(i + 1, len(sorted_levels)):
                if used[j]:
                    continue
                if sorted_levels[j] - sorted_levels[i] <= self.zone_tolerance:
                    cluster.append(sorted_levels[j])
                    used[j] = True
                else:
                    break
            
            if len(cluster) >= MIN_TOUCHES_ZONE:
                avg_price = np.mean(cluster)
                median_close = np.median(closes)
                zone_type = 'support' if avg_price < median_close else 'resistance'
                
                # Calcular força (normalizada)
                strength = min(len(cluster) / 5.0, 1.0)
                
                zones.append(ZonaBriga(
                    price=avg_price,
                    zone_type=zone_type,
                    touches=len(cluster),
                    strength=strength,
                    upper=avg_price + self.zone_tolerance / 2,
                    lower=avg_price - self.zone_tolerance / 2,
                ))
        
        self._zones = zones
    
    @property
    def zones(self) -> List[ZonaBriga]:
        """Retorna as zonas atuais."""
        return self._zones
    
    @property
    def valid_zones(self) -> List[ZonaBriga]:
        """Retorna apenas zonas válidas (2-5 toques)."""
        return [z for z in self._zones if z.is_valid]
    
    @property
    def support_zones(self) -> List[ZonaBriga]:
        """Retorna zonas de suporte válidas."""
        return [z for z in self.valid_zones if z.zone_type == 'support']
    
    @property
    def resistance_zones(self) -> List[ZonaBriga]:
        """Retorna zonas de resistência válidas."""
        return [z for z in self.valid_zones if z.zone_type == 'resistance']
