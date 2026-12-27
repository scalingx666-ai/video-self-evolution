"""Tabular feature builder shared by all baselines.

Keeps category levels aligned between train and test via a fitted DesignBuilder.
"""

from __future__ import annotations

import pandas as pd

from ..data.io import CATEGORICAL, CONTENT_BOOL, CONTENT_NUMERIC, CREATOR_NUMERIC

NUMERIC_FEATURES = CONTENT_NUMERIC + CONTENT_BOOL + CREATOR_NUMERIC
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL


class DesignBuilder:
    """Fit on train, transform train/test to a consistent numeric design matrix."""

    def __init__(self) -> None:
        self.columns_: list[str] | None = None
        self.numeric_medians_: pd.Series | None = None

    @staticmethod
    def _raw(df: pd.DataFrame) -> pd.DataFrame:
        out = df[NUMERIC_FEATURES + CATEGORICAL].copy()
        for col in CATEGORICAL:
            out[col] = out[col].astype("string").fillna("missing")
        return out

    def fit(self, train: pd.DataFrame) -> "DesignBuilder":
        raw = self._raw(train)
        self.numeric_medians_ = raw[NUMERIC_FEATURES].median(numeric_only=True).fillna(0.0)
        raw[NUMERIC_FEATURES] = raw[NUMERIC_FEATURES].fillna(self.numeric_medians_)
        dummies = pd.get_dummies(raw, columns=CATEGORICAL, dtype=float)
        self.columns_ = list(dummies.columns)
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.columns_ is None:
            raise RuntimeError("DesignBuilder.fit must be called before transform")
        raw = self._raw(df)
        raw[NUMERIC_FEATURES] = raw[NUMERIC_FEATURES].fillna(self.numeric_medians_)
        dummies = pd.get_dummies(raw, columns=CATEGORICAL, dtype=float)
        return dummies.reindex(columns=self.columns_, fill_value=0.0).astype(float)

    def fit_transform(self, train: pd.DataFrame) -> pd.DataFrame:
        return self.fit(train).transform(train)
