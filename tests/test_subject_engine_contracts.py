"""Smoke tests proving every registered subject can generate a lesson."""
from src.engines.registry import SUBJECTS
from src.engines.runner import get_shared_diagram, run_subject_engine


def _valid(lesson):
    assert isinstance(lesson, dict)
    assert lesson.get("title")
    assert isinstance(lesson.get("steps"), list) and lesson["steps"]
    assert all(isinstance(step, dict) for step in lesson["steps"])
    assert all(step.get("say") or step.get("text") for step in lesson["steps"])


def test_every_registered_subject_engine_generates_a_lesson():
    failures = []
    for subject, config in SUBJECTS.items():
        try:
            lesson = run_subject_engine(subject, config["default_topic"], "beginner")
            _valid(lesson)
        except Exception as exc:  # retain subject context in assertion output
            failures.append(f"{subject}: {type(exc).__name__}: {exc}")
    assert not failures, "\\n".join(failures)


def test_diagram_is_a_shared_capability_not_a_subject():
    assert "diagram" not in SUBJECTS
    assert get_shared_diagram("photosynthesis") is not None
    assert get_shared_diagram("সালোকসংশ্লেষণ") is not None
    assert get_shared_diagram("জলচক্র") is not None


def test_unknown_subject_is_not_silently_routed():
    assert run_subject_engine("not-a-subject", "anything") is None


def test_empty_topic_is_rejected():
    assert run_subject_engine("biology", "   ") is None
