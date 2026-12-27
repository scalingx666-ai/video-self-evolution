"""ffmpeg renderer: keyframes -> animated clips -> concat -> subtitles+music -> MP4."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .models import FONTS_DIR, FPS, HEIGHT, WIDTH


class RenderError(RuntimeError):
    pass


def _run(cmd, cwd=None, timeout=600):
    proc = subprocess.run(
        cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout
    )
    if proc.returncode != 0:
        raise RenderError(
            "command failed ({}): {}\n{}".format(proc.returncode, " ".join(map(str, cmd)), proc.stderr[-2500:])
        )
    return proc


def make_shot_clip(keyframe, duration_ms: int, out_mp4, fps: int = FPS, width: int = WIDTH, height: int = HEIGHT) -> str:
    dur = duration_ms / 1000.0
    vf = (
        "zoompan=z='min(1+0.0010*on,1.12)'"
        ":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        ":d=1:s={}x{}:fps={},format=yuv420p".format(width, height, fps)
    )
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-loop", "1", "-framerate", str(fps), "-i", str(keyframe),
        "-t", "{:.3f}".format(dur),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
        "-pix_fmt", "yuv420p", "-r", str(fps),
        str(out_mp4),
    ]
    _run(cmd)
    return str(out_mp4)


def concat_clips(clip_paths, out_mp4, workdir) -> str:
    workdir = Path(workdir)
    lines = ["file '{}'".format(Path(p).resolve().as_posix()) for p in clip_paths]
    list_file = workdir / "concat.txt"
    list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", str(out_mp4)])
    return str(out_mp4)


def mux_final(silent_mp4, subs_ass, music_wav, out_mp4, duration_s: float, workdir) -> str:
    """Burn subtitles, normalize loudness and mux audio into the final MP4."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    for src, name in ((silent_mp4, "silent.mp4"), (subs_ass, "subs.ass"), (music_wav, "music.wav")):
        dst = workdir / name
        if Path(src).resolve() != dst.resolve():
            shutil.copyfile(src, dst)

    dur = round(float(duration_s), 3)
    fade_out_start = max(0.0, dur - 0.6)
    vf = "subtitles=subs.ass:fontsdir={}".format(FONTS_DIR)
    af = "loudnorm=I=-15:TP=-1.5:LRA=11,atrim=0:{dur},afade=t=in:st=0:d=0.3,afade=t=out:st={fade:.3f}:d=0.6".format(
        dur=dur, fade=fade_out_start
    )
    filter_complex = "[0:v]{vf}[v];[1:a]{af}[a]".format(vf=vf, af=af)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", "silent.mp4", "-i", "music.wav",
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", "-movflags", "+faststart",
        "final.mp4",
    ]
    _run(cmd, cwd=str(workdir))
    final = workdir / "final.mp4"
    out = Path(out_mp4)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.resolve() != final.resolve():
        shutil.copyfile(final, out)
    return str(out)


def probe(path) -> dict:
    proc = _run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    data = json.loads(proc.stdout)
    fmt = data.get("format", {})
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
    return {
        "duration_s": float(fmt.get("duration") or 0.0),
        "size_bytes": int(fmt.get("size") or 0),
        "width": int(video.get("width") or 0),
        "height": int(video.get("height") or 0),
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name"),
        "fps": video.get("avg_frame_rate") or video.get("r_frame_rate"),
    }


def volumedetect(path) -> dict:
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    mean = None
    peak = None
    for line in proc.stderr.splitlines():
        if "mean_volume:" in line:
            try:
                mean = float(line.split("mean_volume:")[1].split("dB")[0])
            except ValueError:
                pass
        if "max_volume:" in line:
            try:
                peak = float(line.split("max_volume:")[1].split("dB")[0])
            except ValueError:
                pass
    return {"mean_volume_db": mean, "max_volume_db": peak}
