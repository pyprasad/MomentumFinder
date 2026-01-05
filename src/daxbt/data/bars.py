from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import pandas as pd

from daxbt.data.ingestion import iter_tick_chunks

logger = logging.getLogger(__name__)

BAR_ALIASES = {
    "1m": "1min",
    "5m": "5min",
    "15m": "15min",
    "30m": "30min",
    "1h": "1H",
    "4h": "4H",
    "1d": "1D",
    "daily": "1D",
}


def normalize_bar(bar: str) -> str:
    return BAR_ALIASES.get(bar, bar)


def _aggregate_ohlc(df: pd.DataFrame, price_col: str) -> pd.DataFrame:
    return df[price_col].agg(["first", "max", "min", "last"]).rename(
        columns={"first": "open", "max": "high", "min": "low", "last": "close"}
    )


def build_bars_from_ticks(
    files: Iterable[Path],
    bar: str,
    output_dir: Path,
    symbol: str,
    chunksize: int = 2_000_000,
    include_bid_ask: bool = True,
) -> None:
    bar = normalize_bar(bar)
    output_dir.mkdir(parents=True, exist_ok=True)
    buffer: Optional[pd.DataFrame] = None
    for chunk in iter_tick_chunks(files, chunksize=chunksize, symbol=symbol):
        if buffer is not None:
            chunk = pd.concat([buffer, chunk], ignore_index=True)
        chunk = chunk.sort_values("ts")
        chunk["bucket"] = chunk["ts"].dt.floor(bar)
        if chunk.empty:
            buffer = None
            continue
        max_bucket = chunk["bucket"].max()
        process = chunk[chunk["bucket"] < max_bucket]
        buffer = chunk[chunk["bucket"] == max_bucket]
        if process.empty:
            continue
        bars = _build_bars_from_bucketed(process, include_bid_ask=include_bid_ask)
        _write_bars_partitioned(bars, output_dir)
    if buffer is not None and not buffer.empty:
        buffer["bucket"] = buffer["ts"].dt.floor(bar)
        bars = _build_bars_from_bucketed(buffer, include_bid_ask=include_bid_ask)
        _write_bars_partitioned(bars, output_dir)


def _build_bars_from_bucketed(df: pd.DataFrame, include_bid_ask: bool) -> pd.DataFrame:
    grouped = df.groupby("bucket", sort=True)
    bars = pd.DataFrame(index=grouped.size().index)
    bars.index.name = "ts"
    mid_ohlc = grouped.apply(lambda group: _aggregate_ohlc(group, "mid"))
    mid_ohlc.index = mid_ohlc.index.get_level_values(0)
    mid_ohlc.columns = [f"mid_{col}" for col in mid_ohlc.columns]
    bars = bars.join(mid_ohlc)
    bars["volume"] = grouped[["bid_vol", "ask_vol"]].sum().sum(axis=1)

    if include_bid_ask:
        bid_ohlc = grouped.apply(lambda group: _aggregate_ohlc(group, "bid"))
        bid_ohlc.index = bid_ohlc.index.get_level_values(0)
        bid_ohlc.columns = [f"bid_{col}" for col in bid_ohlc.columns]
        ask_ohlc = grouped.apply(lambda group: _aggregate_ohlc(group, "ask"))
        ask_ohlc.index = ask_ohlc.index.get_level_values(0)
        ask_ohlc.columns = [f"ask_{col}" for col in ask_ohlc.columns]
        bars = bars.join([bid_ohlc, ask_ohlc])

    bars = bars.reset_index()
    bars["year"] = bars["ts"].dt.year
    bars["month"] = bars["ts"].dt.month
    return bars


def _write_bars_partitioned(bars: pd.DataFrame, output_dir: Path) -> None:
    if bars.empty:
        return
    bars.to_parquet(
        output_dir,
        engine="pyarrow",
        partition_cols=["year", "month"],
        index=False,
    )


def load_bars(path: Path) -> pd.DataFrame:
    return pd.read_parquet(path, engine="pyarrow")


def resample_bars(bars: pd.DataFrame, bar: str) -> pd.DataFrame:
    bar = normalize_bar(bar)
    bars = bars.copy()
    bars = bars.set_index("ts")
    resampled = pd.DataFrame()
    resampled["mid_open"] = bars["mid_open"].resample(bar).first()
    resampled["mid_high"] = bars["mid_high"].resample(bar).max()
    resampled["mid_low"] = bars["mid_low"].resample(bar).min()
    resampled["mid_close"] = bars["mid_close"].resample(bar).last()
    if "bid_open" in bars.columns:
        resampled["bid_open"] = bars["bid_open"].resample(bar).first()
        resampled["bid_high"] = bars["bid_high"].resample(bar).max()
        resampled["bid_low"] = bars["bid_low"].resample(bar).min()
        resampled["bid_close"] = bars["bid_close"].resample(bar).last()
    if "ask_open" in bars.columns:
        resampled["ask_open"] = bars["ask_open"].resample(bar).first()
        resampled["ask_high"] = bars["ask_high"].resample(bar).max()
        resampled["ask_low"] = bars["ask_low"].resample(bar).min()
        resampled["ask_close"] = bars["ask_close"].resample(bar).last()
    resampled["volume"] = bars["volume"].resample(bar).sum()
    resampled = resampled.dropna(subset=["mid_close"]).reset_index()
    resampled["year"] = resampled["ts"].dt.year
    resampled["month"] = resampled["ts"].dt.month
    return resampled
