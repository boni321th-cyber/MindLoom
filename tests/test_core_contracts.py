import pytest
from src.core.contracts import validate_lesson

def test_valid_lesson_passes():
    lesson = {"title": "Demo", "steps": [{"say": "Hello", "draw": {"type": "text", "content": "x"}}]}
    assert validate_lesson(lesson) is lesson

@pytest.mark.parametrize("lesson", [None, {}, {"steps": []}, {"steps": [None]}, {"steps": [{"say": ""}]}])
def test_invalid_lesson_fails(lesson):
    with pytest.raises(ValueError):
        validate_lesson(lesson)

from src.data.lesson_schema import parse_lesson_payload


def test_data_schema_accepts_valid_lesson():
    lesson = {"title": "Test", "steps": [{"say": "Explain", "text": "Content"}]}
    assert parse_lesson_payload(lesson) is lesson
