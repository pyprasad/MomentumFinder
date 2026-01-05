from __future__ import annotations

from pathlib import Path
from typing import Dict

import matplotlib.pyplot as plt
import pandas as pd

from daxbt.execution.engine import BacktestResult


def generate_report(result: BacktestResult, output_dir: Path) -> Dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    equity_path = output_dir / "equity_curve.csv"
    trades_path = output_dir / "trades.csv"
    stats_path = output_dir / "stats.json"
    monthly_returns_path = output_dir / "monthly_returns.csv"
    heatmap_path = output_dir / "monthly_heatmap.png"
    curve_path = output_dir / "equity_curve.png"
    drawdown_path = output_dir / "drawdown.png"

    result.equity_curve.to_csv(equity_path, index=False)
    result.trades.to_csv(trades_path, index=False)
    pd.Series(result.stats).to_json(stats_path)

    equity = result.equity_curve.set_index("ts")
    monthly = equity["equity"].resample("M").last().pct_change().dropna()
    monthly.to_csv(monthly_returns_path)

    _plot_equity(equity, curve_path, drawdown_path)
    _plot_monthly_heatmap(monthly, heatmap_path)

    return {
        "equity_curve": equity_path,
        "trades": trades_path,
        "stats": stats_path,
        "monthly_returns": monthly_returns_path,
        "heatmap": heatmap_path,
        "equity_plot": curve_path,
        "drawdown_plot": drawdown_path,
    }


def _plot_equity(equity: pd.DataFrame, curve_path: Path, drawdown_path: Path) -> None:
    plt.figure(figsize=(10, 4))
    plt.plot(equity.index, equity["equity"], label="Equity")
    plt.title("Equity Curve")
    plt.xlabel("Date")
    plt.ylabel("Equity")
    plt.tight_layout()
    plt.savefig(curve_path)
    plt.close()

    plt.figure(figsize=(10, 3))
    plt.plot(equity.index, equity["drawdown"], color="red", label="Drawdown")
    plt.title("Drawdown")
    plt.xlabel("Date")
    plt.ylabel("Drawdown")
    plt.tight_layout()
    plt.savefig(drawdown_path)
    plt.close()


def _plot_monthly_heatmap(monthly: pd.Series, heatmap_path: Path) -> None:
    if monthly.empty:
        return
    df = monthly.to_frame(name="return")
    df["year"] = df.index.year
    df["month"] = df.index.month
    pivot = df.pivot(index="year", columns="month", values="return").fillna(0)

    plt.figure(figsize=(12, 4))
    plt.imshow(pivot, aspect="auto", cmap="RdYlGn")
    plt.colorbar(label="Monthly Return")
    plt.yticks(range(len(pivot.index)), pivot.index)
    plt.xticks(range(12), range(1, 13))
    plt.title("Monthly Returns Heatmap")
    plt.tight_layout()
    plt.savefig(heatmap_path)
    plt.close()
