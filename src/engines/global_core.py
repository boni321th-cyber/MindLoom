"""Global Core: exactly three dedicated subject engines plus one shared AI engine."""
from __future__ import annotations

from functools import lru_cache
from threading import RLock
from typing import Any, Callable

_CORE_ENGINE_FACTORIES: dict[str, Callable[[], Any]] = {
    "chemistry": lambda: __import__(
        "src.engines.chemistry_engine", fromlist=["create_engine"]
    ).create_engine(),
    "mathematics": lambda: __import__(
        "src.engines.mathematics_engine", fromlist=["create_engine"]
    ).create_engine(),
    "physics": lambda: __import__(
        "src.engines.physics_engine", fromlist=["create_engine"]
    ).create_engine(),
}
_GLOBAL_AI_SUBJECTS = (
    "biology", "geography", "ict", "statistics", "economics",
    "bangla", "english", "history", "science", "general",
)
_ALIASES = {
    "math": "mathematics",
    "geo": "geography",
    "computer science": "ict",
    "computer/ict": "ict",
}


class GlobalCore:
    """Dispatch deterministic subject capabilities only to the three core engines.

    Every other subject is handled by the single shared AIEngine in the lesson
    pipeline. Legacy subject adapter modules are deliberately not registered.
    """

    def __init__(self) -> None:
        self._instances: dict[str, Any] = {}
        self._lock = RLock()

    @property
    def subjects(self) -> tuple[str, ...]:
        return tuple(sorted(_CORE_ENGINE_FACTORIES))

    @property
    def global_ai_subjects(self) -> tuple[str, ...]:
        return _GLOBAL_AI_SUBJECTS

    def route(self, subject: str, capability: str, payload: dict[str, Any]) -> dict[str, Any]:
        key = _ALIASES.get(str(subject or "").strip().lower(),
                           str(subject or "").strip().lower())
        if key not in _CORE_ENGINE_FACTORIES:
            if key in _GLOBAL_AI_SUBJECTS:
                return {
                    "ok": False,
                    "status": "global_ai_required",
                    "subject": key,
                    "engine": "global_ai_engine",
                    "message": "This subject is served by the shared global AI engine.",
                }
            return {
                "ok": False,
                "status": "unknown_subject",
                "supported_subject_engines": list(self.subjects),
                "global_ai_subjects": list(self.global_ai_subjects),
            }

        with self._lock:
            engine = self._instances.get(key)
            if engine is None:
                try:
                    engine = _CORE_ENGINE_FACTORIES[key]()
                    self._instances[key] = engine
                except Exception as exc:
                    return {
                        "ok": False,
                        "status": "engine_load_failed",
                        "subject": key,
                        "error": type(exc).__name__,
                    }

        result = engine.execute(capability, payload)
        return {"subject": key, "engine_version": engine.version, **result}

    def health(self) -> dict[str, Any]:
        with self._lock:
            return {
                "status": "ready",
                "architecture": "three_subject_engines_plus_one_global_ai",
                "registered_subject_engines": list(self.subjects),
                "global_ai_subjects": list(self.global_ai_subjects),
                "instantiated_subjects": sorted(self._instances),
            }


def create_global_core() -> GlobalCore:
    return GlobalCore()


@lru_cache(maxsize=1)
def get_global_core() -> GlobalCore:
    """Return the process-wide lazy router."""
    return create_global_core()
