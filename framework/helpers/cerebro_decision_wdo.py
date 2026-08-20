"""
Cérebro Decision WDO — Lógica de Decisão para o Dólar
=======================================================
Recebe o MarketState (3 camadas) e decide quais instâncias WDO podem operar.

A lógica é baseada na combinação:
- Macro (direção dos 20 dias) define o VIÉS
- Zonas (proximidade a S/R) define o MOMENTO
- Fluxo (volume/delta) define a CONFIRMAÇÃO

Cada instância WDO tem um PERFIL:
- SM1_2 (Clássica): Tendência — precisa de direção + longe de zona
- SM2_2 (Trade da Bunda): Reversão em bandeira — precisa de pullback + zona
- SM3_2 (Momentum): Continuação rápida — precisa de fluxo forte
- SM5_2 (Segunda Barra): Reversão — precisa de zona + rejeição
- SM8_1 (Range Fader): Lateralidade — precisa de zona + absorção
- SM9_2 (Breakout): Rompimento — precisa de zona + volume alto + delta forte
- SM12_1 (TFO): Abertura — precisa de gap + direção macro
- SM12_3 (Spike & Channel): Spike — precisa de barra grande + volume explosivo
- SM12_4 (Dueling Lines): Canal — precisa de tendência + pullback

Autores: Manos e Fernando
Data: 08/08/2026
"""

from typing import Set
from helpers.market_reader import (
    MarketState, DirecaoMacro, PosicaoCanal, 
    FluxoControle, ProximidadeZona
)


