import pytest

from src.core.contracts import validate_lesson
from src.engines.geography import geography_lesson


@pytest.mark.parametrize(
    ("topic", "expected"),
    [
        ("জলবায়ু ও আবহাওয়া", "জলবায়ু ও আবহাওয়া"),
        ("বাংলাদেশের নদনদী", "বাংলাদেশের নদনদী"),
        ("মানচিত্রের স্কেল", "মানচিত্রের মৌলিক ধারণা"),
        ("ভূমিরূপ ও বদ্বীপ", "ভূমিরূপ"),
    ],
)
def test_geography_topics_return_valid_lessons(topic, expected):
    lesson = geography_lesson(topic)
    assert lesson is not None
    assert lesson["title"] == expected
    assert len(lesson["steps"]) >= 5
    assert validate_lesson(lesson) is lesson


def test_geography_advanced_level_adds_reasoning_prompt():
    lesson = geography_lesson("বাংলাদেশের নদী", "advanced")
    assert any("উদাহরণসহ ব্যাখ্যা" in step["text"] for step in lesson["steps"])


def test_geography_unknown_topic_is_not_misclassified():
    assert geography_lesson("কোষের গঠন") is None
