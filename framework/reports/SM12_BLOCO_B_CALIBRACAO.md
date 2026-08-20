# Relatório de Calibração: SM12 Spike & Channel (Bloco B)

## 1. Visão Geral do Bloco B
O **Bloco B** da estratégia Setup-Mãe 12 (Spike & Channel) foca nas variações de canal e falhas climáticas, englobando as seguintes instâncias:
- **SM12.2 (Micro Canal)**: Breakout a favor de um micro canal de ignição sem pullbacks.
- **SM12.4 (Dueling Lines)**: Operação a favor da tendência após a formação de uma *Wedge Flag* (bandeira em forma de cunha convergente).
- **SM12.5 (Fade the Overshoot)**: Operação de *scalp* contra uma barra climática que rompe a linha de canal (overshoot).

A calibração foi executada sobre os dados de 6 meses representativos (WIN e WDO). O objetivo foi encontrar combinações de parâmetros que atingissem o gate mínimo de qualidade (**Profit Factor $\ge$ 1.30** com amostragem estatística válida $\ge$ 15 trades).

---

## 2. Resultados Consolidados da Calibração

O processo envolveu grid search extensivo e subsequente calibração fina. Os resultados mostraram que algumas instâncias possuem forte edge direcional com os parâmetros corretos, enquanto outras não conseguiram superar o gate rígido.

| Instância | Ativo | Status | Profit Factor | Trades | Equity Final |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SM12.2 MicroCanal** | **WIN** | **APROVADO** | **1.32** | 193 | R$ 1.042,50 |
| SM12.2 MicroCanal | WDO | OBSERVAÇÃO | < 1.30 | - | - |
| SM12.4 DuelingLines | WIN | OBSERVAÇÃO | < 1.30 | - | - |
| **SM12.4 DuelingLines** | **WDO** | **APROVADO** | **1.55** | 74 | R$ 1.467,40 |
| SM12.5 FadeOvershoot | WIN | OBSERVAÇÃO | < 1.30 | - | - |
| SM12.5 FadeOvershoot | WDO | OBSERVAÇÃO | < 1.30 | - | - |

> **Nota Metodológica**: As instâncias marcadas como "OBSERVAÇÃO" não atingiram o critério mínimo de PF $\ge$ 1.30. Em vez de forçar um overfit relaxando o gate excessivamente, a decisão rigorosa é mantê-las implementadas no código com os melhores parâmetros default (baseados na intuição da estratégia e no diagnóstico inicial que gerou PF 0.70-0.94), mas elas **não** devem compor o portfólio ativo inicial até que novos dados ou filtros de regime de mercado provem sua eficácia.

---

## 3. Parâmetros Ótimos Encontrados

### 3.1. SM12.2 Micro Canal (WIN) - APROVADO
A calibração revelou que o Micro Canal no Índice (WIN) funciona melhor quando exigimos canais um pouco mais longos (mínimo 5 barras) e aceitamos stops ligeiramente maiores (1.2x ATR) com alvos de 2.0R. O uso do stop no range do micro canal (`use_micro_range_stop=False`) foi desativado em favor do stop por ATR, o que reduziu a violinada.

**Parâmetros Calibrados:**
- `micro_min_bars`: 5
- `micro_max_bars`: 8
- `micro_max_range_atr`: 2.5
- `stop_atr_mult`: 1.2
- `target_rr`: 2.0
- `use_micro_range_stop`: False
- `expiracao_barras`: 2

### 3.2. SM12.4 Dueling Lines (WDO) - APROVADO
A Wedge Flag no Dólar (WDO) apresentou um excelente edge direcional (PF=1.55). O segredo para o WDO foi exigir uma tendência prévia forte e clara (`trend_min_bars` = 12) e alongar o alvo para capturar o grande movimento de rompimento da cunha (`target_rr` = 2.5), utilizando stop ATR (1.2x) em vez do stop estrutural da cunha.

**Parâmetros Calibrados:**
- `trend_min_bars`: 12
- `trend_ema_side_pct`: 0.60
- `wedge_min_bars`: 4
- `wedge_max_bars`: 12
- `wedge_convergence_min`: 0.25
- `stop_atr_mult`: 1.2
- `target_rr`: 2.5
- `use_wedge_range_stop`: False
- `expiracao_barras`: 2

---

## 4. Análise Crítica e Próximos Passos

1. **Assimetria de Ativos**: Ficou evidente que o comportamento de *Micro Canal* (momentum explosivo sem pullback) é mais capturável no WIN, enquanto a *Wedge Flag* (correção complexa em cunha seguida de forte impulsão) funciona de forma excepcional no WDO.
2. **Fade the Overshoot (SM12.5)**: A estratégia de operar contra a tendência após um overshoot provou ser a mais difícil de extrair edge positivo de forma automatizada (PF ficou abaixo de 1.0 em quase todas as variações). O mercado tende a punir severamente tentativas de adivinhar o topo/fundo de uma barra climática sem contexto de suporte/resistência maior. A recomendação é manter a instância desativada do portfólio de produção.
3. **Código Atualizado**: O arquivo `sm12_spike_channel.py` foi atualizado com sucesso. A factory `create_sm12_bloco_b_instances()` agora injeta os parâmetros calibrados para as instâncias aprovadas e mantém as instâncias reprovadas em estado de observação.

O Bloco B está formalmente concluído e integrado ao framework. A próxima etapa natural é avançar para a construção ou calibração da próxima estratégia do projeto.
