"""Shared constants and small helpers for the Studio MVP."""

from __future__ import annotations

import datetime
import json
import uuid
from pathlib import Path

WIDTH = 720
HEIGHT = 1280
FPS = 24
FONTS_DIR = "/usr/share/fonts/opentype/noto"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_REGULAR = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"

STAGE_ORDER = [
    "BRIEF",
    "CONCEPTS",
    "SCRIPT",
    "STORYBOARD",
    "ASSETS",
    "ASSEMBLY",
    "PACKAGING",
    "QC",
    "READY_FOR_PREDICTION",
]


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_dir(path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_json(path, obj) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def short(text: str, n: int = 14) -> str:
    """Trim a string to at most n chars (ellipsis counts as 1)."""
    text = " ".join(str(text).split())
    if len(text) <= n:
        return text
    return text[: n - 1] + "…"
