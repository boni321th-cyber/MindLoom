import pytest

from src.config.settings import _int_env
from src.data.lesson_schema import parse_lesson_payload


def test_integer_setting_uses_default_for_invalid_or_below_minimum(monkeypatch):
    monkeypatch.setenv("MINDLOOM_TEST_LIMIT", "invalid")
    assert _int_env("MINDLOOM_TEST_LIMIT", 12) == 12
    monkeypatch.setenv("MINDLOOM_TEST_LIMIT", "0")
    assert _int_env("MINDLOOM_TEST_LIMIT", 12) == 12
    monkeypatch.setenv("MINDLOOM_TEST_LIMIT", "25")
    assert _int_env("MINDLOOM_TEST_LIMIT", 12) == 25


def test_lesson_data_boundary_accepts_valid_payload():
    lesson = {
        "title": "Demo",
        "steps": [{"say": "দেখো", "text": "2 + 2 = 4"}],
    }
    assert parse_lesson_payload(lesson) is lesson


@pytest.mark.parametrize("payload", [None, {}, {"title": "No steps", "steps": []}])
def test_lesson_data_boundary_rejects_invalid_payload(payload):
    with pytest.raises(ValueError):
        parse_lesson_payload(payload)
