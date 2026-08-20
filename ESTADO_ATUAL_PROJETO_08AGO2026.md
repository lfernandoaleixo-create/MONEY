# Estado Atual do Projeto Cérebro — 08/08/2026

## O que foi feito HOJE (sessão atual):

### 1. Engenharia Reversa dos Trades (3.030 trades, 18 meses)
- NENHUM fator individual de qualidade de barra diferencia vencedores de perdedores
- O problema NÃO é a entrada — é o CONTEXTO DO DIA
- Arquivo: etapa9_engenharia_reversa_achados.md

### 2. Contexto Macro 20 Dias (IMPLEMENTADO no PM)
- Janela de 20 dias úteis (testamos 10, 15, 20, 30, 60 — 20 venceu com melhor WR)
- Classifica o dia em 11 contextos baseado na posição da abertura vs canal dos 20 dias
- Módulo: /framework/helpers/macro_context_engine.py
- Integrado no PM: enable_macro_context=True, Fase 1.6
- Resultado com Macro: R$ 69.929 (vs R$ 26.022 baseline) — melhoria de +R$ 43.907
- WDO virou positivo: de -R$ 11.291 para +R$ 28.785

### 3. Teste Livre (sem 2x2)
- Resultado praticamente IDÊNTICO ao 2x2 (R$ 69.736 vs R$ 69.929)
- Decisão: MANTER regra 2x2 (protege sem custar performance)

### 4. Foco no WDO — Problema de Frequência
- WDO com Macro: apenas 0.65 trades/dia (deveria ser 5+)
- Fernando: "um dia normal dá pelo menos 5 bons trades no dólar"
- Problema: instâncias WDO buscam movimentos longos, mas o WDO dá pernadas curtas entre S/R

### 5. Estudo de Zonas de Briga (18.747 eventos analisados)
- **ACHADO PRINCIPAL:** Volume + Delta confirmam se zona segura ou rompe
- Suporte: Volume baixo + Delta positivo = segura 70%
- Resistência: Volume baixo + Delta negativo = segura 66%
- Barra pequena (< 5 pts) na zona = segura. Barra grande (> 6 pts) = rompe.
- Zona com 3-5 toques = mais forte. 6+ toques = enfraquece.
- Dados salvos: etapa9_eventos_suporte_wdo.csv, etapa9_eventos_resistencia_wdo.csv

### 6. Dados Disponíveis nos Parquets M5
- volume, trades_count, delta, cum_delta, aggressor_buy_qty, aggressor_sell_qty
- vwap_bar, vwap_cumulative, max_single_trade, rlp_qty, financial_vol
- TUDO disponível para construir o módulo de Zonas de Briga

## PRÓXIMO PASSO IMEDIATO:
Construir o módulo de Zonas de Briga + Confirmação de Fluxo para o WDO.
Regras derivadas dos dados:
- Identificar zonas de S/R dos 20 dias com peso (toques)
- Quando preço chega na zona: ler volume, delta, range da barra
- Se volume baixo + delta a favor + barra pequena = REVERSÃO (WR 70%)
- Se volume alto + delta contra + barra grande = ROMPIMENTO (WR 55%)
- Alvo: 5-8 pontos, Stop: 5 pontos, Frequência: 5+ trades/dia

## DECISÕES FIXAS:
- 10 minis fixos em todas as simulações
- Regra 2x2 (2 WIN + 2 WDO simultâneos)
- WIN e WDO tratados de forma INDEPENDENTE
- Janela macro de 20 dias úteis
- Gestão de risco é dinâmica e humana (módulo separado no final)
- Nunca alterar código existente antes de provar via simulação
