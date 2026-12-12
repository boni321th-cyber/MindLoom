"""Hierarchical subject-expert contracts.

A topic capability is executable only when its parent subject engine is registered
and explicitly declares that chapter/topic. This prevents orphan topic tools.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


TopicHandler = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True)
class TopicCapability:
    name: str
    description: str
    handler: TopicHandler
    required_fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class SubjectEngine:
    subject_id: str
    display_name: str
    version: str
    description: str
    chapters: tuple[str, ...]
    topics_by_chapter: dict[str, tuple[str, ...]]
    topic_capabilities: dict[str, TopicCapability] = field(default_factory=dict)


class SubjectEngineRegistry:
    """Registers complete subject roots before allowing topic-level execution."""

    def __init__(self) -> None:
        self._subjects: dict[str, SubjectEngine] = {}

    @staticmethod
    def _normalize(value: str) -> str:
        return str(value or "").strip().lower().replace(" ", "_")

    def register_subject(self, engine: SubjectEngine) -> None:
        if not isinstance(engine, SubjectEngine):
            raise TypeError("Only SubjectEngine instances can be registered.")
        subject_id = self._normalize(engine.subject_id)
        if not subject_id or subject_id != engine.subject_id:
            raise ValueError("subject_id must be non-empty, lowercase and normalized.")
        if subject_id in self._subjects:
            raise ValueError(f"Subject engine already registered: {subject_id}")
        if not engine.display_name.strip() or not engine.version.strip():
            raise ValueError("Subject display name and version are required.")
        chapters = tuple(self._normalize(chapter) for chapter in engine.chapters)
        if not chapters or len(set(chapters)) != len(chapters):
            raise ValueError("A subject engine must declare unique chapters.")
        if set(engine.topics_by_chapter) - set(chapters):
            raise ValueError("Topics reference a chapter not declared by the subject.")
        declared_topics = {
            self._normalize(topic)
            for topics in engine.topics_by_chapter.values()
            for topic in topics
        }
        if len(declared_topics) != sum(len(items) for items in engine.topics_by_chapter.values()):
            raise ValueError("Topic identifiers must be unique within a subject.")
        if set(engine.topic_capabilities) - declared_topics:
            raise ValueError("A topic capability is not declared in the subject syllabus.")
        for topic_id, capability in engine.topic_capabilities.items():
            if self._normalize(topic_id) != topic_id or not callable(capability.handler):
                raise ValueError("Topic IDs must be normalized and handlers callable.")
        self._subjects[subject_id] = engine

    def get_subject(self, subject_id: str) -> SubjectEngine | None:
        return self._subjects.get(self._normalize(subject_id))

    def list_subjects(self) -> list[dict[str, Any]]:
        return [
            {"subject_id": item.subject_id, "display_name": item.display_name,
             "version": item.version, "chapters": list(item.chapters),
             "topic_count": sum(len(topics) for topics in item.topics_by_chapter.values()),
             "executable_topic_count": len(item.topic_capabilities)}
            for item in sorted(self._subjects.values(), key=lambda value: value.subject_id)
        ]

    def execute_topic(
        self, subject_id: str, chapter_id: str, topic_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        subject = self.get_subject(subject_id)
        if subject is None:
            return {"ok": False, "status": "subject_engine_unavailable",
                    "error": f"No subject expert engine is registered for {subject_id}."}
        chapter = self._normalize(chapter_id)
        topic = self._normalize(topic_id)
        if chapter not in subject.chapters:
            return {"ok": False, "status": "chapter_not_supported",
                    "subject": subject.subject_id, "chapter": chapter}
        if topic not in {self._normalize(item) for item in subject.topics_by_chapter.get(chapter, ())}:
            return {"ok": False, "status": "topic_not_in_chapter",
                    "subject": subject.subject_id, "chapter": chapter, "topic": topic}
        capability = subject.topic_capabilities.get(topic)
        if capability is None:
            return {"ok": False, "status": "topic_capability_unavailable",
                    "subject": subject.subject_id, "chapter": chapter, "topic": topic}
        if not isinstance(payload, dict):
            return {"ok": False, "status": "invalid_input", "error": "Topic input must be an object."}
        missing = [key for key in capability.required_fields if key not in payload]
        if missing:
            return {"ok": False, "status": "invalid_input", "missing_fields": missing}
        try:
            result = capability.handler(payload)
        except Exception as exc:
            return {"ok": False, "status": "execution_error", "error": type(exc).__name__}
        if not isinstance(result, dict) or not isinstance(result.get("ok"), bool):
            return {"ok": False, "status": "invalid_engine_output"}
        return {"ok": result["ok"], "status": "executed" if result["ok"] else "execution_failed",
                "subject": subject.subject_id, "chapter": chapter, "topic": topic,
                "engine_version": subject.version, "result": result}
