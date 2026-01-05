from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import BaseModel, Field


class DataConfig(BaseModel):
    symbol: str = "DEUIDXEUR"
    input_dir: Path = Path("dax_backtest/data/raw")
    bars_dir: Path = Path("dax_backtest/data/bars")
    bar: str = "1m"
    chunksize: int = 2_000_000


class StrategyConfig(BaseModel):
    name: str = "regime_rsi"
    regime_len: int = 200
    rsi_len: int = 2
    rsi_entry: float = 10.0
    rsi_exit: float = 50.0
    fast_ma: int = 50
    slow_ma: int = 200


class RiskConfig(BaseModel):
    atr_len: int = 14
    atr_stop: float = 3.0
    trailing_stop: Optional[float] = None
    risk_per_trade: Optional[float] = None
    fixed_contracts: int = 1


class ExecutionConfig(BaseModel):
    slippage_points: float = 0.0
    slippage_atr_frac: Optional[float] = None
    commission_per_trade: float = 0.0


class BacktestConfig(BaseModel):
    data: DataConfig = Field(default_factory=DataConfig)
    strategy: StrategyConfig = Field(default_factory=StrategyConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)
    start: Optional[str] = None
    end: Optional[str] = None
    initial_equity: float = 100_000.0


class GridConfig(BaseModel):
    base: BacktestConfig = Field(default_factory=BacktestConfig)
    grid: Dict[str, List[Any]]


class WalkForwardConfig(BaseModel):
    base: BacktestConfig = Field(default_factory=BacktestConfig)
    train_years: int = 3
    test_years: int = 1


def load_yaml_config(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}
