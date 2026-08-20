# Regras do Position Manager (PM) — Extraídas do Blueprint V4

## 6.1 Regras de Precedência (Conflitos Lógicos)

O PM avalia as ordens submetidas na mesma barra e aplica regras estritas:

1. SM10 (MTR) vs SM12 (Spike & Channel): SM10 tem precedência (exaustão macro > continuação micro)
2. SM6 (Pullback) vs SM7 (Momentum): SM7 vence se spike com volume; SM6 vence se pullback em canal amplo
3. SM11 (Wedge) vs SM8 (Range Fader): SM11 vence se cunha em extremo de TR

## 6.2 Tabela Completa de Regras de Precedência

| # | Conflito | Regra | Fonte |
|---|----------|-------|-------|
| 1 | SM10 vs SM12 | SM10 (MTR) tem precedência sobre SM12 (exaustão de canal) | CI_SM10, CI_SM12 |
| 2 | SM6 vs SM7 (spike) | SM7 tem precedência se gatilho é spike vertical com volume | CI_SM6, CI_SM7 |
| 3 | SM6 vs SM7 (canal) | SM6 tem precedência se contexto é broad channel com pullback | CI_SM6, CI_SM7 |
| 4 | SM11 vs SM8 | SM11 tem precedência se padrão de cunha em extremo de TR | CI_SM11 |
| 5 | SM11 vs SM9 | SM9 em tendência, SM11 em TR (não conflitam se contexto diferente) | CI_SM11 |
| 6 | SM8 vs SM9 | SM9 tem precedência se origem do padrão é boa; senão SM8 | CI_SM9 |
| 7 | SM8 vs SM4 | Vetar exposição dupla (mesmo trade — falso rompimento em extremo) | CI_SM8 |
| 8 | SM8 vs SM7 | Executar a que acionar gatilho primeiro (FIFO temporal) | CI_SM8 |
| 9 | SM7 → SM12 | Handoff: SM7 opera spike, SM12 assume canal (sequência, não conflito) | CI_SM7, CI_SM12 |
| 10 | SM12 vs SM7 (overshoot) | SM12 tem precedência em overshoot; SM7 em ignição com volume | CI_SM12 |
| 11 | SM11 + SM10 | Confluência máxima (wedge + MTR) — ambos aprovados, lote somado | CI_SM11 |
| 12 | SM7 → SM9 | Sequenciais (spike→compressão) — sem conflito | CI_SM9 |

## 6.3 Gestão de Risco e Correlação (WIN x WDO)

| Regra | Descrição | Fonte |
|-------|-----------|-------|
| Conflito Intra-Ativo | Máximo de 1 posição por ativo. Se SM1_WIN e SM6_WIN querem comprar simultaneamente, a de menor número (SM1) entra, SM6 é bloqueada. | Regra de Portfólio |
| Bloqueio de Alavancagem Dupla | Se PM recebe ordens na mesma direção macro para WIN e WDO simultâneo, reduz lote de ambas pela metade | CI_SM6, SM7, SM9 |
| Trava Disciplinar SM4 | Se SM1 E SM4 tomaram stop no mesmo dia, SM4 é bloqueada até meia-noite | CI_SM4 |
| Limite de Trades Diários | Instâncias com limite (ex: max_daily_trades=2) são bloqueadas após atingir a cota | CIs Bloco 1 |
| Limite de Exposição Total | Máximo de 2 posições abertas simultaneamente (1 WIN + 1 WDO) | Regra de Portfólio |
| Lote Reduzido OCO | SM9 no modo bilateral: lote = 50% do normal (risco bilateral) | CI_SM9 |
| Scalps Permitidos Duplos | SM8 (scalps curtos) pode operar WIN e WDO simultaneamente | CI_SM8 |

## 6.4 O Mecanismo de Handoff (SM7 → SM12)

Quando SM7 detecta que o spike se transformou em canal (>20 barras sem novo extremo):
1. SM7 emite evento handoff_to("SM12", position)
2. O PM transfere o objeto Position da SM7 para a SM12
3. SM12 assume trailing stop e alvos de canal
4. SM7 volta para IDLE

## RESUMO PARA ETAPA 4 (Escopo Atual)

Para a Etapa 4, o PM precisa implementar:
1. **Limite de Exposição Total:** max 1 WIN + 1 WDO abertos simultaneamente
2. **Conflito Intra-Ativo:** max 1 posição por ativo (FIFO por número de SM)
3. **Bloqueio de Alavancagem Dupla:** mesma direção WIN+WDO → reduz lote pela metade
4. **Limite de Trades Diários:** respeitar max_daily_trades de cada instância
5. **Trava Disciplinar SM4:** SM1+SM4 stop no dia → SM4 bloqueada
6. **Log de decisões:** registrar cada aprovação/rejeição com motivo

NOTA: As regras de precedência (quem vence quem) são da Etapa 5. Na Etapa 4 focamos em:
- Limites de exposição
- Conflitos de margem
- Travas disciplinares
- Log completo
