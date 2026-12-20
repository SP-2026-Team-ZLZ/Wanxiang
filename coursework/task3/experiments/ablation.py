"""Replay the five initial methods and the refined solution on the same public validation cases."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import run
import seven_day

DAY = 96
MODELS = ["naive", "original", "no_history", "forecast_only", "full", "refined"]


def controls(train, forecast):
    """Original student ridge, matched-date ablation and forecast-only interaction."""
    x = train.nwp_ghi.to_numpy() / 1000
    y = (train.power_mw / train.capacity_mw).to_numpy()
    f = forecast.nwp_ghi.to_numpy() / 1000

    def ridge(a, b):
        return (a @ b) / (a @ a + 1.0)

    original = ridge(x, y) * f
    # Match the initial one-day model: exclude the first day even when no lag is required.
    x, y = x[DAY:], y[DAY:]
    reduced = ridge(x, y) * f
    daily = x.reshape(-1, DAY).mean(axis=1)
    design = np.column_stack((x, x * daily.repeat(DAY)))
    b = np.linalg.solve(design.T @ design + np.eye(2), design.T @ y)
    forecast_only = f * (b[0] + b[1] * f.mean())
    return np.clip(np.column_stack((original, reduced, forecast_only)), 0, 1) * (
        forecast.capacity_mw.to_numpy()[:, None]
    )


def main():
    data = run.load(ROOT / "train.csv")
    grid = pd.date_range("2025-01-01", periods=365 * DAY, freq="15min")
    if set(data.site) != {"A", "B", "C"}:
        raise ValueError("Unexpected sites")
    cutoff = grid[-32 * DAY]
    train = data[data.time < cutoff]
    cases, labels, predictions = [], [], []
    for site, frame in data.groupby("site"):
        if not grid.equals(pd.DatetimeIndex(frame.time)):
            raise ValueError(f"Unexpected time grid at {site}")
        prefix = train[train.site == site]
        tail = frame[frame.time >= cutoff]
        for i in range(4):
            block = tail.iloc[i * 8 * DAY:(i + 1) * 8 * DAY]
            target = block.iloc[-DAY:]
            forecast = target[["site", "time", "capacity_mw", "nwp_ghi", "nwp_temp"]]
            cid = f"{site}{i + 1:02d}"
            cases.append((cid, block.iloc[:-DAY], forecast))
            predictions.append(controls(prefix, forecast))
            labels.append(target[["site", "time", "capacity_mw", "power_mw"]].assign(case_id=cid))

    points = pd.concat(labels, ignore_index=True)
    points[MODELS[1:4]] = np.vstack(predictions)
    for name in ("naive", "full"):
        replay = run.replay(train, cases, naive=name == "naive")
        keys = ["case_id", "time"]
        pd.testing.assert_frame_equal(points[keys], replay[keys])
        points[name] = replay.prediction_mw

    models = seven_day.fit(train)
    points["refined"] = np.concatenate([seven_day.predict(models, h, f) for _, h, f in cases])
    if not np.isfinite(points[MODELS]).all().all() or not points.capacity_mw.gt(0).all():
        raise ValueError("Invalid predictions or capacity")
    errors = points[MODELS].sub(points.power_mw, axis=0).abs().div(points.capacity_mw, axis=0) * 100
    scores = errors.groupby(points.site).mean().T
    scores["mean"] = scores.mean(axis=1)
    baseline = pd.read_csv(ROOT / "results/baseline.csv").set_index("model")
    np.testing.assert_allclose(scores.loc[["naive", "original"]],
                               baseline.loc[["SeasonalNaive", "solution"]], atol=0.00005, rtol=0)
    by_case = errors.groupby([points.site, points.time.dt.date.rename("date")]).mean()
    print("nMAE (%)")
    print(scores.round(6).to_string())
    print(by_case.round(6).to_string())
    print(by_case.groupby(level="date").mean().round(6).to_string())
    points.to_csv(ROOT / "results/ablation_predictions.csv", index=False)


if __name__ == "__main__":
    main()
