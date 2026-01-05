from __future__ import annotations

import pandas as pd

from daxbt.indicators.core import rsi, sma
from daxbt.strategies.base import BaseStrategy


class RegimeRsiStrategy(BaseStrategy):
    def __init__(self, regime_len: int, rsi_len: int, rsi_entry: float, rsi_exit: float):
        self.regime_len = regime_len
        self.rsi_len = rsi_len
        self.rsi_entry = rsi_entry
        self.rsi_exit = rsi_exit

    def generate_signal(self, bars: pd.DataFrame) -> pd.Series:
        bars = bars.copy()
        bars["daily_close"] = bars.set_index("ts")["mid_close"].resample("1D").last().reindex(
            bars.set_index("ts").index, method="ffill"
        )
        bars["regime_sma"] = sma(bars["daily_close"], self.regime_len)
        bars["bull"] = bars["daily_close"] > bars["regime_sma"]
        bars["rsi"] = rsi(bars["mid_close"], self.rsi_len)
        signal = pd.Series(0, index=bars.index, dtype="int")
        in_position = False
        for idx, row in bars.iterrows():
            if not row["bull"]:
                signal.at[idx] = 0
                in_position = False
                continue
            if not in_position and row["rsi"] <= self.rsi_entry:
                signal.at[idx] = 1
                in_position = True
            elif in_position and row["rsi"] >= self.rsi_exit:
                signal.at[idx] = 0
                in_position = False
            else:
                signal.at[idx] = 1 if in_position else 0
        return signal
