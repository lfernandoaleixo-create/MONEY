"""
Metrics Engine — Cálculo de Métricas e Análise Estatística.
=============================================================
Conforme Blueprint V4, Capítulos 10 e 12.

Responsabilidades:
1. Calcular métricas de performance (Win Rate, Profit Factor, Sharpe, etc.)
2. Calcular drawdown máximo (em R$ e %)
3. Calcular Fração de Kelly
4. Executar Monte Carlo Simulation (bootstrap de trades)
5. Executar Walk-Forward Analysis (in-sample vs out-of-sample)
6. Gerar relatório consolidado por instância e global
"""

import sys
import math
import random
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import date, datetime

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Trade, Asset, ExitReason


# ================================================================
# ESTRUTURAS DE SAÍDA
# ================================================================

@dataclass
class PerformanceMetrics:
    """Métricas de performance consolidadas."""
    # Identificação
    instance_id: str = ""
    asset: str = ""
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    
    # Contadores
    total_trades: int = 0
    total_wins: int = 0
    total_losses: int = 0
    total_breakeven: int = 0
    
    # PnL
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    net_pnl: float = 0.0
    total_commission: float = 0.0
    
    # Métricas Primárias (Blueprint Cap. 12.2)
    win_rate: float = 0.0           # % (Alvo > 50%)
    expectancy: float = 0.0         # R$ por trade (Alvo > 0)
    profit_factor: float = 0.0      # Ratio (Alvo > 1.5)
    max_drawdown_abs: float = 0.0   # R$ (Alvo < 20% do capital)
    max_drawdown_pct: float = 0.0   # % do pico
    sharpe_ratio: float = 0.0       # Ratio (Alvo > 1.0)
    kelly_fraction: float = 0.0     # % (fração ótima de risco)
    
    # Métricas Secundárias
    avg_win: float = 0.0
    avg_loss: float = 0.0
    payoff_ratio: float = 0.0       # avg_win / avg_loss
    max_consecutive_wins: int = 0
    max_consecutive_losses: int = 0
    avg_bars_held: float = 0.0
    avg_mae: float = 0.0            # Maximum Adverse Excursion médio
    avg_mfe: float = 0.0            # Maximum Favorable Excursion médio
    
    # Performance temporal
    best_day: float = 0.0
    worst_day: float = 0.0
    avg_daily_pnl: float = 0.0
    trading_days: int = 0
    
    # Equity
    equity_final: float = 0.0
    equity_peak: float = 0.0


@dataclass
class MonteCarloResult:
    """Resultado da simulação Monte Carlo."""
    n_simulations: int = 0
    drawdown_95: float = 0.0        # Drawdown no percentil 95%
    drawdown_99: float = 0.0        # Drawdown no percentil 99%
    drawdown_median: float = 0.0    # Drawdown mediano
    equity_95_low: float = 0.0      # Equity final no percentil 5% (pior caso)
    equity_95_high: float = 0.0     # Equity final no percentil 95% (melhor caso)
    equity_median: float = 0.0      # Equity final mediana
    ruin_probability: float = 0.0   # P(drawdown > capital_risk)


@dataclass
class WalkForwardResult:
    """Resultado da Walk-Forward Analysis."""
    in_sample_pf: float = 0.0       # Profit Factor in-sample
    out_sample_pf: float = 0.0      # Profit Factor out-of-sample
    degradation_pct: float = 0.0    # % de degradação
    is_valid: bool = False          # True se degradação < 30%
    in_sample_trades: int = 0
    out_sample_trades: int = 0
    in_sample_period: str = ""
    out_sample_period: str = ""


# ================================================================
# METRICS ENGINE
# ================================================================

