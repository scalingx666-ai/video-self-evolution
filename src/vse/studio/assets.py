"""Mock asset providers for the Studio MVP.

* keyframes + covers: rendered locally with PIL (deterministic, no external API)
* subtitles: ASS file burned in by ffmpeg (libass)
* music: a small numpy chord/kick/hat bed written as WAV

Real image/video/TTS/music providers plug in behind the same functions later.
"""

from __future__ import annotations

import math
import random
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .models import FONT_BOLD, FONT_REGULAR, HEIGHT, WIDTH

PALETTES = {
    "curiosity": {"accent": (255, 209, 74), "bg2": (36, 26, 78)},
    "conflict": {"accent": (255, 96, 84), "bg2": (72, 18, 28)},
    "pov": {"accent": (84, 220, 198), "bg2": (10, 56, 66)},
    "listicle": {"accent": (142, 168, 255), "bg2": (26, 34, 92)},
}
DEFAULT_PALETTE = {"accent": (255, 209, 74), "bg2": (36, 26, 78)}


def palette_for(pattern: str) -> dict:
    p = dict(PALETTES.get(pattern, DEFAULT_PALETTE))
    p["top"] = (9, 13, 28)
    p["bottom"] = p["bg2"]
    p["chip"] = p["accent"]
    return p


@lru_cache(maxsize=64)
def _font(size: int, bold: bool = True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, int(size))


def _lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def wrap_text(draw, text: str, font, max_width: int) -> list[str]:
    """Greedy CJK-friendly wrap (breaks on spaces when present, else char-by-char)."""
    lines: list[str] = []
    for para in str(text).split("\n"):
        if " " in para:
            tokens = para.split(" ")
            cur = ""
            for tok in tokens:
                trial = tok if not cur else cur + " " + tok
                if cur and draw.textlength(trial, font=font) > max_width:
                    lines.append(cur)
                    cur = tok
                else:
                    cur = trial
            lines.append(cur)
        else:
            cur = ""
            for ch in para:
                trial = cur + ch
                if cur and draw.textlength(trial, font=font) > max_width:
                    lines.append(cur)
                    cur = ch
                else:
                    cur = trial
            lines.append(cur)
    return [ln for ln in lines if ln] or [""]


def fit_text(draw, text: str, max_width: int, start_size: int, min_size: int = 56, max_lines: int = 1):
    """Shrink the font until text fits in <= max_lines; returns (font, lines)."""
    size = int(start_size)
    while size > min_size:
        font = _font(size)
        lines = wrap_text(draw, text, font, max_width)
        if len(lines) <= max_lines:
            return font, lines
        size -= 4
    font = _font(min_size)
    return font, wrap_text(draw, text, font, max_width)


def _gradient(top, bottom) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), top)
    d = ImageDraw.Draw(img)
    for y in range(HEIGHT):
        d.line([(0, y), (WIDTH, y)], fill=_lerp(top, bottom, y / max(1, HEIGHT - 1)))
    return img


