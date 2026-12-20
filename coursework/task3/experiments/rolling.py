"""Expanding-prefix evaluation. Use --plot to regenerate the report figure."""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import run
import seven_day

CONFIGS = {"one_day": (0., 0.), "weighted": (.25, 0.), "damped": (0., 5.),
           "refined": (seven_day.DECAY, seven_day.DAMPING)}


def evaluate(data):
    rows = []
    for site, frame in data.groupby("site"):
        grid = pd.date_range("2025-01-01", periods=365 * 96, freq="15min")
        if not grid.equals(pd.DatetimeIndex(frame.time)):
            raise ValueError(f"Unexpected grid at {site}")
        x = frame.nwp_ghi.to_numpy().reshape(-1, 96) / 1000
        y = (frame.power_mw / frame.capacity_mw).to_numpy().reshape(-1, 96)
        observed = frame.lmd_ghi.to_numpy().reshape(-1, 96).mean(axis=1)
        history = np.lib.stride_tricks.sliding_window_view(observed[:-1], 7)
        # Row d-7 uses observations from d-7 to d-1 only.
        gaps = {name: seven_day.history_gap(x[7:].mean(axis=1) * 1000, history, *params)
                for name, params in CONFIGS.items()}
        for end in range(93, 334, 30):
            days = np.arange(end, end + 30) if end < 333 else np.arange(340, 365, 8)
            train_x, train_y = x[7:end].ravel(), y[7:end].ravel()
            fold = "public" if end == 333 else str(grid[end * 96].date())
            scores = {}
            for name, gap in gaps.items():
                a, b = seven_day.fit_ridge(train_x, train_y, gap[:end - 7])
                pred = x[days] * (a + b * gap[days - 7])[:, None]
                scores[name] = 100 * np.abs(pred.clip(0, 1) - y[days]).mean(axis=1)
            for i, day in enumerate(days):
                rows.append(dict(site=site, fold=fold, date=grid[day * 96],
                                 **{name: values[i] for name, values in scores.items()}))
    return pd.DataFrame(rows)


def plot(rolling, public):
    import matplotlib.pyplot as plt

    colors = ["#536C87", "#078377"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [1.7, 1]})
    means = rolling.groupby("fold")[["one_day", "refined"]].mean()
    gain = means.one_day - means.refined
    ax, right = axes
    ax.bar(range(8), gain, color=np.where(gain >= 0, colors[1], "#CC632F"), width=.65)
    ax.axhline(0, color="#506275", lw=.9)
    ax.set_xticks(range(8), [pd.Timestamp(t).strftime("%b %d") for t in gain.index], rotation=35)
    ax.set(xlabel="Start of 30-day window", ylabel="nMAE reduction (percentage points)")
    ax.set_title("A    Rolling validation", loc="left", weight="bold")
    sites = public.groupby("site")[["one_day", "refined"]].mean()
    for j, name in enumerate(["one_day", "refined"]):
        bars = right.bar(np.arange(3) + (j - .5) * .36, sites[name], .36,
                         color=colors[j], label=["One day", "Refined"][j])
        right.bar_label(bars, fmt="%.3f", fontsize=8, padding=3)
    right.set_xticks(range(3), ["Site " + s for s in sites.index])
    right.set_ylim(0, 2.4)
    right.set_ylabel("nMAE (%)")
    right.set_title("B    December validation", loc="left", weight="bold")
    right.legend(frameon=False, ncol=2, fontsize=9, loc="upper center")
    for panel in axes:
        panel.spines[["top", "right"]].set_visible(False)
        panel.grid(axis="y", color="#e3e9ef")
        panel.set_axisbelow(True)
        panel.tick_params(labelsize=9)
    fig.tight_layout(w_pad=2)
    out = ROOT.parent / "figures/task3"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "rolling.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    table = evaluate(run.load(ROOT / "train.csv"))
    rolling = table[table.fold != "public"]
    public = table[table.fold == "public"]
    for name, data in [("Rolling", rolling), ("December", public)]:
        print(name, len(data), "site-days")
        means = data.groupby("site")[list(CONFIGS)].mean()
        means.loc["mean"] = means.mean()
        print(means.round(6))
        print("Improved site-days:", (data.refined < data.one_day).sum())
    print(rolling.groupby("fold")[list(CONFIGS)].mean().round(6))
    if args.plot:
        plot(rolling, public)
