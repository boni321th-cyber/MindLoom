"""Resolve the three explicit subject adapters and the shared global fallback."""
from __future__ import annotations

from functools import lru_cache

from src.engines.subject_engines import MathematicsEngine, PhysicsEngine, ChemistryEngine

SUBJECT_ENGINE_TYPES = {
    "mathematics": MathematicsEngine,
    "physics": PhysicsEngine,
    "chemistry": ChemistryEngine,
}


@lru_cache(maxsize=3)
def _cached_subject_engine(subject: str):
    return SUBJECT_ENGINE_TYPES[subject]()


def get_lesson_engine(subject: str, global_engine):
    """Return a dedicated core-subject adapter, otherwise the supplied global engine."""
    key = str(subject or "").strip().lower()
    if key in SUBJECT_ENGINE_TYPES:
        return _cached_subject_engine(key)
    return global_engine
