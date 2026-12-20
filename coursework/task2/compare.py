"""Join the official forecasts to T04 labels and reproduce scene metrics."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
sys.path.insert(0, str(HERE.parent / "task1"))
from check_workflow import MODELS, STEP, check


def compare():
    first = check()
    models = [*MODELS, "AutoLasso", "AutoLinearRegression"]
    test = check(OUT, models)
    keys = ["unique_id", "origin", "ds", "lead", "model"]
    common = test[test.model.isin(MODELS)]
    pd.testing.assert_frame_equal(first.set_index(keys).sort_index(),
                                  common.set_index(keys).sort_index(),
                                  rtol=1e-9, atol=1e-10)
    scenes = pd.read_csv(OUT / "scenarios.csv", parse_dates=["forecast_start"])
    scenes = scenes.sort_values("forecast_start")
    np.testing.assert_array_equal(scenes.window_id, np.arange(1, 33))
    np.testing.assert_array_equal(pd.to_datetime(scenes.origin) + STEP, scenes.forecast_start)
    np.testing.assert_array_equal(pd.to_datetime(scenes.forecast_end),
                                  scenes.forecast_start + 95 * STEP)
    scenes = scenes[["origin", "forecast_start", "window_id", "scene"]]
    test["forecast_start"] = pd.to_datetime(test.origin) + STEP
    points = test.merge(scenes, on=["origin", "forecast_start"], how="outer",
                        validate="many_to_one")
    if points.isna().any().any() or set(points.scene) != {"low_variation", "high_variation"}:
        raise ValueError("Unmatched windows or unexpected labels")
    error = points.y_pred - points.y
    points["absolute_error"] = error.abs()
    points["squared_error"] = error**2
    summary = points.groupby(["scene", "model"], as_index=False).agg(
        n_windows=("origin", "nunique"), n_points=("ds", "size"),
        mae=("absolute_error", "mean"), rmse=("squared_error", "mean"))
    summary["rmse"] = np.sqrt(summary.rmse)
    if len(summary) != 2 * len(models) or not (summary.n_windows * 96 == summary.n_points).all():
        raise ValueError("Incomplete scene or horizon")
    points.sort_values(keys).to_csv(OUT / "scene_forecasts.csv", index=False)
    summary.to_csv(OUT / "scene_scores.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    compare()
