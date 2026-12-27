"""Model gateway + cost ledger for the Studio MVP.

Providers are deliberately small interfaces:
  * LLMClient     - template (default, offline) or OpenAI-compatible HTTP JSON call
  * ImageProvider - interface only: the MVP renders keyframes locally with PIL (MockImageProvider)
  * VideoProvider - interface only: the MVP animates keyframes with ffmpeg (MockVideoProvider)
  * VoiceProvider - interface only: MVP has no TTS; captions carry the script
  * MusicProvider - interface only: MVP synthesises a BGM bed with numpy (MockMusicProvider)

Real providers can be added behind the same interfaces without touching the pipeline.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class CostEvent:
    stage: str
    provider: str
    units: float = 0.0
    unit: str = "call"
    usd: float = 0.0
    note: str = ""


@dataclass
class CostLedger:
    events: list[CostEvent] = field(default_factory=list)

    def add(self, stage: str, provider: str, units: float = 0.0, unit: str = "call", usd: float = 0.0, note: str = "") -> CostEvent:
        ev = CostEvent(stage=stage, provider=provider, units=units, unit=unit, usd=usd, note=note)
        self.events.append(ev)
        return ev

    def total_usd(self) -> float:
        return float(sum(e.usd for e in self.events))

    def to_dict(self) -> dict:
        return {
            "events": [asdict(e) for e in self.events],
            "total_usd": self.total_usd(),
            "note": "Mock providers have zero marginal cost; real adapters populate usd via their own pricing.",
        }

    def save(self, path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class LLMClient:
    """Template mode (offline, deterministic) or OpenAI-compatible chat completions."""

    def __init__(self, mode: str = "template") -> None:
        self.mode = mode

    @property
    def available(self) -> bool:
        return self.mode == "http" and bool(os.environ.get("VSE_LLM_BASE_URL")) and bool(os.environ.get("VSE_LLM_API_KEY"))

    def chat_json(self, system: str, user: str, timeout: int = 40) -> dict | None:
        """Call an OpenAI-compatible /chat/completions endpoint and parse a JSON object.

        Returns None when unavailable or on any error (caller falls back to templates).
        """
        if not self.available:
            return None
        base = os.environ["VSE_LLM_BASE_URL"].rstrip("/")
        model = os.environ.get("VSE_LLM_MODEL", "gpt-4o-mini")
        payload = {
            "model": model,
            "temperature": 0.7,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        req = urllib.request.Request(
            base + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + os.environ["VSE_LLM_API_KEY"],
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"]
            start, end = content.find("{"), content.rfind("}")
            if start < 0 or end < 0:
                return None
            return json.loads(content[start : end + 1])
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError):
            return None
