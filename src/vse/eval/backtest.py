"""Backtest harness: splits x models -> metrics dictionary."""

from __future__ import annotations

import math

import pandas as pd

from ..baselines.median import MedianModel
from ..baselines.ridge import RidgeModel
from ..data.split import make_splits
from .metrics import evaluate_predictions

DEFAULT_MODELS = [
    ("B0_median", lambda: MedianModel()),
    ("B1_ridge", lambda: RidgeModel(lam=3.0)),
]


def _clean(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def run_backtest(df: pd.DataFrame, cutoff=None, seed: int = 42, models=None) -> dict:
    """Run all splits and models; return a JSON-serialisable report dict."""
    splits, cutoff_ts = make_splits(df, cutoff=cutoff, seed=seed)
    models = models or DEFAULT_MODELS

    report: dict = {
        "n_rows": int(len(df)),
        "cutoff": cutoff_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": seed,
        "splits": {},
    }

    for split_name, (train, test) in splits.items():
        split_res = {
            "n_train": int(len(train)),
            "n_test": int(len(test)),
            "models": {},
        }
        test_r = test.reset_index(drop=True)
        for name, factory in models:
            model = factory().fit(train)
            pred = model.predict(test).reset_index(drop=True)
            metrics = evaluate_predictions(test_r, pred)
            split_res["models"][name] = {k: _clean(v) for k, v in metrics.items()}
        report["splits"][split_name] = split_res

    return report
