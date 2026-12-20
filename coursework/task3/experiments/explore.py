"""Issue #6: training-period diagnostics only. Run with Python, numpy and pandas."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
END = pd.Timestamp("2025-11-30")
EXPECTED = pd.date_range("2025-01-01", END, freq="15min", inclusive="left")


def summarize(site, frame):
    times = pd.DatetimeIndex(frame.time)
    if not times.equals(EXPECTED):
        raise ValueError(f"{site}: missing, duplicated or unordered timestamps")
    values = frame.drop(columns=["time", "site"])
    if not np.isfinite(values.to_numpy(dtype=float)).all():
        raise ValueError(f"{site}: missing or non-finite observations")
    cap = frame.capacity_mw.iloc[0]
    if frame.capacity_mw.nunique() != 1 or cap <= 0:
        raise ValueError(f"{site}: invalid capacity")
    if not frame.power_mw.between(0, cap).all():
        raise ValueError(f"{site}: power outside physical limits")

    row = dict(site=site, rows=len(frame), days=len(frame)//96, capacity_mw=cap,
               missing=int(frame.isna().sum().sum()), duplicates=int(times.duplicated().sum()))
    for field in ("ghi", "temp"):
        error = frame["nwp_" + field] - frame["lmd_" + field]
        row[field + "_bias"] = error.mean()
        row[field + "_mae"] = error.abs().mean()
    daily = frame.groupby(frame.time.dt.normalize())[["power_mw", "lmd_ghi", "nwp_ghi"]].mean()
    bias = daily.nwp_ghi - daily.lmd_ghi
    gap = daily.nwp_ghi - daily.lmd_ghi.shift(1)
    # Compare on identical days and remove the common linear forecast component.
    design = np.column_stack([np.ones(len(daily)-1), daily.nwp_ghi.iloc[1:]])
    pair = np.column_stack([gap.iloc[1:], bias.iloc[1:]])
    residual = pair - design @ np.linalg.lstsq(design, pair, rcond=None)[0]
    row["partial_corr"] = np.corrcoef(residual.T)[0, 1]
    row.update(power_lag1=daily.power_mw.autocorr(), bias_lag1=bias.autocorr(),
               gap_bias_corr=gap.corr(bias), forecast_bias_corr=daily.nwp_ghi.corr(bias))
    return row


def main():
    data = pd.read_csv(ROOT / "train.csv", parse_dates=["time"])
    if data.time.isna().any():
        raise ValueError("Missing timestamp")
    train = data.loc[data.time < END]
    if train.site.isna().any() or set(train.site) != {"A", "B", "C"}:
        raise ValueError("Expected exactly sites A, B and C")
    result = pd.DataFrame([summarize(s, g) for s, g in train.groupby("site")])
    dest = ROOT / "results" / "training_diagnostics.csv"
    dest.parent.mkdir(exist_ok=True)
    result.to_csv(dest, index=False, float_format="%.6f", lineterminator="\n")
    print(result.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
