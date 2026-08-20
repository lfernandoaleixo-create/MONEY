# Engenharia Reversa dos Trades — Achados Críticos

**Data:** 05/08/2026
**Autores:** Manos e Fernando

---

## Conclusão Principal

**NENHUM fator individual de qualidade de barra de sinal diferencia vencedores de perdedores com significância estatística.**

Isso significa que o problema NÃO é "entrar em barras ruins". O body ratio, o pavio contra, o tamanho relativo ao ATR — NADA disso separa um trade vencedor de um perdedor no nosso sistema.

## O Que Os Dados Revelam

### 1. Body Ratio (Qualidade da Barra)
- WR com body 0-30%: 28.0%
- WR com body 30-50%: 30.7%
- WR com body 50-70%: 31.8%
- WR com body 70-100%: 32.2%

**Diferença de apenas 4.2 pontos percentuais entre a pior e a melhor faixa.** Filtrar barras com body < 50% eliminaria 1.188 trades para ganhar apenas 1.5% de WR. Não resolve.

### 2. Pavio Contra (Hesitação)
- WR com pavio 0-10%: 32.8%
- WR com pavio 10-20%: 29.9%
- WR com pavio 20-35%: 31.0%
- WR com pavio 35%+: 29.1%

**Diferença de 3.7 pontos percentuais.** Insignificante.

### 3. Overlap (Consolidação Local)
- WR com overlap 0-50%: 31.5%
- WR com overlap 85-100%: 22.2% (apenas 9 trades — amostra irrelevante)

**Sem significância estatística.**

### 4. ACHADO IMPORTANTE — Amplitude do Dia (WDO)
- WDO com amplitude < 30 pts: WR 29.5%, PnL = **-R$ 20.461** (325 trades)
- WDO com amplitude 30-50 pts: WR 35.4%, PnL = +R$ 4.312
- WDO com amplitude > 120 pts: WR 70.0%, PnL = +R$ 9.840

**O WDO sangra massivamente em dias de baixa amplitude (< 30 pts).** Isso confirma a tese original do Fernando sobre amplitude diária.

### 5. ACHADO IMPORTANTE — Hora do Dia
- 09:15-09:30: WR 23.9% (o pior horário)
- 11:00-13:00: WR 32.6% (o melhor horário)

---

## Interpretação

O problema do nosso sistema não é a QUALIDADE do sinal individual. É o CONTEXTO em que ele opera. Os trades vencedores e perdedores têm barras de sinal praticamente idênticas. O que muda é SE o mercado estava propício para aquele tipo de operação naquele momento.

Isso confirma que o caminho correto é o que o Fernando intuiu desde o início: **o Cérebro precisa ler o mercado corretamente e só ligar o robô certo no momento certo.**
