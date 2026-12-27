#!/usr/bin/env python3
"""Wrapper: run the Studio MVP pipeline (brief -> rendered variants)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vse.studio.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
