# Diagnóstico e Proposta de Calibração Específica para o WDO

**Data:** 05/08/2026
**Autores:** Manos e Fernando

---

## 1. O Problema: A Falácia do Espelhamento

Nossa tentativa de espelhar as instâncias vencedoras do WIN diretamente para o WDO resultou em uma destruição massiva de valor (-R$ 257.000 em 18 meses). As 7 instâncias WDO testadas (SM6, SM7, SM10, SM11, SM12.2, SM12.4, SM12.6) fracassaram.

### Por que isso aconteceu?
A análise quantitativa da microestrutura dos dois ativos revela naturezas fundamentalmente diferentes:

| Métrica (Janela M5) | WIN | WDO | Implicação Operacional |
|---------------------|-----|-----|------------------------|
| **Overlap %** | 80.7% | 83.7% | WDO é **mais lateral** e sobreposto. |
| **Trend Structure** | 61.1% | 56.2% | WDO tem **menos tendências limpas**. |
| **Transições** | Normais | Altas | WDO entra e sai de consolidação muito mais rápido. |
| **Ruído Intraday** | Menor | Maior | WDO sofre mais influência de fluxo externo instantâneo. |

**Conclusão:** O WIN é um ativo de tendência. O WDO é um ativo de lateralidade e reversão rápida. Setups que exigem longos canais estreitos (Tight Channels) ou rompimentos sustentados (Breakouts) funcionam no WIN, mas são "violinados" (stopados antes de andar) no WDO.

---

## 2. O Que Funciona no WDO (Evidências Reais)

Apesar do fracasso dos espelhos, temos 4 instâncias no WDO que **já são lucrativas**:

1. **SM12_3_SC_WDO (Spike & Channel):** +R$ 12.307
   * *Por que funciona?* Opera apenas após um "Spike" (rompimento violento e inegável), filtrando o ruído lateral.
2. **SM5_2_SEGUNDA_BARRA_WDO:** +R$ 11.583
   * *Por que funciona?* É um setup de reversão rápida e alvo curto. Não exige que o mercado ande muito.
3. **SM12_1_TFO_WDO (Trend From Open):** +R$ 5.434
   * *Por que funciona?* Opera na abertura, o único momento do dia em que o WDO tem direcionalidade pura sem tanto ruído.
4. **SM8_1_RANGE_FADER_WDO:** +R$ 1.693
   * *Por que funciona?* É um setup feito EXCLUSIVAMENTE para operar lateralidade (vender topo, comprar fundo). Combina perfeitamente com a natureza do ativo.

---

## 3. Proposta de Calibração para as Instâncias WDO

Para transformar as instâncias WDO perdedoras em vencedoras, precisamos adaptar seus parâmetros à realidade do ativo. A regra de ouro será: **Stops técnicos mais curtos, Alvos mais rápidos, e Filtros mais rígidos contra lateralidade.**

### A. Setups de Tendência Longa (SM6, SM10, SM11)
Estes setups sofrem no WDO porque a tendência não se sustenta.
* **Proposta:** 
  * Reduzir o `target_rr` (Risk:Reward) de 2.0 para **1.5**. No WDO, é melhor colocar o lucro no bolso rápido.
  * Ativar o `trail_trigger_mult` mais cedo (ex: 0.8 em vez de 1.0) para proteger o breakeven rapidamente.
  * Aumentar a exigência da barra de sinal (`signal_min_body_pct` de 0.33 para **0.45**). Só entrar se o sinal for inegável.

### B. Setups de Rompimento (SM7, SM12.2)
Estes setups sofrem porque o WDO faz muitos falsos rompimentos (Failed Breakouts).
* **Proposta:**
  * Exigir uma consolidação prévia muito mais limpa (`min_consolidation_bars` de 8 para **12**).
  * Exigir que a barra de rompimento feche quase na máxima/mínima (`min_body_ratio` de 0.50 para **0.65**).
  * Usar ordem LIMITada (esperar o pullback) em vez de ordem MARKET no rompimento.

### C. Setups de Retorno/Reversão (SM12.4, SM12.6)
Estes setups entram bem, mas são stopados pelo ruído antes de atingir o alvo na origem.
* **Proposta:**
  * Usar o **Stop Estrutural** (acima/abaixo do pivô) em vez de Stop ATR fixo. O WDO caça stops fixos.
  * Mudar o alvo da "Origem" (que é muito distante) para a **EMA20** (alvo magnético de alta probabilidade no Brooks).

---

## 4. Próximos Passos

Se você concordar com esta tese, o próximo passo lógico é:
1. Pegar **uma** instância WDO perdedora (ex: SM6_2_WDO).
2. Aplicar as regras acima (alvo mais curto, stop no breakeven mais rápido, sinal mais forte).
3. Rodar a otimização apenas para ela e ver se o PnL vira positivo.
4. Se funcionar, replicar o racional para as outras.

Concorda com este diagnóstico e plano de ataque para o WDO?
