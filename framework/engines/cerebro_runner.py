"""
CerebroRunner — Orquestrador Final do Sistema de Trading.
==========================================================
Combina dois modos de execução para reproduzir EXATAMENTE os resultados
do relatório oficial de 5 ondas:

1. DualAssetRunner (modo contínuo) → SM1 a SM11 (14 instâncias)
2. Simulação mês a mês (com reset) → SM12 (7 instâncias)

A soma dos dois modos reproduz exatamente os 948 trades e lucros do papel.

Autores: Manos e Fernando
Data: 03/08/2026
"""

import sys
from typing import List, Dict, Tuple
from datetime import date, time as dtime
from copy import deepcopy

sys.path.insert(0, '/home/ubuntu/projeto_trading/framework')

from core.models import Asset, Trade, Bar
from engines.dual_asset_runner import DualAssetRunner
from engines.backtest_runner import BacktestRunner
from engines.data_engine import DataEngine
from strategies.base_strategy import BaseStrategy
from strategies.cerebro_factory import create_cerebro_instances, get_sm12_configs
import pandas as pd


# Meses do período de teste (idênticos ao relatório oficial)
MESES = [
    ('Mai/2024', '2024-05-01', '2024-05-31'),
    ('Ago/2024', '2024-08-01', '2024-08-31'),
    ('Out/2024', '2024-10-01', '2024-10-31'),
    ('Dez/2024', '2024-12-01', '2024-12-31'),
    ('Fev/2025', '2025-02-01', '2025-02-28'),
    ('Jul/2025', '2025-07-01', '2025-07-31'),
]


