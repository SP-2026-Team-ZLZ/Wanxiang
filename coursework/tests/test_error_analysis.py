"""Small deterministic fixtures test calculations and data guards only."""
import importlib.util
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

COURSE = Path(__file__).resolve().parents[1]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


e2 = load_module("error_analysis", COURSE / "task2/error_analysis.py")
e3 = load_module("site_errors", COURSE / "task3/experiments/site_errors.py")


def task2_fixture():
    origin = pd.Timestamp("2020-01-01")
    return pd.concat([pd.DataFrame({"window_id": 1, "model": model,
        "origin": origin, "scene": "low_variation", "ds": pd.date_range(origin+pd.Timedelta(minutes=15),periods=96,freq="15min"),
        "lead": np.arange(1,97), "y": 1., "y_pred": 3.}) for model in e2.MODELS],ignore_index=True)


def task3_fixture():
    points = pd.DataFrame({"case_id":"A01", "site":"A", "time":pd.date_range("2025-12-07",periods=96,freq="15min"),
        "capacity_mw":8., "power_mw":2.})
    for model in e3.MODELS:
        points[model]=3.
    return points


class ErrorAnalysisTests(unittest.TestCase):
    def test_mae_rmse_bias(self):
        result=e2.summarize(task2_fixture())
        np.testing.assert_allclose(result[["mae","rmse","bias"]],2.)

    def test_missing_point_rejected(self):
        with self.assertRaises(ValueError): e2.summarize(task2_fixture().iloc[1:])

    def test_duplicate_rejected(self):
        frame=task2_fixture()
        with self.assertRaises(ValueError): e2.summarize(pd.concat([frame,frame.iloc[:1]]))

    def test_nan_rejected(self):
        frame=task2_fixture(); frame.loc[0,"y_pred"]=np.nan
        with self.assertRaises(ValueError): e2.summarize(frame)

    def test_inconsistent_truth_rejected(self):
        frame=task2_fixture(); frame.loc[0,"y"]=99.
        with self.assertRaises(ValueError): e2.summarize(frame)

    def test_selection_uses_fixed_model_and_stable_tie(self):
        scores=pd.DataFrame({"window_id":[3,2,1,4],"model":["AutoRidge"]*3+["SeasonalNaive"],"mae":[5.,5.,1.,100.]})
        self.assertEqual(e2.select_windows(scores),[2,3])

    def test_capacity_normalization(self):
        sites,cases,bias=e3.score_predictions(task3_fixture())
        self.assertAlmostEqual(sites.loc["A","full"],12.5)
        self.assertAlmostEqual(bias.loc[0,"full"],12.5)
        self.assertAlmostEqual(cases.loc[0,"gain_vs_original_pp"],0.)

    def test_site_equal_weight(self):
        a=task3_fixture(); b=a.copy(); b["case_id"]="B01"; b["site"]="B"; b["capacity_mw"]=16.
        sites,_,_=e3.score_predictions(pd.concat([a,b],ignore_index=True))
        self.assertAlmostEqual(sites.full.mean(),9.375)

    def test_nonpositive_capacity_rejected(self):
        frame=task3_fixture(); frame.loc[0,"capacity_mw"]=0
        with self.assertRaises(ValueError): e3.score_predictions(frame)

    def test_site_day_requires_96_points(self):
        with self.assertRaises(ValueError): e3.score_predictions(task3_fixture().iloc[:-1])

    def test_duplicate_site_time_rejected(self):
        frame=task3_fixture()
        with self.assertRaises(ValueError): e3.score_predictions(pd.concat([frame,frame.iloc[:1]]))

    def test_failure_selection_across_all_sites(self):
        cases=pd.DataFrame({"case_id":["A01","B01","C01"],"site":["A","B","C"],"date":["2025-12-07"]*3,"gain_vs_original_pp":[.1,.6,-.4]})
        self.assertEqual(e3.select_cases(cases),("C01","B01"))


if __name__=="__main__": unittest.main()
