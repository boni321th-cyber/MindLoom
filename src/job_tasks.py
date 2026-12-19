"""RQ task entrypoints. Keep task arguments JSON-serializable and secret-free."""
from __future__ import annotations

from typing import Any


def generate_lesson_job(payload: dict[str, Any], owner_id: str) -> dict[str, Any]:
    """Generate a lesson in a worker; never persist or log the user's auth token."""
    from api.index import LessonRequest, _create_lesson

    request = LessonRequest.model_validate(payload)
    result = _create_lesson(request)
    if not isinstance(result, dict):
        raise RuntimeError("Lesson worker returned an invalid result.")
    return {"ok": bool(result.get("ok")), "owner_id": owner_id, "lesson_result": result}
