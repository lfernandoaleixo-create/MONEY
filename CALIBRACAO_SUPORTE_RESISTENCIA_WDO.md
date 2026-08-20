# Calibração — Instância SUPORTE/RESISTÊNCIA WDO
## Autores: Manos e Fernando
## Data: 09/08/2026

---

## RESUMO EXECUTIVO

| Métrica | Valor |
|---------|-------|
| **Nome** | Suporte/Resistência WDO |
| **Ativo** | WDO (Dólar Futuro) |
| **Timeframe entrada** | M1 (1 minuto) |
| **Timeframe gerenciamento** | M2 (2 minutos) |
| **Horário de entrada** | 9:05 às 12:00 |
| **Gerenciamento** | Até 16:00 (trade flui até alvo/stop) |
| **Lotes** | 10 minis fixos |
| **PnL (6 meses)** | R$ 34.750 |
| **Trades/dia** | 4.50 |
| **WR** | 46.6% |
| **PtsW médio** | +7.2 pts (R$ 720) |
| **PtsL médio** | -5.1 pts (R$ 510) |
| **RR** | 1.41 |
| **PF** | 1.23 |
| **Duração média** | 19 minutos |
| **Período calibração** | Jul-Dez/2023 |

---

## LÓGICA OPERACIONAL

### Conceito
Compra no suporte forte / vende na resistência forte, com confirmação de fluxo acumulado. Entrada precisa no M1, gerenciamento paciente no M2 para evitar ser tirado pelo balanço dos HFTs.

### Zone Engine V2 (Identificação de Zonas)
- **Cluster:** 5 pontos (agrupa swings dentro de 5 pts)
- **Mínimo dias:** 3 (zona precisa ter sido tocada em pelo menos 3 dias diferentes)
- **Peso mínimo:** 2.0
- **Lookback:** 20 dias úteis
- **Radar:** ±40 pontos do preço atual
- **Resultado:** ~7 zonas no radar, distância média de 11.5 pts entre elas
- **Fonte de swings:** Barras M1 com volume >= 1.3x mediana
- **Peso:** dias × volume_ratio × recência × (1 + 0.3 × delta_confirma)

### Entrada (avaliada no M1)
- **Proximidade:** Preço dentro de 2.5 pts da zona ("na zona")
- **Fluxo acumulado:** Soma dos deltas das últimas 5 barras M1 >= 1000 (compra) ou <= -1000 (venda)
- **Filtro volume:** Volume da barra <= 2.0x mediana M1
- **Filtro RR:** Distância ao alvo / distância ao stop >= 1.0
- **Cooldown:** 3 barras M1 entre trades
- **Máximo diário:** 10 trades

### Saída (avaliada no M2)
- **Alvo 1:** Próxima zona forte na direção do trade (distância >= 3 pts)
- **Continuação para Alvo 2:** Se fluxo acumulado do trade >= 1000 ao atingir alvo 1
- **Stop técnico:** Zona de entrada rompida com corpo >= 1.5 pts + margem de 3 pts
- **Stop máximo:** 15 pts (proteção catástrofe)
- **Sem fechamento forçado:** Trade flui até resolver (alvo ou stop)
- **Limite absoluto:** 16:00 (se ainda aberto, fecha)

### Regras Importantes
- **Sem breakeven/trailing** — o WDO tem balanço natural dos HFTs
- **Sem saída por delta/fluxo contra** — deixa o trade respirar
- **Stop é técnico** — sai quando a zona rompe de verdade (corpo + margem)
- **Alvo é a próxima zona forte** — não fixo em pontos

---

## PARÂMETROS DEFINITIVOS

