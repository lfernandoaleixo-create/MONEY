# CONTEXTO COMPLETO DO PROJETO — Sessão de Retomada 11/07/2026

> Este arquivo preserva TUDO que foi relido para garantir continuidade.

---

## 1. VISÃO GERAL DO PROJETO MONEY

**Objetivo:** Construir sistema de trading algorítmico com 12 setups-mãe (SM1-SM12).

**Estrutura:**
- Bloco 1 (João Homem): SM1-SM5 = 24 instâncias (execução, pontos de referência)
- Bloco 2 (Brooks/Aranha): SM6-SM12 = 39 instâncias (leitura de contexto, price action)
- Total: 63 instâncias documentadas

**Catálogo Definitivo (escopo fechado):** 51 instâncias (SM1-SM10). SM11 e SM12 são adições posteriores.

---

## 2. ENTREGÁVEIS CONCLUÍDOS

### ZIP 1: PACOTE_JOAO_5_SETUPS.zip (Bloco 1)
- SM1 A Clássica: 8 inst (Apostila + Gabarito + Dossiê)
- SM2 Trade da Bunda: 3 inst
- SM3 Momentum: 5 inst
- SM4 Pedala Robinho: 4 inst
- SM5 Segunda Barra: 4 inst
- Formato: Apostila 12 seções + Gabarito Visual + Dossiê Evidências + Imagens

### ZIP 2: BLOCO2_7_ESPECIFICACOES_TECNICAS.zip (Bloco 2)
- SM6 Pullback Trend: 7 inst (17 pgs PDF)
- SM7 Momentum Breakout: 6 inst (14 pgs)
- SM8 Range Fader: 4 inst (14 pgs)
- SM9 Breakout Mode: 4 inst (11 pgs)
- SM10 MTR: 6 inst (16 pgs)
- SM11 Wedge: 6 inst (16 pgs)
- SM12 Spike & Channel: 6 inst (13 pgs)
- Formato: Especificação Técnica 10 seções + References

---

## 3. CONTAGEM DETALHADA (do arquivo _contagem_variacoes.md)

### Regra: Instância = setup × perfil de filtros × ativo
### Eixos de filtro:
- Contexto (C): C1 Tendência, C2 Range, C3 Abertura
- Macro (M): M0 sem, M1 maré a favor, M2 pós-evento
- Fluxo (F): F0 sem, F1 absorção, F2 exaustão HFT

### João (24):
- SM1: 4 perfis × 2 ativos = 8
- SM2: 2 perfis, mas F2 só WIN = 3
- SM3: 3 perfis, mas HFT só WIN = 5
- SM4: 2 perfis × 2 ativos = 4
- SM5: 2 perfis × 2 ativos = 4

### Brooks (27):
- SM6: 4 perfis, mas F2 só WIN = 7
- SM7: 3 perfis × 2 ativos = 6
- SM8: 2 perfis × 2 ativos = 4
- SM9: 2 perfis × 2 ativos = 4
- SM10: 3 perfis × 2 ativos = 6

### Adições posteriores (12):
- SM11: 6 instâncias (da apostila)
- SM12: 6 instâncias (da apostila)

---

## 4. ESPECIFICAÇÃO TÉCNICA BLOCO 1 (documento consolidado)

Existe um documento separado (ESPECIFICACAO_TECNICA_BLOCO1_JOAO.md) que:
- Define dicionário global (PR, Candle de Força, Candle Assimétrico, Maré Macro, Absorção, Exaustão HFT)
- Detalha cada instância 1.1-5.4 com filtro, gatilho, stop, alvo
- Usa etiquetas [FONTE] e [PROPOSTA A CALIBRAR]
- É mais enxuto que as apostilas individuais (foco em parametrização)

---

## 5. DISCREPÂNCIAS CONHECIDAS (não bloqueantes)

1. SM1: Apostila=10 inst, Catálogo=8 (apostila inclui divisão de lotes como variação extra)
2. SM2: Apostila=6 inst, Catálogo=3 (apostila duplica por ativo o que catálogo agrupa)
3. SM3: Apostila não lista instâncias na Seção 9, Catálogo=5
4. SM11/SM12: Não estão no catálogo de 51 (adições posteriores)
5. Bloco 1 formato Apostila (12 seções) vs Bloco 2 formato Especificação (10 seções)

---

## 6. MÉTODO DE TRABALHO ESTABELECIDO

### Template Bloco 2 (10 seções):
1. Lógica-Mãe + Dicionário
2. Regras de Entrada
3. Stop (3 camadas)
4. Alvos e Scale Out
5. Gestão + Sizing
6. Classificador (LIGA/DESLIGA)
7. Vetos
8. Instâncias
9. Interface Cérebro (4 Perguntas + Estado + Knobs + Portfólio)
10. Lacunas
+ References

### Checklist 17 itens (auto-auditoria obrigatória)
### Regras invioláveis: nunca pressa, nunca omitir, nunca afirmar sem verificar

---

## 7. MANUAL DE PROCESSO (Seção 8)

> "Quando as 7 especificações estiverem prontas e validadas pelo Fernando:
> - Gerar ZIP de backup atualizado
> - Atualizar o diário do projeto
> - **Passar para a fase de BACKTEST**"

---

## 8. PRÓXIMA ETAPA

Fernando não definiu antes de pausar. O Manual de Processo indica que o próximo passo natural é a **fase de BACKTEST**. Aguardar instrução do Fernando.

---

## 9. ARQUIVOS NO SANDBOX

Todos os arquivos de governança, especificações, apostilas e fontes primárias permanecem no sandbox em:
- /home/ubuntu/projeto_trading/ (documentos finais)
- /home/ubuntu/projeto_trading/apostilas/ (fontes primárias)
- /home/ubuntu/projeto_trading/acervo_bloco2/ (fichas Aranha, Brooks, Hanna)
