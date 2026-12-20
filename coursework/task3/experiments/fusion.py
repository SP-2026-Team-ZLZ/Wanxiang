"""Nested time validation for an experimental first-model / original blend."""
import numpy as np
import pandas as pd

from generalization import DAY, ROOT, references, run
import seven_day

# Prefer the unchanged first model on a tie.
FIXED = (1., .75, .5, .25, 0.)
DYNAMIC = (0., .25, 1., 4., np.inf)
NAMES = ["original", "first", "refined", "fixed", "dynamic"]


def calibrate(frame):
    original, first, _, threshold = references(frame)
    forecast = frame.nwp_ghi.to_numpy().reshape(-1, DAY).mean(1)
    observed = frame.lmd_ghi.to_numpy().reshape(-1, DAY).mean(1)
    scale = np.quantile(abs(forecast[1:] - observed[:-1]), .75)
    return original, first, max(scale, 1e-8), threshold


def candidates(model, x, yesterday):
    """x has shape (days, 96). All predictions are fractions of capacity."""
    original, (a, b), scale, _ = model
    gap = x.mean(1) * 1000 - yesterday
    base = (original * x).clip(0, 1)
    first = (x * (a + b * gap[:, None] / 1000)).clip(0, 1)
    ratio = (gap / scale) ** 2
    weights = [np.full_like(gap, w) for w in FIXED]
    weights += [1 / (1 + k * ratio) if np.isfinite(k) else np.zeros_like(gap)
                for k in DYNAMIC]
    weights = np.stack(weights)
    return base + weights[:, :, None] * (first - base), weights


def fit(train):
    """Use four expanding inner folds, pooled across sites, then refit."""
    loss = np.zeros(len(FIXED) + len(DYNAMIC))
    models = {}
    for site, frame in train.groupby("site"):
        x = frame.nwp_ghi.to_numpy().reshape(-1, DAY) / 1000
        y = (frame.power_mw / frame.capacity_mw).to_numpy().reshape(-1, DAY)
        observed = frame.lmd_ghi.to_numpy().reshape(-1, DAY).mean(1)
        for days in np.array_split(np.arange(len(x) // 2, len(x)), 4):
            model = calibrate(frame.iloc[:days[0] * DAY])
            pred, _ = candidates(model, x[days], observed[days - 1])
            loss += abs(pred - y[days]).sum(axis=(1, 2))
        models[site] = calibrate(frame)
    split = len(FIXED)
    return models, int(loss[:split].argmin()), split + int(loss[split:].argmin())


def forecast_pair(fitted, history, forecast):
    models, fixed, dynamic = fitted
    model = models[forecast.site.iloc[0]]
    x = forecast.nwp_ghi.to_numpy()[None, :] / 1000
    yesterday = history.sort_values("time").lmd_ghi.iloc[-DAY:].mean()
    pred, weights = candidates(model, x, yesterday)
    cap = forecast.capacity_mw.to_numpy()
    return pred[[len(FIXED) - 1, 0, fixed, dynamic], 0] * cap, weights[dynamic, 0]


def predict(fitted, history, forecast):
    return forecast_pair(fitted, history, forecast)[0][-1]


def evaluate(data):
    grid = pd.date_range("2025-01-01", periods=365 * DAY, freq="15min")
    if set(data.site) != {"A", "B", "C"}:
        raise ValueError("Expected three sites")
    rows = []
    for end in (70, 166, 262, 333):
        train = data[data.time < grid[end * DAY]]
        fitted = fit(train)
        models, fixed, dynamic = fitted
        print(end, "fixed alpha", FIXED[fixed], "dynamic k", DYNAMIC[dynamic - len(FIXED)])
        second = seven_day.fit(train)
        offsets, count = (1, 4) if end == 333 else (8, 12)
        for site, frame in data.groupby("site"):
            if not grid.equals(pd.DatetimeIndex(frame.time)):
                raise ValueError("Unexpected time grid")
            for offset in range(offsets):
                for i in range(count):
                    start = (end + offset + 8 * i) * DAY
                    block = frame.iloc[start:start + 8 * DAY]
                    history, target = block.iloc[:-DAY], block.iloc[-DAY:]
                    f = target[["site", "time", "capacity_mw", "nwp_ghi", "nwp_temp"]]
                    pair, alpha = forecast_pair(fitted, history, f)
                    pred = np.vstack([pair[:2], seven_day.predict(second, history, f), pair[2:]])
                    if pred.shape != (len(NAMES), DAY) or not np.isfinite(pred).all():
                        raise ValueError("Invalid forecast")
                    errors = abs(pred - target.power_mw.to_numpy()) / f.capacity_mw.to_numpy()
                    change = abs(target.lmd_ghi.mean() - history.lmd_ghi.iloc[-DAY:].mean())
                    rows.append(dict(end=end, site=site, offset=offset, date=f.time.iloc[0],
                                     large=change > models[site][-1], alpha=alpha,
                                     **dict(zip(NAMES, 100 * errors.mean(axis=1)))))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    table = evaluate(run.load(ROOT / "train.csv"))
    outer = table[table.end != 333]
    public = table[table.end == 333]
    if len(outer) != 864 or len(public) != 12 or outer.duplicated(["site", "date"]).any():
        raise ValueError("Unexpected evaluation layout")
    for key in ["end", "site", "large"]:
        print(outer.groupby(key)[NAMES + ["alpha"]].mean().round(5))
    scores = outer.groupby(["end", "offset"])[NAMES].mean()
    print(pd.DataFrame({"mean": scores.mean(), "worst_schedule": scores.max(),
                        "worst_site_day": outer[NAMES].max(),
                        "public": public[NAMES].mean()}).round(5))
    print("Dynamic wins by schedule (ties excluded)")
    print(scores.gt(scores.dynamic + 1e-10, axis=0).sum())
