"""The only three permitted MindLoom subject engines.

All three classes share the same rigorously validated AIEngine implementation.
No fourth subject engine is defined here.
"""
from __future__ import annotations

from src.ai_engine import AIEngine


class MathematicsEngine(AIEngine):
    """Mathematics domain adapter over the shared reasoning core."""

    ENGINE_NAME = "Mathematics Engine"
    SUBJECT = "mathematics"

    def generate_lesson(self, subject, topic, voice_lang="Bengali", level="beginner", reference=None, intent="explain", execution_evidence=None):
        return super().generate_lesson(self.SUBJECT, topic, voice_lang, level, reference, intent, execution_evidence)


class PhysicsEngine(AIEngine):
    """Physics domain adapter over the shared reasoning core."""

    ENGINE_NAME = "Physics Engine"
    SUBJECT = "physics"

    def generate_lesson(self, subject, topic, voice_lang="Bengali", level="beginner", reference=None, intent="explain", execution_evidence=None):
        return super().generate_lesson(self.SUBJECT, topic, voice_lang, level, reference, intent, execution_evidence)


class ChemistryEngine(AIEngine):
    """Chemistry domain adapter over the shared reasoning core."""

    ENGINE_NAME = "Chemistry Engine"
    SUBJECT = "chemistry"

    def generate_lesson(self, subject, topic, voice_lang="Bengali", level="beginner", reference=None, intent="explain", execution_evidence=None):
        return super().generate_lesson(self.SUBJECT, topic, voice_lang, level, reference, intent, execution_evidence)
