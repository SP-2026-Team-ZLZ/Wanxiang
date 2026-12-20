"""Fixed-model backtest with 12 disjoint eight-day cases per site and start."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import run
import seven_day

DAY = 96
METHODS = ["original", "first", "matched", "refined"]


def references(train):
    x = train.nwp_ghi.to_numpy() / 1000
    y = (train.power_mw / train.capacity_mw).to_numpy()
    original = (x @ y) / (x @ x + 1)
    observed = train.lmd_ghi.to_numpy().reshape(-1, DAY).mean(axis=1)
    gap = x.reshape(-1, DAY).mean(axis=1)[1:] - observed[:-1] / 1000
    first = seven_day.fit_ridge(x[DAY:], y[DAY:], gap)
    matched = seven_day.fit_ridge(x[7 * DAY:], y[7 * DAY:], gap[6:])
    return original, first, matched, np.quantile(np.abs(np.diff(observed)), 0.75)


def evaluate(data):
    grid = pd.date_range("2025-01-01", periods=365 * DAY, freq="15min")
    if set(data.site) != {"A", "B", "C"}:
        raise ValueError("Expected three sites")
    rows = []
    # Freeze each model before the first history block, even for later offsets.
    for end in (70, 166, 262):
        prefix = data[data.time < grid[end * DAY]]
        models = seven_day.fit(prefix)
        for site, frame in data.groupby("site"):
            if not grid.equals(pd.DatetimeIndex(frame.time)):
                raise ValueError("Unexpected timestamps")
            original, (a, b), (c, d), threshold = references(prefix[prefix.site == site])
            for offset in range(8):
                for i in range(12):
                    start = (end + offset + 8 * i) * DAY
                    block = frame.iloc[start:start + 8 * DAY]
                    history, target = block.iloc[:-DAY], block.iloc[-DAY:]
                    f = target[["site", "time", "capacity_mw", "nwp_ghi", "nwp_temp"]]
                    x = f.nwp_ghi.to_numpy() / 1000
                    yesterday = history.lmd_ghi.iloc[-DAY:].mean()
                    gap = x.mean() - yesterday / 1000
                    cap = f.capacity_mw.to_numpy()
                    predictions = np.stack([
                        np.clip(x * original, 0, 1) * cap,
                        np.clip(x * (a + b * gap), 0, 1) * cap,
                        np.clip(x * (c + d * gap), 0, 1) * cap,
                        seven_day.predict(models, history, f),
                    ])
                    if predictions.shape != (len(METHODS), DAY) or not np.isfinite(predictions).all():
                        raise ValueError("Invalid forecast")
                    errors = 100 * np.mean(abs(predictions - target.power_mw.to_numpy()) / cap, axis=1)
                    # Observed change is an ex post label only.
                    large = abs(target.lmd_ghi.mean() - yesterday) > threshold
                    rows.append(dict(end=end, offset=offset, site=site, date=f.time.iloc[0],
                                     large=large, **dict(zip(METHODS, errors))))
    return pd.DataFrame(rows)


def main():
    results = evaluate(run.load(ROOT / "train.csv"))
    base = results[results.offset == 0]
    if len(base) != 108 or results.duplicated(["site", "date"]).any():
        raise ValueError("Unexpected sample layout")
    print("Primary schedule by training days, nMAE (%)")
    print(base.groupby("end")[METHODS].mean().round(4))
    print(base[METHODS].mean().round(4))
    scores = results.groupby(["end", "offset"])[METHODS].mean()
    print("All starts by training days, site and observed change")
    for key in ["end", "site", "large"]:
        print(results.groupby(key)[METHODS].mean().round(4))
    print(results.groupby("large").size())
    print(results[METHODS].mean().round(4))
    for name in METHODS[:-1]:
        gain = scores[name] - scores.refined
        print(name, "minus refined (pp):", gain.unstack().round(4))
        print("Positive schedules:", (gain > 0).sum(), "/", len(gain))
        print("Worst, best:", gain.min(), gain.max())
        print("Improved site-days:", (results.refined < results[name]).sum(), "/", len(results))


if __name__ == "__main__":
    main()
