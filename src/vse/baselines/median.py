"""B0: constant quantiles from the training distribution (no features)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .base import BacktestModel, prediction_frame


class MedianModel(BacktestModel):
    name = "B0_median"

    def __init__(self, views_col: str = "views_72h", tips_col: str = "tips_gross_72h"):
        self.views_col = views_col
        self.tips_col = tips_col

    def fit(self, train: pd.DataFrame) -> "MedianModel":
        views = train[self.views_col].to_numpy(dtype=float)
        self.views_p10, self.views_p50, self.views_p90 = np.quantile(views, [0.10, 0.50, 0.90])
        self.tips_p50 = float(np.quantile(train[self.tips_col].to_numpy(dtype=float), 0.50))
        return self

    def predict(self, test: pd.DataFrame) -> pd.DataFrame:
        out = prediction_frame(test)
        out["views_pred"] = float(self.views_p50)
        out["views_p10"] = float(self.views_p10)
        out["views_p90"] = float(self.views_p90)
        out["tips_pred"] = float(self.tips_p50)
        return out
