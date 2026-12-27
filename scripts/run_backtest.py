#!/usr/bin/env python3
"""Run the W1-2 backtest harness on a videos CSV and write JSON + Markdown reports."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vse.data.io import load_videos  # noqa: E402
from vse.eval.backtest import run_backtest  # noqa: E402
from vse.eval.report import results_to_markdown  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default=str(ROOT / "data" / "sample" / "videos_sample.csv"))
    ap.add_argument("--out-dir", default=str(ROOT / "reports" / "sample"))
    ap.add_argument("--cutoff", default=None, help="ISO timestamp; default = 75th percentile of published_at")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    df = load_videos(args.data)
    report = run_backtest(df, cutoff=args.cutoff, seed=args.seed)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "backtest_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    md = results_to_markdown(report, title=f"Backtest report - {Path(args.data).name}")
    (out_dir / "backtest_report.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
