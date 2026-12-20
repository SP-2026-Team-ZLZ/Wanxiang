"""Report per-site scores for the teacher's public validation windows."""
from pathlib import Path
import hashlib
import pandas as pd
import run

ROOT = Path(__file__).resolve().parent
DRIVER = "707fcc7cef9b00340715a107bdee42982b26ab0ae95f6ff0ac5e788cb762108d"


def main():
    if hashlib.sha256((ROOT / "run.py").read_bytes()).hexdigest() != DRIVER:
        raise ValueError("Restore the original run.py from the student package")
    data = run.load(ROOT / "train.csv")
    cutoff = pd.Timestamp("2025-11-30")
    train = data[data.time < cutoff]
    cases, labels = [], []
    if set(data.site) != {"A", "B", "C"}:
        raise ValueError("Expected sites A, B and C")
    for site, group in data.groupby("site"):
        expected = pd.date_range("2025-01-01", periods=365 * 96, freq="15min")
        if not expected.equals(pd.DatetimeIndex(group.time)):
            raise ValueError(f"Invalid timestamps at {site}")
        tail = group[group.time >= cutoff]
        for i in range(4):
            block = tail.iloc[i * 768:(i + 1) * 768]
            target = block.iloc[-96:]
            forecast = target[["site", "time", "capacity_mw", "nwp_ghi", "nwp_temp"]]
            cases.append((f"{site}{i+1:02d}", block.iloc[:672], forecast))
            labels.append(target)
    truth = pd.concat(labels, ignore_index=True)
    rows = []
    for naive in (True, False):
        pred = run.replay(train, cases, naive)
        if not pred.time.equals(truth.time):
            raise ValueError("Prediction timestamps do not match labels")
        errors = (pred.prediction_mw - truth.power_mw).abs() / truth.capacity_mw
        scores = errors.groupby(truth.site).mean() * 100
        rows.append({"model": "SeasonalNaive" if naive else "solution",
                     **scores.to_dict(), "mean_nMAE_pct": scores.mean()})
    print(pd.DataFrame(rows).to_csv(index=False, lineterminator="\n", float_format="%.4f"), end="")


if __name__ == "__main__":
    main()
