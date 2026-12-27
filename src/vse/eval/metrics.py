"""Metrics used by the W1-2 backtest protocol (docs/EVAL_PROTOCOL.md)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import rankdata


def _as_f64(x) -> np.ndarray:
    return np.asarray(x, dtype=float)


def spearman(y_true, y_pred) -> float:
    """Rank correlation between predictions and outcomes (higher is better)."""
    yt, yp = _as_f64(y_true), _as_f64(y_pred)
    if yt.size < 2:
        return float("nan")
    rt, rp = rankdata(yt), rankdata(yp)
    if rt.std() == 0 or rp.std() == 0:
        return float("nan")
    return float(np.corrcoef(rt, rp)[0, 1])


def log_mae(y_true, y_pred) -> float:
    """Mean absolute error on log1p scale (scale-free, robust to heavy tails)."""
    yt = np.log1p(np.clip(_as_f64(y_true), 0.0, None))
    yp = np.log1p(np.clip(_as_f64(y_pred), 0.0, None))
    return float(np.mean(np.abs(yt - yp)))


def _top_k_indices(values: np.ndarray, frac: float) -> np.ndarray:
    k = max(1, int(np.floor(values.size * frac)))
    return np.argsort(-values, kind="stable")[:k]


def top_k_hit(y_true, y_pred, frac: float = 0.1) -> float:
    """Precision@k of predicted top-k against actual top-k (k = frac * n)."""
    yt, yp = _as_f64(y_true), _as_f64(y_pred)
    pred_idx = _top_k_indices(yp, frac)
    true_idx = set(_top_k_indices(yt, frac).tolist())
    return float(np.mean([i in true_idx for i in pred_idx]))


def top_k_lift(y_true, y_pred, frac: float = 0.1) -> float:
    """Mean actual outcome of predicted top-k divided by the overall mean."""
    yt, yp = _as_f64(y_true), _as_f64(y_pred)
    overall = float(yt.mean())
    if overall <= 0:
        return float("nan")
    idx = _top_k_indices(yp, frac)
    return float(yt[idx].mean() / overall)


def interval_coverage(y_true, lo, hi) -> float:
    yt, lo_, hi_ = _as_f64(y_true), _as_f64(lo), _as_f64(hi)
    return float(np.mean((yt >= lo_) & (yt <= hi_)))


def revenue_mae(y_true, y_pred) -> float:
    """Mean absolute error in original currency units (e.g. CNY)."""
    return float(np.mean(np.abs(_as_f64(y_true) - _as_f64(y_pred))))


def evaluate_predictions(df: pd.DataFrame, pred: pd.DataFrame) -> dict:
    """Compute all headline metrics for one (model, split) pair.

    `df` must contain views_72h / tips_gross_72h; `pred` must contain
    views_pred / views_p10 / views_p90 / tips_pred (aligned by position).
    """
    y_views = df["views_72h"].to_numpy(dtype=float)
    y_tips = df["tips_gross_72h"].to_numpy(dtype=float)

    return {
        "spearman_views": spearman(y_views, pred["views_pred"]),
        "log_mae_views": log_mae(y_views, pred["views_pred"]),
        "top10_hit": top_k_hit(y_views, pred["views_pred"], 0.10),
        "top10_lift": top_k_lift(y_views, pred["views_pred"], 0.10),
        "coverage_p10_p90": interval_coverage(y_views, pred["views_p10"], pred["views_p90"]),
        "median_interval_width_log": float(
            np.median(
                np.log1p(pred["views_p90"].clip(lower=0))
                - np.log1p(pred["views_p10"].clip(lower=0))
            )
        ),
        "tips_revenue_mae": revenue_mae(y_tips, pred["tips_pred"]),
        "tips_spearman": spearman(y_tips, pred["tips_pred"]),
    }