def _decorate(img: Image.Image, palette: dict, seed: int = 0) -> Image.Image:
    rng = random.Random(seed)
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    acc = palette["accent"]
    # big soft accent circle at bottom-right + white circle top-left
    od.ellipse([WIDTH - 420, HEIGHT - 560, WIDTH + 220, HEIGHT + 60], fill=acc + (34,))
    od.ellipse([-180, -160, 360, 380], fill=(255, 255, 255, 16))
    od.ellipse([WIDTH - 150, 180, WIDTH - 70, 260], fill=(255, 255, 255, 30))
    # dotted grid (subtle)
    for gx in range(30, WIDTH, 90):
        for gy in range(240, HEIGHT - 160, 90):
            if rng.random() < 0.35:
                od.ellipse([gx, gy, gx + 5, gy + 5], fill=(255, 255, 255, 26))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def _chip(draw, text: str, palette: dict, x: int = 44, y: int = 54, size: int = 30) -> None:
    f = _font(size)
    w = int(draw.textlength(text, font=f)) + 44
    draw.rounded_rectangle([x, y, x + w, y + size + 26], radius=(size + 26) // 2, fill=palette["chip"])
    draw.text((x + 22, y + 10), text, font=f, fill=(16, 20, 30))


def render_keyframe(shot: dict, index: int, total_shots: int, out_path, palette: dict, brief: dict, seed: int = 0) -> str:
    img = _decorate(_gradient(palette["top"], palette["bottom"]), palette, seed + index)
    d = ImageDraw.Draw(img)
    _chip(d, brief.get("tag") or "AI 工具 · 效率", palette)

    purpose = shot.get("purpose", "other")
    main = shot.get("on_screen_text") or ""
    if purpose == "hook":
        main_font, lines = fit_text(d, main, WIDTH - 110, 96, min_size=56, max_lines=1)
    elif purpose == "step":
        main_font, lines = fit_text(d, main, WIDTH - 110, 84, min_size=56, max_lines=1)
    else:
        main_font, lines = fit_text(d, main, WIDTH - 110, 76, min_size=52, max_lines=2)
    lines = lines[:3]
    y = 430 if len(lines) <= 2 else 360
    for ln in lines:
        d.text((54, y), ln, font=main_font, fill=(255, 255, 255))
        y += int(main_font.size * 1.2)
    if lines:
        lw = int(d.textlength(lines[-1], font=main_font))
        d.rounded_rectangle([54, y + 4, 54 + max(120, lw), y + 20], radius=8, fill=palette["accent"])
        y += 74

    dialogue = shot.get("dialogue") or ""
    if dialogue and purpose != "hook":
        sub_font = _font(38, bold=False)
        for ln in wrap_text(d, dialogue, sub_font, WIDTH - 120)[:3]:
            d.text((54, y), ln, font=sub_font, fill=(212, 222, 248))
            y += 58

    if purpose == "cta":
        d.rounded_rectangle([54, HEIGHT - 330, WIDTH - 54, HEIGHT - 210], radius=40, outline=palette["accent"], width=5)
        d.text((86, HEIGHT - 300), "评论区扣 1 · 发你清单", font=_font(36), fill=palette["accent"])

    footer_y = HEIGHT - 84
    d.text((54, footer_y), f"{index + 1:02d} / {total_shots:02d}", font=_font(26, bold=False), fill=(150, 160, 190))
    d.text((WIDTH - 210, footer_y), "AI 生成 · 演示", font=_font(24, bold=False), fill=(130, 140, 170))
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return str(out_path)


def render_cover(brief: dict, concept: dict, genome: dict, out_path, palette: dict) -> str:
    img = _decorate(_gradient(palette["top"], palette["bottom"]), palette, seed=7)
    d = ImageDraw.Draw(img)
    _chip(d, brief.get("tag") or "AI 工具 · 效率", palette)

    cover_text = (genome.get("cover") or {}).get("text_overlay") or concept.get("cover_text") or ""
    f_big, lines = fit_text(d, cover_text, WIDTH - 100, 104, min_size=60, max_lines=1)
    lines = lines[:3]
    y = 300
    for ln in lines:
        d.text((50, y), ln, font=f_big, fill=palette["accent"])
        y += int(f_big.size * 1.16)

    title = (genome.get("title") or {}).get("chosen") or concept.get("title") or ""
    f_title = _font(44)
    for ln in wrap_text(d, title, f_title, WIDTH - 110)[:4]:
        d.text((54, y + 60), ln, font=f_title, fill=(255, 255, 255))
        y += 62

    d.rounded_rectangle([54, HEIGHT - 220, WIDTH - 54, HEIGHT - 110], radius=38, fill=palette["chip"])
    d.text((96, HEIGHT - 192), brief.get("cta") or "评论区扣 1，发你清单", font=_font(36), fill=(16, 20, 30))
    d.text((54, HEIGHT - 84), "AI 生成 · 演示", font=_font(24, bold=False), fill=(130, 140, 170))
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return str(out_path)


# ---------------------------------------------------------------- subtitles

ASS_HEADER = (
    "[Script Info]\n"
    "ScriptType: v4.00+\n"
    "PlayResX: 720\n"
    "PlayResY: 1280\n"
    "WrapStyle: 0\n"
    "ScaledBorderAndShadow: yes\n"
    "\n"
    "[V4+ Styles]\n"
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
    "Style: Default,Noto Sans CJK SC,46,&H00FFFFFF,&H000000FF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,5,1,2,44,44,120,1\n"
    "\n"
    "[Events]\n"
    "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
)


def ass_time(ms: int) -> str:
    cs = int(round(ms / 10.0))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _wrap_sub(text: str, max_chars: int = 14, max_lines: int = 3) -> str:
    text = str(text).replace("{", "(").replace("}", ")").strip()
    lines = []
    while text and len(lines) < max_lines:
        lines.append(text[:max_chars])
        text = text[max_chars:]
    return r"\N".join(lines)


def write_ass(shots: list[dict], out_path) -> int:
    """Write an ASS subtitle file for the shots; returns the number of dialogue lines."""
    entries = []
    for shot in shots:
        text = shot.get("dialogue") or shot.get("on_screen_text") or ""
        if not text:
            continue
        entries.append(
            "Dialogue: 0,{start},{end},Default,,0,0,0,,{{\\fad(100,100)}}{text}".format(
                start=ass_time(int(shot["start_ms"])),
                end=ass_time(int(shot["end_ms"])),
                text=_wrap_sub(text),
            )
        )
    Path(out_path).write_text(ASS_HEADER + "\n".join(entries) + "\n", encoding="utf-8")
    return len(entries)


# ---------------------------------------------------------------- music bed

def synth_music(duration_s: float, out_path, bpm: int = 110, seed: int = 0) -> str:
    """Small deterministic synth bed: pad chords + kick + hats, 44.1k stereo WAV."""
    sr = 44100
    n = int(round(duration_s * sr))
    t = np.arange(n) / sr
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    out = np.zeros(n, dtype=np.float64)

    chords = [
        (261.63, 329.63, 392.00),
        (220.00, 261.63, 329.63),
        (174.61, 220.00, 261.63),
        (196.00, 246.94, 293.66),
    ]
    bar = 4.0 * beat
    n_bars = int(math.ceil(duration_s / bar))
    for i in range(n_bars):
        a = int(i * bar * sr)
        b = min(n, int((i + 1) * bar * sr))
        if b <= a:
            break
        tt = t[a:b] - t[a]
        chord = chords[i % len(chords)]
        env = 0.5 + 0.5 * np.exp(-tt / (2.0 * beat))
        seg = sum(np.sin(2 * np.pi * f * tt) for f in chord) / len(chord)
        out[a:b] += 0.22 * seg * env

    for k in range(int(duration_s / beat)):
        s = int(k * beat * sr)
        ln = min(int(0.18 * sr), n - s)
        if ln <= 0:
            continue
        tt = np.arange(ln) / sr
        out[s : s + ln] += 0.55 * np.sin(2 * np.pi * 55.0 * tt) * np.exp(-tt * 28.0)
        s2 = int((k + 0.5) * beat * sr)
        ln2 = min(int(0.05 * sr), n - s2)
        if ln2 > 0:
            out[s2 : s2 + ln2] += 0.07 * rng.normal(0.0, 1.0, ln2) * np.exp(-np.arange(ln2) / (0.015 * sr))

    peak = float(np.max(np.abs(out))) or 1.0
    out = out / peak * 0.5
    fade = min(int(0.05 * sr), n // 4)
    if fade > 0:
        env = np.linspace(0.0, 1.0, fade)
        out[:fade] *= env
        out[-fade:] *= env[::-1]

    stereo = np.stack([out, out], axis=1)
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767.0).astype("<i2")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return str(out_path)
