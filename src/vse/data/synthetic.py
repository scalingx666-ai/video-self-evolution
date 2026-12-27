"""Deterministic synthetic data for the W1-2 smoke test.

The sample dataset is SYNTHETIC. It exists only so that the harness, metrics and
tests can run without private platform data. Do not interpret its numbers as
real-world effects.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

PLATFORMS = ["douyin", "tiktok", "bilibili", "xhs"]
PLATFORM_P = [0.70, 0.15, 0.10, 0.05]
CATEGORIES = ["\u77e5\u8bc6", "\u641e\u7b11", "\u7f8e\u98df", "\u5267\u60c5", "\u6d4b\u8bc4", "\u60c5\u611f", "\u751f\u6d3b"]
HOOKS = ["curiosity", "conflict", "shock", "pov", "listicle", "demo", "before_after", "other"]
HOOK_P = [0.20, 0.12, 0.10, 0.13, 0.12, 0.12, 0.08, 0.13]
HOOK_EFFECT = {
    "curiosity": 0.28,
    "conflict": 0.20,
    "shock": 0.30,
    "pov": 0.18,
    "listicle": 0.08,
    "demo": 0.10,
    "before_after": 0.16,
    "other": 0.0,
}
DURATIONS = [15.0, 20.0, 25.0, 30.0, 45.0, 60.0]
DURATION_P = [0.20, 0.20, 0.20, 0.20, 0.12, 0.08]


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def generate_videos(n_videos: int = 900, seed: int = 20261227) -> pd.DataFrame:
    """Generate a synthetic `videos` table with the canonical columns."""
    rng = np.random.default_rng(seed)
    n_creators = max(8, n_videos // 25)

    followers = np.exp(rng.normal(9.2, 1.1, n_creators)).clip(500, 5_000_000).round()
    quality = rng.normal(0.0, 0.35, n_creators)
    tip_rate = _sigmoid(rng.normal(-4.2, 0.5, n_creators))
    avg_views = (followers * rng.uniform(0.3, 3.0, n_creators)).round()
    post_age = rng.integers(30, 900, n_creators)

    creator_idx = rng.integers(0, n_creators, n_videos)

    start = pd.Timestamp("2026-10-01 00:00:00+00:00")
    day = rng.integers(0, 84, n_videos)
    hour_w = (
        np.ones(24)
        + 3.0 * np.exp(-0.5 * ((np.arange(24) - 20) / 2.5) ** 2)
        + 1.5 * np.exp(-0.5 * ((np.arange(24) - 12) / 1.5) ** 2)
    )
    hour_p = hour_w / hour_w.sum()
    hour = rng.choice(np.arange(24), size=n_videos, p=hour_p)
    minute = rng.integers(0, 60, n_videos)
    published_at = (
        start
        + pd.to_timedelta(day, unit="D")
        + pd.to_timedelta(hour, unit="h")
        + pd.to_timedelta(minute, unit="m")
    )

    platform = rng.choice(PLATFORMS, n_videos, p=PLATFORM_P)
    category = rng.choice(CATEGORIES, n_videos)
    hook_type = rng.choice(HOOKS, n_videos, p=HOOK_P)
    duration_s = rng.choice(DURATIONS, n_videos, p=DURATION_P)
    has_face = rng.random(n_videos) < 0.55
    first3s_text_chars = rng.integers(0, 18, n_videos)
    title_len = rng.normal(18, 6, n_videos).clip(5, 45).round().astype(int)
    hashtag_count = rng.integers(0, 6, n_videos)
    cover_text_len = rng.integers(0, 13, n_videos)
    n_shots = rng.integers(3, 11, n_videos)
    avg_shot_len_s = (duration_s / n_shots).round(2)
    voice_present = rng.random(n_videos) < 0.85
    music_present = rng.random(n_videos) < 0.80

    hook_eff = np.array([HOOK_EFFECT[h] for h in hook_type])
    trend = day / 84.0

    log_views72 = (
        0.9 * np.log(followers[creator_idx])
        - 0.6
        + 0.35 * has_face
        + hook_eff
        + 0.08 * (title_len >= 15)
        + 0.04 * hashtag_count
        - 0.010 * np.abs(duration_s - 30.0)
        + 0.10 * music_present
        + 0.15 * voice_present
        + 0.30 * quality[creator_idx]
        + 0.08 * trend
        + rng.normal(0.0, 0.55, n_videos)
    )
    views_72h = np.exp(log_views72).round().clip(10, None)

    frac24 = np.clip(rng.normal(0.55, 0.06, n_videos), 0.35, 0.75)
    views_24h = (views_72h * frac24).round()
    plays_3s_24h = (views_24h * np.clip(rng.normal(0.55, 0.07, n_videos), 0.30, 0.85)).round()

    completion = np.clip(
        _sigmoid(
            -1.4
            + 0.35 * has_face
            + 1.5 * hook_eff
            + 0.02 * (30.0 - duration_s) / 10.0
            + 0.10 * music_present
            + 0.25 * quality[creator_idx]
            + rng.normal(0.0, 0.25, n_videos)
        ),
        0.03,
        0.90,
    )

    like_rate = np.clip(0.035 + 0.14 * completion + 0.01 * has_face + rng.normal(0, 0.01, n_videos), 0.005, 0.40)
    likes_72h = (views_72h * like_rate).round()

    comment_rate = np.clip(0.0015 + 0.012 * completion + 0.002 * hook_eff + rng.normal(0, 0.0015, n_videos), 0.0002, 0.05)
    comments_72h = (views_72h * comment_rate).round()

    share_rate = np.clip(0.0012 + 0.018 * completion + 0.004 * hook_eff + rng.normal(0, 0.0012, n_videos), 0.0001, 0.06)
    shares_72h = (views_72h * share_rate).round()

    save_rate = np.clip(0.002 + 0.03 * completion + rng.normal(0, 0.002, n_videos), 0.0002, 0.08)
    saves_72h = (views_72h * save_rate).round()

    follow_rate = np.clip(0.0003 + 0.008 * completion + 0.002 * has_face + rng.normal(0, 0.0005, n_videos), 0.00002, 0.03)
    follows_72h = (views_72h * follow_rate).round()

    # Tips: zero-inflated count * lognormal ticket; platform keeps 50%.
    p_tip = _sigmoid(
        -4.3
        + 1.8 * completion
        + 0.5 * has_face
        + 0.4 * quality[creator_idx]
        + 0.3 * voice_present
        + rng.normal(0.0, 0.25, n_videos)
    )
    tips_count_72h = rng.poisson(views_72h * p_tip)
    ticket = np.exp(rng.normal(1.9, 0.7, n_videos))
    tips_gross_72h = (tips_count_72h * ticket).round(2)
    tips_net_72h = (tips_gross_72h * 0.5).round(2)

    def _to_24h(x: np.ndarray) -> np.ndarray:
        return (x * np.clip(frac24 + rng.normal(0, 0.03, n_videos), 0.2, 0.9)).round()

    df = pd.DataFrame(
        {
            "video_id": [f"v_{i:05d}" for i in range(n_videos)],
            "creator_id": [f"c_{ci:03d}" for ci in creator_idx],
            "platform": platform,
            "published_at": published_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "category": category,
            "duration_s": duration_s,
            "publish_hour": hour,
            "title_len": title_len,
            "hashtag_count": hashtag_count,
            "cover_text_len": cover_text_len,
            "first3s_has_face": has_face.astype(bool),
            "first3s_text_chars": first3s_text_chars,
            "hook_type": hook_type,
            "n_shots": n_shots,
            "avg_shot_len_s": avg_shot_len_s,
            "voice_present": voice_present.astype(bool),
            "music_present": music_present.astype(bool),
            "creator_followers": followers[creator_idx].astype(int),
            "creator_post_age_days": post_age[creator_idx].astype(int),
            "creator_avg_views_30d": avg_views[creator_idx].astype(int),
            "creator_avg_tip_rate_30d": np.round(tip_rate[creator_idx], 5),
            "views_24h": views_24h.astype(int),
            "views_72h": views_72h.astype(int),
            "plays_3s_24h": plays_3s_24h.astype(int),
            "completion_rate_24h": np.round(completion, 4),
            "likes_24h": _to_24h(likes_72h).astype(int),
            "likes_72h": likes_72h.astype(int),
            "comments_24h": _to_24h(comments_72h).astype(int),
            "comments_72h": comments_72h.astype(int),
            "shares_24h": _to_24h(shares_72h).astype(int),
            "shares_72h": shares_72h.astype(int),
            "saves_24h": _to_24h(saves_72h).astype(int),
            "saves_72h": saves_72h.astype(int),
            "follows_24h": _to_24h(follows_72h).astype(int),
            "follows_72h": follows_72h.astype(int),
            "tips_count_24h": _to_24h(tips_count_72h).astype(int),
            "tips_count_72h": tips_count_72h.astype(int),
            "tips_gross_24h": _to_24h(tips_gross_72h).astype(float),
            "tips_gross_72h": tips_gross_72h.astype(float),
            "tips_net_24h": (tips_gross_72h * 0.5 * 0.55).round(2),
            "tips_net_72h": tips_net_72h.astype(float),
        }
    )
    return df.sort_values("published_at").reset_index(drop=True)
