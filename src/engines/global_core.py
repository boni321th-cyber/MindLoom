"""Global Core router: one unified engine per subject, lazy engine construction."""
from __future__ import annotations

from threading import RLock
from functools import lru_cache
from typing import Any, Callable


_ENGINE_FACTORIES: dict[str, Callable[[], Any]] = {
    "biology": lambda: __import__("src.engines.biology_engine", fromlist=["create_engine"]).create_engine(),
    "geography": lambda: __import__("src.engines.geography_engine", fromlist=["create_engine"]).create_engine(),
    "chemistry": lambda: __import__("src.engines.chemistry_engine", fromlist=["create_engine"]).create_engine(),
    "physics": lambda: __import__("src.engines.physics_engine", fromlist=["create_engine"]).create_engine(),
    "mathematics": lambda: __import__("src.engines.mathematics_engine", fromlist=["create_engine"]).create_engine(),
    "ict": lambda: __import__("src.engines.ict_engine", fromlist=["create_engine"]).create_engine(),
    "statistics": lambda: __import__("src.engines.statistics_engine", fromlist=["create_engine"]).create_engine(),
    "economics": lambda: __import__("src.engines.economics_engine", fromlist=["create_engine"]).create_engine(),
}
_ALIASES = {"math": "mathematics", "geo": "geography", "computer science": "ict", "computer/ict": "ict"}


class GlobalCore:
    """Routes explicit subject requests and isolates failures between subject engines."""

    def __init__(self):
        self._instances: dict[str, Any] = {}
        self._lock = RLock()

    @property
    def subjects(self) -> tuple[str, ...]:
        return tuple(sorted(_ENGINE_FACTORIES))

    def route(self, subject: str, capability: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(subject, str) or not subject.strip():
            return {"ok": False, "status": "invalid_subject"}
        if not isinstance(capability, str) or not capability.strip():
            return {"ok": False, "status": "invalid_capability"}
        if not isinstance(payload, dict):
            return {"ok": False, "status": "invalid_input", "error": "Capability input must be an object."}

        key = subject.strip().lower()
        key = _ALIASES.get(key, key)
        capability_id = capability.strip().lower()
        if key not in _ENGINE_FACTORIES:
            return {"ok": False, "status": "unknown_subject", "supported_subjects": list(self.subjects)}

        with self._lock:
            engine = self._instances.get(key)
            if engine is None:
                try:
                    candidate = _ENGINE_FACTORIES[key]()
                    if not callable(getattr(candidate, "execute", None)):
                        return {"ok": False, "status": "engine_load_failed", "subject": key,
                                "error": "invalid_engine_interface"}
                    engine = candidate
                    self._instances[key] = engine
                except Exception as exc:
                    return {"ok": False, "status": "engine_load_failed", "subject": key,
                            "error": type(exc).__name__}

        try:
            result = engine.execute(capability_id, payload)
        except Exception as exc:
            return {"ok": False, "status": "engine_execution_error", "subject": key,
                    "error": type(exc).__name__}
        if not isinstance(result, dict) or not isinstance(result.get("ok"), bool):
            return {"ok": False, "status": "invalid_engine_output", "subject": key}

        # A faulty version property must not turn a successful engine call into a crash.
        try:
            raw_version = getattr(engine, "version", "unknown")
            engine_version = str(raw_version)[:80] if raw_version is not None else "unknown"
        except Exception:
            engine_version = "unknown"

        # Keep router-owned identity fields authoritative; engine payload cannot spoof them.
        return {
            **result,
            "subject": key,
            "engine_version": engine_version,
        }

    def health(self) -> dict[str, Any]:
        with self._lock:
            return {
                "status": "ready",
                "registered_subjects": list(self.subjects),
                "instantiated_subjects": sorted(self._instances),
                "uninstantiated_subjects": sorted(set(self.subjects) - set(self._instances)),
            }


def create_global_core() -> GlobalCore:
    return GlobalCore()


@lru_cache(maxsize=1)
def get_global_core() -> GlobalCore:
    """Return the process-wide lazy router so unified engine instances persist between requests."""
    return create_global_core()
