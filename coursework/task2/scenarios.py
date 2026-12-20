"""Derive post-hoc PVOD station00 test-window scenarios matching the official pipeline."""

from __future__ import annotations

import argparse
import csv
import math
import statistics
from datetime import datetime, timedelta
from pathlib import Path

STEP_DELTA = timedelta(minutes=15)
FMT = "%Y-%m-%d %H:%M:%S"


def load_station_grid(csv_path: Path) -> list[tuple[datetime, float]]:
    """Mirror examples/pvod_split_pipeline.py::load_station using stdlib only."""
    raw: list[tuple[datetime, float]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            dt = datetime.fromisoformat(row["date_time"])
            val = float(row["lmd_totalirrad"])
            if not math.isfinite(val):
                raise ValueError(f"Non-finite lmd_totalirrad at {dt}")
            raw.append((dt, val))

    raw.sort(key=lambda item: item[0])
    dedup: list[tuple[datetime, float]] = []
    seen: set[datetime] = set()
    for dt, val in raw:
        if dt not in seen:
            seen.add(dt)
            dedup.append((dt, val))

    after_gap = [
        dedup[i][0]
        for i in range(1, len(dedup))
        if dedup[i][0] - dedup[i - 1][0] > STEP_DELTA
    ]
    rows = [item for item in dedup if item[0] >= after_gap[-1]] if after_gap else dedup
    for i in range(1, len(rows)):
        if rows[i][0] - rows[i - 1][0] != STEP_DELTA:
            raise ValueError("Cleaned timestamp grid is not regular 15min")
    return rows


def window_score(values: list[float]) -> float:
    """Total variation relative to one ideal rise and fall."""
    if len(values) < 2:
        raise ValueError("Window must contain at least 2 points")
    peak = max(values)
    if peak <= 0:
        raise ValueError("No positive irradiance in window")
    return sum(abs(b - a) for a, b in zip(values, values[1:])) / (2 * peak)


def build_scenarios(
    rows: list[tuple[datetime, float]],
    *,
    h: int = 96,
    step: int = 96,
    train_fraction: float = 0.6,
    validation_fraction: float = 0.2,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    """Mirror eneygyexpert.pipeline.train_validation_test boundaries and test windows."""
    n = len(rows)
    train_n = int(n * train_fraction)
    val_end_n = train_n + int(n * validation_fraction)
    dts = [dt for dt, _ in rows]
    irr = [val for _, val in rows]

    train_scores = [window_score(irr[i : i + h]) for i in range(0, train_n - h + 1, h)]
    if not train_scores:
        raise ValueError("No complete train windows available")
    threshold = statistics.median(train_scores)

    records: list[dict[str, object]] = []
    start_pos, end_pos = val_end_n, n - 1
    for window_id, origin_pos in enumerate(
        range(start_pos - 1, end_pos - h + 1, step), start=1
    ):
        target_start = origin_pos + 1
        target_end = target_start + h
        score = window_score(irr[target_start:target_end])
        scene = "low_variation" if score <= threshold else "high_variation"
        records.append(
            {
                "window_id": window_id,
                "origin": dts[origin_pos].strftime(FMT),
                "forecast_start": dts[target_start].strftime(FMT),
                "forecast_end": dts[target_end - 1].strftime(FMT),
                "score": score,
                "threshold": threshold,
                "scene": scene,
            }
        )

    meta = {
        "n_rows": n,
        "train_n": train_n,
        "val_n": val_end_n - train_n,
        "test_n": n - val_end_n,
        "train_start": dts[0].strftime(FMT),
        "train_end": dts[train_n - 1].strftime(FMT),
        "validation_start": dts[train_n].strftime(FMT),
        "validation_end": dts[val_end_n - 1].strftime(FMT),
        "test_start": dts[val_end_n].strftime(FMT),
        "test_end": dts[-1].strftime(FMT),
        "train_windows": len(train_scores),
        "train_min": min(train_scores),
        "train_max": max(train_scores),
        "threshold": threshold,
    }
    return records, meta


def write_csv(records: list[dict[str, object]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "window_id",
        "origin",
        "forecast_start",
        "forecast_end",
        "score",
        "threshold",
        "scene",
    ]
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            writer.writerow(
                {
                    **rec,
                    "score": f"{rec['score']:.6f}",
                    "threshold": f"{rec['threshold']:.6f}",
                }
            )


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Build T04 post-hoc scenario list.")
    parser.add_argument(
        "--input",
        type=Path,
        default=repo_root / "packages/energy-expert/dataset/PVOD/station00.csv",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=repo_root / "coursework/task2/results/scenarios.csv",
    )
    parser.add_argument("--h", type=int, default=96)
    parser.add_argument("--step", type=int, default=96)
    parser.add_argument("--train-fraction", type=float, default=0.6)
    parser.add_argument("--validation-fraction", type=float, default=0.2)
    args = parser.parse_args()

    rows = load_station_grid(args.input)
    records, meta = build_scenarios(
        rows,
        h=args.h,
        step=args.step,
        train_fraction=args.train_fraction,
        validation_fraction=args.validation_fraction,
    )
    if {r["scene"] for r in records} != {"low_variation", "high_variation"}:
        raise ValueError("Need both scenes for comparison")
    write_csv(records, args.output)

    print(
        f"Grid: {meta['n_rows']} rows | train={meta['train_n']} "
        f"({meta['train_start']} -> {meta['train_end']}) | "
        f"val={meta['val_n']} ({meta['validation_start']} -> {meta['validation_end']}) | "
        f"test={meta['test_n']} ({meta['test_start']} -> {meta['test_end']})"
    )
    print(
        f"Train windows: {meta['train_windows']} | "
        f"score range=[{meta['train_min']:.6f}, {meta['train_max']:.6f}] | "
        f"threshold(median)={meta['threshold']:.6f}"
    )
    print(f"Test windows: {len(records)} | output={args.output}")
    for scene_name in ("low_variation", "high_variation"):
        group = [r for r in records if r["scene"] == scene_name]
        if group:
            scores = [float(r["score"]) for r in group]
            print(
                f"  {scene_name}: n={len(group)}, "
                f"forecast_start=[{group[0]['forecast_start']} .. {group[-1]['forecast_start']}], "
                f"score=[{min(scores):.6f}, {max(scores):.6f}]"
            )
        else:
            print(f"  {scene_name}: n=0 (WARNING: empty group on test set)")


if __name__ == "__main__":
    main()
