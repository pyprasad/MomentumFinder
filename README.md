# DAX Backtesting Research System

Research-grade backtesting framework for DAX (DEUIDXEUR) tick data. The system ingests yearly CSVs using chunked streaming reads, builds bar caches in Parquet, runs deterministic backtests with realistic bid/ask execution, and produces professional reports.

## Key Features
- Chunked ingestion of very large tick CSVs (never loads full files into memory)
- Tick-to-bar aggregation with optional bid/ask OHLC
- Parquet caching for fast bar access
- Deterministic bar-by-bar backtest engine with bid/ask execution
- Parameter grid search and walk-forward validation
- Reporting: equity curve, drawdowns, monthly returns, heatmap

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Data Layout

```
dax_backtest/
├── data/
│   ├── raw/         # yearly CSV files
│   └── bars/        # cached parquet bars
```

Tick CSV schema:

```
symbol, ts (ISO UTC), bid, ask, bid_vol, ask_vol, mid
DEUIDXEUR,2012-01-19T16:09:15.818000Z,6401.96,6401.96,1.0,1.0,6401.96
```

## Build Bars

```bash
python -m daxbt.cli.app build-bars --symbol DEUIDXEUR --bar 1m --input-dir dax_backtest/data/raw --output-dir dax_backtest/data/bars
```

Higher timeframes are resampled from 1m bars:

```bash
python -m daxbt.cli.app build-bars --symbol DEUIDXEUR --bar 5m --input-dir dax_backtest/data/raw --output-dir dax_backtest/data/bars
```

Parquet layout (example):

```
data/bars/1m/year=2012/month=01/*.parquet
```

## Run Baseline

```bash
python -m daxbt.cli.app run-baseline --config-path configs/baseline.yml
```

## Run Parameter Grid

```bash
python -m daxbt.cli.app run-grid --config-path configs/grid.yml
```

## Walk-Forward Validation

```bash
python -m daxbt.cli.app run-walkforward --config-path configs/walkforward.yml
```

## Generate Reports

```bash
python -m daxbt.cli.app report --run-dir dax_backtest/outputs/baseline
```

## Execution Logic (Bid/Ask)
- Long entry uses **ask**
- Long exit uses **bid**
- Short entry uses **bid**
- Short exit uses **ask**

Slippage can be configured in `execution.slippage_points` (fixed points). Commission hooks are included in config for later integration.

## Why Bar-Based Research First
Tick data is preserved in the raw layer, but bar-based research accelerates iteration and supports robust parameter exploration. Bar caching in Parquet enables rapid, repeatable testing while keeping tick-level processing available for later refinements.

## Performance Caveats
- Results are research-grade and **not** production trading systems.
- No live trading, order book, or latency modeling.
- Slippage and commission are configurable but simplified.
- Always validate on out-of-sample data before production deployment.

## Running with a Small Subset
To verify the pipeline end-to-end, you can place a small CSV subset in `dax_backtest/data/raw/DEUIDXEUR_2012.csv`, build 1m bars, and run the baseline backtest.
