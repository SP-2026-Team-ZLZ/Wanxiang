"""Reconstruct the selected station00 models and run fixed-feature diagnostics."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Lasso, LinearRegression, Ridge

from compare import MODELS, OUT, STEP, check

ROOT = Path(__file__).resolve().parents[2]
H, CONTEXT, START, WINDOWS = 96, 672, 12641, 32
N = H * WINDOWS
MODELS4 = [*MODELS, "AutoLasso", "AutoLinearRegression"]


def inputs():
    # check() also validates the split, all forecast keys and actuals against station00.
    test = check(OUT, MODELS4)
    curves = test.pivot(index="ds", columns="model", values="y_pred").sort_index()
    scenes = pd.read_csv(OUT / "scenarios.csv", parse_dates=["origin"]).sort_values("origin")
    np.testing.assert_array_equal(scenes.window_id, np.arange(1, WINDOWS + 1))
    np.testing.assert_array_equal(scenes.origin + STEP, pd.to_datetime(curves.index[::H]))
    if set(scenes.scene) != {"low_variation", "high_variation"}:
        raise ValueError("Unexpected scenario labels")
    raw = pd.read_csv(ROOT / "packages/energy-expert/dataset/PVOD/station00.csv")
    power = raw.sort_values("date_time").drop_duplicates("date_time").power.iloc[-15802:]
    return power.reset_index(drop=True), curves, scenes.scene.to_numpy()


def differences(y):
    return y.diff().diff(H).dropna()


def forecast(history, weights):
    """One complete window. All inputs end at the forecast origin."""
    u = differences(history)
    mu, scale = u.mean(), u.std(ddof=0)
    z = (u - mu) / scale
    daily = z.iloc[-H:].to_numpy()
    rolling = z.rolling(H).mean().iloc[-H:].to_numpy()
    e = z.ewm(alpha=0.9, adjust=False).mean().iloc[-1]
    increments = []
    for d, r in zip(daily, rolling):
        v = weights["d"] * d + weights["e"] * e + weights["r"] * r
        increments.append(v * scale + mu)
        e = 0.9 * v + 0.1 * e  # Feed back the prediction, never the next actual.
    offset = history.iloc[-1] - history.iloc[-H - 1]
    return history.iloc[-H:].to_numpy() + offset + np.cumsum(increments)


def reconstruct(power, log, features, estimator):
    y = np.log1p(power) if log else power
    u = differences(y.iloc[:START])
    z = (u - u.mean()) / u.std(ddof=0)
    design = pd.DataFrame({
        "d": z.shift(H),
        "e": z.shift(1).ewm(alpha=0.9, adjust=False).mean(),
        "r": z.shift(H).rolling(H, min_periods=1).mean(),
    })[list(features)].dropna()
    target = z.loc[design.index]
    estimator.fit(design, target)
    weights = dict.fromkeys("der", 0.0)
    weights.update(zip(features, estimator.coef_))
    fit = dict(log=log, features=features, alpha=getattr(estimator, "alpha", 0),
               lasso_threshold=(design.T @ target).abs().max() / len(target), **weights)
    pred = np.concatenate([
        forecast(y.iloc[i - CONTEXT:i], weights) for i in range(START, START + N, H)
    ])
    return (np.expm1(pred) if log else pred), fit


def experiments(power, curves):
    params = json.loads((OUT / "selection.json").read_text(encoding="utf8"))["tuning_logs"]
    ridge = params["AutoRidge"][0]["best_config"]["model_params"]
    lasso = params["AutoLasso"][0]["best_config"]["model_params"]
    specs = [
        ("AutoRidge", False, "d", Ridge(**ridge)),
        ("AutoLasso", False, "e", Lasso(**lasso)),
        ("AutoLinearRegression", True, "der", LinearRegression(fit_intercept=False)),
        ("raw_d_lasso", False, "d", Lasso(**lasso)),
        ("log_der_ridge", True, "der", Ridge(**ridge)),
        ("log_der_lasso", True, "der", Lasso(**lasso)),
    ]
    for log, keys in [(False, "d"), (False, "e"), (False, "der"),
                      (True, "d"), (True, "de"), (True, "dr")]:
        name = f"{'log' if log else 'raw'}_{keys}_ols"
        specs.append((name, log, keys, LinearRegression(fit_intercept=False)))

    yesterday = power.iloc[START-H:START-H+N].to_numpy()
    earlier = power.iloc[START-2*H:START-2*H+N].to_numpy()
    predictions = {"SeasonalNaive": yesterday}
    fits = {}
    for name, log, features, estimator in specs:
        predictions[name], fits[name] = reconstruct(power, log, features, estimator)
    for name in MODELS4:
        diff = np.abs(predictions[name] - curves[name].to_numpy())
        np.testing.assert_allclose(diff, 0, rtol=0, atol=1e-12, err_msg=name)
        print(f"{name}: max reconstruction error {diff.max():.3g}")
    predictions["mean2"] = (yesterday + earlier) / 2
    predictions["geometric2"] = np.sqrt((1 + yesterday) * (1 + earlier)) - 1
    predictions["clip_ols"] = np.maximum(predictions["AutoLinearRegression"], 0)
    # These identities depend on the zero-power boundaries in this particular split.
    weight = -fits["AutoRidge"]["d"]
    np.testing.assert_allclose(predictions["AutoRidge"], (1-weight)*yesterday + weight*earlier,
                               atol=1e-12, rtol=0)
    for name in ("AutoLasso", "raw_e_ols"):
        np.testing.assert_allclose(predictions[name], yesterday, atol=1e-12, rtol=0)
    return predictions, fits


def evaluate(power, predictions, fits, scenes):
    actual = power.iloc[START:START+N].to_numpy()
    low = np.repeat(scenes == "low_variation", H)
    groups = {"all": np.ones(N, dtype=bool), "low": low, "high": ~low,
              "zero": actual == 0, "positive": actual > 0, "last24": np.arange(N) % H >= 72}
    rows = []
    for name, pred in predictions.items():
        for group, mask in groups.items():
            e = (pred - actual)[mask]
            rows.append(dict(model=name, group=group, n=len(e), mae=np.abs(e).mean(),
                             rmse=np.sqrt(np.mean(e**2)), bias=e.mean(),
                             above_1=(np.abs(e) > 1).sum(), above_2=(np.abs(e) > 2).sum(),
                             above_3=(np.abs(e) > 3).sum(), negative=(pred[mask] < -1e-8).sum()))
    metrics = pd.DataFrame(rows)
    windows = pd.DataFrame({"window_id": np.arange(1, WINDOWS + 1), "scene": scenes})
    earlier = power.iloc[START-2*H:START-2*H+N].to_numpy()
    for name in ["SeasonalNaive", "AutoRidge", "AutoLinearRegression", "lag2"]:
        pred = earlier if name == "lag2" else predictions[name]
        e = (pred - actual).reshape(-1, H)
        windows[name + "_mae"] = np.abs(e).mean(axis=1)
        windows[name + "_mse"] = (e**2).mean(axis=1)

    # With zero endpoints the integrated rolling feature is a second daily difference.
    coef = fits["AutoLinearRegression"]
    totals = np.log1p(power.iloc[START-3*H:START+N-H].to_numpy()).reshape(-1, H).sum(axis=1)
    windows["ols_end"] = predictions["AutoLinearRegression"][H-1::H]
    windows["ols_end_formula"] = np.expm1(coef["r"] * np.diff(totals, 2) / (H * (1-coef["e"])))
    np.testing.assert_allclose(windows.ols_end, windows.ols_end_formula, atol=1e-12, rtol=0)

    for group, part in windows.groupby("scene"):
        print(group, "lag2 closer:", (part.lag2_mae < part.SeasonalNaive_mae).sum())
        for name in ("SeasonalNaive", "AutoRidge"):
            mse = part[name + "_mse"]
            rmse = np.sqrt((mse.sum() - mse) / (len(part) - 1))
            windows.loc[part.index, name + "_rmse_without_window"] = rmse
    return metrics, windows


def plot_examples(power, predictions):
    """Show opposite effects of averaging and the accumulated OLS offset."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    fig.subplots_adjust(left=.06, right=.98, bottom=.20, top=.76, wspace=.09)
    actual = power.iloc[START:START+N].to_numpy()
    for ax, wid, title in zip(axes, [2, 9, 4],
                              ["Averaging helps", "Averaging hurts", "Late forecast offset"]):
        segment = slice((wid - 1) * H, wid * H)
        ax.plot(actual[segment], color="#182636", lw=1.6, label="Observed")
        ax.plot(predictions["SeasonalNaive"][segment], color="#3577b5", ls="--",
                lw=1.25, label="SeasonalNaive")
        ax.plot(predictions["AutoRidge"][segment], color="#c65815", lw=1.25, label="AutoRidge")
        if wid == 4:
            ax.plot(predictions["AutoLinearRegression"][segment], color="#00866d",
                    lw=1.25, label="AutoLinearRegression")
            ax.annotate("−0.215", xy=(94, -.215), xytext=(83, 1.2), ha="center",
                        arrowprops={"arrowstyle": "->", "color": "#00866d"}, color="#00866d")
        ax.set_title(f"Window {wid}  |  {title}", fontsize=11)
        ax.set_xticks([0, 25, 49, 73, 95], ["17:45", "00:00", "06:00", "12:00", "17:30"])
        ax.tick_params(labelsize=9)
        ax.grid(axis="y", alpha=.2)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Power (source units)")
    fig.legend(*axes[-1].get_legend_handles_labels(), loc="upper center", ncol=4, frameon=False)
    fig.supxlabel("Station00   /   Target time (15-minute steps)", fontsize=10)
    path = ROOT / "coursework/figures/task2/task2-mechanisms.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=300)
    plt.close(fig)


def main():
    power, curves, scenes = inputs()
    predictions, fits = experiments(power, curves)
    metrics, windows = evaluate(power, predictions, fits, scenes)
    for size in (9481, START):
        d = power.iloc[:size].diff()
        print(size, "lag-96 correlation after differencing:", d.diff(H).autocorr(H))
    dest = OUT / "mechanisms"
    dest.mkdir(exist_ok=True)
    coefficients = pd.DataFrame.from_dict(fits, orient="index").rename_axis("model").reset_index()
    for name, frame in [("metrics", metrics), ("windows", windows), ("coefficients", coefficients)]:
        # Normalize signed zero to make regenerated tables stable across platforms.
        cols = frame.select_dtypes("float").columns
        frame[cols] = frame[cols].round(10) + 0.0
        frame.to_csv(dest / f"{name}.csv", index=False, float_format="%.10f", lineterminator="\n")
    plot_examples(power, predictions)


if __name__ == "__main__":
    main()
