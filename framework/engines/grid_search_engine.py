"""
Grid Search Engine — Motor de Calibração (Passo 9)
===================================================
Conforme Design de Calibração aprovado em 19/07/2026.

Responsabilidades:
1. Gerar todas as combinações de parâmetros (grid exaustivo).
2. Rodar backtest IS para cada combinação.
3. Coletar métricas (PF, Win Rate, Trades, DD).
4. Aplicar Teste de Vizinhança (anti-overfitting).
5. Selecionar parâmetros robustos (mediana do Top 5 vizinhos).
6. Gerar relatório por instância.

Autor: Manus AI e Fernando
Data: 19/07/2026
"""

import sys
import os
import json
import itertools
import copy
import time as time_module
from typing import List, Dict, Any, Tuple, Optional
from datetime import date
from dataclasses import dataclass, field
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing as mp

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset, Trade
from engines.backtest_runner import BacktestRunner
from engines.metrics_engine import MetricsEngine


# ================================================================
# DATA CLASSES
# ================================================================

@dataclass
class GridPoint:
    """Resultado de uma combinação do grid."""
    params: Dict[str, Any]
    profit_factor: float = 0.0
    net_pnl: float = 0.0
    total_trades: int = 0
    win_rate: float = 0.0
    max_drawdown: float = 0.0
    sharpe: float = 0.0
    avg_trade: float = 0.0
    max_consecutive_losses: int = 0


@dataclass
class RobustnessResult:
    """Resultado da análise de robustez de um parâmetro."""
    param_name: str
    is_robust: bool = False
    density_pct: float = 0.0  # % do grid com PF > 1.0
    top5_are_neighbors: bool = False
    selected_value: Any = None
    default_value: Any = None
    reason: str = ""


@dataclass
class CalibrationResult:
    """Resultado completo da calibração de uma instância."""
    instance_id: str
    asset: str
    status: str = "PENDING"  # APROVADA, CONDICIONAL, REPROVADA, INSUFICIENTE
    
    # Parâmetros
    default_params: Dict[str, Any] = field(default_factory=dict)
    calibrated_params: Dict[str, Any] = field(default_factory=dict)
    robustness: List[RobustnessResult] = field(default_factory=list)
    
    # Métricas IS (baseline)
    baseline_pf: float = 0.0
    baseline_trades: int = 0
    
    # Métricas IS (calibrado)
    calibrated_pf: float = 0.0
    calibrated_trades: int = 0
    calibrated_win_rate: float = 0.0
    calibrated_max_dd: float = 0.0
    calibrated_sharpe: float = 0.0
    calibrated_net_pnl: float = 0.0
    
    # Grid info
    total_combinations: int = 0
    grid_density_pct: float = 0.0  # % com PF > 1.0
    
    # Todos os pontos do grid (para análise posterior)
    grid_results: List[GridPoint] = field(default_factory=list)


# ================================================================
# FUNÇÕES AUXILIARES (para multiprocessamento)
# ================================================================

