from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable, Iterator, List, Optional

import pandas as pd

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = ["symbol", "ts", "bid", "ask", "bid_vol", "ask_vol", "mid"]


def discover_csv_files(input_dir: Path, symbol: str) -> List[Path]:
    pattern = f"{symbol}_*.csv"
    files = sorted(input_dir.glob(pattern))
    if not files:
        raise FileNotFoundError(f"No CSV files found for {symbol} in {input_dir}")
    return files


def _coerce_numeric(df: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    for col in columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def iter_tick_chunks(
    files: Iterable[Path],
    chunksize: int,
    symbol: Optional[str] = None,
) -> Iterator[pd.DataFrame]:
    for file in files:
        logger.info("Reading ticks from %s", file)
        chunk_iter = pd.read_csv(
            file,
            chunksize=chunksize,
            names=REQUIRED_COLUMNS,
            header=0,
            on_bad_lines="skip",
        )
        for chunk in chunk_iter:
            if chunk.empty:
                continue
            if symbol:
                chunk = chunk[chunk["symbol"] == symbol]
            chunk["ts"] = pd.to_datetime(chunk["ts"], utc=True, errors="coerce")
            chunk = _coerce_numeric(chunk, ["bid", "ask", "bid_vol", "ask_vol", "mid"])
            before = len(chunk)
            chunk = chunk.dropna(subset=["ts", "bid", "ask", "mid"])
            dropped = before - len(chunk)
            if dropped:
                logger.warning("Dropped %s malformed rows from %s", dropped, file)
            if chunk.empty:
                continue
            chunk = chunk.sort_values("ts")
            chunk = chunk.drop_duplicates(subset=["ts"], keep="last")
            yield chunk
