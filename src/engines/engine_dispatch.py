"""Resolve one of three subject adapters around the shared reasoning core."""
from __future__ import annotations

from src.engines.subject_engines import MathematicsEngine, PhysicsEngine, ChemistryEngine

SUBJECT_ENGINE_TYPES = {
    "mathematics": MathematicsEngine,
    "physics": PhysicsEngine,
    "chemistry": ChemistryEngine,
}


def get_lesson_engine(subject: str, global_engine):
    """Return a lightweight subject adapter or the shared global engine."""
    key = str(subject or "").strip().lower()
    engine_type = SUBJECT_ENGINE_TYPES.get(key)
    return engine_type(global_engine) if engine_type else global_engine
