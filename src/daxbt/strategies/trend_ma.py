from __future__ import annotations

import pandas as pd

from daxbt.indicators.core import sma
from daxbt.strategies.base import BaseStrategy


class TrendMaStrategy(BaseStrategy):
    def __init__(self, fast_len: int, slow_len: int):
        self.fast_len = fast_len
        self.slow_len = slow_len

    def generate_signal(self, bars: pd.DataFrame) -> pd.Series:
        bars = bars.copy()
        bars["fast_ma"] = sma(bars["mid_close"], self.fast_len)
        bars["slow_ma"] = sma(bars["mid_close"], self.slow_len)
        signal = (bars["fast_ma"] > bars["slow_ma"]).astype(int)
        return signal.fillna(0)
