"""Studio pipeline: brief -> N variants -> genome + assets + MP4 + cover + QC + report.

Stages per variant follow the state machine in state.py:
CONCEPTS -> SCRIPT -> STORYBOARD -> ASSETS -> ASSEMBLY -> PACKAGING -> QC -> READY_FOR_PREDICTION
"""

from __future__ import annotations

import shutil
from pathlib import Path

from .assets import palette_for, render_cover, render_keyframe, synth_music, write_ass
from .director import build_script, generate_concepts
from .gateway import CostLedger, LLMClient
from .models import FPS, HEIGHT, WIDTH, ensure_dir, now_iso, read_json, write_json
from .qc import qc_to_markdown, run_qc
from .render import concat_clips, make_shot_clip, mux_final
from .state import PipelineState
from .storyboard import build_storyboard, flatten_shots, storyboard_duration_ms


def compose_genome(brief: dict, concept: dict, script: dict, storyboard: dict, gid: str, fps: int = FPS,
                   width: int = WIDTH, height: int = HEIGHT) -> dict:
    beats = [
        {
            "id": b["id"],
            "start_ms": int(b["start_ms"]),
            "end_ms": int(b["end_ms"]),
            "purpose": b["purpose"],
            "text": b["text"],
            "on_screen_text": b.get("on_screen_text", ""),
            "visual_hint": b.get("visual_hint", ""),
        }
        for b in script["beats"]
    ]
    return {
        "id": gid,
        "project_id": brief.get("project_id", "p_demo"),
        "parent_id": None,
        "version": 1,
        "mutation": {"op": "initial", "params": {"pattern": concept["pattern"]}},
        "brief": {
            "topic": brief.get("topic", ""),
            "platform": brief.get("platform", "douyin"),
            "audience": brief.get("audience", ""),
            "goal": brief.get("goal", "views"),
            "duration_ms": int(brief.get("duration_ms", 20000)),
        },
        "title": {"chosen": concept["title"], "variants": [concept["title"]]},
        "cover": {"asset_id": "cover", "text_overlay": concept.get("cover_text", ""), "frame_ms": 0},
        "hook": script["hook"],
        "script": {"beats": beats},
        "storyboard": storyboard,
        "packaging": {
            "caption": concept["title"],
            "hashtags": brief.get("hashtags", ["#AI工具", "#效率"]),
            "publish_time": brief.get("publish_time", ""),
        },
        "spec": {"aspect": "9:16", "fps": fps, "resolution": f"{width}x{height}"},
        "lineage": {"generation": 0, "elite": False, "tags": [f"hook:{concept['pattern']}", "mutation:initial"]},
    }


def generate_assets(genome: dict, variant_dir, brief: dict, concept: dict, seed: int = 0,
                    fps: int = FPS, width: int = WIDTH, height: int = HEIGHT) -> dict:
    adir = ensure_dir(Path(variant_dir) / "assets")
    shots = flatten_shots(genome["storyboard"])
    palette = palette_for(concept["pattern"])
    keyframes = []
    for i, shot in enumerate(shots):
        p = adir / f"shot_{i + 1:02d}.png"
        render_keyframe(shot, i, len(shots), p, palette, brief, seed=seed + i)
        keyframes.append(str(p))
    cover = adir / "cover.png"
    render_cover(brief, concept, genome, cover, palette)
    total_ms = storyboard_duration_ms(genome["storyboard"])
    music = adir / "music.wav"
    synth_music(total_ms / 1000.0, music, seed=seed)
    subs = adir / "subs.ass"
    subs_lines = write_ass(shots, subs)
    return {
        "keyframes": keyframes,
        "cover": str(cover),
        "music": str(music),
        "subs": str(subs),
        "subs_lines": subs_lines,
        "n_shots": len(shots),
    }


def render_variant(genome: dict, assets: dict, variant_dir, fps: int = FPS, width: int = WIDTH,
                   height: int = HEIGHT) -> dict:
    shots = flatten_shots(genome["storyboard"])
    wdir = ensure_dir(Path(variant_dir) / "render")
    clips = []
    for i, shot in enumerate(shots):
        clip = wdir / f"clip_{i + 1:02d}.mp4"
        make_shot_clip(assets["keyframes"][i], int(shot["duration_ms"]), clip, fps=fps, width=width, height=height)
        clips.append(str(clip))
    silent = wdir / "silent.mp4"
    concat_clips(clips, silent, wdir)
    final = Path(variant_dir) / "final.mp4"
    total_s = storyboard_duration_ms(genome["storyboard"]) / 1000.0
    mux_final(silent, assets["subs"], assets["music"], final, total_s, wdir)
    cover = Path(variant_dir) / "cover.png"
    shutil.copyfile(assets["cover"], cover)
    return {"mp4": str(final), "cover": str(cover), "workdir": str(wdir), "n_clips": len(clips)}


def _rel(path, root: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(root.resolve()))
    except Exception:
        return str(path)


