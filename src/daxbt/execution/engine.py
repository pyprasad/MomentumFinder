from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Dict, List, Optional

import pandas as pd

from daxbt.indicators.core import atr


@dataclass
class BacktestResult:
    run_id: str
    equity_curve: pd.DataFrame
    trades: pd.DataFrame
    stats: Dict[str, float]


def _apply_slippage(price: float, slippage_points: float) -> float:
    return price + slippage_points


def run_backtest(
    bars: pd.DataFrame,
    signal: pd.Series,
    initial_equity: float,
    atr_len: int,
    atr_stop: float,
    trailing_stop: Optional[float],
    slippage_points: float,
    commission_per_trade: float,
) -> BacktestResult:
    bars = bars.copy()
    bars["atr"] = atr(bars["mid_high"], bars["mid_low"], bars["mid_close"], atr_len)
    bars["signal"] = signal.reindex(bars.index).fillna(0)

    position = 0
    entry_price = None
    entry_time = None
    stop_price = None
    peak_price = None
    equity = initial_equity
    equity_records = []
    trades: List[Dict[str, float]] = []

    for idx, row in bars.iterrows():
        desired = int(row["signal"])
        if position != 0:
            if position > 0:
                peak_price = max(peak_price or row["mid_high"], row["mid_high"])
                if trailing_stop is not None:
                    stop_price = max(stop_price or -float("inf"), peak_price - row["atr"] * trailing_stop)
                if stop_price is not None and row["mid_low"] <= stop_price:
                    exit_price = _apply_slippage(row.get("bid_close", row["mid_close"]), -slippage_points)
                    pnl = (exit_price - entry_price) * position
                    equity += pnl - commission_per_trade
                    trades.append(
                        {
                            "entry_time": entry_time,
                            "exit_time": row["ts"],
                            "entry_price": entry_price,
                            "exit_price": exit_price,
                            "position": position,
                            "pnl": pnl - commission_per_trade,
                            "reason": "stop",
                        }
                    )
                    position = 0
                    entry_price = None
                    entry_time = None
                    stop_price = None
                    peak_price = None
                    desired = 0
            else:
                peak_price = min(peak_price or row["mid_low"], row["mid_low"])
                if trailing_stop is not None:
                    stop_price = min(stop_price or float("inf"), peak_price + row["atr"] * trailing_stop)
                if stop_price is not None and row["mid_high"] >= stop_price:
                    exit_price = _apply_slippage(row.get("ask_close", row["mid_close"]), slippage_points)
                    pnl = (entry_price - exit_price) * abs(position)
                    equity += pnl - commission_per_trade
                    trades.append(
                        {
                            "entry_time": entry_time,
                            "exit_time": row["ts"],
                            "entry_price": entry_price,
                            "exit_price": exit_price,
                            "position": position,
                            "pnl": pnl - commission_per_trade,
                            "reason": "stop",
                        }
                    )
                    position = 0
                    entry_price = None
                    entry_time = None
                    stop_price = None
                    peak_price = None
                    desired = 0

        if desired != position:
            if position != 0 and entry_price is not None:
                if position > 0:
                    exit_price = _apply_slippage(row.get("bid_close", row["mid_close"]), -slippage_points)
                    pnl = (exit_price - entry_price) * position
                else:
                    exit_price = _apply_slippage(row.get("ask_close", row["mid_close"]), slippage_points)
                    pnl = (entry_price - exit_price) * abs(position)
                equity += pnl - commission_per_trade
                trades.append(
                    {
                        "entry_time": entry_time,
                        "exit_time": row["ts"],
                        "entry_price": entry_price,
                        "exit_price": exit_price,
                        "position": position,
                        "pnl": pnl - commission_per_trade,
                        "reason": "signal",
                    }
                )
            position = desired
            if position != 0:
                if position > 0:
                    entry_price = _apply_slippage(row.get("ask_close", row["mid_close"]), slippage_points)
                    stop_price = entry_price - row["atr"] * atr_stop
                    peak_price = row["mid_high"]
                else:
                    entry_price = _apply_slippage(row.get("bid_close", row["mid_close"]), -slippage_points)
                    stop_price = entry_price + row["atr"] * atr_stop
                    peak_price = row["mid_low"]
                entry_time = row["ts"]
            else:
                entry_price = None
                entry_time = None
                stop_price = None
                peak_price = None

        equity_records.append({"ts": row["ts"], "equity": equity, "position": position})

    equity_curve = pd.DataFrame(equity_records)
    equity_curve["drawdown"] = equity_curve["equity"].cummax() - equity_curve["equity"]
    trades_df = pd.DataFrame(trades)
    stats = {
        "total_trades": float(len(trades_df)),
        "total_pnl": float(trades_df["pnl"].sum()) if not trades_df.empty else 0.0,
        "max_drawdown": float(equity_curve["drawdown"].max()),
        "final_equity": float(equity_curve["equity"].iloc[-1]) if not equity_curve.empty else initial_equity,
    }
    return BacktestResult(run_id=str(uuid.uuid4()), equity_curve=equity_curve, trades=trades_df, stats=stats)