def decide_instancias_permitidas_wdo(state: MarketState) -> Set[str]:
    """
    Com base no MarketState, retorna o SET de instance_ids WDO que podem operar.
    
    Lógica:
    1. Macro define o viés geral (quais TIPOS de setup fazem sentido)
    2. Zonas refinam (se estamos na zona, libera reversão; se longe, libera tendência)
    3. Fluxo confirma (se o fluxo contradiz, bloqueia)
    """
    permitidas = set()
    
    # === INSTÂNCIAS DISPONÍVEIS ===
    TENDENCIA = {'SM1_2_CLASSICA_TREND_WDO', 'SM3_2_MOMENTUM_VOLTADINHA_WDO'}
    REVERSAO = {'SM5_2_SEGUNDA_BARRA_WDO', 'SM2_2_TDB_TREND_WDO', 'SM8_1_RANGE_FADER_WDO'}
    ROMPIMENTO = {'SM9_2_BREAKOUT_MODE_WDO', 'SM12_3_SC_WDO'}
    ABERTURA = {'SM12_1_TFO_WDO'}
    CANAL = {'SM12_4_DL_WDO'}
    
    # === REGRA 1: ABERTURA (SM12_1) — Sempre permitida nas primeiras barras ===
    # (O filtro de horário é feito pela própria instância)
    permitidas.update(ABERTURA)
    
    # === REGRA 2: MACRO + ZONAS combinados ===
    
    macro = state.direcao_macro
    zona = state.proximidade_zona
    fluxo = state.fluxo_controle
    
    # --- Cenário A: Preço NA ZONA de suporte ---
    if zona == ProximidadeZona.NA_ZONA_SUPORTE:
        # Zona de suporte = momento de reversão para cima
        # Liberar instâncias de COMPRA (reversão)
        if fluxo in (FluxoControle.COMPRADOR_FORTE, FluxoControle.COMPRADOR_LEVE, FluxoControle.NEUTRO):
            # Comprador presente ou neutro no suporte = vai segurar
            permitidas.update(REVERSAO)
            # Se macro é de alta, libera também tendência de compra
            if macro == DirecaoMacro.ALTA:
                permitidas.update(TENDENCIA)
        
        # Se absorção detectada, libera Range Fader com certeza
        if state.absorcao_detectada:
            permitidas.add('SM8_1_RANGE_FADER_WDO')
            permitidas.add('SM5_2_SEGUNDA_BARRA_WDO')
        
        # Se vendedor FORTE no suporte = rompimento para baixo possível
        if fluxo == FluxoControle.VENDEDOR_FORTE and state.volume_relativo > 1.5:
            permitidas.update(ROMPIMENTO)
    
    # --- Cenário B: Preço NA ZONA de resistência ---
    elif zona == ProximidadeZona.NA_ZONA_RESISTENCIA:
        # Zona de resistência = momento de reversão para baixo
        if fluxo in (FluxoControle.VENDEDOR_FORTE, FluxoControle.VENDEDOR_LEVE, FluxoControle.NEUTRO):
            # Vendedor presente ou neutro na resistência = vai segurar
            permitidas.update(REVERSAO)
            if macro == DirecaoMacro.BAIXA:
                permitidas.update(TENDENCIA)
        
        if state.absorcao_detectada:
            permitidas.add('SM8_1_RANGE_FADER_WDO')
            permitidas.add('SM5_2_SEGUNDA_BARRA_WDO')
        
        # Se comprador FORTE na resistência = rompimento para cima possível
        if fluxo == FluxoControle.COMPRADOR_FORTE and state.volume_relativo > 1.5:
            permitidas.update(ROMPIMENTO)
    
    # --- Cenário C: Preço PERTO de suporte ---
    elif zona == ProximidadeZona.PERTO_SUPORTE:
        # Perto mas não na zona ainda — preparar
        if macro == DirecaoMacro.ALTA:
            permitidas.update(TENDENCIA)
            permitidas.update(REVERSAO)
        elif macro == DirecaoMacro.LATERAL:
            permitidas.update(REVERSAO)
        # Se macro baixa e perto do suporte, esperar (não libera nada agressivo)
        permitidas.update(CANAL)
    
    # --- Cenário D: Preço PERTO de resistência ---
    elif zona == ProximidadeZona.PERTO_RESISTENCIA:
        if macro == DirecaoMacro.BAIXA:
            permitidas.update(TENDENCIA)
            permitidas.update(REVERSAO)
        elif macro == DirecaoMacro.LATERAL:
            permitidas.update(REVERSAO)
        permitidas.update(CANAL)
    
    # --- Cenário E: Preço LONGE de qualquer zona ---
    elif zona == ProximidadeZona.LONGE_DE_ZONA:
        # Longe de zona = espaço aberto = tendência ou canal
        if macro in (DirecaoMacro.ALTA, DirecaoMacro.BAIXA):
            permitidas.update(TENDENCIA)
            permitidas.update(CANAL)
            # Se fluxo forte na direção, libera rompimento também
            if ((macro == DirecaoMacro.ALTA and fluxo == FluxoControle.COMPRADOR_FORTE) or
                (macro == DirecaoMacro.BAIXA and fluxo == FluxoControle.VENDEDOR_FORTE)):
                permitidas.update(ROMPIMENTO)
        else:
            # Lateral e longe de zona = canal
            permitidas.update(CANAL)
            permitidas.update(REVERSAO)
    
    # === REGRA 3: SPIKE (SM12_3) — Condição especial ===
    # Spike precisa de volume explosivo + barra grande (independente de zona)
    if state.volume_relativo > 2.0 and fluxo in (FluxoControle.COMPRADOR_FORTE, FluxoControle.VENDEDOR_FORTE):
        permitidas.add('SM12_3_SC_WDO')
    
    # === REGRA 4: VWAP como filtro direcional ===
    # Se abaixo do VWAP, não liberar compras de tendência (só reversão)
    if not state.acima_vwap:
        # Remover tendência de compra se abaixo do VWAP (contra o fluxo do dia)
        # Mas manter se macro é de baixa (vender abaixo do VWAP faz sentido)
        if macro == DirecaoMacro.ALTA:
            # Conflito: macro alta mas abaixo do VWAP = cautela
            permitidas.discard('SM1_2_CLASSICA_TREND_WDO')
            permitidas.discard('SM3_2_MOMENTUM_VOLTADINHA_WDO')
    
    return permitidas


def is_instance_allowed_wdo(instance_id: str, state: MarketState) -> bool:
    """
    Verifica se uma instância WDO específica tem permissão no estado atual.
    """
    if 'WDO' not in instance_id:
        return True  # Não é WDO, não filtra aqui
    
    permitidas = decide_instancias_permitidas_wdo(state)
    return instance_id in permitidas
