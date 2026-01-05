import pandas as pd

from daxbt.indicators.core import atr, ema, rsi, sma


def test_indicators_basic():
    series = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], dtype=float)
    assert sma(series, 3).iloc[-1] == 9.0
    assert ema(series, 3).iloc[-1] > 0
    assert 0 <= rsi(series, 3).iloc[-1] <= 100

    high = series + 1
    low = series - 1
    close = series
    atr_values = atr(high, low, close, 3)
    assert atr_values.iloc[-1] > 0
