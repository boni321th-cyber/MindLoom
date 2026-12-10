import pytest

from src.core.contracts import validate_lesson
from src.engines.biology import biology_lesson


@pytest.mark.parametrize(
    ("topic", "expected_title"),
    [
        ("কোষের গঠন", "কোষের গঠন ও কাজ"),
        ("photosynthesis", "সালোকসংশ্লেষণ"),
        ("বাস্তুতন্ত্র", "বাস্তুতন্ত্র"),
        ("কোষীয় শ্বসন", "কোষীয় শ্বসন"),
    ],
)
def test_biology_topics_return_valid_lesson(topic, expected_title):
    lesson = biology_lesson(topic)
    assert lesson is not None
    assert lesson["title"] == expected_title
    assert len(lesson["steps"]) >= 5
    assert validate_lesson(lesson) is lesson


def test_biology_advanced_adds_reflection_prompt():
    lesson = biology_lesson("কোষ", "advanced")
    assert lesson["_level"] == "advanced"
    assert any("সম্পর্ক ব্যাখ্যা" in step["text"] for step in lesson["steps"])


def test_biology_unknown_topic_is_not_misclassified():
    assert biology_lesson("মহাকর্ষীয় তরঙ্গ") is None
