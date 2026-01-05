from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import typer

from daxbt.data.bars import build_bars_from_ticks, load_bars, normalize_bar, resample_bars
from daxbt.data.ingestion import discover_csv_files
from daxbt.experiments.grid import run_grid
from daxbt.experiments.runner import run_backtest_config
from daxbt.experiments.walkforward import run_walk_forward
from daxbt.reporting.report import generate_report
from daxbt.utils.config import BacktestConfig, GridConfig, WalkForwardConfig, load_yaml_config

app = typer.Typer(add_completion=False)
logging.basicConfig(level=logging.INFO)


@app.command("build-bars")
def build_bars(
    symbol: str = typer.Option("DEUIDXEUR", help="Symbol to ingest"),
    bar: str = typer.Option("1m", help="Bar size, e.g. 1m, 5m, 1h"),
    input_dir: Path = typer.Option(Path("dax_backtest/data/raw"), exists=True, file_okay=False),
    output_dir: Path = typer.Option(Path("dax_backtest/data/bars"), file_okay=False),
    chunksize: int = typer.Option(2_000_000, help="CSV chunk size"),
) -> None:
    files = discover_csv_files(input_dir, symbol)
    bar_dir = output_dir / bar
    if normalize_bar(bar) == "1min":
        build_bars_from_ticks(files, bar, bar_dir, symbol, chunksize=chunksize)
        typer.echo(f"Built 1m bars in {bar_dir}")
        return

    one_min_dir = output_dir / "1m"
    bars = load_bars(one_min_dir)
    resampled = resample_bars(bars, bar)
    resampled.to_parquet(bar_dir, engine="pyarrow", partition_cols=["year", "month"], index=False)
    typer.echo(f"Built {bar} bars in {bar_dir}")


@app.command("run-baseline")
def run_baseline(
    config_path: Path = typer.Option(Path("configs/baseline.yml"), exists=True, dir_okay=False),
    output_dir: Path = typer.Option(Path("dax_backtest/outputs/baseline"), file_okay=False),
) -> None:
    data = load_yaml_config(config_path)
    config = BacktestConfig(**data)
    result = run_backtest_config(config, output_dir)
    typer.echo(f"Baseline run {result.run_id} complete. Results in {output_dir}")


@app.command("run-grid")
def run_grid_cmd(
    config_path: Path = typer.Option(Path("configs/grid.yml"), exists=True, dir_okay=False),
    output_dir: Path = typer.Option(Path("dax_backtest/outputs/grid"), file_okay=False),
) -> None:
    data = load_yaml_config(config_path)
    config = GridConfig(**data)
    df = run_grid(config, output_dir)
    typer.echo(f"Grid run complete. {len(df)} runs saved to {output_dir}")


@app.command("run-walkforward")
def run_walkforward_cmd(
    config_path: Path = typer.Option(Path("configs/walkforward.yml"), exists=True, dir_okay=False),
    output_dir: Path = typer.Option(Path("dax_backtest/outputs/walkforward"), file_okay=False),
) -> None:
    data = load_yaml_config(config_path)
    config = WalkForwardConfig(**data)
    df = run_walk_forward(config, output_dir)
    typer.echo(f"Walk-forward complete. {len(df)} windows saved to {output_dir}")


@app.command("report")
def report_cmd(
    run_dir: Path = typer.Option(..., help="Path to a run directory with equity_curve.csv and trades.csv"),
    output_dir: Path = typer.Option(None, help="Optional output directory"),
) -> None:
    if output_dir is None:
        output_dir = run_dir
    equity = pd.read_csv(run_dir / "equity_curve.csv", parse_dates=["ts"])
    trades = pd.read_csv(run_dir / "trades.csv")
    stats_path = run_dir / "stats.json"
    stats = pd.read_json(stats_path, typ="series").to_dict() if stats_path.exists() else {}
    result = type("ReportResult", (), {"equity_curve": equity, "trades": trades, "stats": stats})()
    generate_report(result, output_dir)
    typer.echo(f"Report generated in {output_dir}")


if __name__ == "__main__":
    app()
