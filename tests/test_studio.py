import json
import shutil
from pathlib import Path

import pytest

from vse.studio.assets import palette_for, render_keyframe, synth_music, write_ass
from vse.studio.director import build_script, generate_concepts
from vse.studio.pipeline import compose_genome, run_studio
from vse.studio.render import probe
from vse.studio.storyboard import build_storyboard, flatten_shots, storyboard_duration_ms

ROOT = Path(__file__).resolve().parents[1]
BRIEF_PATH = ROOT / "examples" / "briefs" / "ai_tools_001.json"


def _brief() -> dict:
    return json.loads(BRIEF_PATH.read_text(encoding="utf-8"))


def test_concepts_and_script_durations():
    brief = _brief()
    concepts = generate_concepts(brief, 3)
    assert len(concepts) == 3
    assert len({c["pattern"] for c in concepts}) == 3
    for c in concepts:
        script = build_script(c, brief)
        beats = script["beats"]
        assert beats[0]["purpose"] == "hook"
        assert beats[0]["end_ms"] <= 3000
        assert beats[-1]["end_ms"] == brief["duration_ms"]
        assert sum(b["end_ms"] - b["start_ms"] for b in beats) == brief["duration_ms"]


def test_storyboard_totals_and_shot_fields():
    brief = _brief()
    c = generate_concepts(brief, 1)[0]
    script = build_script(c, brief)
    sb = build_storyboard(script, brief, c)
    shots = flatten_shots(sb)
    assert len(shots) >= 3
    assert storyboard_duration_ms(sb) == brief["duration_ms"]
    for sh in shots:
        for key in ("shot_id", "duration_ms", "shot_size", "subject", "action"):
            assert key in sh
    assert sum(int(sh["duration_ms"]) for sh in shots) == brief["duration_ms"]


def test_compose_genome_matches_schema_required():
    brief = _brief()
    c = generate_concepts(brief, 1)[0]
    script = build_script(c, brief)
    sb = build_storyboard(script, brief, c)
    genome = compose_genome(brief, c, script, sb, "g_test")
    schema = json.loads((ROOT / "schemas" / "content_genome.schema.json").read_text())
    for key in schema["required"]:
        assert key in genome, key


def test_write_ass(tmp_path):
    brief = _brief()
    c = generate_concepts(brief, 1)[0]
    script = build_script(c, brief)
    sb = build_storyboard(script, brief, c)
    p = tmp_path / "subs.ass"
    n = write_ass(flatten_shots(sb), p)
    assert n >= 3
    text = p.read_text(encoding="utf-8")
    assert "[Events]" in text and "Dialogue:" in text


def test_synth_music(tmp_path):
    p = tmp_path / "m.wav"
    synth_music(2.0, p, seed=1)
    assert p.exists() and p.stat().st_size > 50_000


def test_keyframe_renders(tmp_path):
    brief = _brief()
    c = generate_concepts(brief, 1)[0]
    script = build_script(c, brief)
    sb = build_storyboard(script, brief, c)
    shots = flatten_shots(sb)
    p = tmp_path / "kf.png"
    render_keyframe(shots[0], 0, len(shots), p, palette_for(c["pattern"]), brief, seed=0)
    assert p.exists() and p.stat().st_size > 5_000


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_run_studio_end_to_end(tmp_path):
    brief = _brief()
    brief["duration_ms"] = 6000
    brief["key_points"] = brief["key_points"][:1]
    brief["variants"] = 1
    bpath = tmp_path / "brief.json"
    bpath.write_text(json.dumps(brief, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "run"
    report = run_studio(bpath, out, variants=1, seed=1)
    assert report["n_variants"] == 1
    v = report["variants"][0]
    mp4 = out / v["paths"]["mp4"]
    assert mp4.exists()
    facts = probe(mp4)
    assert facts["width"] == 720 and facts["height"] == 1280
    assert facts["video_codec"] == "h264" and facts["audio_codec"] == "aac"
    checks = v["qc"]["checks"]
    assert checks["file_exists"] and checks["resolution_720x1280"] and checks["subtitles_present"]
    assert (out / "project.json").exists()
