"""Prepare chart values and speaker text for the seven-minute local deck."""
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd

PRESENTATION = Path(__file__).resolve().parent
COURSE = PRESENTATION.parent
sys.path.insert(0, str(COURSE / "task3/experiments"))
import generalization


def main():
    p2 = pd.read_csv(COURSE / "task2/results/scene_forecasts.csv", parse_dates=["ds"])
    p3 = pd.read_csv(COURSE / "task3/results/ablation_predictions.csv", parse_dates=["time"])
    scenes = pd.read_csv(COURSE / "task2/results/scene_scores.csv")
    windows = pd.read_csv(COURSE / "figures/task1/task1_window.csv")
    sites = pd.read_csv(COURSE / "task3/results/site_error_scores.csv")
    errors = pd.read_csv(COURSE / "task2/results/error_cases.csv")
    cases = pd.read_csv(COURSE / "task3/results/site_day_errors.csv")
    meteo = pd.read_csv(COURSE / "task3/results/site_weather_diagnostics.csv")
    # Recompute rather than transcribe the generalization summary used on slide 10.
    rolling = generalization.evaluate(generalization.run.load(COURSE / "task3/train.csv"))
    chart2 = []
    for wid in [28,24]:
        part = p2[p2.window_id.eq(wid)].sort_values("ds")
        first = part[part.model.eq("AutoRidge")]
        chart2.append({"window_id":wid,"time":first.ds.dt.strftime("%m-%d %H:%M").tolist(),
            "truth":first.y.tolist(),
            **{m:part[part.model.eq(m)].y_pred.tolist() for m in ["SeasonalNaive","AutoRidge"]}})
    fail = p3[p3.case_id.eq("C02")].sort_values("time")
    payload = {"task1_window":windows.to_dict("list"), "scenes":scenes.to_dict("records"),
        "error_cases":errors.to_dict("records"),"error_curves":chart2,
        "sites":sites.to_dict("records"),"site_days":cases.to_dict("records"),
        "failure":{"time":fail.time.dt.strftime("%H:%M").tolist(),
            **{m:fail[m].tolist() for m in ["power_mw","original","full"]}},
        "failure_weather":meteo[meteo.case_id.eq("C02")].iloc[0].to_dict(),
        "generalization":{"n":len(rolling),"mean":rolling[generalization.METHODS].mean().to_dict(),
            "by_large":{str(k):v[generalization.METHODS].mean().to_dict() | {"n":len(v)} for k,v in rolling.groupby("large")}}}
    (PRESENTATION / "deck_data.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("Prepared slide values", len(windows), "window points and",len(rolling),"generalization site-days")


if __name__ == "__main__": main()