def studio_report_markdown(report: dict) -> str:
    lines = [
        f"# Studio report — {report['project_id']}",
        "",
        f"- generated_at: {report['generated_at']}",
        f"- variants: {report['n_variants']}",
        f"- all_qc_passed: {report['all_qc_passed']}",
        f"- cost_total_usd: {report['cost']['total_usd']} (mock providers)",
        "",
        "| genome | pattern | title | duration_ms | shots | subs | QC | mp4 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for v in report["variants"]:
        lines.append(
            f"| {v['genome_id']} | {v['pattern']} | {v['title']} | {v['duration_ms']} | {v['shots']} | "
            f"{v['subs_lines']} | {'PASS' if v['qc_passed'] else 'FAIL'} | {v['paths']['mp4']} |"
        )
    lines.append("")
    lines.append("> Rendered files live under the output directory; binary assets are git-ignored and can be re-generated with the CLI.")
    lines.append("")
    return "\n".join(lines)


def run_studio(brief_path, out_dir, variants: int | None = None, seed: int = 42, llm_mode: str = "template",
               fps: int = FPS, width: int = WIDTH, height: int = HEIGHT) -> dict:
    brief = read_json(brief_path)
    n_variants = int(variants or brief.get("variants", 3))
    root = ensure_dir(out_dir)
    project_id = brief.get("project_id") or f"p_{Path(brief_path).stem}"
    state = PipelineState(project_id, brief, root)

    state.project_stage("CONCEPTS", n=n_variants)
    llm = LLMClient(llm_mode)
    concepts = generate_concepts(brief, n=n_variants, llm=llm)

    ledger = CostLedger()
    ledger.add(
        stage="concepts",
        provider="template-director" if not llm.available else "llm",
        units=n_variants,
        unit="concepts",
        usd=0.0,
        note="mock / template director has zero marginal cost",
    )

    target_ms = int(brief.get("duration_ms", 20000))
    variant_reports = []
    for i, concept in enumerate(concepts):
        gid = f"g_{i + 1:02d}_{concept['pattern']}"
        vdir = ensure_dir(root / "variants" / gid)

        state.variant_stage(gid, "CONCEPTS", pattern=concept["pattern"])
        state.variant_stage(gid, "SCRIPT")
        script = build_script(concept, brief)

        state.variant_stage(gid, "STORYBOARD")
        storyboard = build_storyboard(script, brief, concept, seed=seed + i)
        genome = compose_genome(brief, concept, script, storyboard, gid, fps=fps, width=width, height=height)
        write_json(vdir / "genome.json", genome)

        state.variant_stage(gid, "ASSETS")
        assets = generate_assets(genome, vdir, brief, concept, seed=seed + i, fps=fps, width=width, height=height)
        ledger.add(stage="assets", provider="mock-pil+numpy", units=len(assets["keyframes"]), unit="images", usd=0.0, note=gid)

        state.variant_stage(gid, "ASSEMBLY")
        rendered = render_variant(genome, assets, vdir, fps=fps, width=width, height=height)

        state.variant_stage(gid, "PACKAGING")
        state.variant_stage(gid, "QC")
        qc = run_qc(rendered["mp4"], genome, rendered["cover"], assets["subs_lines"], target_ms)
        write_json(vdir / "qc.json", qc)
        (vdir / "qc.md").write_text(qc_to_markdown(gid, qc), encoding="utf-8")
        if qc["passed"]:
            state.variant_stage(gid, "READY_FOR_PREDICTION", qc_passed=True)
        else:
            state.variant_stage(gid, "QC", qc_passed=False)

        variant_reports.append(
            {
                "genome_id": gid,
                "pattern": concept["pattern"],
                "title": concept["title"],
                "hook": concept["hook"],
                "stage": "READY_FOR_PREDICTION" if qc["passed"] else "QC",
                "qc_passed": qc["passed"],
                "qc": {"checks": qc["checks"], "facts": qc["facts"]},
                "duration_ms": storyboard_duration_ms(storyboard),
                "shots": assets["n_shots"],
                "subs_lines": assets["subs_lines"],
                "paths": {
                    "dir": _rel(vdir, root),
                    "mp4": _rel(rendered["mp4"], root),
                    "cover": _rel(rendered["cover"], root),
                    "genome": _rel(vdir / "genome.json", root),
                    "qc": _rel(vdir / "qc.json", root),
                },
            }
        )

    all_passed = bool(variant_reports) and all(v["qc_passed"] for v in variant_reports)
    state.project_stage("ASSEMBLY", variants=len(variant_reports))
    state.project_stage("PACKAGING")
    state.project_stage("QC", passed=all_passed)
    if all_passed:
        state.project_stage("READY_FOR_PREDICTION")
    else:
        state.project_state = "FAILED"
        state.save()

    report = {
        "project_id": project_id,
        "generated_at": now_iso(),
        "brief": brief,
        "n_variants": len(variant_reports),
        "all_qc_passed": all_passed,
        "variants": variant_reports,
        "cost": ledger.to_dict(),
        "state_file": "project.json",
    }
    write_json(root / "studio_report.json", report)
    ledger.save(root / "cost_report.json")
    (root / "studio_report.md").write_text(studio_report_markdown(report), encoding="utf-8")
    return report
