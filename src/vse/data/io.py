"""Loading and validating the canonical `videos` table.

Column definitions live in docs/DATA_DICTIONARY.md.
"""

from __future__ import annotations

import pandas as pd

ID_COLUMNS = ["video_id", "creator_id", "platform", "published_at", "category"]

CONTENT_NUMERIC = [
    "duration_s",
    "publish_hour",
    "title_len",
    "hashtag_count",
    "cover_text_len",
    "first3s_text_chars",
    "n_shots",
    "avg_shot_len_s",
]
CONTENT_BOOL = ["first3s_has_face", "voice_present", "music_present"]
CREATOR_NUMERIC = [
    "creator_followers",
    "creator_post_age_days",
    "creator_avg_views_30d",
    "creator_avg_tip_rate_30d",
]
CATEGORICAL = ["platform", "category", "hook_type"]

LABEL_VIEWS = ["views_24h", "views_72h", "plays_3s_24h", "completion_rate_24h"]
LABEL_ENGAGEMENT = [
    "likes_24h", "likes_72h",
    "comments_24h", "comments_72h",
    "shares_24h", "shares_72h",
    "saves_24h", "saves_72h",
    "follows_24h", "follows_72h",
]
LABEL_TIPS = [
    "tips_gross_24h", "tips_gross_72h",
    "tips_net_24h", "tips_net_72h",
    "tips_count_24h", "tips_count_72h",
]

REQUIRED_COLUMNS = (
    ID_COLUMNS
    + ["hook_type"]
    + CONTENT_NUMERIC
    + CONTENT_BOOL
    + CREATOR_NUMERIC
    + LABEL_VIEWS
    + LABEL_ENGAGEMENT
    + LABEL_TIPS
)

RATE_COLUMNS = ["completion_rate_24h", "creator_avg_tip_rate_30d"]

NON_NEGATIVE_COLUMNS = (
    CONTENT_NUMERIC
    + CREATOR_NUMERIC
    + [
        "views_24h", "views_72h", "plays_3s_24h",
        "likes_24h", "likes_72h", "comments_24h", "comments_72h",
        "shares_24h", "shares_72h", "saves_24h", "saves_72h",
        "follows_24h", "follows_72h",
        "tips_gross_24h", "tips_gross_72h", "tips_net_24h", "tips_net_72h",
        "tips_count_24h", "tips_count_72h",
    ]
)


def load_videos(path, validate: bool = True) -> pd.DataFrame:
    """Load a videos CSV (features known at publish + 24h/72h outcomes)."""
    df = pd.read_csv(path)
    if "published_at" in df.columns:
        df["published_at"] = pd.to_datetime(df["published_at"], utc=True, errors="coerce")
    if validate:
        problems = validate_videos(df)
        if problems:
            raise ValueError("videos table failed validation:\n - " + "\n - ".join(problems))
    return df


def validate_videos(df: pd.DataFrame) -> list[str]:
    """Return a list of human-readable problems; empty list means valid."""
    problems: list[str] = []
    missing = sorted(set(REQUIRED_COLUMNS) - set(df.columns))
    if missing:
        return [f"missing columns: {missing}"]

    if df["video_id"].isna().any():
        problems.append("video_id contains nulls")
    if df["video_id"].duplicated().any():
        problems.append("video_id is not unique")
    if df["published_at"].isna().any():
        problems.append("published_at contains unparsable/null timestamps")

    for col in NON_NEGATIVE_COLUMNS:
        if col not in df.columns:
            continue
        if (df[col] < 0).any():
            problems.append(f"{col} has negative values")

    for col in RATE_COLUMNS:
        if ((df[col] < 0) | (df[col] > 1)).any():
            problems.append(f"{col} must be within [0, 1]")

    if (df["views_72h"] < df["views_24h"]).any():
        problems.append("views_72h < views_24h for some rows")

    return problems