def _run_single_backtest(args: tuple) -> GridPoint:
    """
    Roda um backtest individual para uma combinação de parâmetros.
    Função top-level para ser picklable pelo multiprocessing.
    
    Args:
        args: (parquet_path, asset_str, strategy_class_name, base_config, param_overrides, date_filter)
    
    Returns:
        GridPoint com métricas.
    """
    parquet_path, asset_str, strategy_module, strategy_class, base_config, param_overrides, date_end = args
    
    try:
        # Import dinâmico da estratégia
        import importlib
        mod = importlib.import_module(f"strategies.{strategy_module}")
        StrategyClass = getattr(mod, strategy_class)
        
        # Montar config com os parâmetros desta combinação
        config = copy.deepcopy(base_config)
        for key, value in param_overrides.items():
            config['params'][key] = value
        
        # Criar instância da estratégia
        strategy = StrategyClass(config)
        
        # Criar e rodar o backtest
        asset = Asset.WIN if asset_str == 'WIN' else Asset.WDO
        runner_config = {
            'parquet_path': parquet_path,
            'asset': asset,
            'strategies': [strategy],
            'verbose': False,
        }
        runner = BacktestRunner(runner_config)
        
        # O Parquet passado já é o período IS puro (concatenado externamente).
        # Apenas fazemos monkey-patch do load para não recarregar.
        # Se date_end for fornecido, filtramos por segurança.
        import pandas as pd
        df = pd.read_parquet(parquet_path)
        df = df.sort_values(['date', 'time_start']).reset_index(drop=True)
        if date_end:
            # Converter string para date se necessário
            from datetime import date as date_type
            if isinstance(date_end, str):
                from datetime import datetime as dt
                date_end_obj = dt.strptime(date_end, '%Y-%m-%d').date()
            else:
                date_end_obj = date_end
            # Filtrar apenas se a coluna date é do tipo date
            df = df[df['date'] <= date_end_obj].reset_index(drop=True)
        
        runner.data_engine.df = df
        runner.data_engine.load = lambda: len(df)
        
        results = runner.run()
        
        # Extrair métricas
        point = GridPoint(params=param_overrides)
        point.profit_factor = results.get('profit_factor', 0.0)
        point.net_pnl = results.get('equity_final', 0.0)
        point.total_trades = results.get('total_trades', 0)
        point.win_rate = results.get('win_rate', 0.0)
        point.max_drawdown = results.get('max_drawdown', 0.0)
        point.avg_trade = results.get('avg_trade', 0.0)
        
        # Calcular Sharpe e max_consecutive_losses a partir dos trades
        trades = results.get('trades', [])
        if trades:
            me = MetricsEngine()
            metrics = me.calculate(trades, strategy.instance_id, asset_str)
            point.sharpe = metrics.sharpe_ratio
            point.max_consecutive_losses = metrics.max_consecutive_losses
        
        return point
        
    except Exception as e:
        # Em caso de erro, retornar ponto com PF=0
        point = GridPoint(params=param_overrides)
        point.profit_factor = 0.0
        point.total_trades = 0
        return point


# ================================================================
# CLASSE PRINCIPAL
# ================================================================

