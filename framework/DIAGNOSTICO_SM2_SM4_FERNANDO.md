# Diagnóstico Profundo: SM2 (Trade da Bunda) e SM4 (Pedala Robinho)

Fernando, investiguei a fundo o código para entender por que dois setups tão comuns no dia a dia não estão gerando trades no nosso backtest de 6 meses (M5).

O problema não está no mercado, mas na forma como os filtros foram codificados. Quando combinamos vários filtros (mesmo que pareçam lógicos isoladamente), o "funil" fica tão estreito que nenhuma operação passa.

Abaixo detalho o diagnóstico exato de cada estratégia e as propostas de solução.

---

## 1. SM2 — Trade da Bunda

### O Funil Atual (Dataset WIN 6 Meses — 13.824 barras)
O motor encontrou **200 armações** (candles de força válidos), mas gerou apenas **5 trades**. Onde as operações estão morrendo?

- **44.5% morrem por Timeout:** O parâmetro `max_candles_bandeira = 4` é muito curto. Quase metade das bandeiras precisa de 5 a 8 barras para romper a trendline.
- **53.5% morrem por Profundidade:** O parâmetro `max_depth_pct = 0.50` (recuo máximo de 50% da perna) veta bandeiras um pouco mais profundas (60-70%), que são comuns no WIN.
- **Muitas ordens STOP expiram:** O parâmetro `bars_valid = 3` faz com que a ordem STOP de rompimento expire antes do mercado pegar tração.

### Teste de Relaxamento (Prova Real)
Quando relaxei os parâmetros para refletir a realidade do M5:
- `max_candles_bandeira` de 4 para **8**
- `max_depth_pct` de 0.50 para **0.75** (75% de recuo permitido)
- `bars_valid` de 3 para **6**
- `min_payoff` de 1.0 para **0.5** (para aceitar trades de momentum curto)

**Resultado:** O número de trades subiu de 5 para **21 trades**, com Win Rate de 52.4%. O setup começou a "respirar".

### Proposta para SM2
Para a calibração, precisamos usar o grid relaxado como base. O Trade da Bunda no M5 precisa de espaço para formar a bandeira (até 8 barras) e aceitar recuos maiores (até 75%).

---

## 2. SM4 — Pedala Robinho

### O Funil Atual (Dataset WIN 6 Meses — 13.824 barras)
A SM4 é o caso mais extremo. Ela gerou **ZERO trades**. O diagnóstico linha a linha mostrou:

**1. A Barra 10Q é rara demais**
O parâmetro `RANGE_MULTIPLIER_10Q = 2.5` exige que a barra isca seja 2.5× maior que a média recente. Em 6 meses, isso ocorreu apenas **96 vezes** (0.69% das barras).

**2. O Descredenciamento falha**
Das 76 vezes que armou (com multiplicador relaxado para 1.5), apenas **6 vezes** houve o descredenciamento (fechar além da abertura da 10Q) dentro do prazo.

**3. O Risco Máximo bloqueia tudo**
Dos 6 descredenciamentos que ocorreram, **4 foram bloqueados porque o stop ficou maior que 300 pts**. Como a barra 10Q é enorme (por definição), colocar o stop no extremo dela sempre gera um risco de 400-600 pts. O filtro de risco máximo (300 pts) veta a operação.

### Teste de Relaxamento (Prova Real)
Relaxei TUDO ao máximo:
- Multiplicador da 10Q caiu para **1.5×**
- Risco máximo subiu para **1000 pts**
- Tempo de descredenciamento subiu para **10 barras**
- Payoff mínimo caiu para **0.3**

**Resultado:** Apenas **8 trades no WIN e 5 no WDO** em 6 meses.

### Proposta para SM4 (Alternativa Radical)
Fernando, os dados provam matematicamente: **O Pedala Robinho é estruturalmente incompatível com o timeframe M5.**
No M5, uma barra de exaustão extrema (10Q) raramente é engolfada nas próximas 3 barras. Quando é engolfada, o stop fica gigantesco (600+ pts).

**Temos duas opções:**
1. Aceitar que no M5 esse setup vai dar 1 trade por mês (usando os parâmetros ultra-relaxados).
2. Desligar a SM4 no M5 e testá-la no M15 ou M30, onde barras de exaustão são mais confiáveis e o engolfo é mais estrutural.

---

## Próximos Passos

1. **SM1 e SM3:** Já temos o diagnóstico claro da Calibração v2 (SM1 precisa de stop curto adaptativo; SM3 precisa de stop largo adaptativo). Estão prontas para a calibração final.
2. **SM2:** Podemos rodar a calibração usando o "grid relaxado" (bandeiras maiores e mais profundas).
3. **SM4:** Preciso da sua decisão se mantemos ela rodando com parâmetros ultra-relaxados ou se a suspendemos no M5.

Como você quer proceder?
