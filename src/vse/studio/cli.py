"""CLI: python -m vse.studio.cli run --brief examples/briefs/ai_tools_001.json --out runs/sample"""

from __future__ import annotations

import argparse

from .models import FPS
from .pipeline import run_studio


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="vse-studio", description="Studio MVP: brief -> N rendered short videos")
    sub = ap.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="generate variants from a brief JSON")
    run.add_argument("--brief", required=True)
    run.add_argument("--out", required=True)
    run.add_argument("--variants", type=int, default=None)
    run.add_argument("--seed", type=int, default=42)
    run.add_argument("--fps", type=int, default=FPS)
    run.add_argument("--llm", choices=["template", "http"], default="template")
    args = ap.parse_args(argv)

    if args.cmd == "run":
        report = run_studio(
            args.brief,
            args.out,
            variants=args.variants,
            seed=args.seed,
            llm_mode=args.llm,
            fps=args.fps,
        )
        print("variants:", report["n_variants"], "all_qc_passed:", report["all_qc_passed"])
        for v in report["variants"]:
            print(
                " -",
                v["genome_id"],
                "|",
                v["title"],
                "| qc:",
                "PASS" if v["qc_passed"] else "FAIL",
                "|",
                v["paths"]["mp4"],
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
