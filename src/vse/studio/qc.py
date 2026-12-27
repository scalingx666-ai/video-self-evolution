"""QC gates for Studio MVP renders: duration / resolution / codec / loudness / cover / subtitles / hook."""

from __future__ import annotations

from pathlib import Path

from .render import probe, volumedetect
from .storyboard import flatten_shots


def run_qc(mp4_path, genome: dict, cover_path, subs_lines: int, target_ms: int) -> dict:
    mp4 = Path(mp4_path)
    cover = Path(cover_path)
    facts = probe(mp4) if mp4.exists() else {}
    vol = volumedetect(mp4) if mp4.exists() else {}

    shots = flatten_shots(genome.get("storyboard", {}))
    shots_total = sum(int(s["duration_ms"]) for s in shots)
    duration_ms = float(facts.get("duration_s", 0.0)) * 1000.0
    mean_vol = vol.get("mean_volume_db")
    max_vol = vol.get("max_volume_db")

    checks = {
        "file_exists": mp4.exists() and mp4.stat().st_size > 10_000,
        "duration_ok": abs(duration_ms - target_ms) <= 800,
        "resolution_720x1280": facts.get("width") == 720 and facts.get("height") == 1280,
        "video_h264": facts.get("video_codec") == "h264",
        "audio_present": bool(facts.get("audio_codec")),
        "loudness_ok": bool(
            mean_vol is not None
            and -22.0 <= mean_vol <= -11.0
            and (max_vol is None or max_vol <= -0.3)
        ),
        "cover_exists": cover.exists() and cover.stat().st_size > 5_000,
        "subtitles_present": int(subs_lines) > 0,
        "hook_present": int(genome.get("hook", {}).get("duration_ms", 99999)) <= 3000
        and bool(genome.get("hook", {}).get("script")),
        "shots_sum_to_target": shots_total == int(target_ms),
        "structure_ok": len(shots) >= 3 and len(genome.get("script", {}).get("beats", [])) >= 3,
    }
    return {
        "passed": bool(all(checks.values())),
        "checks": checks,
        "facts": {
            "duration_ms": round(duration_ms, 1),
            "target_ms": int(target_ms),
            "mp4": facts,
            "volume": vol,
            "shots": len(shots),
            "subs_lines": int(subs_lines),
        },
    }


def qc_to_markdown(genome_id: str, qc: dict) -> str:
    lines = [f"# QC — {genome_id}", "", f"**passed: {qc['passed']}**", "", "| check | ok |", "|---|---|"]
    for k, v in qc.get("checks", {}).items():
        lines.append(f"| {k} | {'PASS' if v else 'FAIL'} |")
    f = qc.get("facts", {})
    lines += [
        "",
        f"- duration_ms: {f.get('duration_ms')} (target {f.get('target_ms')})",
        f"- shots: {f.get('shots')}, subtitle lines: {f.get('subs_lines')}",
        f"- audio: {f.get('volume')}",
        f"- video: {f.get('mp4')}",
        "",
    ]
    return "\n".join(lines)
