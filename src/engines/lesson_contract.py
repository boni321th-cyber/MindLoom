"""Shared validation boundary for lessons before they reach the player."""

import json


MAX_STEPS = 200
MAX_SAY_LENGTH = 5000
MAX_TEXT_LENGTH = 10000
MAX_LESSON_BYTES = 2_000_000
LEVELS = {"beginner", "intermediate", "advanced"}

LANGUAGE_ALIASES = {
    "bn": "Bengali",
    "bn-bd": "Bengali",
    "bn-in": "Bengali",
    "bengali": "Bengali",
    "বাংলা": "Bengali",
    "en": "English",
    "en-us": "English",
    "english": "English",
}


class LessonContractError(ValueError):
    """Raised when generated lesson data cannot safely enter the player."""


def normalize_language(language):
    value = str(language or "Bengali").strip().lower()
    return LANGUAGE_ALIASES.get(value, "Bengali")


def validate_lesson(lesson, *, topic="", level="beginner", language="Bengali"):
    """Return a detached, normalized lesson or raise LessonContractError."""
    if not isinstance(lesson, dict):
        raise LessonContractError("lesson must be an object")
    if level not in LEVELS:
        raise LessonContractError("unsupported lesson level")

    result = dict(lesson)
    title = result.get("title", topic)
    if not isinstance(title, str) or len(title) > 240:
        raise LessonContractError("lesson title must be a string of at most 240 characters")
    result["title"] = title.strip() or str(topic or "পাঠ")
    steps = result.get("steps")
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
        raise LessonContractError("lesson must contain 1 to 200 steps")

    normalized_steps = []
    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            raise LessonContractError(f"lesson step {index} must be an object")
        item = dict(step)
        for field, limit in (("say", MAX_SAY_LENGTH), ("text", MAX_TEXT_LENGTH)):
            value = item.get(field, "")
            if value is None:
                value = ""
            if not isinstance(value, str) or len(value) > limit:
                raise LessonContractError(f"lesson step {index} has invalid {field}")
            item[field] = value

        draw = item.get("draw")
        if draw is not None and not isinstance(draw, (str, dict)):
            raise LessonContractError(f"lesson step {index} has invalid draw data")
        if not any((item.get("say"), item.get("text"), draw, item.get("graph"), item.get("diagram"))):
            raise LessonContractError(f"lesson step {index} is empty")
        more = item.get("more")
        if more is not None:
            if not isinstance(more, dict):
                raise LessonContractError(f"lesson step {index} has invalid more data")
            if len(str(more.get("say", ""))) > MAX_SAY_LENGTH:
                raise LessonContractError(f"lesson step {index} has oversized more narration")
        normalized_steps.append(item)

    diagrams = result.get("_diagrams")
    if diagrams is not None and not isinstance(diagrams, dict):
        raise LessonContractError("lesson diagrams must be an object")

    result["steps"] = normalized_steps
    result["language"] = normalize_language(result.get("language", language))
    result["_level"] = result.get("_level", level)
    try:
        encoded = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise LessonContractError("lesson contains unsupported data") from exc
    if len(encoded) > MAX_LESSON_BYTES:
        raise LessonContractError("lesson payload exceeds 2 MB")
    return result
