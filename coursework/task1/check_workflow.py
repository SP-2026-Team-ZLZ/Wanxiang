"""Verify both rolling splits against station00 and the official score tables."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "coursework/task1/results"
MODELS = ["SeasonalNaive", "AutoRidge"]
STEP = pd.Timedelta(minutes=15)


def check(directory=RESULTS, models=MODELS):
    raw = pd.read_csv(ROOT / "packages/energy-expert/dataset/PVOD/station00.csv",
                      parse_dates=["date_time"])
    power = raw.sort_values("date_time").drop_duplicates("date_time").set_index("date_time").power
    power = power.iloc[-15802:]
    grid = pd.date_range("2018-12-31 01:30", periods=15802, freq=STEP)
    pd.testing.assert_index_equal(power.index, grid, check_names=False)
    meta = json.loads((directory / "selection.json").read_text(encoding="utf8"))
    for key, pos in zip(("train_end", "validation_start", "validation_end",
                         "test_start", "test_end"), (9480, 9481, 12640, 12641, -1)):
        if pd.Timestamp(meta["boundaries"][key]) != grid[pos]:
            raise ValueError(key)
    validation = pd.read_csv(directory / "validation_scores.csv").set_index("model")
    ranking = validation.sort_values(["mae", "model"]).index.tolist()
    if ranking != meta["selected_models"] or set(ranking) != set(models):
        raise ValueError("Validation selection mismatch")
    scores = pd.read_csv(directory / "test_comparison_scores.csv").set_index("model")
    test = pd.read_csv(directory / "test_comparison_forecasts.csv")
    test = test[test.model.isin(models)].copy()
    for model in models:
        valid = pd.read_csv(directory / f"validation_{model}.csv")
        for start, frame, table in [(9481, valid, validation),
                                    (12641, test[test.model == model], scores)]:
            times = grid[start:start + 32 * 96]
            f = frame.sort_values("ds")
            if set(f.unique_id) != {"PVOD"} or set(f.model) != {model}:
                raise ValueError("Unexpected station or model")
            np.testing.assert_array_equal(pd.to_datetime(f.ds), times)
            np.testing.assert_array_equal(f.lead, np.tile(np.arange(1, 97), 32))
            np.testing.assert_array_equal(pd.to_datetime(f.origin), times[::96].repeat(96) - STEP)
            np.testing.assert_allclose(f.y, power.loc[times], rtol=0, atol=1e-12)
            if not np.isfinite(f[["y", "y_pred"]]).all().all():
                raise ValueError("Non-finite power")
            if model == "SeasonalNaive":
                np.testing.assert_allclose(f.y_pred, power.loc[times - 96 * STEP])
            err = f.y_pred - f.y
            np.testing.assert_allclose([err.abs().mean(), np.sqrt((err**2).mean())],
                                       table.loc[model, ["mae", "rmse"]].astype(float))
    print("Verified 32 x 96 validation and test points per model:", ranking)
    return test


if __name__ == "__main__":
    check()
