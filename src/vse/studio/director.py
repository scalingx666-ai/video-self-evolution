"""Director (mock LLM path): brief -> concepts -> script beats.

Everything is deterministic and works offline. When an OpenAI-compatible
endpoint is configured (VSE_LLM_BASE_URL / VSE_LLM_API_KEY / VSE_LLM_MODEL)
and --llm http is selected, title/hook may be refined by the model; any error
falls back to the templates silently.
"""

from __future__ import annotations

import random

from .gateway import LLMClient
from .models import short

PATTERNS = [
    {
        "pattern": "curiosity",
        "label": "悬念好奇",
        "angle": "先抛痛点，再给反转",
        "title_tpl": "别再瞎忙了：{promise}",
        "hook_tpl": "如果你每天还在「{pain}」，先别划走——",
    },
    {
        "pattern": "conflict",
        "label": "冲突对立",
        "angle": "否定旧方法，制造紧迫感",
        "title_tpl": "别再用老办法了！{promise}",
        "hook_tpl": "别再用老办法了：{pain}，你每多花一分钟都在亏。",
    },
    {
        "pattern": "pov",
        "label": "第一视角",
        "angle": "代入式情境，强共鸣",
        "title_tpl": "POV：{promise}",
        "hook_tpl": "POV：下班前 10 分钟，老板突然让你交结果——",
    },
    {
        "pattern": "listicle",
        "label": "清单体",
        "angle": "数字承诺，降低理解成本",
        "title_tpl": "{n_points} 个方法，{promise}",
        "hook_tpl": "{n_points} 个方法，最后一个我每天都在用。",
    },
]


def _split_ms(total: int, n: int) -> list[int]:
    base = total // n
    rem = total - base * n
    return [base + (1 if i < rem else 0) for i in range(n)]


def _brief_fields(brief: dict) -> dict:
    topic = brief.get("topic", "这个主题")
    pain = brief.get("pain_point") or f"被「{topic}」折腾"
    promise = brief.get("promise") or f"把「{topic}」做好"
    points = brief.get("key_points") or [promise]
    cta = brief.get("cta") or "评论区扣 1，发你清单"
    cover_text = brief.get("cover_text") or short(promise, 14)
    return {
        "topic": topic,
        "pain": pain,
        "promise": promise,
        "points": list(points),
        "cta": cta,
        "cover_text": cover_text,
        "audience": brief.get("audience", ""),
    }


def template_concepts(brief: dict, n: int = 3) -> list[dict]:
    fields = _brief_fields(brief)
    rng = random.Random(20261227)
    patterns = PATTERNS[:]
    rng.shuffle(patterns)
    out = []
    for i in range(n):
        p = patterns[i % len(patterns)]
        out.append(
            {
                "concept_id": f"c_{i + 1:02d}",
                "pattern": p["pattern"],
                "label": p["label"],
                "angle": p["angle"],
                "title": p["title_tpl"].format(promise=fields["promise"], n_points=len(fields["points"])),
                "hook": p["hook_tpl"].format(pain=fields["pain"], n_points=len(fields["points"])),
                "cover_text": fields["cover_text"],
            }
        )
    return out


def generate_concepts(brief: dict, n: int = 3, llm: LLMClient | None = None) -> list[dict]:
    concepts = template_concepts(brief, n)
    if llm is not None and llm.mode == "http" and llm.available:
        fields = _brief_fields(brief)
        for c in concepts:
            out = llm.chat_json(
                system=(
                    "You are a short-video director. Reply with a JSON object only: "
                    '{"title": "...", "hook": "..."} (Simplified Chinese, <= 30 chars title, <= 40 chars hook).'
                ),
                user=(
                    f"topic={fields['topic']}; pain={fields['pain']}; promise={fields['promise']}; "
                    f"audience={fields['audience']}; pattern={c['pattern']}; base_title={c['title']}"
                ),
            )
            if isinstance(out, dict):
                if isinstance(out.get("title"), str) and out["title"].strip():
                    c["title"] = out["title"].strip()[:60]
                if isinstance(out.get("hook"), str) and out["hook"].strip():
                    c["hook"] = out["hook"].strip()[:80]
                c["llm_refined"] = True
    return concepts


def build_script(concept: dict, brief: dict) -> dict:
    """Return {'beats': [...], 'total_ms': int, 'hook': {...}, 'title': str}."""
    fields = _brief_fields(brief)
    total = int(brief.get("duration_ms", 20000))

    hook_ms = min(3000, max(1600, round(total * 0.14)))
    cta_ms = min(3200, max(1600, round(total * 0.15)))
    context_ms = min(3600, max(1800, round(total * 0.18)))
    payoff_ms = max(1000, total - hook_ms - context_ms - cta_ms)
    points = fields["points"]
    parts = _split_ms(payoff_ms, len(points))

    beats: list[dict] = []
    cur = 0

    def add(purpose: str, dur: int, text: str, ost: str, hint: str) -> None:
        nonlocal cur
        beats.append(
            {
                "id": f"b{len(beats) + 1}",
                "start_ms": cur,
                "end_ms": cur + dur,
                "purpose": purpose,
                "text": text,
                "on_screen_text": ost,
                "visual_hint": hint,
            }
        )
        cur += dur

    add("hook", hook_ms, concept["hook"], concept.get("cover_text") or short(concept["hook"], 12), "hook")
    add(
        "context",
        context_ms,
        f"以前我{fields['pain']}，直到我换了这套方法。",
        short(fields["pain"], 14),
        "pain",
    )
    for j, (pt, d) in enumerate(zip(points, parts)):
        label = pt.split("：")[0].split(":")[0].strip() or pt
        add("payoff", d, pt, f"0{j + 1} {short(label, 12)}", "step")
    add("cta", cta_ms, fields["cta"], short(fields["cta"], 12), "cta")

    assert cur == total, (cur, total)
    return {
        "title": concept["title"],
        "total_ms": total,
        "beats": beats,
        "hook": {
            "duration_ms": beats[0]["end_ms"],
            "script": beats[0]["text"],
            "visual_prompt": f"close-up, direct-to-camera hook: {beats[0]['on_screen_text']}",
            "pattern": concept["pattern"],
        },
    }
