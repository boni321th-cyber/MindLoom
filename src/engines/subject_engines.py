"""Three explicit subject adapters over one injected shared AI reasoning core."""
from __future__ import annotations


class _SubjectEngineAdapter:
    ENGINE_NAME = "Global Learning Engine"
    SUBJECT = ""

    def __init__(self, shared_engine):
        if shared_engine is None or not callable(getattr(shared_engine, "generate_lesson", None)):
            raise TypeError("A shared AIEngine-compatible instance is required")
        self.shared_engine = shared_engine

    def generate_lesson(self, subject, topic, voice_lang="Bengali", level="beginner",
                        reference=None, intent="explain", execution_evidence=None):
        return self.shared_engine.generate_lesson(
            self.SUBJECT, topic, voice_lang, level, reference, intent, execution_evidence
        )


class MathematicsEngine(_SubjectEngineAdapter):
    ENGINE_NAME = "Mathematics Engine"
    SUBJECT = "mathematics"


class PhysicsEngine(_SubjectEngineAdapter):
    ENGINE_NAME = "Physics Engine"
    SUBJECT = "physics"


class ChemistryEngine(_SubjectEngineAdapter):
    ENGINE_NAME = "Chemistry Engine"
    SUBJECT = "chemistry"
