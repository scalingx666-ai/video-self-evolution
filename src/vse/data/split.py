"""Train/test splits for the backtest protocol (docs/EVAL_PROTOCOL.md)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _ensure_utc(ts) -> pd.Timestamp:
    ts = pd.Timestamp(ts)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def _ensure_datetime(df: pd.DataFrame) -> pd.DataFrame:
    if pd.api.types.is_datetime64_any_dtype(df["published_at"]):
        return df
    out = df.copy()
    out["published_at"] = pd.to_datetime(out["published_at"], utc=True)
    return out


def time_split(df: pd.DataFrame, cutoff) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Train on videos published before `cutoff`, test on videos published at/after it."""
    cutoff = _ensure_utc(cutoff)
    df = _ensure_datetime(df)
    train = df[df["published_at"] < cutoff].reset_index(drop=True)
    test = df[df["published_at"] >= cutoff].reset_index(drop=True)
    if len(train) == 0 or len(test) == 0:
        raise ValueError(f"time_split produced an empty side for cutoff={cutoff}")
    return train, test


def creator_group_split(
    df: pd.DataFrame, val_frac: float = 0.25, seed: int = 42
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Hold out a random subset of creators entirely (tests generalisation to new creators)."""
    creators = np.array(sorted(df["creator_id"].dropna().unique().tolist()))
    rng = np.random.default_rng(seed)
    rng.shuffle(creators)
    n_val = max(1, int(round(len(creators) * val_frac)))
    val = set(creators[:n_val].tolist())
    train = df[~df["creator_id"].isin(val)].reset_index(drop=True)
    test = df[df["creator_id"].isin(val)].reset_index(drop=True)
    if len(train) == 0 or len(test) == 0:
        raise ValueError("creator_group_split produced an empty side; need more creators")
    return train, test


def make_splits(
    df: pd.DataFrame, cutoff=None, seed: int = 42
) -> tuple[dict[str, tuple[pd.DataFrame, pd.DataFrame]], pd.Timestamp]:
    """Return (splits, cutoff_used).

    Splits:
      * time_holdout   - future videos from the same creators
      * unseen_creators - random 25% of creators held out entirely
    """
    df = _ensure_datetime(df)
    if cutoff is None:
        # Robust to pandas versions where datetime .quantile() is unreliable:
        ordered = df["published_at"].sort_values().reset_index(drop=True)
        cutoff = ordered.iloc[min(len(ordered) - 1, int(len(ordered) * 0.75))]
    cutoff = _ensure_utc(cutoff)
    splits = {
        "time_holdout": time_split(df, cutoff),
        "unseen_creators": creator_group_split(df, val_frac=0.25, seed=seed),
    }
    return splits, cutoff