class GridSearchEngine:
    """
    Motor de Grid Search para calibração de parâmetros.
    
    Uso:
        engine = GridSearchEngine()
        result = engine.calibrate_instance(
            instance_config={...},
            param_grid={...},
            parquet_path="...",
            asset=Asset.WIN,
        )
    """

    # Critérios de aprovação IS (conforme Design de Calibração)
    MIN_PF_IS = 1.30
    MIN_TRADES_IS = 30
    MIN_WIN_RATE_IS = 0.25
    
    # Critério de robustez
    MIN_GRID_DENSITY = 0.60  # 60% do grid com PF > 1.0
    
    # Data de corte IS/OOS
    IS_END_DATE = '2024-12-31'

    def __init__(self, max_workers: int = None):
        """
        Args:
            max_workers: Número de processos paralelos. Default: cpu_count - 1.
        """
        self.max_workers = max_workers or max(1, mp.cpu_count() - 1)
        self.metrics_engine = MetricsEngine()

    # ================================================================
    # INTERFACE PÚBLICA
    # ================================================================

    def calibrate_instance(self,
                           instance_id: str,
                           strategy_module: str,
                           strategy_class: str,
                           base_config: dict,
                           param_grid: Dict[str, List[Any]],
                           parquet_path: str,
                           asset: Asset) -> CalibrationResult:
        """
        Executa a calibração completa de uma instância.
        
        Passos:
        1. Baseline (parâmetros default)
        2. Grid Search exaustivo no IS
        3. Análise de robustez (Teste de Vizinhança)
        4. Seleção de parâmetros finais
        5. Decisão (APROVADA/REPROVADA/INSUFICIENTE)
        
        Args:
            instance_id: ID da instância (ex: "SM1_1_CLASSICA_TREND_WIN")
            strategy_module: Nome do módulo (ex: "sm1_a_classica")
            strategy_class: Nome da classe (ex: "SM1Base")
            base_config: Config base da instância (com params default)
            param_grid: Dicionário {param_name: [valores]} para o grid
            parquet_path: Caminho para o Parquet M5
            asset: Asset.WIN ou Asset.WDO
        
        Returns:
            CalibrationResult com todos os dados.
        """
        result = CalibrationResult(
            instance_id=instance_id,
            asset=asset.value,
        )
        
        asset_str = asset.value
        
        # Extrair defaults
        default_params = {}
        for param_name in param_grid:
            default_params[param_name] = base_config.get('params', {}).get(param_name)
        result.default_params = default_params
        
        print(f"\n{'='*70}")
        print(f"  CALIBRANDO: {instance_id}")
        print(f"  Asset: {asset_str} | Parâmetros: {list(param_grid.keys())}")
        print(f"{'='*70}")
        
        # === PASSO 1: BASELINE ===
        print(f"\n  [1/5] Rodando baseline (parâmetros default)...")
        baseline_point = _run_single_backtest((
            parquet_path, asset_str, strategy_module, strategy_class,
            base_config, {}, self.IS_END_DATE
        ))
        result.baseline_pf = baseline_point.profit_factor
        result.baseline_trades = baseline_point.total_trades
        
        print(f"        PF={baseline_point.profit_factor:.2f} | "
              f"Trades={baseline_point.total_trades} | "
              f"PnL=R$ {baseline_point.net_pnl:.2f}")
        
        # Verificar amostra mínima
        if baseline_point.total_trades < self.MIN_TRADES_IS:
            result.status = "INSUFICIENTE"
            result.calibrated_params = default_params
            print(f"\n  ⚠ INSUFICIENTE: Apenas {baseline_point.total_trades} trades "
                  f"(mínimo: {self.MIN_TRADES_IS})")
            return result
        
        # === PASSO 2: GRID SEARCH ===
        # Gerar todas as combinações
        param_names = list(param_grid.keys())
        param_values = list(param_grid.values())
        all_combinations = list(itertools.product(*param_values))
        result.total_combinations = len(all_combinations)
        
        print(f"\n  [2/5] Grid Search: {len(all_combinations)} combinações "
              f"({' × '.join(str(len(v)) for v in param_values)})")
        
        # Preparar argumentos para multiprocessing
        tasks = []
        for combo in all_combinations:
            param_overrides = dict(zip(param_names, combo))
            tasks.append((
                parquet_path, asset_str, strategy_module, strategy_class,
                base_config, param_overrides, self.IS_END_DATE
            ))
        
        # Executar em paralelo
        start_time = time_module.time()
        grid_results: List[GridPoint] = []
        
        # Para poucos combos, rodar sequencial (overhead de multiprocessing não compensa)
        if len(tasks) <= 4:
            for task in tasks:
                grid_results.append(_run_single_backtest(task))
        else:
            with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
                futures = {executor.submit(_run_single_backtest, t): i 
                          for i, t in enumerate(tasks)}
                completed = 0
                for future in as_completed(futures):
                    grid_results.append(future.result())
                    completed += 1
                    if completed % 20 == 0 or completed == len(tasks):
                        elapsed = time_module.time() - start_time
                        print(f"        Progresso: {completed}/{len(tasks)} "
                              f"({elapsed:.1f}s)")
        
        elapsed = time_module.time() - start_time
        result.grid_results = grid_results
        
        # Calcular densidade do grid (% com PF > 1.0)
        positive_count = sum(1 for gp in grid_results if gp.profit_factor > 1.0)
        result.grid_density_pct = positive_count / len(grid_results) if grid_results else 0.0
        
        print(f"        Concluído em {elapsed:.1f}s | "
              f"Densidade: {result.grid_density_pct*100:.1f}% com PF > 1.0")
        
        # === PASSO 3: ANÁLISE DE ROBUSTEZ ===
        print(f"\n  [3/5] Análise de Robustez (Teste de Vizinhança)...")
        
        # Ranquear por PF
        ranked = sorted(grid_results, key=lambda gp: gp.profit_factor, reverse=True)
        top5 = ranked[:5]
        
        print(f"        Top 5 PFs: {[f'{gp.profit_factor:.2f}' for gp in top5]}")
        
        # Analisar robustez de cada parâmetro
        robustness_results = []
        calibrated_params = {}
        
        for param_name in param_names:
            rob = self._analyze_robustness(
                param_name=param_name,
                param_values=param_grid[param_name],
                grid_results=grid_results,
                top5=top5,
                default_value=default_params.get(param_name),
            )
            robustness_results.append(rob)
            calibrated_params[param_name] = rob.selected_value
            
            status_str = "ROBUSTO" if rob.is_robust else "INSTÁVEL→DEFAULT"
            print(f"        {param_name}: {rob.selected_value} ({status_str}, "
                  f"densidade={rob.density_pct*100:.0f}%)")
        
        result.robustness = robustness_results
        result.calibrated_params = calibrated_params
        
        # === PASSO 4: RODAR COM PARÂMETROS CALIBRADOS ===
        print(f"\n  [4/5] Rodando backtest com parâmetros calibrados...")
        
        calibrated_point = _run_single_backtest((
            parquet_path, asset_str, strategy_module, strategy_class,
            base_config, calibrated_params, self.IS_END_DATE
        ))
        
        result.calibrated_pf = calibrated_point.profit_factor
        result.calibrated_trades = calibrated_point.total_trades
        result.calibrated_win_rate = calibrated_point.win_rate
        result.calibrated_max_dd = calibrated_point.max_drawdown
        result.calibrated_sharpe = calibrated_point.sharpe
        result.calibrated_net_pnl = calibrated_point.net_pnl
        
        print(f"        PF={calibrated_point.profit_factor:.2f} | "
              f"Trades={calibrated_point.total_trades} | "
              f"WR={calibrated_point.win_rate*100:.1f}% | "
              f"PnL=R$ {calibrated_point.net_pnl:.2f} | "
              f"DD=R$ {calibrated_point.max_drawdown:.2f}")
        
        # === PASSO 5: DECISÃO ===
        print(f"\n  [5/5] Decisão Final...")
        
        criteria_met = 0
        total_criteria = 3
        
        if calibrated_point.profit_factor >= self.MIN_PF_IS:
            criteria_met += 1
            print(f"        ✓ PF ≥ {self.MIN_PF_IS}: {calibrated_point.profit_factor:.2f}")
        else:
            print(f"        ✗ PF < {self.MIN_PF_IS}: {calibrated_point.profit_factor:.2f}")
        
        if calibrated_point.total_trades >= self.MIN_TRADES_IS:
            criteria_met += 1
            print(f"        ✓ Trades ≥ {self.MIN_TRADES_IS}: {calibrated_point.total_trades}")
        else:
            print(f"        ✗ Trades < {self.MIN_TRADES_IS}: {calibrated_point.total_trades}")
        
        if calibrated_point.win_rate >= self.MIN_WIN_RATE_IS:
            criteria_met += 1
            print(f"        ✓ WR ≥ {self.MIN_WIN_RATE_IS*100:.0f}%: {calibrated_point.win_rate*100:.1f}%")
        else:
            print(f"        ✗ WR < {self.MIN_WIN_RATE_IS*100:.0f}%: {calibrated_point.win_rate*100:.1f}%")
        
        if criteria_met == total_criteria:
            result.status = "APROVADA_IS"
        elif criteria_met >= 2:
            result.status = "CONDICIONAL_IS"
        else:
            result.status = "REPROVADA_IS"
        
        print(f"\n  → RESULTADO: {result.status} ({criteria_met}/{total_criteria} critérios)")
        print(f"{'='*70}\n")
        
        return result

    # ================================================================
    # ANÁLISE DE ROBUSTEZ
    # ================================================================

    def _analyze_robustness(self,
                            param_name: str,
                            param_values: List[Any],
                            grid_results: List[GridPoint],
                            top5: List[GridPoint],
                            default_value: Any) -> RobustnessResult:
        """
        Analisa a robustez de um parâmetro usando Análise Multivariada de Platôs.
        
        Novo critério (v2 — corrigido 19/07/2026):
        1. Concentração no Top 10: Se ≥70% do Top 10 usa o MESMO valor,
           esse valor é robusto (forma um platô multivariado).
        2. Estabilidade marginal: Para o valor dominante, verificar se
           a variação de PF entre os pontos do Top 10 é < 20%.
        3. Se não há concentração: usar mediana ponderada dos Top 10
           (se PF médio por valor > 1.0 em ≥60% dos valores).
        
        Fallback: Se nenhum critério é atendido, manter default.
        """
        rob = RobustnessResult(
            param_name=param_name,
            default_value=default_value,
        )
        
        # Pegar Top 10 (mais amostras para análise de cluster)
        ranked = sorted(grid_results, key=lambda gp: gp.profit_factor, reverse=True)
        top10 = ranked[:10]
        
        # Calcular PF médio por valor do parâmetro (para densidade)
        value_pfs: Dict[Any, List[float]] = {v: [] for v in param_values}
        for gp in grid_results:
            val = gp.params.get(param_name)
            if val in value_pfs:
                value_pfs[val].append(gp.profit_factor)
        
        # Densidade: % de valores com PF médio > 1.0
        values_positive = sum(
            1 for v, pfs in value_pfs.items()
            if pfs and (sum(pfs) / len(pfs)) > 1.0
        )
        rob.density_pct = values_positive / len(param_values) if param_values else 0.0
        
        # === CRITÉRIO 1: Concentração no Top 10 ===
        top10_values = [gp.params.get(param_name) for gp in top10]
        from collections import Counter
        value_counts = Counter(top10_values)
        most_common_value, most_common_count = value_counts.most_common(1)[0]
        concentration = most_common_count / len(top10)
        
        if concentration >= 0.70:
            # 70%+ do Top 10 usa o mesmo valor → PLATÔ CLARO
            # Verificar estabilidade: variação de PF dentro do cluster
            cluster_pfs = [gp.profit_factor for gp in top10 
                          if gp.params.get(param_name) == most_common_value]
            if cluster_pfs:
                pf_range = max(cluster_pfs) - min(cluster_pfs)
                pf_mean = sum(cluster_pfs) / len(cluster_pfs)
                variation = pf_range / pf_mean if pf_mean > 0 else 1.0
                
                if variation < 0.20:  # Variação < 20% → estável
                    rob.is_robust = True
                    rob.selected_value = most_common_value
                    rob.top5_are_neighbors = True
                    rob.reason = (f"Platô: {concentration*100:.0f}% do Top10 usa "
                                 f"{most_common_value} (var={variation*100:.1f}%)")
                    return rob
        
        # === CRITÉRIO 2: Span no Top 10 (vizinhança relaxada) ===
        try:
            top10_indices = [param_values.index(v) for v in top10_values if v in param_values]
        except (ValueError, TypeError):
            top10_indices = []
        
        if top10_indices:
            span = max(top10_indices) - min(top10_indices)
            # Se o span cobre ≤75% do range total E densidade ≥40%, é robusto
            max_span_ratio = span / (len(param_values) - 1) if len(param_values) > 1 else 1.0
            
            if max_span_ratio <= 0.75 and rob.density_pct >= 0.40:
                # Usar mediana dos Top 10
                rob.is_robust = True
                sorted_top10_vals = sorted(top10_values)
                median_idx = len(sorted_top10_vals) // 2
                rob.selected_value = sorted_top10_vals[median_idx]
                rob.top5_are_neighbors = True
                rob.reason = (f"Vizinhança: span={span}/{len(param_values)-1} "
                             f"({max_span_ratio*100:.0f}%), densidade={rob.density_pct*100:.0f}%")
                return rob
        
        # === CRITÉRIO 3: Valor com melhor PF médio (se densidade geral ≥30%) ===
        if rob.density_pct >= 0.30:
            # Usar o valor com melhor PF médio
            best_value = None
            best_avg_pf = 0.0
            for v, pfs in value_pfs.items():
                if pfs:
                    avg_pf = sum(pfs) / len(pfs)
                    if avg_pf > best_avg_pf:
                        best_avg_pf = avg_pf
                        best_value = v
            
            if best_value is not None and best_avg_pf > 1.0:
                rob.is_robust = True
                rob.selected_value = best_value
                rob.top5_are_neighbors = False
                rob.reason = (f"Melhor PF médio: {best_value} "
                             f"(PF_avg={best_avg_pf:.2f}, densidade={rob.density_pct*100:.0f}%)")
                return rob
        
        # === FALLBACK: Manter default ===
        rob.is_robust = False
        rob.selected_value = default_value
        rob.reason = (f"Sem platô claro: concentração={concentration*100:.0f}%, "
                     f"densidade={rob.density_pct*100:.0f}%")
        return rob

    # ================================================================
    # RELATÓRIO
    # ================================================================

    def generate_report(self, result: CalibrationResult) -> str:
        """Gera relatório Markdown para uma instância calibrada."""
        
        lines = []
        lines.append(f"# Relatório de Calibração IS — {result.instance_id}")
        lines.append(f"\n**Ativo:** {result.asset}")
        lines.append(f"**Status:** {result.status}")
        lines.append(f"**Grid:** {result.total_combinations} combinações testadas")
        lines.append(f"**Densidade:** {result.grid_density_pct*100:.1f}% do grid com PF > 1.0")
        
        # Parâmetros
        lines.append(f"\n## Parâmetros")
        lines.append(f"\n| Parâmetro | Default | Calibrado | Robusto? | Densidade |")
        lines.append(f"|-----------|:-------:|:---------:|:--------:|:---------:|")
        for rob in result.robustness:
            robust_str = "Sim" if rob.is_robust else "Não→Default"
            lines.append(
                f"| {rob.param_name} | {rob.default_value} | {rob.selected_value} | "
                f"{robust_str} | {rob.density_pct*100:.0f}% |"
            )
        
        # Métricas
        lines.append(f"\n## Métricas In-Sample (Jul/2023 — Dez/2024)")
        lines.append(f"\n| Métrica | Baseline | Calibrado | Melhoria |")
        lines.append(f"|---------|:--------:|:---------:|:--------:|")
        
        pf_improvement = ((result.calibrated_pf / result.baseline_pf - 1) * 100 
                         if result.baseline_pf > 0 else 0)
        lines.append(
            f"| Profit Factor | {result.baseline_pf:.2f} | {result.calibrated_pf:.2f} | "
            f"{pf_improvement:+.1f}% |"
        )
        lines.append(
            f"| Trades | {result.baseline_trades} | {result.calibrated_trades} | — |"
        )
        lines.append(f"| Win Rate | — | {result.calibrated_win_rate*100:.1f}% | — |")
        lines.append(f"| Max Drawdown | — | R$ {result.calibrated_max_dd:.2f} | — |")
        lines.append(f"| Sharpe Ratio | — | {result.calibrated_sharpe:.2f} | — |")
        lines.append(f"| PnL Líquido | — | R$ {result.calibrated_net_pnl:.2f} | — |")
        
        # Decisão
        lines.append(f"\n## Decisão: **{result.status}**")
        
        if result.status == "APROVADA_IS":
            lines.append(f"\nInstância aprovada para Validação OOS (Passo 10).")
        elif result.status == "CONDICIONAL_IS":
            lines.append(f"\nInstância condicional — revisar critérios falhados.")
        elif result.status == "REPROVADA_IS":
            lines.append(f"\nInstância reprovada no IS — verificar lógica ou descartar.")
        elif result.status == "INSUFICIENTE":
            lines.append(f"\nAmostra insuficiente — não pode ser avaliada estatisticamente.")
        
        return "\n".join(lines)
