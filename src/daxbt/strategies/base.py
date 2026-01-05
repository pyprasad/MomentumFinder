from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd


class BaseStrategy(ABC):
    @abstractmethod
    def generate_signal(self, bars: pd.DataFrame) -> pd.Series:
        """Return target position series (-1, 0, +1)."""

    @property
    def name(self) -> str:
        return self.__class__.__name__
