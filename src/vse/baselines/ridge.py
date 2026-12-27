"""B1: ridge regression on log1p targets with split-conformal style intervals.

* views_72h: fit log1p(views) with ridge; p10/p90 = prediction + residual quantiles.
* tips_gross_72h: fit log1p(tips) with ridge (zeros are fine); predict expm1, clipped at 0.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..features.tabular import DesignBuilder
from .base import BacktestModel, prediction_frame


def _fit_ridge(X: np.ndarray, y: np.ndarray, lam: float) -> dict:
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd = np.where(sd < 1e-9, 1.0, sd)
    Xs = (X - mu) / sd
    ym = float(y.mean())
    A = Xs.T @ Xs + lam * np.eye(X.shape[1])
    w = np.linalg.solve(A, Xs.T @ (y - ym))
    return {"mu": mu, "sd": sd, "w": w, "b": ym}


def _apply_ridge(model: dict, X: np.ndarray) -> np.ndarray:
    return ((X - model["mu"]) / model["sd"]) @ model["w"] + model["b"]


class RidgeModel(BacktestModel):
    name = "B1_ridge"

    def __init__(
        self,
        views_col: str = "views_72h",
        tips_col: str = "tips_gross_72h",
        lam: float = 3.0,
    ):
        self.views_col = views_col
        self.tips_col = tips_col
        self.lam = lam

    def fit(self, train: pd.DataFrame) -> "RidgeModel":
        self.design_ = DesignBuilder()
        X = self.design_.fit_transform(train).to_numpy(dtype=float)

        y_views = np.log1p(train[self.views_col].to_numpy(dtype=float))
        self.views_model_ = _fit_ridge(X, y_views, self.lam)
        resid = y_views - _apply_ridge(self.views_model_, X)
        self.resid_q10_, self.resid_q50_, self.resid_q90_ = np.quantile(resid, [0.10, 0.50, 0.90])

        y_tips = np.log1p(train[self.tips_col].to_numpy(dtype=float))
        self.tips_model_ = _fit_ridge(X, y_tips, self.lam)
        return self

    def predict(self, test: pd.DataFrame) -> pd.DataFrame:
        X = self.design_.transform(test).to_numpy(dtype=float)
        out = prediction_frame(test)

        pred_log = _apply_ridge(self.views_model_, X)
        out["views_pred"] = np.expm1(pred_log).clip(0.0)
        out["views_p10"] = np.expm1(pred_log + self.resid_q10_).clip(0.0)
        out["views_p90"] = np.expm1(pred_log + self.resid_q90_).clip(0.0)

        tips_log = _apply_ridge(self.tips_model_, X)
        out["tips_pred"] = np.expm1(tips_log).clip(0.0)
        return out
