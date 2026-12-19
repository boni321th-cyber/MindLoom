"""Global Core: twenty-five dedicated subject engines plus shared cross-domain AI/tools."""
from __future__ import annotations

from functools import lru_cache
import importlib.util
from threading import RLock
from typing import Any, Callable

_ENGINE_MODULES = {
    "astronomy": "astronomy_engine",
    "bangla": "bangla_engine",
    "biology": "biology_engine",
    "chemistry": "chemistry_engine",
    "economics": "economics_engine",
    "electronics": "electronics_engine",
    "english": "english_engine",
    "geography": "geography_engine",
    "ict": "ict_engine",
    "mathematics": "mathematics_engine",
    "music": "music_engine",
    "physics": "physics_engine",
    "statistics": "statistics_engine",
    "history": "history_engine",
    "computer_science": "computer_science_engine",
    "business_management": "business_management_engine",
    "accounting_finance": "accounting_finance_engine",
    "psychology": "psychology_engine",
    "sociology_anthropology": "sociology_anthropology_engine",
    "political_science": "political_science_engine",
    "philosophy_ethics": "philosophy_ethics_engine",
    "law": "law_engine",
    "engineering": "engineering_engine",
    "health_sports_science": "health_sports_science_engine",
    "arts_design": "arts_design_engine"
}
_GLOBAL_AI_SUBJECTS = ("general", "science")
_ALIASES = {
    "math": "mathematics",
    "geo": "geography",
    "environment": "geography",
    "computer/ict": "ict",
    "song": "music",
    "songs": "music",
    "business": "business_management",
    "management": "business_management",
    "accounting": "accounting_finance",
    "finance": "accounting_finance",
    "sociology": "sociology_anthropology",
    "anthropology": "sociology_anthropology",
    "politics": "political_science",
    "philosophy": "philosophy_ethics",
    "ethics": "philosophy_ethics",
    "health": "health_sports_science",
    "sports science": "health_sports_science",
    "arts": "arts_design",
    "design": "arts_design",
}


def _factory(module_name: str) -> Callable[[], Any]:
    def create():
        module = __import__(f"src.engines.{module_name}", fromlist=["create_engine"])
        return module.create_engine()
    return create


_CORE_ENGINE_FACTORIES: dict[str, Callable[[], Any]] = {
    subject: _factory(module) for subject, module in _ENGINE_MODULES.items()
}


class GlobalCore:
    """Lazy per-domain engines; shared tools remain independently reusable."""

    def __init__(
        self,
        *,
        reviewer_authorizer: Callable[[str, str, str, bool, str], bool] | None = None,
    ) -> None:
        if reviewer_authorizer is not None and not callable(reviewer_authorizer):
            raise TypeError("reviewer_authorizer must be callable or None")
        self._reviewer_authorizer = reviewer_authorizer
        self._instances: dict[str, Any] = {}
        self._lock = RLock()

    @property
    def subjects(self) -> tuple[str, ...]:
        return tuple(sorted(_CORE_ENGINE_FACTORIES))

    @property
    def global_ai_subjects(self) -> tuple[str, ...]:
        return _GLOBAL_AI_SUBJECTS

    def route(self, subject: str, capability: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(subject, str) or not subject.strip():
            return {"ok": False, "status": "invalid_input",
                    "error": "subject_must_be_non_empty_text"}
        if not isinstance(capability, str) or not capability.strip():
            return {"ok": False, "status": "invalid_input",
                    "error": "capability_must_be_non_empty_text"}
        if not isinstance(payload, dict):
            return {"ok": False, "status": "invalid_input",
                    "error": "payload_must_be_object"}
        raw = subject.strip().lower()
        capability_key = capability.strip().lower()
        key = _ALIASES.get(raw, raw)
        if key not in _CORE_ENGINE_FACTORIES:
            if key in _GLOBAL_AI_SUBJECTS:
                return {"ok": False, "status": "global_ai_required", "subject": key,
                        "engine": "global_ai_engine",
                        "message": "This subject is served by the shared global AI engine."}
            return {"ok": False, "status": "unknown_subject",
                    "supported_subject_engines": list(self.subjects),
                    "global_ai_subjects": list(self.global_ai_subjects)}
        with self._lock:
            engine = self._instances.get(key)
            if engine is None:
                try:
                    engine = _CORE_ENGINE_FACTORIES[key]()
                    if self._reviewer_authorizer is not None:
                        configure = getattr(engine, "configure_reviewer_authorizer", None)
                        if not callable(configure):
                            raise TypeError("subject_engine_missing_reviewer_configuration")
                        configure(
                            lambda reviewer, passage_id, approved, rationale:
                                self._reviewer_authorizer(
                                    key, reviewer, passage_id, approved, rationale
                                )
                        )
                    self._instances[key] = engine
                except Exception as exc:
                    return {"ok": False, "status": "engine_load_failed",
                            "subject": key, "error": type(exc).__name__}
        result = engine.execute(capability_key, payload)
        return {"subject": key, "engine_version": engine.version, **result}

    def health(self) -> dict[str, Any]:
        # Verify the production package tree without importing optional scientific
        # dependencies or eagerly constructing every subject engine.
        module_status: dict[str, bool] = {}
        for subject, module_name in _ENGINE_MODULES.items():
            module_path = f"src.engines.{module_name}"
            try:
                module_status[subject] = importlib.util.find_spec(module_path) is not None
            except (ImportError, ModuleNotFoundError, ValueError):
                module_status[subject] = False
        try:
            shared_capabilities_present = (
                importlib.util.find_spec("src.engines.cross_discipline_capabilities") is not None
            )
        except (ImportError, ModuleNotFoundError, ValueError):
            shared_capabilities_present = False
        missing_subjects = sorted(subject for subject, present in module_status.items()
                                  if not present)
        ready = not missing_subjects and shared_capabilities_present
        with self._lock:
            return {
                "status": "ready" if ready else "degraded",
                "architecture": "twenty_five_subject_engines_plus_shared_global_ai_and_tools",
                "registered_subject_engines": list(self.subjects),
                "subject_engine_module_status": module_status,
                "missing_subject_engines": missing_subjects,
                "shared_cross_discipline_capabilities_present": shared_capabilities_present,
                "global_ai_subjects": list(self.global_ai_subjects),
                "shared_global_capabilities": ["safe_arithmetic", "symbolic_math",
                                               "graph_engine", "diagram_lesson",
                                               "pdf_knowledge_ingestion", "voice",
                                               "ocr", "translation"],
                "instantiated_subjects": sorted(self._instances),
            }


def create_global_core() -> GlobalCore:
    return GlobalCore()


@lru_cache(maxsize=1)
def get_global_core() -> GlobalCore:
    return create_global_core()
