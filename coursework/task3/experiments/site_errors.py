"""Compare sites and select success/failure cases on public validation data."""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT.parent
sys.path.insert(0, str(COURSE))
sys.path.insert(0, str(ROOT))
from common.analysis_utils import BLUE, GREEN, INK, ORANGE, configure_plots, plt, provenance, save_figure

MODELS = ["naive", "original", "no_history", "forecast_only", "full", "refined"]


def score_predictions(points):
    required = ["case_id", "site", "time", "capacity_mw", "power_mw", *MODELS]
    if not set(required).issubset(points):
        raise ValueError("Missing prediction columns")
    points = points.copy()
    points["time"] = pd.to_datetime(points.time)
    if points[required].isna().any().any() or not np.isfinite(points[["capacity_mw", "power_mw", *MODELS]]).all().all():
        raise ValueError("Missing or non-finite data")
    if points.duplicated(["site", "time"]).any() or not points.capacity_mw.gt(0).all():
        raise ValueError("Duplicate times or nonpositive capacity")
    for cid, case in points.groupby("case_id"):
        case = case.sort_values("time")
        target = pd.date_range(case.time.iloc[0].normalize(), periods=96, freq="15min")
        if len(case) != 96 or not pd.DatetimeIndex(case.time).equals(target) or case.site.nunique() != 1:
            raise ValueError(f"Incomplete or mixed-site case {cid}")
    if not points.groupby("site").capacity_mw.nunique().eq(1).all():
        raise ValueError("Capacity changes within a site")
    norm = points[MODELS].sub(points.power_mw, axis=0).div(points.capacity_mw, axis=0) * 100
    keys = [points.site, points.case_id, points.time.dt.strftime("%Y-%m-%d").rename("date")]
    cases = norm.abs().groupby(keys).mean().reset_index()
    bias = norm.groupby(keys).mean().reset_index()
    cases["gain_vs_original_pp"] = cases.original - cases.full
    cases["gain_vs_no_history_pp"] = cases.no_history - cases.full
    # Average points within a site, then average the site scores with equal weight.
    sites = norm.abs().groupby(points.site).mean()
    return sites, cases, bias


def select_cases(cases):
    """Largest loss and gain versus the original across every site-day."""
    if len(cases) < 2:
        raise ValueError("Need at least two cases")
    ordered = cases.sort_values(["gain_vs_original_pp", "site", "date"])
    return ordered.iloc[0].case_id, ordered.iloc[-1].case_id


