# AUDITORIA DO MANUAL DE IMPLEMENTAÇÃO DE INSTÂNCIAS

## 1. VERIFICAÇÃO DE CONTAGEM E CLASSIFICAÇÃO

### SM1 — A Clássica
CI diz: "INSTÂNCIAS 1.1 e 1.2", "1.3 e 1.4", "1.5 e 1.6", "1.7 e 1.8", "1.9 e 1.10"
= 10 instâncias ✅ (Manual diz 10)

Classificação:
- 1.1-1.4: VERDE ✅ (PRs, regime, candle de força — tudo M5)
- 1.5-1.6: AMARELO ✅ (Maré Macro M1 — precisa EWZ/DXY)
- 1.7-1.8: VERMELHO ✅ (Absorção F1 — precisa book)
- 1.9-1.10: VERDE ✅ (Emendada — lógica M5)

### SM2 — Trade da Bunda
CI diz: "INSTÂNCIAS 2.1 e 2.2", "2.3 e 2.4", "2.5 e 2.6"
= 6 instâncias ✅ (Manual diz 6)

Classificação:
- 2.1-2.4: VERDE ✅
- 2.5-2.6: AMARELO ✅ (Maré Macro M1)

### SM3 — Momentum
CI diz: "INSTÂNCIAS 3.1 e 3.2", "3.3 e 3.4", "INSTÂNCIA 3.5"
= 5 instâncias ✅ (Manual diz 5)

Classificação:
- 3.1-3.2: AMARELO ✅ (Voltadinha — intra-barra)
- 3.3-3.4: VERDE ✅ (Susto — opera no fechamento)
- 3.5: VERDE ✅ (Lotes Clonados)

### SM4 — Pedala Robinho
CI diz: "INSTÂNCIAS 4.1 e 4.2", "4.3 e 4.4"
= 4 instâncias ✅ (Manual diz 4)

Classificação:
- 4.1-4.2: VERDE ✅
- 4.3-4.4: VERMELHO ✅ (Absorção F1)

### SM5 — Segunda Barra
CI diz: "INSTÂNCIAS 5.1 e 5.2", "5.3 e 5.4"
= 4 instâncias ✅ (Manual diz 4)

Classificação:
- 5.1-5.2: AMARELO — PRECISO VERIFICAR
  O CI diz que opera no "último minuto da barra 1" e precisa de M15.
  Mas a lógica principal (segunda barra confirma) funciona em M5.
  Classificação correta: 🟡 AMARELO (proxy no Close + agregação M15) ✅
- 5.3-5.4: AMARELO ✅ (Gap Macro M1 — precisa EWZ/DXY)

### SM6 — Pullback Trend
CI diz: "INSTÂNCIA 6.1", "6.2", "6.3", "6.4", "6.5", "6.6", "6.7"
= 7 instâncias ✅ (Manual diz 7)

Classificação:
- 6.1-6.4: VERDE ✅
- 6.5-6.6: AMARELO ✅ (Macro Hanna)
- 6.7: VERDE ✅ (Wedge Flag H3/L3)

### SM7 — Momentum Breakout
CI diz: "INSTÂNCIA 7.1", "7.2", "7.3", "7.4", "7.5", "7.6"
= 6 instâncias ✅ (Manual diz 6)

Classificação:
- 7.1-7.6: VERDE ✅ (tudo M5)
NOTA: 7.5 e 7.6 são marcadas [WIN] apenas no CI. Não têm versão WDO separada.
⚠️ DISCREPÂNCIA: O Manual lista 7.5 como "Gap Spike Abertura" e 7.6 como "Breakout Pullback" sem especificar ativo. O CI confirma que são WIN-only? Preciso verificar.

### SM8 — Range Fader
CI diz: "INSTÂNCIA 8.1: Failed Breakout Puro [WIN]", "8.1 [WDO]", "8.2: Failed Breakout + Absorção [WIN]", "8.2 [WDO]"
⚠️ PROBLEMA: O CI usa numeração 8.1 WIN, 8.1 WDO, 8.2 WIN, 8.2 WDO
= 4 instâncias (2 pares)

Mas o Manual classifica como:
- 8.1 Fade Range WIN: VERDE
- 8.2 Fade Range WDO: VERDE
- 8.3 Fade + Absorção WIN: VERMELHO
- 8.4 Fade + Absorção WDO: VERMELHO

⚠️ DISCREPÂNCIA DE NUMERAÇÃO: O CI usa 8.1 e 8.2 (cada um com WIN e WDO), mas o Manual renumerou para 8.1-8.4. Preciso decidir qual convenção seguir.

### SM9 — Breakout Mode
CI diz: "INSTÂNCIA 9.1: Bilateral [WIN]", "9.2: Bilateral [WDO]", "9.3: Direcional Macro [WIN]", "9.4: Direcional Macro [WDO]"
= 4 instâncias ✅ (Manual diz 4)

Classificação:
- 9.1-9.2: VERDE ✅
- 9.3-9.4: AMARELO ✅ (Macro)

### SM10 — MTR
CI diz: "INSTÂNCIA 10.1", "10.2", "10.3", "10.4", "10.5", "10.6"
= 6 instâncias ✅ (Manual diz 6)

Classificação:
- 10.1-10.2: VERDE ✅
- 10.3-10.4: AMARELO ✅ (Macro)
- 10.5-10.6: VERMELHO ✅ (Absorção)

### SM11 — Wedge
CI diz: "INSTÂNCIA 11.1", "11.2", "11.3", "11.4", "11.5", "11.6"
= 6 instâncias ✅ (Manual diz 6)

Classificação:
- 11.1-11.6: VERDE ✅ (tudo M5)

### SM12 — Spike & Channel
CI diz: "INSTÂNCIA 12.1", "12.2", "12.3", "12.4", "12.5", "12.6"
= 6 instâncias ✅ (Manual diz 6)

⚠️ DISCREPÂNCIA: O Manual lista 12.4 como "Broad Channel Scale-In" mas o CI diz "Dueling Lines (Wedge Flag)". Preciso corrigir o nome.

Classificação:
- 12.1-12.6: VERDE ✅ (tudo M5)

---

## 2. RESUMO DE DISCREPÂNCIAS ENCONTRADAS

| # | Tipo | Descrição | Gravidade |
|:-:|------|-----------|:---------:|
| 1 | Numeração | SM8: CI usa 8.1/8.2 (WIN+WDO cada), Manual renumerou para 8.1-8.4 | MÉDIA |
| 2 | Nome | SM12.4: Manual diz "Broad Channel Scale-In", CI diz "Dueling Lines (Wedge Flag)" | BAIXA |
| 3 | Ativo | SM7.5/7.6: CI marca [WIN] apenas. Manual não especifica. São WIN-only? | MÉDIA |
| 4 | Contagem Onda 1 | Manual diz 14 no resumo (Cap 3.2) mas lista 15 na tabela | ALTA |

## PENDENTE: Validação dos ranges de parâmetros contra dados reais
