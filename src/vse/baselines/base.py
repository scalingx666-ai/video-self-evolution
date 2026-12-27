"""Baseline interface shared by all backtest models."""

from __future__ import annotations

import pandas as pd

PREDICTION_COLUMNS = ["views_pred", "views_p10", "views_p90", "tips_pred"]


class BacktestModel:
    """A model predicts 72h views (point + p10/p90) and 72h gross tips."""

    name = "base"

    def fit(self, train: pd.DataFrame) -> "BacktestModel":  # pragma: no cover - interface
        raise NotImplementedError

    def predict(self, test: pd.DataFrame) -> pd.DataFrame:  # pragma: no cover - interface
        raise NotImplementedError


def prediction_frame(test: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(index=test.index, columns=PREDICTION_COLUMNS, dtype=float)
