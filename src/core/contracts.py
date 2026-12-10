"""Dependency-free validation helpers for lesson payloads."""

from typing import Any

from src.core.errors import LessonValidationError


def validate_lesson(lesson: Any) -> dict:
    if not isinstance(lesson, dict):
        raise LessonValidationError("Lesson must be a dictionary")
    steps = lesson.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("Lesson must contain a non-empty steps list")
    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            raise ValueError(f"Step {index} must be a dictionary")
        if not isinstance(step.get("say"), str) or not step["say"].strip():
            raise ValueError(f"Step {index} is missing a non-empty say string")
        if not any(key in step for key in ("draw", "text", "graph")):
            raise ValueError(f"Step {index} is missing visual content")
    return lesson
