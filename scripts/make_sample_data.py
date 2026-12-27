#!/usr/bin/env python3
"""Generate the deterministic SYNTHETIC sample dataset (W1-2 smoke test)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vse.data.synthetic import generate_videos  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=900, help="number of videos")
    ap.add_argument("--seed", type=int, default=20261227)
    ap.add_argument("--out", default=str(ROOT / "data" / "sample" / "videos_sample.csv"))
    args = ap.parse_args()

    df = generate_videos(n_videos=args.n, seed=args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"wrote {len(df)} synthetic rows -> {out}")


if __name__ == "__main__":
    main()
