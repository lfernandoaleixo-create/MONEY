# Zonas de Briga WDO — Achados do Estudo de Fluxo

**Data:** 08/08/2026
**Autores:** Manos e Fernando

---

## Dados Gerais do WDO (M5)

- Volume médio por barra: 26.134 contratos
- Delta médio: -57 (praticamente neutro)
- Desvio padrão do delta: 4.821
- Max single trade médio: 539 (institucional)
- Max single trade P99: 6.300 (big player)

---

## ACHADOS CRÍTICOS — O que diferencia "segurou" de "rompeu"

### SUPORTE (8.027 eventos analisados)
- **60.5% das vezes o suporte SEGURA** (taxa base)

**Os 3 fatores discriminantes:**

1. **VOLUME:** Quando o volume é BAIXO na barra que toca o suporte, ele segura **69.6%** das vezes. Quando o volume é ALTO, segura apenas **51.4%**.
   - **Interpretação:** Volume alto no suporte = vendedor agredindo com força = rompimento provável. Volume baixo = mercado testando sem convicção = vai segurar.

2. **DELTA:** Quando o delta é POSITIVO (comprador agredindo) no suporte, segura **67.2%**. Quando é NEGATIVO (vendedor agredindo), segura apenas **53.6%**.
   - **Interpretação:** Se no suporte o comprador está agredindo (delta +), alguém está defendendo = segura. Se o vendedor está agredindo (delta -), está empurrando para baixo = risco de romper.

3. **RANGE DA BARRA:** Barras que seguram têm range de 4.5 pts. Barras que rompem têm range de 6.0 pts.
   - **Interpretação:** Barra grande no suporte = movimento forte = rompimento. Barra pequena = hesitação = segura.

### RESISTÊNCIA (10.720 eventos analisados)
- **55.9% das vezes a resistência SEGURA** (taxa base)

**Os 3 fatores discriminantes (espelho do suporte):**

1. **VOLUME:** Volume BAIXO = segura **65.8%**. Volume ALTO = segura apenas **46.0%**.
2. **DELTA:** Delta NEGATIVO (vendedor agredindo) = segura **62.6%**. Delta POSITIVO (comprador agredindo) = segura apenas **49.2%**.
3. **RANGE:** Barra pequena (4.8 pts) = segura. Barra grande (6.2 pts) = rompe.

### FORÇA DA ZONA (toques)
- **Resistência com 5 toques:** Segura **70.5%** das vezes (muito forte!)
- **Suporte com 3 toques:** Segura **62.8%**
- **Zonas com 6+ toques:** ROMPEM (provavelmente porque o mercado "cansou" de testar)

---

## REGRAS PARA O CÉREBRO (derivadas dos dados)

### Operar REVERSÃO no suporte quando:
- Volume da barra <= mediana (19.878)
- Delta >= 0 (comprador presente)
- Range da barra < 5 pts
- Zona com 2-5 toques
- **Probabilidade de acerto: ~70%**

### Operar REVERSÃO na resistência quando:
- Volume da barra <= mediana
- Delta <= 0 (vendedor presente)
- Range da barra < 5 pts
- Zona com 3-5 toques
- **Probabilidade de acerto: ~66%**

### Operar ROMPIMENTO quando:
- Volume da barra > P75 (53.297)
- Delta forte na direção do rompimento
- Range da barra > 6 pts (barra de corpo grande)
- **Probabilidade de acerto: ~55%** (menor, mas com RR maior)
