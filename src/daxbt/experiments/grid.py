from __future__ import annotations

from itertools import product
from pathlib import Path
from typing import Dict, List

import pandas as pd

from daxbt.experiments.runner import run_backtest_config
from daxbt.utils.config import BacktestConfig, GridConfig
from daxbt.utils.params import set_nested


def run_grid(config: GridConfig, output_dir: Path) -> pd.DataFrame:
    output_dir.mkdir(parents=True, exist_ok=True)
    keys = list(config.grid.keys())
    values = list(config.grid.values())
    results: List[Dict[str, float]] = []

    for combination in product(*values):
        run_config = config.base
        for key, value in zip(keys, combination):
            run_config = set_nested(run_config, key, value)
        run_id = "_".join(f"{k.replace('.', '-')}-{v}" for k, v in zip(keys, combination))
        run_dir = output_dir / run_id
        result = run_backtest_config(run_config, run_dir)
        record = {"run_id": run_id, **{k: v for k, v in zip(keys, combination)}, **result.stats}
        results.append(record)

    df = pd.DataFrame(results)
    df.to_csv(output_dir / "grid_results.csv", index=False)
    return df
