"""
Macro Context Engine — Módulo de Contexto Macro 20 Dias
=========================================================
Lê os últimos 20 dias úteis e classifica o contexto macro do dia atual.
Usado pelo Portfolio Manager para decidir quais instâncias podem operar.

Contextos possíveis:
- CONTINUACAO_ALTA: Tendência de alta macro, abre no topo do canal
- CONTINUACAO_BAIXA: Tendência de baixa macro, abre no fundo do canal
- CORRECAO_ALTA: Tendência de alta macro, abre no fundo (pullback macro)
- CORRECAO_BAIXA: Tendência de baixa macro, abre no topo (pullback macro)
- MEIO_TENDENCIA_ALTA: Tendência de alta macro, abre no meio
- MEIO_TENDENCIA_BAIXA: Tendência de baixa macro, abre no meio
- MEIO_LATERAL: Mercado lateral, abre no meio
- SUPORTE_LATERAL: Mercado lateral, abre perto do fundo
- RESISTENCIA_LATERAL: Mercado lateral, abre perto do topo
- BREAKOUT_ALTA: Abre acima da máxima dos 20 dias
- BREAKOUT_BAIXA: Abre abaixo da mínima dos 20 dias

Autores: Manos e Fernando
"""

import numpy as np
from typing import List, Dict, Optional, Tuple


LOOKBACK_DAYS = 20