def analyze(predictions=None, data_path=None):
    predictions = Path(predictions or ROOT / "results/ablation_predictions.csv")
    data_path = Path(data_path or ROOT / "train.csv")
    if not data_path.exists():
        raise FileNotFoundError("Place the course student-package train.csv in coursework/task3, then rerun this script")
    if not predictions.exists():
        import ablation
        ablation.main()
    points = pd.read_csv(predictions, parse_dates=["time"])
    raw = pd.read_csv(data_path, parse_dates=["time"])
    if raw.duplicated(["site", "time"]).any():
        raise ValueError("Duplicate weather keys")
    weather_cols = ["site", "time", "capacity_mw", "power_mw", "nwp_ghi", "lmd_ghi"]
    joined = points.merge(raw[weather_cols], on=["site", "time"], suffixes=("", "_source"), validate="one_to_one", how="left")
    if joined[weather_cols].isna().any().any():
        raise ValueError("Missing matching weather")
    for field in ("capacity_mw", "power_mw"):
        np.testing.assert_allclose(joined[field], joined[field + "_source"], rtol=0, atol=1e-10)
    sites, cases, biases = score_predictions(points)
    if set(sites.index) != {"A", "B", "C"} or len(cases) != 12:
        raise ValueError("Expected the twelve public site-days")
    if not set(cases.date) == {"2025-12-07", "2025-12-15", "2025-12-23", "2025-12-31"}:
        raise ValueError("Unexpected public validation dates")
    baseline = pd.read_csv(ROOT / "results/baseline.csv").set_index("model")
    np.testing.assert_allclose(sites[["naive", "original"]].T.to_numpy(), baseline.loc[["SeasonalNaive", "solution"], ["A", "B", "C"]].to_numpy(), rtol=0, atol=.00005)
    site_table = sites.reset_index()
    site_table["capacity_mw"] = site_table.site.map(points.groupby("site").capacity_mw.first())
    site_table["gain_vs_original_pp"] = site_table.original - site_table.full
    site_table["relative_reduction_pct"] = 100 * site_table.gain_vs_original_pp / site_table.original
    site_table["share_of_total_gain_pct"] = 100 * site_table.gain_vs_original_pp / site_table.gain_vs_original_pp.sum()
    failure_id, success_id = select_cases(cases)
    import solution
    train = raw[raw.time.lt("2025-11-30")]
    fitted = solution.fit(train)
    diagnostics = []
    for _, row in cases.iterrows():
        site, day = row.site, pd.Timestamp(row.date)
        current = joined[joined.case_id.eq(row.case_id)]
        previous = raw[raw.site.eq(site) & raw.time.ge(day-pd.Timedelta(days=1)) & raw.time.lt(day)]
        if len(previous) != 96:
            raise ValueError("Missing historical day")
        prefix = train[train.site.eq(site)]
        x = prefix.nwp_ghi.to_numpy() / 1000
        y = (prefix.power_mw / prefix.capacity_mw).to_numpy()
        original_slope = (x @ y) / (x @ x + 1)
        first_slope, history_slope = fitted[site]
        diagnostics.append({"case_id": row.case_id, "site": site, "date": row.date,
            "original_slope": original_slope, "first_slope": first_slope,
            "history_slope": history_slope,
            "effective_first_slope": first_slope + history_slope * (current.nwp_ghi.mean()-previous.lmd_ghi.mean())/1000,
            "forecast_ghi_mean": current.nwp_ghi.mean(), "observed_ghi_mean": current.lmd_ghi.mean(),
            "yesterday_ghi_mean": previous.lmd_ghi.mean(),
            "available_gap": current.nwp_ghi.mean()-previous.lmd_ghi.mean(),
            "realized_forecast_bias": current.nwp_ghi.mean()-current.lmd_ghi.mean()})
    diagnostics = pd.DataFrame(diagnostics)
    out = ROOT / "results"
    site_table.to_csv(out / "site_error_scores.csv", index=False)
    cases.to_csv(out / "site_day_errors.csv", index=False)
    biases.to_csv(out / "site_day_bias.csv", index=False)
    diagnostics.to_csv(out / "site_weather_diagnostics.csv", index=False)
    configure_plots()
    fig, ax = plt.subplots(figsize=(9, 4))
    x = np.arange(3)
    for i, (field, color, label) in enumerate([("naive", BLUE, "前日同期功率"), ("original", ORANGE, "学生包原版"), ("full", GREEN, "第一版单日修正")]):
        bars = ax.bar(x + (i-1)*.24, sites[field], .23, label=label, color=color)
        ax.bar_label(bars, fmt="%.3f", fontsize=9, padding=3)
    ax.set(xticks=x, xticklabels=["A 站（8 MW）", "B 站（15 MW）", "C 站（25 MW）"], ylabel="公开验证 nMAE（%）", ylim=(0,4))
    ax.grid(axis="y", color="#e7edf2")
    ax.legend(frameon=False, ncol=3, fontsize=9)
    save_figure(fig, COURSE / "figures/task3/site-error-comparison.png")
    fig, ax = plt.subplots(figsize=(9, 3.7))
    ordered = cases.sort_values(["site", "date"])
    ax.bar(np.arange(len(ordered)), ordered.gain_vs_original_pp, color=np.where(ordered.gain_vs_original_pp.ge(0), GREEN, ORANGE))
    ax.axhline(0, color=INK, lw=.8)
    ax.set(xticks=np.arange(len(ordered)), xticklabels=[f"{r.site}\n{r.date[5:]}" for r in ordered.itertuples()], ylabel="原版减第一版 nMAE（百分点）")
    ax.grid(axis="y", color="#e7edf2")
    save_figure(fig, COURSE / "figures/task3/site-day-gains.png")
    for cid, role in [(failure_id,"failure"), (success_id,"success")]:
        part = joined[joined.case_id.eq(cid)].sort_values("time")
        row = cases[cases.case_id.eq(cid)].iloc[0]
        w = diagnostics[diagnostics.case_id.eq(cid)].iloc[0]
        hours = np.arange(96)/4
        fig, axes = plt.subplots(2, 1, figsize=(9, 5.8), sharex=True)
        for field,color,label in [("power_mw",INK,"实测功率"),("original",ORANGE,"学生包原版"),("full",GREEN,"第一版单日修正")]:
            axes[0].plot(hours,part[field],label=label,color=color,lw=2)
        axes[0].set_ylabel("功率（MW）")
        axes[1].plot(hours,part.nwp_ghi,label="当日预报",color=BLUE)
        axes[1].plot(hours,part.lmd_ghi,label="当日实测",color=INK)
        axes[1].axhline(w.yesterday_ghi_mean,label="昨日全天实测均值",color=ORANGE,ls="--")
        axes[1].set(xlabel="本地时间（时）",ylabel="辐照度（W/m²）",xticks=np.arange(0,25,4))
        for ax in axes:
            ax.grid(color="#e7edf2")
            ax.legend(frameon=False,fontsize=9,ncol=3)
        fig.suptitle(f"{row.site} 站 {row.date}　原版 {row.original:.4f}%　第一版 {row.full:.4f}%",weight="bold")
        fig.tight_layout()
        save_figure(fig, COURSE / f"figures/task3/site-{role}.png")
    provenance(out / "site_errors_manifest.json", [predictions, data_path, ROOT / "results/baseline.csv"],
        {"metric": "100 * mean(abs(prediction-truth)/capacity), equal-weight sites", "public_site_days": 12,
         "failure": failure_id, "success": success_id, "comparison": "full against original",
         "claims": "public validation only, post-hoc selection"},
        code_files=[Path(__file__), ROOT / "solution.py", ROOT / "experiments/ablation.py"])
    print(site_table.round(6).to_string(index=False))
    print("Selected failure and success", failure_id, success_id)
    print(cases[cases.case_id.isin([failure_id,success_id])].round(6).to_string(index=False))
    print(diagnostics[diagnostics.case_id.isin([failure_id,success_id])].round(6).to_string(index=False))
    print(biases[biases.case_id.isin([failure_id,success_id])].round(6).to_string(index=False))
    return site_table, cases, diagnostics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, help="A pointwise ablation export")
    parser.add_argument("--data", type=Path, help="Student-package train.csv")
    args = parser.parse_args()
    analyze(args.predictions, args.data)
