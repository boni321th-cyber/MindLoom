"""RQ task entrypoints. Keep task arguments JSON-serializable and secret-free."""
from __future__ import annotations

from typing import Any


def _persist_lesson(owner_id: str, result: dict[str, Any]) -> dict[str, Any]:
    """Persist worker output using server credentials, scoped to enqueue-time owner."""
    from api.index import _sb_request

    lesson = result.get("lesson")
    route = result.get("route") or {}
    if not isinstance(lesson, dict) or not isinstance(route, dict):
        raise RuntimeError("Lesson worker produced incomplete persistence data.")
    subject = str(route.get("subject") or "general").strip().lower()
    if subject == "math":
        subject = "mathematics"
    allowed = {
        "mathematics", "physics", "chemistry", "biology", "geography", "ict",
        "statistics", "economics", "bangla", "english", "electronics", "astronomy", "music",
        "history", "computer_science", "business_management", "accounting_finance",
        "psychology", "sociology_anthropology", "political_science", "philosophy_ethics",
        "law", "engineering", "health_sports_science", "arts_design",
    }
    subject_value = subject if subject in allowed else "general"
    question = str(route.get("topic") or lesson.get("title") or "lesson").strip()[:120]
    title = str(lesson.get("title") or question)[:180]
    level = str(route.get("level") or "beginner")
    saved, _ = _sb_request(
        "/rest/v1/learning_sessions", "", method="POST", service=True,
        body={
            "student_id": owner_id, "subject": subject_value,
            "topic_key": question.lower().replace(" ", "-")[:120],
            "topic_title": title, "level": level, "status": "started",
            "lesson_content": lesson,
        },
        prefer="return=representation",
    )
    if not isinstance(saved, list) or not saved:
        raise RuntimeError("Lesson was generated but could not be saved to student progress.")
    session = saved[0]
    _sb_request(
        "/rest/v1/activity_events", "", method="POST", service=True,
        body={
            "user_id": owner_id, "event_type": "lesson_started",
            "subject": subject_value, "resource_key": question,
            "metadata": {"level": level, "session_id": session.get("id"),
                         "source": "async_worker"},
        },
        prefer="return=minimal",
    )
    result["session"] = session
    result["saved"] = True
    return result


def generate_lesson_job(payload: dict[str, Any], owner_id: str) -> dict[str, Any]:
    """Generate and persist a lesson without retaining the student's auth token."""
    from api.index import LessonRequest, _create_lesson

    request = LessonRequest.model_validate(payload)
    result = _create_lesson(request)
    if not isinstance(result, dict) or not result.get("ok"):
        raise RuntimeError("The lesson could not be generated reliably.")
    result = _persist_lesson(owner_id, result)
    return {"ok": True, "lesson_result": result}