class MetricsEngine:
    """
    Motor de cálculo de métricas.
    Recebe uma lista de trades e produz métricas consolidadas.
    """

    def __init__(self, capital_inicial: float = 100_000.0):
        """
        Args:
            capital_inicial: Capital de referência para cálculos de % (default R$ 100k).
        """
        self.capital_inicial = capital_inicial

    # ================================================================
    # CÁLCULO PRINCIPAL
    # ================================================================

    def calculate(self, trades: List[Trade], instance_id: str = "GLOBAL",
                  asset: str = "") -> PerformanceMetrics:
        """
        Calcula todas as métricas para uma lista de trades.
        
        Args:
            trades: Lista de Trade objects.
            instance_id: Identificador da instância (ou "GLOBAL").
            asset: Nome do ativo.
        
        Returns:
            PerformanceMetrics com todas as métricas preenchidas.
        """
        metrics = PerformanceMetrics(instance_id=instance_id, asset=asset)
        
        if not trades:
            return metrics
        
        # Ordenar por data de saída
        trades_sorted = sorted(trades, key=lambda t: t.exit_time)
        
        # === Período ===
        metrics.period_start = trades_sorted[0].entry_time.date()
        metrics.period_end = trades_sorted[-1].exit_time.date()
        
        # === Contadores ===
        metrics.total_trades = len(trades_sorted)
        wins = [t for t in trades_sorted if t.net_pnl > 0]
        losses = [t for t in trades_sorted if t.net_pnl < 0]
        breakeven = [t for t in trades_sorted if t.net_pnl == 0]
        
        metrics.total_wins = len(wins)
        metrics.total_losses = len(losses)
        metrics.total_breakeven = len(breakeven)
        
        # === PnL ===
        metrics.gross_profit = sum(t.net_pnl for t in wins)
        metrics.gross_loss = abs(sum(t.net_pnl for t in losses))
        metrics.net_pnl = sum(t.net_pnl for t in trades_sorted)
        metrics.total_commission = sum(t.commission for t in trades_sorted)
        
        # === Win Rate ===
        metrics.win_rate = metrics.total_wins / metrics.total_trades
        
        # === Expectância (R$ por trade) ===
        metrics.expectancy = metrics.net_pnl / metrics.total_trades
        
        # === Profit Factor ===
        if metrics.gross_loss > 0:
            metrics.profit_factor = metrics.gross_profit / metrics.gross_loss
        else:
            metrics.profit_factor = float('inf') if metrics.gross_profit > 0 else 0.0
        
        # === Médias ===
        metrics.avg_win = metrics.gross_profit / len(wins) if wins else 0.0
        metrics.avg_loss = metrics.gross_loss / len(losses) if losses else 0.0
        
        # === Payoff Ratio ===
        if metrics.avg_loss > 0:
            metrics.payoff_ratio = metrics.avg_win / metrics.avg_loss
        else:
            metrics.payoff_ratio = float('inf') if metrics.avg_win > 0 else 0.0
        
        # === Drawdown ===
        equity_curve = self._build_equity_curve(trades_sorted)
        metrics.max_drawdown_abs, metrics.max_drawdown_pct = self._calculate_max_drawdown(equity_curve)
        metrics.equity_final = equity_curve[-1] if equity_curve else 0.0
        metrics.equity_peak = max(equity_curve) if equity_curve else 0.0
        
        # === Sharpe Ratio (diário, anualizado) ===
        metrics.sharpe_ratio = self._calculate_sharpe(trades_sorted)
        
        # === Kelly Fraction ===
        metrics.kelly_fraction = self._calculate_kelly(metrics.win_rate, metrics.payoff_ratio)
        
        # === Consecutivos ===
        metrics.max_consecutive_wins = self._max_consecutive(trades_sorted, win=True)
        metrics.max_consecutive_losses = self._max_consecutive(trades_sorted, win=False)
        
        # === Bars Held ===
        bars_held = [t.bars_held for t in trades_sorted if t.bars_held > 0]
        metrics.avg_bars_held = sum(bars_held) / len(bars_held) if bars_held else 0.0
        
        # === MAE / MFE ===
        maes = [t.max_adverse_excursion for t in trades_sorted if t.max_adverse_excursion > 0]
        mfes = [t.max_favorable_excursion for t in trades_sorted if t.max_favorable_excursion > 0]
        metrics.avg_mae = sum(maes) / len(maes) if maes else 0.0
        metrics.avg_mfe = sum(mfes) / len(mfes) if mfes else 0.0
        
        # === Performance Diária ===
        daily_pnl = self._daily_pnl(trades_sorted)
        if daily_pnl:
            metrics.best_day = max(daily_pnl.values())
            metrics.worst_day = min(daily_pnl.values())
            metrics.avg_daily_pnl = sum(daily_pnl.values()) / len(daily_pnl)
            metrics.trading_days = len(daily_pnl)
        
        return metrics

    # ================================================================
    # MONTE CARLO SIMULATION
    # ================================================================

    def monte_carlo(self, trades: List[Trade], n_simulations: int = 10_000,
                    capital_risk: float = 50_000.0, seed: int = 42) -> MonteCarloResult:
        """
        Executa Monte Carlo Simulation (bootstrap de trades).
        
        Embaralha a ordem dos trades N vezes e calcula a distribuição
        de drawdowns possíveis.
        
        Args:
            trades: Lista de trades originais.
            n_simulations: Número de simulações (default 10.000).
            capital_risk: Capital máximo de risco para calcular P(ruin).
            seed: Seed para reprodutibilidade.
        
        Returns:
            MonteCarloResult com percentis de drawdown e equity.
        """
        result = MonteCarloResult(n_simulations=n_simulations)
        
        if not trades or len(trades) < 5:
            return result
        
        random.seed(seed)
        pnl_list = [t.net_pnl for t in trades]
        
        max_drawdowns = []
        final_equities = []
        ruin_count = 0
        
        for _ in range(n_simulations):
            # Embaralhar a ordem dos trades
            shuffled = pnl_list.copy()
            random.shuffle(shuffled)
            
            # Calcular equity curve e drawdown
            equity = 0.0
            peak = 0.0
            max_dd = 0.0
            
            for pnl in shuffled:
                equity += pnl
                if equity > peak:
                    peak = equity
                dd = peak - equity
                if dd > max_dd:
                    max_dd = dd
            
            max_drawdowns.append(max_dd)
            final_equities.append(equity)
            
            if max_dd > capital_risk:
                ruin_count += 1
        
        # Ordenar para percentis
        max_drawdowns.sort()
        final_equities.sort()
        
        # Percentis de drawdown
        result.drawdown_median = max_drawdowns[n_simulations // 2]
        result.drawdown_95 = max_drawdowns[int(n_simulations * 0.95)]
        result.drawdown_99 = max_drawdowns[int(n_simulations * 0.99)]
        
        # Percentis de equity final
        result.equity_95_low = final_equities[int(n_simulations * 0.05)]
        result.equity_95_high = final_equities[int(n_simulations * 0.95)]
        result.equity_median = final_equities[n_simulations // 2]
        
        # Probabilidade de ruína
        result.ruin_probability = ruin_count / n_simulations
        
        return result

    # ================================================================
    # WALK-FORWARD ANALYSIS
    # ================================================================

    def walk_forward(self, trades: List[Trade],
                     split_date: date = date(2025, 1, 1)) -> WalkForwardResult:
        """
        Executa Walk-Forward Analysis dividindo os trades em in-sample e out-of-sample.
        
        Conforme Blueprint V4, Cap. 10.3:
        - In-Sample: Jul/2023 — Dez/2024 (calibração)
        - Out-of-Sample: Jan/2025 — Jul/2026 (validação cega)
        - Critério: PF out-of-sample >= 70% do PF in-sample
        
        Args:
            trades: Lista completa de trades.
            split_date: Data de corte (default: 2025-01-01).
        
        Returns:
            WalkForwardResult com métricas comparativas.
        """
        result = WalkForwardResult()
        
        if not trades:
            return result
        
        # Dividir trades
        in_sample = [t for t in trades if t.exit_time.date() < split_date]
        out_sample = [t for t in trades if t.exit_time.date() >= split_date]
        
        result.in_sample_trades = len(in_sample)
        result.out_sample_trades = len(out_sample)
        
        if not in_sample or not out_sample:
            return result
        
        # Calcular PF de cada período
        is_wins = sum(t.net_pnl for t in in_sample if t.net_pnl > 0)
        is_losses = abs(sum(t.net_pnl for t in in_sample if t.net_pnl < 0))
        result.in_sample_pf = is_wins / is_losses if is_losses > 0 else float('inf')
        
        os_wins = sum(t.net_pnl for t in out_sample if t.net_pnl > 0)
        os_losses = abs(sum(t.net_pnl for t in out_sample if t.net_pnl < 0))
        result.out_sample_pf = os_wins / os_losses if os_losses > 0 else float('inf')
        
        # Calcular degradação
        if result.in_sample_pf > 0 and result.in_sample_pf != float('inf'):
            result.degradation_pct = (1 - result.out_sample_pf / result.in_sample_pf) * 100
        else:
            result.degradation_pct = 0.0
        
        # Critério de aprovação: degradação < 30%
        result.is_valid = result.degradation_pct < 30.0
        
        # Períodos
        if in_sample:
            result.in_sample_period = (
                f"{in_sample[0].entry_time.date()} → {in_sample[-1].exit_time.date()}"
            )
        if out_sample:
            result.out_sample_period = (
                f"{out_sample[0].entry_time.date()} → {out_sample[-1].exit_time.date()}"
            )
        
        return result

    # ================================================================
    # MÉTODOS AUXILIARES
    # ================================================================

    def _build_equity_curve(self, trades: List[Trade]) -> List[float]:
        """Constrói a curva de equity a partir dos trades."""
        curve = [0.0]
        for trade in trades:
            curve.append(curve[-1] + trade.net_pnl)
        return curve

    def _calculate_max_drawdown(self, equity_curve: List[float]) -> Tuple[float, float]:
        """
        Calcula o Maximum Drawdown absoluto (R$) e percentual (%).
        
        Returns:
            (max_dd_abs, max_dd_pct)
        """
        if not equity_curve:
            return 0.0, 0.0
        
        peak = equity_curve[0]
        max_dd_abs = 0.0
        max_dd_pct = 0.0
        
        for equity in equity_curve:
            if equity > peak:
                peak = equity
            
            dd_abs = peak - equity
            if dd_abs > max_dd_abs:
                max_dd_abs = dd_abs
            
            # Percentual relativo ao capital + pico
            capital_at_peak = self.capital_inicial + peak
            if capital_at_peak > 0:
                dd_pct = dd_abs / capital_at_peak
                if dd_pct > max_dd_pct:
                    max_dd_pct = dd_pct
        
        return max_dd_abs, max_dd_pct * 100  # Retorna em %

    def _calculate_sharpe(self, trades: List[Trade]) -> float:
        """
        Calcula o Sharpe Ratio anualizado.
        
        Fórmula: Sharpe = (média_retorno_diário / std_retorno_diário) × sqrt(252)
        
        Usa retornos diários (soma dos PnL do dia / capital).
        """
        daily_pnl = self._daily_pnl(trades)
        
        if not daily_pnl or len(daily_pnl) < 2:
            return 0.0
        
        # Converter para retornos percentuais
        returns = [pnl / self.capital_inicial for pnl in daily_pnl.values()]
        
        mean_return = sum(returns) / len(returns)
        
        # Desvio padrão
        variance = sum((r - mean_return) ** 2 for r in returns) / (len(returns) - 1)
        std_return = math.sqrt(variance)
        
        if std_return == 0:
            return 0.0
        
        # Anualizar (252 dias úteis)
        sharpe = (mean_return / std_return) * math.sqrt(252)
        
        return sharpe

    def _calculate_kelly(self, win_rate: float, payoff_ratio: float) -> float:
        """
        Calcula a Fração de Kelly.
        
        Fórmula: Kelly% = W - (1 - W) / R
        Onde:
            W = win rate (0 a 1)
            R = payoff ratio (avg_win / avg_loss)
        
        Retorna o % ótimo do capital a arriscar por trade.
        Se negativo, a estratégia não é lucrativa.
        """
        if payoff_ratio <= 0 or payoff_ratio == float('inf'):
            return 0.0
        
        kelly = win_rate - (1 - win_rate) / payoff_ratio
        
        # Limitar entre 0 e 0.25 (nunca arriscar mais que 25%)
        return max(0.0, min(kelly, 0.25))

    def _max_consecutive(self, trades: List[Trade], win: bool = True) -> int:
        """Calcula a maior sequência consecutiva de wins ou losses."""
        max_seq = 0
        current_seq = 0
        
        for trade in trades:
            is_win = trade.net_pnl > 0
            if (win and is_win) or (not win and not is_win):
                current_seq += 1
                max_seq = max(max_seq, current_seq)
            else:
                current_seq = 0
        
        return max_seq

    def _daily_pnl(self, trades: List[Trade]) -> Dict[date, float]:
        """Agrupa PnL por dia de saída."""
        daily = {}
        for trade in trades:
            day = trade.exit_time.date()
            daily[day] = daily.get(day, 0.0) + trade.net_pnl
        return daily

    # ================================================================
    # FORMATAÇÃO DE RELATÓRIO
    # ================================================================

    def format_report(self, metrics: PerformanceMetrics,
                      mc: Optional[MonteCarloResult] = None,
                      wf: Optional[WalkForwardResult] = None) -> str:
        """
        Gera um relatório em formato Markdown.
        
        Args:
            metrics: Métricas calculadas.
            mc: Resultado Monte Carlo (opcional).
            wf: Resultado Walk-Forward (opcional).
        
        Returns:
            String Markdown formatada.
        """
        lines = []
        lines.append(f"# Relatório de Backtest — {metrics.instance_id}")
        lines.append(f"**Ativo:** {metrics.asset}")
        lines.append(f"**Período:** {metrics.period_start} → {metrics.period_end}")
        lines.append(f"**Gerado por:** Manus e Fernando")
        lines.append("")
        
        # Métricas Primárias
        lines.append("## Métricas Primárias")
        lines.append("")
        lines.append("| Métrica | Valor | Alvo |")
        lines.append("|---------|------:|:----:|")
        lines.append(f"| Win Rate | {metrics.win_rate*100:.1f}% | > 50% |")
        lines.append(f"| Expectância | R$ {metrics.expectancy:,.2f} | > 0 |")
        lines.append(f"| Profit Factor | {metrics.profit_factor:.2f} | > 1.5 |")
        lines.append(f"| Max Drawdown | R$ {metrics.max_drawdown_abs:,.2f} ({metrics.max_drawdown_pct:.1f}%) | < 20% |")
        lines.append(f"| Sharpe Ratio | {metrics.sharpe_ratio:.2f} | > 1.0 |")
        lines.append(f"| Kelly Fraction | {metrics.kelly_fraction*100:.1f}% | — |")
        lines.append("")
        
        # Contadores
        lines.append("## Estatísticas")
        lines.append("")
        lines.append("| Métrica | Valor |")
        lines.append("|---------|------:|")
        lines.append(f"| Total de Trades | {metrics.total_trades} |")
        lines.append(f"| Wins | {metrics.total_wins} |")
        lines.append(f"| Losses | {metrics.total_losses} |")
        lines.append(f"| Breakeven | {metrics.total_breakeven} |")
        lines.append(f"| Avg Win | R$ {metrics.avg_win:,.2f} |")
        lines.append(f"| Avg Loss | R$ {metrics.avg_loss:,.2f} |")
        lines.append(f"| Payoff Ratio | {metrics.payoff_ratio:.2f} |")
        lines.append(f"| Max Consec. Wins | {metrics.max_consecutive_wins} |")
        lines.append(f"| Max Consec. Losses | {metrics.max_consecutive_losses} |")
        lines.append(f"| Avg Bars Held | {metrics.avg_bars_held:.1f} |")
        lines.append(f"| Avg MAE | R$ {metrics.avg_mae:,.2f} |")
        lines.append(f"| Avg MFE | R$ {metrics.avg_mfe:,.2f} |")
        lines.append("")
        
        # PnL
        lines.append("## Resultado Financeiro")
        lines.append("")
        lines.append("| Item | Valor |")
        lines.append("|------|------:|")
        lines.append(f"| Lucro Bruto | R$ {metrics.gross_profit:,.2f} |")
        lines.append(f"| Perda Bruta | R$ {metrics.gross_loss:,.2f} |")
        lines.append(f"| PnL Líquido | R$ {metrics.net_pnl:,.2f} |")
        lines.append(f"| Comissões Totais | R$ {metrics.total_commission:,.2f} |")
        lines.append(f"| Equity Final | R$ {metrics.equity_final:,.2f} |")
        lines.append(f"| Equity Pico | R$ {metrics.equity_peak:,.2f} |")
        lines.append("")
        
        # Performance Diária
        lines.append("## Performance Diária")
        lines.append("")
        lines.append(f"- **Melhor dia:** R$ {metrics.best_day:,.2f}")
        lines.append(f"- **Pior dia:** R$ {metrics.worst_day:,.2f}")
        lines.append(f"- **Média diária:** R$ {metrics.avg_daily_pnl:,.2f}")
        lines.append(f"- **Dias operados:** {metrics.trading_days}")
        lines.append("")
        
        # Monte Carlo
        if mc and mc.n_simulations > 0:
            lines.append("## Monte Carlo Simulation")
            lines.append(f"*{mc.n_simulations:,} simulações (bootstrap)*")
            lines.append("")
            lines.append("| Percentil | Max Drawdown |")
            lines.append("|:---------:|-------------:|")
            lines.append(f"| 50% (mediana) | R$ {mc.drawdown_median:,.2f} |")
            lines.append(f"| 95% | R$ {mc.drawdown_95:,.2f} |")
            lines.append(f"| 99% | R$ {mc.drawdown_99:,.2f} |")
            lines.append("")
            lines.append(f"- **Equity final (5%-95%):** R$ {mc.equity_95_low:,.2f} → R$ {mc.equity_95_high:,.2f}")
            lines.append(f"- **Equity final (mediana):** R$ {mc.equity_median:,.2f}")
            lines.append(f"- **Probabilidade de Ruína:** {mc.ruin_probability*100:.2f}%")
            lines.append("")
        
        # Walk-Forward
        if wf and wf.in_sample_trades > 0:
            lines.append("## Walk-Forward Analysis")
            lines.append("")
            lines.append("| Período | Trades | Profit Factor |")
            lines.append("|---------|:------:|--------------:|")
            lines.append(f"| In-Sample ({wf.in_sample_period}) | {wf.in_sample_trades} | {wf.in_sample_pf:.2f} |")
            lines.append(f"| Out-of-Sample ({wf.out_sample_period}) | {wf.out_sample_trades} | {wf.out_sample_pf:.2f} |")
            lines.append("")
            lines.append(f"- **Degradação:** {wf.degradation_pct:.1f}%")
            status = "✅ APROVADA" if wf.is_valid else "❌ REPROVADA (overfitting)"
            lines.append(f"- **Status:** {status}")
            lines.append("")
        
        lines.append("---")
        lines.append("*Relatório gerado automaticamente pelo Framework de Backtest — Projeto MONEY.*")
        
        return "\n".join(lines)