```python
CONFIG_SR_WDO = {
    # Zone Engine V2
    'zone_cluster_pts': 5.0,
    'zone_min_days': 3,
    'zone_min_weight': 2.0,
    'zone_lookback_days': 20,
    'zone_radar_range': 40.0,
    'zone_na_zona_pts': 2.5,
    'zone_swing_vol_threshold': 1.3,
    'zone_recency_decay': 0.92,
    
    # Entrada (M1)
    'entry_fluxo_lookback': 5,        # barras M1
    'entry_fluxo_min': 1000,          # delta acumulado mínimo
    'entry_volume_max_rel': 2.0,      # volume <= 2x mediana
    'entry_rr_min': 1.0,              # RR mínimo projetado
    'entry_cooldown_bars': 3,         # barras M1 entre trades
    'entry_max_daily': 10,
    'entry_max_bar_m1': 180,          # até 12:00
    
    # Saída (M2)
    'exit_stop_margin': 3.0,          # pts além da zona
    'exit_stop_body_min': 1.5,        # corpo mínimo para confirmar rompimento
    'exit_stop_max': 15.0,            # stop catástrofe
    'exit_fluxo_continuacao': 1000,   # fluxo para continuar para zona 2
    'exit_max_bar_m1': 420,           # gerenciamento até 16:00
    'exit_alvo_dist_min': 3.0,        # distância mínima do alvo
    
    # Geral
    'lot_size': 10,
    'asset': 'WDO',
}
```

---

## RESULTADOS DETALHADOS (Jul-Dez/2023)

### Por Tipo de Saída
| Saída | % | Pts médio | R$ médio | Duração |
|-------|---|-----------|----------|---------|
| Alvo 1 | 7.2% | +7.2 | +R$ 716 | 17 min |
| Alvo 2 | 23.1% | +10.9 | +R$ 1.091 | 23 min |
| Stop técnico | 69.5% | -3.4 | -R$ 343 | 18 min |
| Stop max | 0.2% | -15.0 | -R$ 1.500 | 7 min |

### Mês a Mês
| Mês | PnL | Trades |
|-----|-----|--------|
| Jul/2023 | -R$ 3.550 | 60 |
| Ago/2023 | +R$ 12.750 | 119 |
| Set/2023 | -R$ 350 | 112 |
| Out/2023 | +R$ 10.050 | 78 |
| Nov/2023 | +R$ 18.900 | 84 |
| Dez/2023 | -R$ 3.050 | 105 |
| **TOTAL** | **+R$ 34.750** | **558** |

### Meses Positivos: 3/6

---

## EVOLUÇÃO DA CALIBRAÇÃO

| Versão | Mudança | PnL | WR | PF |
|--------|---------|-----|-----|-----|
| V1 (M5) | Zona V1 + delta 500 | R$ 25.062 | 57.8% | — |
| V2 (M1) | Zona V1 + fluxo 800 | R$ 26.250 | 42.9% | 1.21 |
| V3 (M1) | Zona V2 (fortes) + fluxo 1000 | R$ 21.650 | 44.1% | 1.15 |
| V4 (M1) | Zona V2 + stop+alvo (sem fluxo saída) | R$ 25.500 | 58.2% | 1.11 |
| V5 (M1) | + Continuação alvo 2 | R$ 26.850 | 46.3% | 1.12 |
| **V6 (Híbrida)** | **Entrada M1 + Gerenciamento M2** | **R$ 27.800** | **46.1%** | **1.19** |
| **V7 (Final)** | **+ Trade flui até 16h** | **R$ 34.750** | **46.6%** | **1.23** |

---

## ARQUIVOS RELACIONADOS

- `/home/ubuntu/projeto_trading/framework/helpers/zone_engine_m1_v2.py` — Zone Engine V2
- `/home/ubuntu/projeto_trading/dados/m1/WDO_2023_M1.parquet` — Dados M1
- `/home/ubuntu/projeto_trading/dados/m2/WDO_2023_M2.parquet` — Dados M2
- `/home/ubuntu/projeto_trading/framework/test_hibrido_m1_m2.py` — Script de simulação

---

## PRÓXIMOS PASSOS

1. **Validar em mais dados** — Processar WDO_2024 e WDO_2025 em M1/M2 e rodar
2. **Integrar no framework** — Criar classe Python e adicionar ao cerebro_factory
3. **Combinar com instâncias existentes** — Rodar junto com SM1_2, SM5_2, SM12_1, SM12_3
4. **Replicar para WIN** — Adaptar a mesma lógica para o índice futuro

---

## NOTAS IMPORTANTES

- **Nunca alterar esta calibração** sem provar que a mudança é melhor via simulação
- **Dados cegos (Jan/2026+)** reservados para teste final — NUNCA tocar
- **10 minis fixos** em todas as simulações
- **Gestão de risco é dinâmica e humana** — não codificar
- **O Cérebro seleciona** — esta instância é uma das ferramentas do Cérebro
