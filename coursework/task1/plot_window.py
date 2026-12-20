"""Plot a complete chronological test window from Task 1 rolling forecasts."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = (
    REPO_ROOT / "coursework" / "task1" / "results" / "test_comparison_forecasts.csv"
)
DEFAULT_OUTPUT_DIR = REPO_ROOT / "coursework" / "figures" / "task1"
DEFAULT_MODELS = ("SeasonalNaive", "AutoRidge")
REQUIRED_COLUMNS = {"unique_id", "ds", "y", "y_pred", "origin", "lead", "model"}

MODEL_STYLES = {
    "SeasonalNaive": {"color": "#0072B2", "linestyle": "--", "linewidth": 1.8},
    "AutoRidge": {"color": "#D55E00", "linestyle": "-", "linewidth": 1.9},
}
FALLBACK_COLORS = ("#009E73", "#CC79A7", "#E69F00", "#56B4E9")


def load_window_data(
    csv_path: Path,
    models: tuple[str, ...],
    horizon: int,
    window_index: int,
    unique_id: str | None = None,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Load forecasts and extract the requested 1-based complete test window."""
    if horizon < 1:
        raise ValueError("horizon must be a positive integer")
    if window_index < 1:
        raise ValueError("window must be a 1-based positive integer")
    if not csv_path.is_file():
        raise FileNotFoundError(f"Forecast CSV not found: {csv_path}")

    df = pd.read_csv(csv_path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns in {csv_path}: {sorted(missing)}")

    df["unique_id"] = df["unique_id"].astype(str)
    df["model"] = df["model"].astype(str)
    df["ds"] = pd.to_datetime(df["ds"], errors="raise")
    df["origin"] = pd.to_datetime(df["origin"], errors="raise")
    df["lead"] = pd.to_numeric(df["lead"], errors="raise").astype(int)
    df["y"] = pd.to_numeric(df["y"], errors="raise")
    df["y_pred"] = pd.to_numeric(df["y_pred"], errors="raise")

    if unique_id is not None:
        df = df.loc[df["unique_id"] == unique_id].copy()
        if df.empty:
            raise ValueError(f"No rows found for unique_id={unique_id!r}")

    available_models = set(df["model"].unique())
    missing_models = [m for m in models if m not in available_models]
    if missing_models:
        raise ValueError(
            f"Models not found: {missing_models}; available: {sorted(available_models)}"
        )

    subset = df.loc[df["model"].isin(models)].copy()
    expected_leads = np.arange(1, horizon + 1, dtype=int)
    candidate_keys = (
        subset[["origin", "unique_id"]]
        .drop_duplicates()
        .sort_values(["origin", "unique_id"])
        .itertuples(index=False, name=None)
    )

    complete_windows: list[tuple[pd.Timestamp, str, pd.DataFrame]] = []
    grouped = subset.groupby(["origin", "unique_id"], sort=False)

    for origin, uid in candidate_keys:
        block = grouped.get_group((origin, uid))
        ref_ds: pd.Series | None = None
        ref_y: np.ndarray | None = None
        model_preds: dict[str, np.ndarray] = {}
        is_complete = True

        for model in models:
            m_df = block.loc[block["model"] == model].sort_values(["lead", "ds"])
            if len(m_df) != horizon:
                is_complete = False
                break
            leads = m_df["lead"].to_numpy(dtype=int)
            y_vals = m_df["y"].to_numpy(dtype=float)
            pred_vals = m_df["y_pred"].to_numpy(dtype=float)
            if (
                not np.array_equal(leads, expected_leads)
                or not m_df["ds"].is_unique
                or not m_df["ds"].is_monotonic_increasing
                or not np.isfinite(y_vals).all()
                or not np.isfinite(pred_vals).all()
            ):
                is_complete = False
                break
            if ref_ds is None:
                ref_ds = m_df["ds"].reset_index(drop=True)
                ref_y = y_vals
            else:
                cur_ds = m_df["ds"].reset_index(drop=True)
                if not cur_ds.equals(ref_ds) or not np.allclose(
                    y_vals, ref_y, rtol=1e-9, atol=1e-9
                ):
                    is_complete = False
                    break
            model_preds[model] = pred_vals

        if is_complete and ref_ds is not None and ref_y is not None:
            window_start = ref_ds.iloc[0]
            wide = pd.DataFrame(
                {
                    "window": 0,  # filled with 1-based rank once selected
                    "unique_id": uid,
                    "origin": origin.strftime("%Y-%m-%d %H:%M:%S"),
                    "window_start": window_start.strftime("%Y-%m-%d %H:%M:%S"),
                    "lead": expected_leads,
                    "ds": ref_ds,
                    "y": ref_y,
                    **model_preds,
                }
            )
            complete_windows.append((origin, uid, wide))

    if not complete_windows:
        raise ValueError(
            f"No complete {horizon}-step test windows found for models {list(models)}"
        )
    if window_index > len(complete_windows):
        raise ValueError(
            f"Requested window {window_index}, but only {len(complete_windows)} "
            "complete test windows are available"
        )

    origin, uid, plot_df = complete_windows[window_index - 1]
    plot_df = plot_df.copy()
    plot_df["window"] = window_index
    meta = {
        "window": window_index,
        "total_windows": len(complete_windows),
        "unique_id": uid,
        "origin": origin,
        "window_start": plot_df["ds"].iloc[0],
        "window_end": plot_df["ds"].iloc[-1],
        "n_points": len(plot_df),
    }
    return plot_df, meta


def save_window_csv(plot_df: pd.DataFrame, csv_path: Path) -> None:
    """Save plotting data to UTF-8 CSV with explicit timestamp formatting."""
    out = plot_df.copy()
    out["ds"] = out["ds"].dt.strftime("%Y-%m-%d %H:%M:%S")
    out.to_csv(csv_path, index=False, encoding="utf-8", lineterminator="\n")


def plot_window(
    plot_df: pd.DataFrame,
    meta: dict[str, object],
    models: tuple[str, ...],
    png_path: Path,
) -> dict[str, tuple[float, float]]:
    """Render and save a 300 DPI English comparison chart."""
    ds = plot_df["ds"]
    y = plot_df["y"].to_numpy(dtype=float)
    metrics: dict[str, tuple[float, float]] = {}

    with plt.rc_context(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "axes.edgecolor": "#374151",
            "axes.linewidth": 0.9,
            "xtick.color": "#374151",
            "ytick.color": "#374151",
        }
    ):
        fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=300)
        fig.subplots_adjust(left=0.10, right=0.97, top=0.77, bottom=0.19)

        ax.axhline(0.0, color="#9CA3AF", linewidth=0.9, linestyle=":", zorder=1)
        ax.plot(ds, y, color="#111827", linewidth=2.2, label="Actual (y)", zorder=4)

        for idx, model in enumerate(models):
            pred = plot_df[model].to_numpy(dtype=float)
            err = pred - y
            mae = float(np.mean(np.abs(err)))
            rmse = float(np.sqrt(np.mean(err**2)))
            metrics[model] = (mae, rmse)
            style = MODEL_STYLES.get(
                model,
                {
                    "color": FALLBACK_COLORS[idx % len(FALLBACK_COLORS)],
                    "linestyle": "-.",
                    "linewidth": 1.8,
                },
            )
            ax.plot(
                ds,
                pred,
                label=f"{model} (MAE={mae:.3f}, RMSE={rmse:.3f})",
                zorder=3,
                **style,
            )

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(True, which="major", linestyle="--", linewidth=0.6, alpha=0.35, color="#9CA3AF")
        ax.set_axisbelow(True)
        ax.margins(x=0.015)

        span_hours = (ds.iloc[-1] - ds.iloc[0]).total_seconds() / 3600.0
        if span_hours <= 36.0:
            ax.xaxis.set_major_locator(mdates.HourLocator(interval=3))
        else:
            ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=5, maxticks=9))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d\n%H:%M"))
        ax.tick_params(axis="both", labelsize=9)

        ax.set_xlabel("Forecast Timestamp (15-min intervals)", fontsize=10.5, labelpad=8, color="#111827")
        ax.set_ylabel("Power (original units, unknown)", fontsize=10.5, labelpad=8, color="#111827")
        ax.legend(
            loc="lower center",
            bbox_to_anchor=(0.5, 1.02),
            ncol=min(len(models) + 1, 3),
            frameon=False,
            fontsize=9.5,
            handlelength=2.4,
            columnspacing=1.5,
        )

        origin_str = pd.Timestamp(meta["origin"]).strftime("%Y-%m-%d %H:%M")
        start_str = pd.Timestamp(meta["window_start"]).strftime("%Y-%m-%d %H:%M")
        end_str = pd.Timestamp(meta["window_end"]).strftime("%Y-%m-%d %H:%M")

        fig.suptitle(
            f"{meta['unique_id']}: {meta['n_points']}-Step Power Forecast Comparison "
            f"(Test Window #{meta['window']})",
            fontsize=13,
            fontweight="bold",
            color="#111827",
            y=0.96,
        )
        fig.text(
            0.5,
            0.895,
            f"Chronological complete window #{meta['window']} of {meta['total_windows']}  |  "
            f"Origin: {origin_str}  |  Window: {start_str} to {end_str}",
            ha="center",
            va="top",
            fontsize=9.2,
            color="#4B5563",
        )
        fig.text(
            0.10,
            0.015,
            "Note: Power values are shown in original dataset units (physical units unspecified in source data).",
            fontsize=8.2,
            color="#6B7280",
        )

        fig.savefig(png_path, dpi=300, bbox_inches="tight", pad_inches=0.15)
        plt.close(fig)

    return metrics


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Plot one complete chronological test window from Task 1 forecasts."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Path to test_comparison_forecasts.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory to save task1_window.png and task1_window.csv",
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=list(DEFAULT_MODELS),
        help="Model names to plot from the comparison forecasts CSV",
    )
    parser.add_argument(
        "--horizon",
        type=int,
        default=96,
        help="Required forecast horizon length for a complete window",
    )
    parser.add_argument(
        "--window",
        type=int,
        default=1,
        help="1-based chronological index of the complete test window to plot",
    )
    parser.add_argument(
        "--unique-id",
        default=None,
        help="Optional series unique_id filter",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    models = tuple(dict.fromkeys(args.models))
    plot_df, meta = load_window_data(
        csv_path=args.input,
        models=models,
        horizon=args.horizon,
        window_index=args.window,
        unique_id=args.unique_id,
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    png_path = args.output_dir / "task1_window.png"
    csv_path = args.output_dir / "task1_window.csv"

    save_window_csv(plot_df, csv_path)
    metrics = plot_window(plot_df, meta, models, png_path)

    print(
        f"Window #{meta['window']}/{meta['total_windows']} | "
        f"unique_id={meta['unique_id']} | "
        f"origin={pd.Timestamp(meta['origin']).strftime('%Y-%m-%d %H:%M:%S')} | "
        f"start={pd.Timestamp(meta['window_start']).strftime('%Y-%m-%d %H:%M:%S')} | "
        f"end={pd.Timestamp(meta['window_end']).strftime('%Y-%m-%d %H:%M:%S')} | "
        f"n={meta['n_points']}"
    )
    for model, (mae, rmse) in metrics.items():
        print(f"  {model}: MAE={mae:.4f}, RMSE={rmse:.4f}")
    print(f"Saved figure: {png_path}")
    print(f"Saved data:   {csv_path}")


if __name__ == "__main__":
    main()
