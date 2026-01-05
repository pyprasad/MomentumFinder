from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Dict, List

import pandas as pd

from daxbt.experiments.runner import run_backtest_config
from daxbt.utils.config import WalkForwardConfig


def run_walk_forward(config: WalkForwardConfig, output_dir: Path) -> pd.DataFrame:
    output_dir.mkdir(parents=True, exist_ok=True)
    base = config.base
    start_year = pd.Timestamp(base.start).year if base.start else None
    end_year = pd.Timestamp(base.end).year if base.end else None
    if start_year is None or end_year is None:
        raise ValueError("Walk-forward requires base.start and base.end to be set")

    results: List[Dict[str, float]] = []
    current_start = start_year
    while current_start + config.train_years + config.test_years - 1 <= end_year:
        train_end = current_start + config.train_years - 1
        test_start = train_end + 1
        test_end = test_start + config.test_years - 1

        test_config = base.model_copy(
            update={
                "start": f"{test_start}-01-01",
                "end": f"{test_end}-12-31",
            }
        )

        run_id = f"{test_start}_{test_end}"
        run_dir = output_dir / run_id
        result = run_backtest_config(test_config, run_dir)
        results.append({"run_id": run_id, "test_start": test_start, "test_end": test_end, **result.stats})
        current_start = current_start + config.test_years

    df = pd.DataFrame(results)
    df.to_csv(output_dir / "walkforward_results.csv", index=False)
    return df
