"""Storyboard builder: script beats -> scenes -> shots."""

from __future__ import annotations

import random

SHOT_SIZES = ["close_up", "medium", "wide", "close_up", "medium"]
CAMERAS = ["push_in", "static", "pan_left", "pull_out", "pan_right"]
SUBJECTS = {
    "hook": ["主角特写", "人物近景"],
    "context": ["办公桌", "电脑屏幕"],
    "payoff": ["步骤演示", "工具界面", "结果卡片"],
    "cta": ["评论区", "手机屏幕"],
}
ACTIONS = {
    "hook": ["直视镜头，压低声音", "快速推近，抓住注意力"],
    "context": ["展示混乱桌面与时钟", "快速切屏，呈现痛点"],
    "payoff": ["放大关键步骤", "分屏对比前后结果", "高亮数字与清单"],
    "cta": ["指向评论区", "展示领取方式"],
}


def _split_ms(total: int, n: int) -> list[int]:
    base = total // n
    rem = total - base * n
    return [base + (1 if i < rem else 0) for i in range(n)]


def flatten_shots(storyboard: dict) -> list[dict]:
    return [shot for scene in storyboard.get("scenes", []) for shot in scene.get("shots", [])]


def storyboard_duration_ms(storyboard: dict) -> int:
    return int(sum(int(s["duration_ms"]) for s in flatten_shots(storyboard)))


def build_storyboard(script: dict, brief: dict, concept: dict, seed: int = 42) -> dict:
    rng = random.Random(seed)
    scenes = []
    shot_no = 0

    for scene_idx, beat in enumerate(script["beats"]):
        dur = int(beat["end_ms"]) - int(beat["start_ms"])
        # ~2.6s per shot, clamp to 1..3 shots per beat
        n = max(1, min(3, int(round(dur / 2600.0))))
        parts = _split_ms(dur, n)
        cur = int(beat["start_ms"])
        shots = []
        for k, d in enumerate(parts):
            shot_no += 1
            purpose = beat["purpose"]
            is_first = k == 0
            shot = {
                "shot_id": f"sh_{shot_no:03d}",
                "duration_ms": int(d),
                "shot_size": SHOT_SIZES[(shot_no + scene_idx) % len(SHOT_SIZES)],
                "camera": CAMERAS[(shot_no + scene_idx) % len(CAMERAS)],
                "subject": rng.choice(SUBJECTS.get(purpose, ["画面"])),
                "action": rng.choice(ACTIONS.get(purpose, ["展示"])),
                "dialogue": beat["text"] if is_first else "",
                "on_screen_text": beat["on_screen_text"] if is_first else "",
                "sfx": "whoosh" if purpose == "hook" else ("ding" if purpose == "cta" else "pop"),
                "music_cue": "beat_drop" if purpose == "hook" else "bed",
                "keyframe_prompt": f"{beat['visual_hint']} | {beat['on_screen_text']} | {brief.get('topic', '')}",
                "reference_ids": [],
                # extra fields used by the renderer/QC (schema allows additional properties)
                "purpose": purpose,
                "beat_id": beat["id"],
                "start_ms": cur,
                "end_ms": cur + int(d),
            }
            shots.append(shot)
            cur += int(d)
        scenes.append({"id": f"scene_{scene_idx + 1:02d}", "shots": shots})

    return {"scenes": scenes}