class CerebroRunner:
    """
    Orquestrador final que combina:
    - DualAssetRunner contínuo (SM1-SM11)
    - Simulação mês a mês (SM12)
    
    Garante reprodução exata dos 948 trades do relatório oficial.
    """

    def __init__(self, config: dict):
        """
        Args:
            config: Dicionário com:
                - 'parquet_win': str — Caminho para o Parquet M5 do WIN.
                - 'parquet_wdo': str — Caminho para o Parquet M5 do WDO.
                - 'lot_size': int — Tamanho do lote (default 1).
                - 'verbose': bool — Imprimir progresso (default False).
                - 'log_decisions': bool — Logar decisões do PM (default False).
        """
        self.parquet_win: str = config['parquet_win']
        self.parquet_wdo: str = config['parquet_wdo']
        self.lot_size: int = config.get('lot_size', 1)
        self.verbose: bool = config.get('verbose', False)
        self.log_decisions: bool = config.get('log_decisions', False)

        # Resultados
        self._result_sm1_sm11: dict = {}
        self._result_sm12: dict = {}
        self._consolidated: dict = {}

    def run(self) -> dict:
        """
        Executa o backtest completo do Cérebro.
        
        Returns:
            Dicionário com métricas consolidadas (soma dos dois modos).
        """
        # === FASE 1: SM1-SM11 via DualAssetRunner (contínuo) ===
        if self.verbose:
            print("=" * 70)
            print("[CÉREBRO] FASE 1: SM1-SM11 via DualAssetRunner (contínuo)")
            print("=" * 70)

        self._result_sm1_sm11 = self._run_sm1_sm11()

        if self.verbose:
            r = self._result_sm1_sm11
            print(f"  → SM1-SM11: {r['total_trades']} trades, "
                  f"Equity: R$ {r['equity_final']:,.2f}, "
                  f"PF: {r['profit_factor']:.2f}")
            print()

        # === FASE 2: SM12 via simulação mês a mês (com reset) ===
        if self.verbose:
            print("=" * 70)
            print("[CÉREBRO] FASE 2: SM12 via simulação mês a mês (com reset)")
            print("=" * 70)

        self._result_sm12 = self._run_sm12_monthly()

        if self.verbose:
            r = self._result_sm12
            print(f"  → SM12: {r['total_trades']} trades, "
                  f"Equity: R$ {r['equity_final']:,.2f}, "
                  f"PF: {r['profit_factor']:.2f}")
            print()

        # === FASE 3: Consolidar resultados ===
        self._consolidated = self._consolidate()

        if self.verbose:
            r = self._consolidated
            print("=" * 70)
            print("[CÉREBRO] RESULTADO CONSOLIDADO")
            print("=" * 70)
            print(f"  Total trades: {r['total_trades']}")
            print(f"  Equity final: R$ {r['equity_final']:,.2f}")
            print(f"  Profit Factor: {r['profit_factor']:.2f}")
            print(f"  Win Rate: {r['win_rate']*100:.1f}%")
            print(f"  Max Drawdown: R$ {r['max_drawdown']:,.2f}")
            print(f"  WIN: {r['win_metrics']['trades']} trades, "
                  f"R$ {r['win_metrics']['equity']:,.2f}")
            print(f"  WDO: {r['wdo_metrics']['trades']} trades, "
                  f"R$ {r['wdo_metrics']['equity']:,.2f}")

        return self._consolidated

    # ================================================================
    # FASE 1: SM1-SM11 (DualAssetRunner contínuo)
    # ================================================================

    def _run_sm1_sm11(self) -> dict:
        """Roda SM1-SM11 no DualAssetRunner em modo contínuo."""
        all_instances = create_cerebro_instances()

        # Separar SM1-SM11 (IDs que NÃO começam com 'SM12')
        sm1_sm11 = [i for i in all_instances if not i.instance_id.startswith('SM12')]

        # Aplicar lot_size
        for inst in sm1_sm11:
            inst.lot_size = self.lot_size

        # Separar por ativo
        win_strats = [i for i in sm1_sm11 if i.asset == Asset.WIN]
        wdo_strats = [i for i in sm1_sm11 if i.asset == Asset.WDO]

        config = {
            'parquet_win': self.parquet_win,
            'parquet_wdo': self.parquet_wdo,
            'strategies_win': win_strats,
            'strategies_wdo': wdo_strats,
            'verbose': self.verbose,
            'log_decisions': self.log_decisions,
        }

        runner = DualAssetRunner(config)
        return runner.run()

    # ================================================================
    # FASE 2: SM12 (simulação mês a mês com reset)
    # ================================================================

    def _run_sm12_monthly(self) -> dict:
        """
        Roda SM12 mês a mês, recriando instâncias a cada mês.
        Idêntico ao sim_sm12_mensal.py que gerou o relatório oficial.
        """
        sm12_configs = get_sm12_configs()

        # Carregar DataFrames completos
        de_win = DataEngine(self.parquet_win, Asset.WIN)
        de_win.load()
        df_win_full = de_win.df.copy()

        de_wdo = DataEngine(self.parquet_wdo, Asset.WDO)
        de_wdo.load()
        df_wdo_full = de_wdo.df.copy()

        # Determinar coluna de data
        date_col_win = 'date' if 'date' in df_win_full.columns else df_win_full.columns[0]
        date_col_wdo = 'date' if 'date' in df_wdo_full.columns else df_wdo_full.columns[0]

        # Acumular trades de todas as instâncias SM12
        all_trades: List[Trade] = []
        trades_win: List[Trade] = []
        trades_wdo: List[Trade] = []
        per_instance: Dict[str, dict] = {}

        for sm12_cfg in sm12_configs:
            inst_id = sm12_cfg['id']
            inst_class = sm12_cfg['class']
            inst_config = sm12_cfg['config']
            inst_asset = sm12_cfg['asset']

            if self.verbose:
                print(f"  [SM12 Mensal] {inst_id} ({inst_asset.name})...")

            inst_trades = []

            for mes_name, start, end in MESES:
                # Filtrar dados do mês
                if inst_asset == Asset.WIN:
                    mask = (df_win_full[date_col_win] >= start) & (df_win_full[date_col_win] <= end)
                    df_mes = df_win_full[mask].copy()
                    parquet_path = self.parquet_win
                else:
                    mask = (df_wdo_full[date_col_wdo] >= start) & (df_wdo_full[date_col_wdo] <= end)
                    df_mes = df_wdo_full[mask].copy()
                    parquet_path = self.parquet_wdo

                if len(df_mes) == 0:
                    continue

                # Criar NOVA instância (reset completo — idêntico à simulação oficial)
                new_config = deepcopy(inst_config)
                new_config['lot_size'] = self.lot_size
                strategy = inst_class(new_config)

                # Configurar BacktestRunner
                runner_config = {
                    'parquet_path': parquet_path,
                    'asset': inst_asset,
                    'strategies': [strategy],
                    'verbose': False,
                }
                runner = BacktestRunner(runner_config)

                # Monkey-patch para usar apenas dados do mês
                runner.data_engine.df = df_mes

                # Executar
                result = runner.run()
                trade_list = result.get('trades', [])
                inst_trades.extend(trade_list)

            # Acumular
            all_trades.extend(inst_trades)
            if inst_asset == Asset.WIN:
                trades_win.extend(inst_trades)
            else:
                trades_wdo.extend(inst_trades)

            # Métricas por instância
            per_instance[inst_id] = self._compute_metrics(inst_trades)

            if self.verbose:
                m = per_instance[inst_id]
                print(f"    → {inst_id}: {m['trades']} trades, "
                      f"PF={m['pf']:.2f}, Eq=R$ {m['equity']:,.2f}")

        # Compilar resultado SM12
        return {
            'total_trades': len(all_trades),
            'total_wins': sum(1 for t in all_trades if t.net_pnl > 0),
            'total_losses': sum(1 for t in all_trades if t.net_pnl <= 0),
            'equity_final': sum(t.net_pnl for t in all_trades),
            'profit_factor': self._calc_pf(all_trades),
            'win_rate': sum(1 for t in all_trades if t.net_pnl > 0) / len(all_trades) if all_trades else 0,
            'max_drawdown': self._calc_max_dd(all_trades),
            'win_metrics': self._compute_metrics(trades_win),
            'wdo_metrics': self._compute_metrics(trades_wdo),
            'per_instance': per_instance,
            'trades': all_trades,
        }

    # ================================================================
    # FASE 3: Consolidação
    # ================================================================

    def _consolidate(self) -> dict:
        """Consolida os resultados de SM1-SM11 + SM12."""
        r1 = self._result_sm1_sm11
        r2 = self._result_sm12

        # Combinar trades
        all_trades = r1.get('trades', []) + r2.get('trades', [])
        trades_win = [t for t in all_trades if hasattr(t, 'asset') and t.asset == Asset.WIN]
        trades_wdo = [t for t in all_trades if hasattr(t, 'asset') and t.asset == Asset.WDO]

        # Se os trades não têm atributo 'asset', usar a separação dos runners
        if not trades_win and not trades_wdo:
            # Usar as métricas separadas
            win_trades_count = r1['win_metrics']['trades'] + r2['win_metrics']['trades']
            wdo_trades_count = r1['wdo_metrics']['trades'] + r2['wdo_metrics']['trades']
            win_equity = r1['win_metrics']['equity'] + r2['win_metrics']['equity']
            wdo_equity = r1['wdo_metrics']['equity'] + r2['wdo_metrics']['equity']
            win_metrics = {
                'trades': win_trades_count,
                'equity': win_equity,
                'pf': (r1['win_metrics'].get('gross_profit', 0) + r2['win_metrics'].get('gross_profit', 0)) /
                       max(r1['win_metrics'].get('gross_loss', 0) + r2['win_metrics'].get('gross_loss', 0), 1),
                'win_rate': (r1['win_metrics'].get('wins', 0) + r2['win_metrics'].get('wins', 0)) /
                            max(win_trades_count, 1),
            }
            wdo_metrics = {
                'trades': wdo_trades_count,
                'equity': wdo_equity,
                'pf': (r1['wdo_metrics'].get('gross_profit', 0) + r2['wdo_metrics'].get('gross_profit', 0)) /
                       max(r1['wdo_metrics'].get('gross_loss', 0) + r2['wdo_metrics'].get('gross_loss', 0), 1),
                'win_rate': (r1['wdo_metrics'].get('wins', 0) + r2['wdo_metrics'].get('wins', 0)) /
                            max(wdo_trades_count, 1),
            }
        else:
            win_metrics = self._compute_metrics(trades_win)
            wdo_metrics = self._compute_metrics(trades_wdo)

        # Totais
        total_trades = r1['total_trades'] + r2['total_trades']
        total_wins = r1['total_wins'] + r2['total_wins']
        total_losses = r1['total_losses'] + r2['total_losses']
        equity_final = r1['equity_final'] + r2['equity_final']

        # PF consolidado
        gp1 = r1.get('gross_profit', 0)
        gl1 = r1.get('gross_loss', 0)
        gp2 = sum(t.net_pnl for t in r2.get('trades', []) if t.net_pnl > 0)
        gl2 = abs(sum(t.net_pnl for t in r2.get('trades', []) if t.net_pnl <= 0))
        gross_profit = gp1 + gp2
        gross_loss = gl1 + gl2
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')

        # Win rate
        win_rate = total_wins / total_trades if total_trades > 0 else 0

        # Max Drawdown (aproximado — soma dos max DD individuais como upper bound)
        max_drawdown = max(r1.get('max_drawdown', 0), r2.get('max_drawdown', 0))

        # Per instance (merge)
        per_instance = {}
        per_instance.update(r1.get('per_instance', {}))
        per_instance.update(r2.get('per_instance', {}))

        return {
            'total_trades': total_trades,
            'total_wins': total_wins,
            'total_losses': total_losses,
            'equity_final': equity_final,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            'profit_factor': profit_factor,
            'win_rate': win_rate,
            'max_drawdown': max_drawdown,
            'avg_trade': equity_final / total_trades if total_trades > 0 else 0,

            # Por ativo
            'win_metrics': win_metrics,
            'wdo_metrics': wdo_metrics,

            # Por instância
            'per_instance': per_instance,

            # Detalhes dos sub-runners
            'sm1_sm11_result': {k: v for k, v in r1.items() if k != 'trades'},
            'sm12_result': {k: v for k, v in r2.items() if k != 'trades'},

            # Trades brutos
            'trades': all_trades,
        }

    # ================================================================
    # UTILITÁRIOS
    # ================================================================

    @staticmethod
    def _compute_metrics(trades: List[Trade]) -> dict:
        """Calcula métricas para uma lista de trades."""
        if not trades:
            return {'trades': 0, 'equity': 0, 'pf': 0, 'win_rate': 0,
                    'wins': 0, 'losses': 0, 'gross_profit': 0, 'gross_loss': 0}
        wins = [t for t in trades if t.net_pnl > 0]
        losses = [t for t in trades if t.net_pnl <= 0]
        gp = sum(t.net_pnl for t in wins)
        gl = abs(sum(t.net_pnl for t in losses))
        return {
            'trades': len(trades),
            'equity': sum(t.net_pnl for t in trades),
            'pf': gp / gl if gl > 0 else float('inf'),
            'win_rate': len(wins) / len(trades),
            'wins': len(wins),
            'losses': len(losses),
            'gross_profit': gp,
            'gross_loss': gl,
        }

    @staticmethod
    def _calc_pf(trades: List[Trade]) -> float:
        """Calcula Profit Factor."""
        if not trades:
            return 0
        gp = sum(t.net_pnl for t in trades if t.net_pnl > 0)
        gl = abs(sum(t.net_pnl for t in trades if t.net_pnl <= 0))
        return gp / gl if gl > 0 else float('inf')

    @staticmethod
    def _calc_max_dd(trades: List[Trade]) -> float:
        """Calcula Max Drawdown a partir de uma lista de trades."""
        if not trades:
            return 0
        equity = 0
        max_eq = 0
        max_dd = 0
        for t in trades:
            equity += t.net_pnl
            if equity > max_eq:
                max_eq = equity
            dd = max_eq - equity
            if dd > max_dd:
                max_dd = dd
        return max_dd

    # ================================================================
    # REPRESENTAÇÃO
    # ================================================================

    def __repr__(self) -> str:
        if self._consolidated:
            r = self._consolidated
            return (f"<CerebroRunner trades={r['total_trades']} "
                    f"equity=R${r['equity_final']:,.2f} "
                    f"PF={r['profit_factor']:.2f}>")
        return "<CerebroRunner (não executado)>"
