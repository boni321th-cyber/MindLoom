"""Typed lesson payload schema shared by storage and application services.

Runtime validation remains dependency-free and delegates to the core contract.
"""
from typing import NotRequired, TypedDict

from src.core.contracts import validate_lesson


class LessonStep(TypedDict):
    say: str
    text: NotRequired[str]
    draw: NotRequired[dict]
    graph: NotRequired[dict]
    note: NotRequired[str]
    hold: NotRequired[bool]


class LessonPayload(TypedDict):
    title: str
    steps: list[LessonStep]
    _model: NotRequired[str]
    _level: NotRequired[str]


def parse_lesson_payload(value: object) -> LessonPayload:
    """Validate a lesson at the data boundary and return its dictionary payload."""
    return validate_lesson(value)  # type: ignore[return-value]
