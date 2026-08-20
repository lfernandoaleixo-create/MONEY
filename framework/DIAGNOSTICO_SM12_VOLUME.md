# Diagnóstico de Volume — SM12 Bloco A

## SM12.1 TFO (Trend from the Open)

| Variação | Trades | PF | Observação |
|---|---|---|---|
| Default (body=0.6, rng=0.8, end=10:00) | 13 | 1.14 | Baixo volume |
| **v1 (body=0.5, rng=0.6, end=10:30)** | **21** | **1.62** | **Melhor PF!** |
| v2 (body=0.45, rng=0.5, end=11:00) | 22 | 1.46 | Bom |
| v4 (body=0.5, rng=0.5, end=10:00) | 21 | 1.62 | Igual v1 |
| v6 (body=0.4, rng=0.4, end=11:00) | 25 | 1.32 | Volume ok, PF cai |

**DECISÃO:** Usar v1 como default (21 trades, PF=1.62). Volume é naturalmente baixo porque TFO só opera na abertura — 21 trades em 6 meses (~3.5/mês) é aceitável para essa instância.

## SM12.3 Spike & Channel Padrão

| Variação | Trades | PF | Observação |
|---|---|---|---|
| Default (strict) | 82 | 1.04 | Volume ok, PF baixo |
| v3 (spk=3, body=0.5, dir=0.65, ch=6) | 202 | 1.03 | Alto volume, PF marginal |
| v6 (spk=3, body=0.45, dir=0.7, ch=5) | 206 | 0.98 | Demais trades ruins |
| v0 com veto_three_pushes=False | 82 | 1.04 | Referência |

**DECISÃO:** Usar v0 como default para calibração (82 trades, PF=1.04). O volume é adequado e o PF marginal indica que a calibração pode encontrar edge. Relaxar demais gera trades ruins (PF < 1).

## SM12.6 Retorno à Origem

Já tem volume excelente (138 WIN, 126 WDO) com PF=0.99 nos defaults. Pronto para calibração direta.

## Próximos Passos

1. Atualizar defaults da SM12.1 para v1 (body=0.5, rng=0.6, time_end=10:30, idx=6)
2. Manter SM12.3 com defaults atuais (82 trades é bom)
3. Calibrar as 3 instâncias com grid search
