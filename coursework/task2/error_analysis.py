"""Rank frozen test errors and diagnose selected windows without tuning models.

Run from the repository root with python coursework/task2/error_analysis.py.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

COURSE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COURSE))
from common.analysis_utils import BLUE, GREEN, INK, ORANGE, configure_plots, plt, provenance, save_figure

MODELS = ["SeasonalNaive", "AutoRidge", "AutoLasso", "AutoLinearRegression"]


def summarize(points):
    required = ["window_id", "model", "ds", "origin", "scene", "y", "y_pred", "lead"]
    if not set(required).issubset(points):
        raise ValueError("Missing forecast columns")
    points = points.copy()
    for field in ("ds", "origin"):
        points[field] = pd.to_datetime(points[field])
    if points[required].isna().any().any() or not np.isfinite(points[["y", "y_pred"]]).all().all():
        raise ValueError("Missing or non-finite forecast values")
    if points.duplicated(["window_id", "model", "ds"]).any():
        raise ValueError("Duplicate forecast keys")
    if set(points.model) != set(MODELS):
        raise ValueError("Expected the four frozen comparison models")
    for wid, block in points.groupby("window_id"):
        if block.origin.nunique() != 1 or block.scene.nunique() != 1:
            raise ValueError(f"Inconsistent metadata in window {wid}")
        target = pd.date_range(block.origin.iloc[0] + pd.Timedelta(minutes=15), periods=96, freq="15min")
        for _, frame in block.groupby("model"):
            frame = frame.sort_values("ds")
            if len(frame) != 96 or not pd.DatetimeIndex(frame.ds).equals(target):
                raise ValueError(f"Incomplete time grid in window {wid}")
            np.testing.assert_array_equal(frame.lead, np.arange(1, 97))
        truth = block.pivot(index="ds", columns="model", values="y")
        if not np.allclose(truth, truth.iloc[:, :1], rtol=0, atol=1e-12):
            raise ValueError("Methods have different truth values")
    points["error"] = points.y_pred - points.y
    points["abs_error"] = points.error.abs()
    points["square_error"] = points.error ** 2
    result = points.groupby(["window_id", "origin", "scene", "model"], as_index=False).agg(
        start=("ds", "min"), end=("ds", "max"), n_points=("ds", "size"),
        mae=("abs_error", "mean"), mse=("square_error", "mean"), bias=("error", "mean"))
    result["rmse"] = np.sqrt(result.pop("mse"))
    return result


def select_windows(scores):
    """Two largest MAEs of the validation-selected model, ties by window ID."""
    ranked = scores[scores.model.eq("AutoRidge")].sort_values(["mae", "window_id"], ascending=[False, True])
    if len(ranked) < 2:
        raise ValueError("Need at least two windows")
    return ranked.head(2).window_id.astype(int).tolist()


def analyze():
    from compare import compare
    compare()  # Recheck original labels, models, metrics and task-1 agreement.
    result_dir = COURSE / "task2/results"
    forecasts = result_dir / "scene_forecasts.csv"
    weather_path = COURSE.parent / "packages/energy-expert/dataset/PVOD/station00.csv"
    points = pd.read_csv(forecasts, parse_dates=["ds", "origin"])
    raw = pd.read_csv(weather_path, parse_dates=["date_time"]).sort_values("date_time").drop_duplicates("date_time").set_index("date_time")
    scores = summarize(points)
    if set(scores.window_id) != set(range(1, 33)):
        raise ValueError("Expected all 32 test windows")
    scores.to_csv(result_dir / "error_windows.csv", index=False)
    chosen = select_windows(scores)
    diagnostics = []
    for wid in chosen:
        part = points[(points.window_id == wid) & points.model.eq("AutoRidge")].sort_values("ds")
        weather = raw.loc[part.ds]
        previous = raw.loc[part.ds - pd.Timedelta(days=1)]
        np.testing.assert_allclose(part.y, weather.power, rtol=0, atol=1e-12)
        row = scores[(scores.window_id == wid) & scores.model.eq("AutoRidge")].iloc[0]
        diagnostics.append({"window_id": wid, "scene": row.scene, "start": row.start, "end": row.end,
            "current_power_mean": weather.power.mean(), "previous_power_mean": previous.power.mean(),
            "nwp_ghi_mean": weather.nwp_globalirrad.mean(), "observed_ghi_mean": weather.lmd_totalirrad.mean(),
            "previous_observed_ghi_mean": previous.lmd_totalirrad.mean(),
            "ghi_bias": (weather.nwp_globalirrad - weather.lmd_totalirrad).mean(),
            "mae": row.mae, "bias": row.bias})
    diagnostics = pd.DataFrame(diagnostics)
    diagnostics.to_csv(result_dir / "error_cases.csv", index=False)
    configure_plots()
    fig, ax = plt.subplots(figsize=(10, 3.7))
    for scene, color, label in [("low_variation", BLUE, "低波动"), ("high_variation", ORANGE, "高波动")]:
        part = scores[scores.model.eq("AutoRidge") & scores.scene.eq(scene)]
        ax.scatter(part.window_id, part.mae, label=label, color=color, s=35)
    for wid in chosen:
        row = scores[scores.model.eq("AutoRidge") & scores.window_id.eq(wid)].iloc[0]
        ax.annotate(f"窗口 {wid}", (wid, row.mae), xytext=(5, 8), textcoords="offset points", color=INK)
    ax.set(xlabel="测试窗口编号", ylabel="AutoRidge MAE（原始 power 标度）", ylim=(0, .85))
    ax.grid(axis="y", color="#e7edf2")
    ax.legend(frameon=False)
    save_figure(fig, COURSE / "figures/task2/error-ranking.png")
    for wid in chosen:
        part = points[points.window_id.eq(wid)].sort_values("ds")
        truth = part[part.model.eq("AutoRidge")]
        weather = raw.loc[truth.ds]
        hours = np.arange(96) / 4
        fig, axes = plt.subplots(2, 1, figsize=(10, 6.0), sharex=True)
        axes[0].plot(hours, truth.y, label="实测功率", color=INK, lw=2.3)
        for model, color in [("SeasonalNaive", ORANGE), ("AutoRidge", GREEN), ("AutoLinearRegression", BLUE)]:
            axes[0].plot(hours, part[part.model.eq(model)].y_pred, label=model, color=color, lw=1.7)
        axes[1].plot(hours, weather.lmd_totalirrad, label="当窗实测辐照度", color=INK)
        axes[1].plot(hours, raw.loc[truth.ds-pd.Timedelta(days=1)].lmd_totalirrad, label="前一日同期实测", color=ORANGE, ls="--")
        axes[1].plot(hours, weather.nwp_globalirrad, label="当窗预报辐照度", color=BLUE, alpha=.8)
        axes[0].set_ylabel("功率（原始 power 标度）")
        axes[1].set(xlabel="距首个预测点的小时数", ylabel="辐照度（W/m²）", xticks=np.arange(0, 25, 4))
        for ax in axes:
            ax.grid(color="#e7edf2")
            ax.legend(frameon=False, fontsize=9, ncol=2)
        fig.suptitle(f"窗口 {wid}　{truth.ds.min():%Y-%m-%d %H:%M} 至 {truth.ds.max():%m-%d %H:%M}", weight="bold")
        fig.tight_layout()
        save_figure(fig, COURSE / f"figures/task2/error-window-{wid:02d}.png")
    provenance(result_dir / "error_analysis_manifest.json", [forecasts, weather_path, result_dir / "selection.json"],
        {"selection": "two largest AutoRidge window MAEs, tie by window_id", "selected_windows": chosen,
         "purpose": "post-hoc explanation only", "horizon": 96, "power_unit": "original power scale"},
        code_files=[Path(__file__), COURSE / "task2/compare.py", COURSE / "task1/check_workflow.py"])
    print("Selected windows", chosen)
    print(diagnostics.to_string(index=False))
    return scores, diagnostics


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    analyze()
