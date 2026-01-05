from __future__ import annotations

from pathlib import Path

import pandas as pd

from daxbt.data.bars import load_bars
from daxbt.execution.engine import BacktestResult, run_backtest
from daxbt.reporting.report import generate_report
from daxbt.strategies.regime_rsi import RegimeRsiStrategy
from daxbt.strategies.trend_ma import TrendMaStrategy
from daxbt.utils.config import BacktestConfig


def run_backtest_config(config: BacktestConfig, run_dir: Path) -> BacktestResult:
    bars_path = config.data.bars_dir / config.data.bar
    bars = load_bars(bars_path)
    bars = bars.sort_values("ts").reset_index(drop=True)
    if config.start:
        bars = bars[bars["ts"] >= pd.Timestamp(config.start, tz="UTC")]
    if config.end:
        bars = bars[bars["ts"] <= pd.Timestamp(config.end, tz="UTC")]

    if config.strategy.name == "trend_ma":
        strategy = TrendMaStrategy(config.strategy.fast_ma, config.strategy.slow_ma)
    else:
        strategy = RegimeRsiStrategy(
            config.strategy.regime_len,
            config.strategy.rsi_len,
            config.strategy.rsi_entry,
            config.strategy.rsi_exit,
        )

    signal = strategy.generate_signal(bars)
    result = run_backtest(
        bars=bars,
        signal=signal,
        initial_equity=config.initial_equity,
        atr_len=config.risk.atr_len,
        atr_stop=config.risk.atr_stop,
        trailing_stop=config.risk.trailing_stop,
        slippage_points=config.execution.slippage_points,
        commission_per_trade=config.execution.commission_per_trade,
    )
    generate_report(result, run_dir)
    return result
