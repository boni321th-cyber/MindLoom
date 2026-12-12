"""Demand-driven capability lifecycle for unified subject engines.

A subject remains one engine. Capabilities are internal implementation units,
loaded only when requested. Missing capabilities become build proposals; they
are never generated and executed automatically in production.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from threading import RLock
from typing import Any, Callable


CapabilityHandler = Callable[[dict[str, Any]], dict[str, Any]]
CapabilityLoader = Callable[[], CapabilityHandler]


class CapabilityState(str, Enum):
    AVAILABLE = "available"
    LOADED = "loaded"
    BUILD_REQUIRED = "build_required"
    DISABLED = "disabled"


@dataclass(frozen=True)
class CapabilitySpec:
    capability_id: str
    description: str
    loader: CapabilityLoader
    required_fields: tuple[str, ...] = ()
    version: str = "1.0"


@dataclass(frozen=True)
class BuildProposal:
    subject_id: str
    capability_id: str
    reason: str
    required_evidence: tuple[str, ...]
    status: str = "approval_required"


class DemandDrivenSubjectEngine:
    """One subject-facing engine with lazy, validated internal capabilities."""

    def __init__(self, subject_id: str, display_name: str, version: str = "1.0") -> None:
        normalized = str(subject_id or "").strip().lower().replace(" ", "_")
        if not normalized or normalized != subject_id:
            raise ValueError("subject_id must be normalized.")
        if not str(display_name or "").strip():
            raise ValueError("display_name is required.")
        self.subject_id = normalized
        self.display_name = display_name.strip()
        self.version = version
        self._specs: dict[str, CapabilitySpec] = {}
        self._loaded: dict[str, CapabilityHandler] = {}
        self._disabled: set[str] = set()
        self._lock = RLock()

    def declare_capability(self, spec: CapabilitySpec) -> None:
        key = str(spec.capability_id or "").strip().lower()
        if not key or key != spec.capability_id:
            raise ValueError("capability_id must be normalized.")
        if key in self._specs:
            raise ValueError(f"Capability already declared: {key}")
        if not callable(spec.loader):
            raise TypeError("Capability loader must be callable.")
        self._specs[key] = spec

    def capability_manifest(self) -> list[dict[str, str]]:
        with self._lock:
            rows = []
            for key, spec in sorted(self._specs.items()):
                state = (CapabilityState.DISABLED if key in self._disabled else
                         CapabilityState.LOADED if key in self._loaded else
                         CapabilityState.AVAILABLE)
                rows.append({"capability_id": key, "state": state.value,
                             "version": spec.version, "description": spec.description})
            return rows

    def plan(self, capability_id: str) -> dict[str, Any]:
        key = str(capability_id or "").strip().lower()
        with self._lock:
            if key in self._disabled:
                return {"ok": False, "status": "capability_disabled"}
            if key in self._specs:
                return {"ok": True, "status": "ready_to_load",
                        "subject": self.subject_id, "capability": key}
        proposal = BuildProposal(
            self.subject_id, key,
            "No approved implementation is registered for this requested capability.",
            ("subject-matter specification", "trusted source material",
             "acceptance tests", "security review", "human approval"),
        )
        return {"ok": False, "status": "build_required", "proposal": {
            "subject": proposal.subject_id, "capability": proposal.capability_id,
            "reason": proposal.reason, "required_evidence": list(proposal.required_evidence),
            "status": proposal.status,
        }}

    def execute(self, capability_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        key = str(capability_id or "").strip().lower()
        if not isinstance(payload, dict):
            return {"ok": False, "status": "invalid_input",
                    "error": "Capability input must be an object."}
        with self._lock:
            if key in self._disabled:
                return {"ok": False, "status": "capability_disabled"}
            spec = self._specs.get(key)
            if spec is None:
                return self.plan(key)
            missing = [name for name in spec.required_fields if name not in payload]
            if missing:
                return {"ok": False, "status": "invalid_input", "missing_fields": missing}
            handler = self._loaded.get(key)
            if handler is None:
                try:
                    candidate = spec.loader()
                    if not callable(candidate):
                        return {"ok": False, "status": "load_failed",
                                "error": "Loader did not return a callable handler."}
                    self._loaded[key] = candidate
                    handler = candidate
                except Exception as exc:
                    return {"ok": False, "status": "load_failed",
                            "error": type(exc).__name__}
        try:
            result = handler(payload)
        except Exception as exc:
            return {"ok": False, "status": "execution_error",
                    "error": type(exc).__name__}
        if not isinstance(result, dict) or not isinstance(result.get("ok"), bool):
            return {"ok": False, "status": "invalid_engine_output"}
        return {"ok": result["ok"], "status": "executed" if result["ok"] else "execution_failed",
                "subject": self.subject_id, "subject_version": self.version,
                "capability": key, "capability_version": spec.version, "result": result}

    def disable(self, capability_id: str) -> None:
        key = str(capability_id or "").strip().lower()
        with self._lock:
            self._disabled.add(key)
            self._loaded.pop(key, None)

    def enable(self, capability_id: str) -> None:
        key = str(capability_id or "").strip().lower()
        with self._lock:
            if key not in self._specs:
                raise KeyError(f"Unknown declared capability: {key}")
            self._disabled.discard(key)
