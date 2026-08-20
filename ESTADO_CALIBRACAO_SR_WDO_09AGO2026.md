# Estado da Calibração — Instância S/R WDO (09/Ago/2026)

## Config Vencedora: "Força 300 + ZonaFraca 2.5"

### Parâmetros:
- margem_rompimento: 3.0 pts (stop técnico = zona + 3 pts)
- corpo_min_rompimento: 1.5 pts (barra de rompimento precisa ter corpo >= 1.5)
- delta_min_confirmacao: 500 (delta mínimo para confirmar entrada)
- delta_saida_contra: 1500 (delta contra para sair)
- delta_forca_continuar: 300 (delta mínimo para pular zona 1 e ir para zona 2)
- zona_fraca_threshold: 2.5 (peso máximo da zona para ser considerada "fraca" e pulável)
- zona_peso_min: 1.5 (peso mínimo da zona para entrar)
- volume_max_rel: 1.5 (volume máximo relativo à mediana)
- alvo_default_pts: 8.0 (alvo se não houver zona acima/abaixo)
- stop_max_pts: 15.0 (stop de catástrofe)
- max_trades_dia: 8
- cooldown_barras: 2
- lot_size: 10 minis
- rr_minimo: 1.0 (só entra se alvo/stop >= 1.0)
- Horário: 9:05 às 12:00 (barras 2 a 37)

### Resultado Calibração (Jan-Jun/2025):
- 128 trades | 1.05/dia
- PnL: R$ 25.062
- WR: 57.8%
- RR: 1.68 (avg_win R$ 598, avg_loss R$ 356)
- Pts Win: 6.0 | Pts Loss: 3.6
- Meses positivos: 4/6

### Mês a Mês (Calibração):
- Jan/2025: +R$ 10.056 (22 trades, R$ 457/trade)
- Fev/2025: +R$ 9.731 (18 trades, R$ 541/trade)
- Mar/2025: +R$ 3.263 (25 trades, R$ 131/trade)
- Abr/2025: -R$ 957 (13 trades, -R$ 74/trade)
- Mai/2025: +R$ 5.005 (22 trades, R$ 228/trade)
- Jun/2025: -R$ 2.035 (28 trades, -R$ 73/trade)

### Razões de Saída:
- Alvo zona 1: 43 trades (33.6%)
- Alvo zona 2: 9 trades (7.0%)
- Fluxo contra: 43 trades (33.6%)
- Stop técnico: 26 trades (20.3%)
- Time stop: 7 trades (5.5%)

### Lógica de Gestão:
1. ENTRADA: Preço na zona (±3 pts) + delta confirma (>=500) + RR projetado >= 1.0
2. STOP: Técnico — zona rompe (fecha além com corpo >= 1.5 pts)
3. ALVO: Próxima zona. Se fluxo forte (delta >= 300) E zona 1 é fraca (peso < 2.5), pula para zona 2
4. SAÍDA FLUXO: Delta contra >= 1500
5. STOP MAX: 15 pts (catástrofe)

### Próximos Passos:
- Validar nos outros 12 meses (Jul-Dez/2025 + Jul/2023-Dez/2024)
- Aumentar frequência (1.05/dia é baixo, meta é 3-5/dia)
- Implementar como classe real no framework (DualAssetRunner)
- Depois: replicar a mesma lógica para o WIN

### Evolução do PnL ao longo da calibração:
- V1 (stop fixo 4 pts, alvo 6 pts): -R$ 15.950
- V2 (confirmação + rejeição): -R$ 5.100
- V3 (stop técnico + alvo zona): +R$ 4.523
- V3 + até 12:00: +R$ 9.761
- V3 + Zona 1.5: +R$ 14.653
- V3 + Zona 1.5 + RR >= 1.0: +R$ 13.955
- V3 + Margem 3: +R$ 21.749
- V3 + Margem 3 + Fluxo 1500: +R$ 21.919
- V3 + Regra de Força: +R$ 25.062 ← MELHOR ATUAL
