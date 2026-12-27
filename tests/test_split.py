import pandas as pd

from vse.data.split import creator_group_split, make_splits, time_split
from vse.data.synthetic import generate_videos


def test_time_split_has_no_leakage():
    df = generate_videos(240, seed=1)
    df["published_at"] = pd.to_datetime(df["published_at"], utc=True)
    ordered = df["published_at"].sort_values().reset_index(drop=True)
    cutoff = ordered.iloc[int(len(ordered) * 0.75)]
    train, test = time_split(df, cutoff)
    assert len(train) > 0 and len(test) > 0
    assert train["published_at"].max() < test["published_at"].min()


def test_creator_group_split_disjoint():
    df = generate_videos(240, seed=2)
    train, test = creator_group_split(df, val_frac=0.25, seed=42)
    assert len(train) > 0 and len(test) > 0
    assert set(train["creator_id"]).isdisjoint(set(test["creator_id"]))


def test_make_splits_returns_both():
    df = generate_videos(240, seed=3)
    splits, cutoff = make_splits(df)
    assert set(splits) == {"time_holdout", "unseen_creators"}
    assert cutoff is not None
