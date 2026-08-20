"""
Report Generator — Exportação de Resultados e Gráficos.
=========================================================
Conforme Blueprint V4, Capítulo 12.

Responsabilidades:
1. Exportar trades para CSV (trades_log.csv) — importável no Excel/Power BI.
2. Exportar relatório consolidado em JSON e Markdown.
3. Gerar gráficos de equity curve (PNG) com matplotlib.
4. Gerar gráfico de drawdown (PNG).
5. Gerar distribuição de PnL por trade (histograma).
6. Gerar heatmap de PnL por dia da semana e hora.
"""

import sys
import csv
import json
import os
from typing import List, Dict, Optional
from datetime import date, datetime
from pathlib import Path
from dataclasses import asdict

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Trade, Asset
from engines.metrics_engine import (
    MetricsEngine, PerformanceMetrics, MonteCarloResult, WalkForwardResult
)

# Matplotlib com backend não-interativo
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter


class ReportGenerator:
    """
    Gera relatórios e gráficos a partir dos resultados do backtest.
    """

    def __init__(self, output_dir: str, instance_id: str = "GLOBAL"):
        """
        Args:
            output_dir: Diretório onde os arquivos serão salvos.
            instance_id: Identificador da instância para nomear os arquivos.
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.instance_id = instance_id
        
        # Estilo dos gráficos
        plt.style.use('seaborn-v0_8-darkgrid')

    # ================================================================
    # EXPORTAÇÃO CSV
    # ================================================================

    def export_trades_csv(self, trades: List[Trade]) -> str:
        """
        Exporta todos os trades para CSV.
        
        Colunas: TradeID, InstanceID, Asset, Direction, EntryTime, EntryPrice,
                 ExitTime, ExitPrice, Qty, GrossPnL, NetPnL, ExitReason,
                 MaxFavorableExcursion, MaxAdverseExcursion, BarsHeld, Commission
        
        Returns:
            Caminho do arquivo CSV gerado.
        """
        filepath = self.output_dir / f"trades_log_{self.instance_id}.csv"
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow([
                'TradeID', 'InstanceID', 'Asset', 'Direction',
                'EntryTime', 'EntryPrice', 'ExitTime', 'ExitPrice',
                'Qty', 'GrossPnL', 'NetPnL', 'ExitReason',
                'MaxFavorableExcursion', 'MaxAdverseExcursion',
                'BarsHeld', 'Commission'
            ])
            
            # Rows
            for i, trade in enumerate(trades, 1):
                direction_str = "LONG" if trade.direction == 1 else "SHORT"
                writer.writerow([
                    i,
                    trade.instance_id,
                    trade.asset.value if hasattr(trade.asset, 'value') else str(trade.asset),
                    direction_str,
                    trade.entry_time.strftime('%Y-%m-%d %H:%M'),
                    f"{trade.entry_price:.2f}",
                    trade.exit_time.strftime('%Y-%m-%d %H:%M'),
                    f"{trade.exit_price:.2f}",
                    trade.qty,
                    f"{trade.gross_pnl:.2f}",
                    f"{trade.net_pnl:.2f}",
                    trade.exit_reason.value if hasattr(trade.exit_reason, 'value') else str(trade.exit_reason),
                    f"{trade.max_favorable_excursion:.2f}",
                    f"{trade.max_adverse_excursion:.2f}",
                    trade.bars_held,
                    f"{trade.commission:.2f}",
                ])
        
        return str(filepath)

    # ================================================================
    # EXPORTAÇÃO JSON
    # ================================================================

    def export_metrics_json(self, metrics: PerformanceMetrics,
                            mc: Optional[MonteCarloResult] = None,
                            wf: Optional[WalkForwardResult] = None) -> str:
        """
        Exporta métricas consolidadas em JSON.
        
        Returns:
            Caminho do arquivo JSON gerado.
        """
        filepath = self.output_dir / f"metrics_{self.instance_id}.json"
        
        data = {
            'instance_id': metrics.instance_id,
            'asset': metrics.asset,
            'period_start': str(metrics.period_start),
            'period_end': str(metrics.period_end),
            'metrics': {
                'total_trades': metrics.total_trades,
                'total_wins': metrics.total_wins,
                'total_losses': metrics.total_losses,
                'win_rate': round(metrics.win_rate, 4),
                'expectancy': round(metrics.expectancy, 2),
                'profit_factor': round(metrics.profit_factor, 4),
                'max_drawdown_abs': round(metrics.max_drawdown_abs, 2),
                'max_drawdown_pct': round(metrics.max_drawdown_pct, 2),
                'sharpe_ratio': round(metrics.sharpe_ratio, 4),
                'kelly_fraction': round(metrics.kelly_fraction, 4),
                'payoff_ratio': round(metrics.payoff_ratio, 4),
                'avg_win': round(metrics.avg_win, 2),
                'avg_loss': round(metrics.avg_loss, 2),
                'net_pnl': round(metrics.net_pnl, 2),
                'equity_final': round(metrics.equity_final, 2),
                'equity_peak': round(metrics.equity_peak, 2),
                'max_consecutive_wins': metrics.max_consecutive_wins,
                'max_consecutive_losses': metrics.max_consecutive_losses,
                'avg_bars_held': round(metrics.avg_bars_held, 1),
                'trading_days': metrics.trading_days,
            }
        }
        
        if mc:
            data['monte_carlo'] = {
                'n_simulations': mc.n_simulations,
                'drawdown_95': round(mc.drawdown_95, 2),
                'drawdown_99': round(mc.drawdown_99, 2),
                'drawdown_median': round(mc.drawdown_median, 2),
                'equity_95_low': round(mc.equity_95_low, 2),
                'equity_95_high': round(mc.equity_95_high, 2),
                'ruin_probability': round(mc.ruin_probability, 4),
            }
        
        if wf:
            data['walk_forward'] = {
                'in_sample_pf': round(wf.in_sample_pf, 4),
                'out_sample_pf': round(wf.out_sample_pf, 4),
                'degradation_pct': round(wf.degradation_pct, 2),
                'is_valid': wf.is_valid,
                'in_sample_trades': wf.in_sample_trades,
                'out_sample_trades': wf.out_sample_trades,
            }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        return str(filepath)

    # ================================================================
    # EXPORTAÇÃO MARKDOWN
    # ================================================================

    def export_report_markdown(self, report_text: str) -> str:
        """
        Salva o relatório Markdown em arquivo.
        
        Returns:
            Caminho do arquivo MD gerado.
        """
        filepath = self.output_dir / f"report_{self.instance_id}.md"
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report_text)
        
        return str(filepath)

    # ================================================================
    # GRÁFICOS
    # ================================================================

    def plot_equity_curve(self, trades: List[Trade], title: str = None) -> str:
        """
        Gera gráfico da curva de equity.
        
        Returns:
            Caminho do arquivo PNG gerado.
        """
        filepath = self.output_dir / f"equity_curve_{self.instance_id}.png"
        
        if not trades:
            return str(filepath)
        
        # Construir equity curve com timestamps
        trades_sorted = sorted(trades, key=lambda t: t.exit_time)
        dates = [trades_sorted[0].entry_time]
        equity = [0.0]
        
        for trade in trades_sorted:
            equity.append(equity[-1] + trade.net_pnl)
            dates.append(trade.exit_time)
        
        # Calcular drawdown
        peak = 0.0
        drawdown = []
        for eq in equity:
            if eq > peak:
                peak = eq
            drawdown.append(eq - peak)
        
        # Criar figura com 2 subplots
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), height_ratios=[3, 1],
                                        sharex=True)
        
        # Equity Curve
        ax1.plot(dates, equity, color='#2196F3', linewidth=1.5, label='Equity')
        ax1.fill_between(dates, 0, equity, alpha=0.1, color='#2196F3')
        ax1.axhline(y=0, color='gray', linestyle='--', linewidth=0.5)
        
        # Marcar pico
        peak_idx = equity.index(max(equity))
        ax1.scatter([dates[peak_idx]], [equity[peak_idx]], color='green', s=80,
                    zorder=5, label=f'Pico: R$ {max(equity):,.0f}')
        
        ax1.set_title(title or f"Curva de Equity — {self.instance_id}", fontsize=14, fontweight='bold')
        ax1.set_ylabel("PnL Acumulado (R$)", fontsize=11)
        ax1.yaxis.set_major_formatter(FuncFormatter(lambda x, p: f'R$ {x:,.0f}'))
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)
        
        # Drawdown
        ax2.fill_between(dates, 0, drawdown, color='#F44336', alpha=0.4)
        ax2.plot(dates, drawdown, color='#F44336', linewidth=1.0)
        ax2.set_ylabel("Drawdown (R$)", fontsize=11)
        ax2.set_xlabel("Data", fontsize=11)
        ax2.yaxis.set_major_formatter(FuncFormatter(lambda x, p: f'R$ {x:,.0f}'))
        ax2.grid(True, alpha=0.3)
        
        # Formatação de datas
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%b/%Y'))
        ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()
        
        return str(filepath)

    def plot_pnl_distribution(self, trades: List[Trade]) -> str:
        """
        Gera histograma de distribuição de PnL por trade.
        
        Returns:
            Caminho do arquivo PNG gerado.
        """
        filepath = self.output_dir / f"pnl_distribution_{self.instance_id}.png"
        
        if not trades:
            return str(filepath)
        
        pnl_values = [t.net_pnl for t in trades]
        
        fig, ax = plt.subplots(figsize=(12, 6))
        
        # Histograma com cores diferentes para ganhos e perdas
        wins = [p for p in pnl_values if p > 0]
        losses = [p for p in pnl_values if p <= 0]
        
        bins = 50
        ax.hist(wins, bins=bins, color='#4CAF50', alpha=0.7, label=f'Wins ({len(wins)})')
        ax.hist(losses, bins=bins, color='#F44336', alpha=0.7, label=f'Losses ({len(losses)})')
        
        # Linha vertical na média
        avg_pnl = sum(pnl_values) / len(pnl_values)
        ax.axvline(x=avg_pnl, color='blue', linestyle='--', linewidth=2,
                   label=f'Média: R$ {avg_pnl:,.0f}')
        ax.axvline(x=0, color='black', linestyle='-', linewidth=1)
        
        ax.set_title(f"Distribuição de PnL por Trade — {self.instance_id}", fontsize=14, fontweight='bold')
        ax.set_xlabel("PnL (R$)", fontsize=11)
        ax.set_ylabel("Frequência", fontsize=11)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: f'R$ {x:,.0f}'))
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()
        
        return str(filepath)

    def plot_monthly_returns(self, trades: List[Trade]) -> str:
        """
        Gera gráfico de barras com retornos mensais.
        
        Returns:
            Caminho do arquivo PNG gerado.
        """
        filepath = self.output_dir / f"monthly_returns_{self.instance_id}.png"
        
        if not trades:
            return str(filepath)
        
        # Agrupar por mês
        monthly = {}
        for trade in trades:
            key = trade.exit_time.strftime('%Y-%m')
            monthly[key] = monthly.get(key, 0.0) + trade.net_pnl
        
        months = sorted(monthly.keys())
        values = [monthly[m] for m in months]
        colors = ['#4CAF50' if v >= 0 else '#F44336' for v in values]
        
        fig, ax = plt.subplots(figsize=(14, 6))
        
        bars = ax.bar(range(len(months)), values, color=colors, alpha=0.8, edgecolor='white')
        
        ax.set_title(f"Retorno Mensal — {self.instance_id}", fontsize=14, fontweight='bold')
        ax.set_xlabel("Mês", fontsize=11)
        ax.set_ylabel("PnL (R$)", fontsize=11)
        ax.set_xticks(range(len(months)))
        ax.set_xticklabels(months, rotation=45, ha='right', fontsize=9)
        ax.axhline(y=0, color='black', linewidth=0.5)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, p: f'R$ {x:,.0f}'))
        ax.grid(True, alpha=0.3, axis='y')
        
        # Anotar valores
        for bar, val in zip(bars, values):
            if abs(val) > 0:
                ax.annotate(f'R$ {val:,.0f}',
                           xy=(bar.get_x() + bar.get_width() / 2, val),
                           xytext=(0, 5 if val >= 0 else -15),
                           textcoords='offset points',
                           ha='center', fontsize=7, color='black')
        
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()
        
        return str(filepath)

    # ================================================================
    # GERAÇÃO COMPLETA
    # ================================================================

    def generate_full_report(self, trades: List[Trade],
                             capital_inicial: float = 100_000.0) -> Dict[str, str]:
        """
        Gera o relatório completo: métricas, Monte Carlo, Walk-Forward,
        CSV, JSON, Markdown, e todos os gráficos.
        
        Args:
            trades: Lista de trades do backtest.
            capital_inicial: Capital de referência.
        
        Returns:
            Dicionário com caminhos de todos os arquivos gerados.
        """
        engine = MetricsEngine(capital_inicial=capital_inicial)
        
        # Calcular métricas
        metrics = engine.calculate(trades, instance_id=self.instance_id)
        
        # Monte Carlo
        mc = engine.monte_carlo(trades)
        
        # Walk-Forward
        wf = engine.walk_forward(trades)
        
        # Gerar relatório Markdown
        report_text = engine.format_report(metrics, mc, wf)
        
        # Exportar tudo
        files = {}
        files['csv'] = self.export_trades_csv(trades)
        files['json'] = self.export_metrics_json(metrics, mc, wf)
        files['markdown'] = self.export_report_markdown(report_text)
        files['equity_curve'] = self.plot_equity_curve(trades)
        files['pnl_distribution'] = self.plot_pnl_distribution(trades)
        files['monthly_returns'] = self.plot_monthly_returns(trades)
        
        return files
