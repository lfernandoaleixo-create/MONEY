# Investigação Completa da SM3 — Momentum
**Data:** 30/07/2026  
**Autores:** Manos e Fernando

---

## 1. O QUE FOI FEITO (Cronologia)

### Calibração v1 (Grid Search Básico)
- Rodou as 5 instâncias com stop financeiro fixo (sem stop adaptativo)
- Resultado: TODAS reprovadas no Gate (PF < 1.0 em todas)
- Melhor resultado: PF ~0.86 (Voltadinha WIN)

### Calibração v2 (Stop Adaptativo + Trailing BE)
- Data: 22/07/2026
- Duração: 40.5 minutos
- Metodologia: 2 fases (Fase 1 = grid de entrada, Fase 2 = grid de saída adaptativa)
- **A calibração v2 MELHOROU significativamente a SM3 no WIN:**

| Instância | PF v2 | Trades | WR | Status |
|:---|:---:|:---:|:---:|:---:|
| SM3_1 Voltadinha WIN | **1.10** | 125 | 27.2% | PF > 1.0 ✓ |
| SM3_3 Susto WIN | **1.12** | 125 | 27.2% | PF > 1.0 ✓ |
| SM3_5 Clonados WIN | **1.12** | 125 | 27.2% | PF > 1.0 ✓ |
| SM3_2 Voltadinha WDO | 0.88 | 106 | 29.2% | REPROVADA |
| SM3_4 Susto WDO | 0.81 | 126 | 31.0% | REPROVADA |

### Simulação Definitiva (10 minis)
- Data: 22/07/2026 (mesma noite)
- **Resultados NEGATIVOS:**
  - SM3 Voltadinha WIN: PF=0.86, -R$3.005
  - SM3 Susto WIN: PF=0.83, -R$4.075

---

## 2. A DISCREPÂNCIA (Por que a calibração deu PF=1.10-1.12 mas a simulação deu PF=0.83-0.86)

### O BUG na Simulação Definitiva

A calibração v2 (`calibracao_sm3_v2_final.py`) aplica o stop adaptativo assim:

```python
# CALIBRAÇÃO (CORRETO):
entry_proxy = strategy._candle_assimetrico.close  # Usa o close como proxy
if order.direction == 1:
    order.stop_loss = entry_proxy - stop_pts
else:
    order.stop_loss = entry_proxy + stop_pts
order.take_profit = 0  # Remove alvo fixo, trailing gerencia
```

A simulação definitiva (`simulacao_definitiva_10minis.py`) tenta aplicar o stop adaptativo assim:

```python
# SIMULAÇÃO DEFINITIVA (FALHA PARA SM3):
ref_price = order.price if order.price > 0 else 0  # ← PROBLEMA!
if stop_adapt > 0 and ref_price > 0:  # ← NUNCA ENTRA PARA SM3!
    if order.direction == 1:
        order.stop_loss = ref_price - stop_adapt
    else:
        order.stop_loss = ref_price + stop_adapt
```

**O problema:** A SM3 submete ordens `MARKET` com `price=0.0`. O script de simulação usa `order.price` como referência, que é 0 para ordens MARKET. Portanto, a condição `ref_price > 0` é **SEMPRE FALSA** para a SM3, e o stop adaptativo **NUNCA É APLICADO**.

### Consequência:
- Na simulação definitiva, a SM3 rodou com o **stop financeiro fixo** original (167.5 pts WIN = R$335/trade)
- O stop adaptativo v2 (que melhorou o PF para 1.10-1.12) **NÃO foi aplicado**
- Os resultados negativos da simulação definitiva refletem a SM3 **SEM** o stop adaptativo v2
- A calibração v2 **FUNCIONA** — o script de calibração aplica corretamente o stop usando `_candle_assimetrico.close` como proxy

### Diferenças adicionais:
1. **take_profit:** A calibração v2 zera o `take_profit` (deixa o trailing gerenciar). A simulação definitiva NÃO zera o take_profit, então a SM3 mantém o alvo fixo de 2R.
2. **Referência do stop:** A calibração usa `_candle_assimetrico.close`. A simulação usa `order.price` (que é 0 para MARKET).

---

## 3. DIAGNÓSTICO FINAL

### A SM3 NÃO está reprovada — ela foi MAL SIMULADA na rodada definitiva.

A calibração v2 provou que com stop adaptativo (mult_atr=1.0-1.5, mult_range=0.3-0.7) e trailing BE, a SM3 WIN atinge PF=1.10-1.12. Porém, o script de simulação definitiva tem um bug que impede a aplicação do stop adaptativo em ordens MARKET.

### Contra o Gate de Qualidade (Documento Métrica Master v2.0):
| Critério | SM3 Voltadinha WIN (v2) | SM3 Susto WIN (v2) | Veredicto |
|:---|:---:|:---:|:---:|
| PF ≥ 1.30 | 1.10 ✗ | 1.12 ✗ | **NÃO PASSA** |
| WR ≥ 30% | 27.2% ✗ | 27.2% ✗ | **NÃO PASSA** |
| Trades ≥ 15 | 125 ✓ | 125 ✓ | PASSA |

### Realidade:
Mesmo com o stop adaptativo v2 aplicado CORRETAMENTE, a SM3 WIN:
- Atinge PF ~1.10-1.12 (abaixo do gate de 1.30)
- Atinge WR ~27% (abaixo do gate de 30%)
- **Não passa no Gate de Qualidade de qualquer forma**

---

## 4. CONCLUSÃO

| Fato | Detalhe |
|:---|:---|
| A calibração v2 melhorou a SM3? | **SIM** — de PF=0.86 para PF=1.10-1.12 no WIN |
| A simulação definitiva aplicou o stop adaptativo? | **NÃO** — bug no `ref_price = order.price` (=0 para MARKET) |
| Os resultados negativos da simulação são confiáveis? | **NÃO** — refletem a SM3 sem stop adaptativo |
| A SM3 com stop adaptativo v2 passa no Gate? | **NÃO** — PF=1.10-1.12 < 1.30 e WR=27% < 30% |
| A SM3 é lucrativa com stop adaptativo v2? | **SIM** — marginalmente (PF > 1.0), mas sem margem de segurança |

### Opções para o Fernando:
1. **Corrigir o bug e re-rodar a simulação definitiva da SM3** — para ter números corretos no dossiê (PF~1.10 ao invés de 0.86)
2. **Aceitar que mesmo corrigida, a SM3 não passa no Gate** — e documentar como "lucrativa mas insuficiente para alocação"
3. **Tentar uma abordagem diferente** — filtrar sinais (ex: só operar em regime TREND, ou só quando o candle assimétrico é > 2× a média ao invés de 1.5×) para reduzir trades e aumentar WR/PF
4. **Suspender a SM3 no M5** — similar à SM4, com roadmap para M15

---

*Documento gerado para decisão informada.*
