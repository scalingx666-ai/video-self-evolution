"""Tiny explicit state machine for Studio pipelines (no framework).

Two levels:
  * per-variant: BRIEF -> CONCEPTS -> SCRIPT -> STORYBOARD -> ASSETS -> ASSEMBLY -> PACKAGING -> QC -> READY_FOR_PREDICTION
  * project: overall status + full history

State is persisted to <project>/project.json after every transition so that runs are inspectable.
"""

from __future__ import annotations

from pathlib import Path

from .models import STAGE_ORDER, now_iso, read_json, write_json


class StateError(RuntimeError):
    pass


class PipelineState:
    def __init__(self, project_id: str, brief: dict, root) -> None:
        self.project_id = project_id
        self.brief = brief
        self.root = Path(root)
        self.project_state = "BRIEF"
        self.history: list[dict] = [{"scope": "project", "state": "BRIEF", "at": now_iso()}]
        self.variants: dict[str, dict] = {}
        self.created_at = now_iso()
        self.updated_at = self.created_at
        self.save()

    # ---- transitions -------------------------------------------------
    def _check(self, current: str, new: str) -> None:
        if new not in STAGE_ORDER:
            raise StateError(f"unknown state: {new}")
        if STAGE_ORDER.index(new) < STAGE_ORDER.index(current):
            raise StateError(f"illegal backward transition {current} -> {new}")

    def variant_stage(self, genome_id: str, stage: str, **meta) -> None:
        v = self.variants.setdefault(genome_id, {"stage": "BRIEF", "stages": []})
        self._check(v["stage"], stage)
        v["stage"] = stage
        ev = {"scope": "variant", "genome_id": genome_id, "state": stage, "at": now_iso(), **meta}
        v["stages"].append(ev)
        self.history.append(ev)
        self.save()

    def project_stage(self, stage: str, **meta) -> None:
        self._check(self.project_state, stage)
        self.project_state = stage
        self.history.append({"scope": "project", "state": stage, "at": now_iso(), **meta})
        self.save()

    # ---- persistence -------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "project_id": self.project_id,
            "brief": self.brief,
            "project_state": self.project_state,
            "variants": self.variants,
            "history": self.history,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def save(self) -> None:
        self.updated_at = now_iso()
        write_json(self.root / "project.json", self.to_dict())

    @classmethod
    def load(cls, path) -> "PipelineState":
        data = read_json(path)
        obj = cls.__new__(cls)
        obj.project_id = data["project_id"]
        obj.brief = data["brief"]
        obj.root = Path(path).parent
        obj.project_state = data["project_state"]
        obj.history = data.get("history", [])
        obj.variants = data.get("variants", {})
        obj.created_at = data.get("created_at", now_iso())
        obj.updated_at = data.get("updated_at", obj.created_at)
        return obj