class MacroContextEngine:
    """
    Motor de Contexto Macro. Mantém os últimos 20 dias de dados diários
    e classifica o contexto do dia atual com base na estrutura macro.
    """
    
    def __init__(self):
        # Buffer de dados diários: lista de dicts com {date, open, high, low, close}
        self._daily_buffer: List[Dict] = []
        self._current_context: str = 'INDEFINIDO'
        self._current_direction: str = 'INDEFINIDO'
        self._current_position_in_channel: float = 0.5
        self._channel_info: Optional[Dict] = None
    
    def update_day(self, day_data: Dict):
        """
        Adiciona um dia ao buffer e recalcula o contexto.
        day_data: {date, open, high, low, close}
        """
        self._daily_buffer.append(day_data)
        if len(self._daily_buffer) > LOOKBACK_DAYS + 1:
            self._daily_buffer = self._daily_buffer[-(LOOKBACK_DAYS + 1):]
    
    def classify_context(self, today_open: float) -> str:
        """
        Classifica o contexto macro do dia atual com base na abertura
        e nos últimos 20 dias.
        """
        if len(self._daily_buffer) < 10:
            self._current_context = 'INDEFINIDO'
            return self._current_context
        
        # Usar os últimos LOOKBACK_DAYS dias (excluindo hoje)
        prev_days = self._daily_buffer[-LOOKBACK_DAYS:] if len(self._daily_buffer) > LOOKBACK_DAYS else self._daily_buffer[:-1]
        
        if len(prev_days) < 5:
            self._current_context = 'INDEFINIDO'
            return self._current_context
        
        # Calcular canal de tendência
        channel = self._calculate_trend_channel(prev_days)
        self._channel_info = channel
        
        if channel is None:
            self._current_context = 'INDEFINIDO'
            return self._current_context
        
        self._current_direction = channel['direction']
        
        # Posição no canal
        if channel['channel_width'] > 0:
            position = (today_open - channel['channel_lower']) / channel['channel_width']
        else:
            position = 0.5
        self._current_position_in_channel = position
        
        # Classificar
        # Breakout/Breakdown
        if today_open > channel['high_20d']:
            self._current_context = 'BREAKOUT_ALTA'
        elif today_open < channel['low_20d']:
            self._current_context = 'BREAKOUT_BAIXA'
        # Terço superior (> 75%)
        elif position > 0.75:
            if channel['direction'] == 'ALTA':
                self._current_context = 'CONTINUACAO_ALTA'
            elif channel['direction'] == 'BAIXA':
                self._current_context = 'CORRECAO_BAIXA'
            else:
                self._current_context = 'RESISTENCIA_LATERAL'
        # Terço inferior (< 25%)
        elif position < 0.25:
            if channel['direction'] == 'BAIXA':
                self._current_context = 'CONTINUACAO_BAIXA'
            elif channel['direction'] == 'ALTA':
                self._current_context = 'CORRECAO_ALTA'
            else:
                self._current_context = 'SUPORTE_LATERAL'
        # Meio (25-75%)
        else:
            if channel['direction'] == 'ALTA':
                self._current_context = 'MEIO_TENDENCIA_ALTA'
            elif channel['direction'] == 'BAIXA':
                self._current_context = 'MEIO_TENDENCIA_BAIXA'
            else:
                self._current_context = 'MEIO_LATERAL'
        
        return self._current_context
    
    @property
    def context(self) -> str:
        return self._current_context
    
    @property
    def direction(self) -> str:
        return self._current_direction
    
    @property
    def position_in_channel(self) -> float:
        return self._current_position_in_channel
    
    def _calculate_trend_channel(self, days: List[Dict]) -> Optional[Dict]:
        """
        Calcula o canal de tendência dos últimos N dias.
        """
        closes = np.array([d['close'] for d in days])
        highs = np.array([d['high'] for d in days])
        lows = np.array([d['low'] for d in days])
        n = len(closes)
        
        if n < 5:
            return None
        
        # Regressão linear nos closes
        x = np.arange(n)
        slope, intercept = np.polyfit(x, closes, 1)
        
        # Linha de tendência
        trend_line = slope * x + intercept
        
        # Canal
        upper_dist = np.max(highs - trend_line)
        lower_dist = np.max(trend_line - lows)
        
        channel_upper = trend_line[-1] + upper_dist
        channel_lower = trend_line[-1] - lower_dist
        channel_width = channel_upper - channel_lower
        
        # Direção
        total_move = closes[-1] - closes[0]
        amplitude_20d = max(highs) - min(lows)
        
        if amplitude_20d > 0 and abs(total_move) > amplitude_20d * 0.30:
            direction = 'ALTA' if total_move > 0 else 'BAIXA'
        else:
            direction = 'LATERAL'
        
        # R²
        ss_res = np.sum((closes - trend_line) ** 2)
        ss_tot = np.sum((closes - np.mean(closes)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        return {
            'slope': slope,
            'channel_upper': channel_upper,
            'channel_lower': channel_lower,
            'channel_width': channel_width,
            'direction': direction,
            'r_squared': r_squared,
            'amplitude_20d': amplitude_20d,
            'high_20d': max(highs),
            'low_20d': min(lows),
        }


# ============================================================
# MATRIZ DE PERMISSÃO: Instância × Contexto
# ============================================================
# Baseada nos dados reais de 18 meses (Jul/2023 - Dez/2024)
# Apenas combinações com >= 5 trades e PnL positivo são permitidas.
# Formato: {instance_id: [lista de contextos PERMITIDOS]}

PERMISSION_MATRIX = {
    # === WIN ===
    'SM1_1_CLASSICA_TREND_WIN': [
        'MEIO_TENDENCIA_BAIXA', 'CONTINUACAO_BAIXA', 'MEIO_LATERAL',
        'CORRECAO_ALTA', 'SUPORTE_LATERAL',
    ],
    'SM2_1_TDB_TREND_WIN': [
        'MEIO_LATERAL', 'CORRECAO_ALTA', 'SUPORTE_LATERAL',
    ],
    'SM5_1_SEGUNDA_BARRA_WIN': [
        'CORRECAO_BAIXA', 'MEIO_TENDENCIA_BAIXA', 'BREAKOUT_ALTA',
        'CONTINUACAO_BAIXA',
    ],
    'SM6_1_PULLBACK_TREND_WIN': [
        'CORRECAO_BAIXA', 'MEIO_TENDENCIA_BAIXA',
    ],
    'SM7_1_MOMENTUM_BREAKOUT_WIN': [
        'MEIO_TENDENCIA_BAIXA', 'MEIO_LATERAL', 'CORRECAO_BAIXA',
        'CONTINUACAO_BAIXA',
    ],
    'SM9_1_BREAKOUT_MODE_WIN': [
        'MEIO_TENDENCIA_BAIXA', 'CORRECAO_BAIXA', 'SUPORTE_LATERAL',
    ],
    'SM10_1_MTR_WIN': [
        'MEIO_TENDENCIA_BAIXA', 'MEIO_LATERAL', 'CORRECAO_BAIXA',
    ],
    'SM11_1_WEDGE_WIN': [
        'MEIO_TENDENCIA_BAIXA', 'BREAKOUT_ALTA', 'CORRECAO_BAIXA',
        'SUPORTE_LATERAL',
    ],
    'SM12_1_TFO_WIN': [
        'MEIO_TENDENCIA_BAIXA', 'MEIO_LATERAL', 'CORRECAO_BAIXA',
        'CONTINUACAO_BAIXA',
    ],
    'SM12_2_MC_WIN': [
        'MEIO_LATERAL', 'MEIO_TENDENCIA_BAIXA', 'CORRECAO_BAIXA',
        'RESISTENCIA_LATERAL',
    ],
    'SM12_3_SC_WIN': [
        'MEIO_TENDENCIA_BAIXA', 'CORRECAO_BAIXA', 'MEIO_LATERAL',
        'CONTINUACAO_BAIXA',
    ],
    'SM12_5_FO_WIN': [
        'MEIO_LATERAL', 'MEIO_TENDENCIA_BAIXA', 'CORRECAO_BAIXA',
        'SUPORTE_LATERAL', 'CONTINUACAO_BAIXA',
    ],
    'SM12_6_RO_WIN': [
        'MEIO_TENDENCIA_BAIXA', 'CORRECAO_BAIXA', 'MEIO_LATERAL',
        'SUPORTE_LATERAL',
    ],
    
    # === WDO ===
    'SM1_2_CLASSICA_TREND_WDO': [
        'MEIO_TENDENCIA_ALTA', 'CONTINUACAO_ALTA', 'CORRECAO_ALTA',
        'BREAKOUT_ALTA',
    ],
    'SM2_2_TDB_TREND_WDO': [
        'MEIO_TENDENCIA_ALTA', 'CORRECAO_ALTA',
    ],
    'SM3_2_MOMENTUM_VOLTADINHA_WDO': [
        'SUPORTE_LATERAL', 'CORRECAO_ALTA',
    ],
    'SM5_2_SEGUNDA_BARRA_WDO': [
        'MEIO_TENDENCIA_ALTA', 'CONTINUACAO_ALTA', 'BREAKOUT_ALTA',
        'CORRECAO_ALTA',
    ],
    'SM8_1_RANGE_FADER_WDO': [
        'CORRECAO_ALTA', 'MEIO_TENDENCIA_ALTA', 'SUPORTE_LATERAL',
    ],
    'SM9_2_BREAKOUT_MODE_WDO': [
        'MEIO_TENDENCIA_ALTA', 'BREAKOUT_ALTA',
    ],
    'SM12_1_TFO_WDO': [
        'MEIO_TENDENCIA_ALTA', 'CONTINUACAO_ALTA', 'BREAKOUT_ALTA',
    ],
    'SM12_3_SC_WDO': [
        'CORRECAO_ALTA', 'MEIO_TENDENCIA_ALTA', 'BREAKOUT_ALTA',
    ],
    'SM12_4_DL_WDO': [
        'CORRECAO_ALTA', 'MEIO_TENDENCIA_BAIXA', 'BREAKOUT_ALTA',
    ],
}


def is_instance_allowed(instance_id: str, context: str) -> bool:
    """
    Verifica se uma instância tem permissão para operar no contexto macro atual.
    Se a instância não está na matriz, permite por padrão (fail-open).
    """
    if instance_id not in PERMISSION_MATRIX:
        return True  # Instância não mapeada = permitida
    
    allowed_contexts = PERMISSION_MATRIX[instance_id]
    return context in allowed_contexts
