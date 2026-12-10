from src.core.contracts import validate_lesson
from src.engines.statistics import statistics_lesson


def test_statistics_engine_calculates_odd_dataset():
    lesson = statistics_lesson("উপাত্ত: 2, 4, 4, 6, 8")
    assert lesson is not None
    text = "\n".join(step["text"] for step in lesson["steps"])
    assert "গড় = যোগফল ÷ মোট মান = 24 ÷ 5 = 4.8" in text
    assert "মধ্যক = সাজানো উপাত্তের মাঝের মান = 4" in text
    assert "প্রচুরক = সবচেয়ে বেশি বার আসা মান: 4" in text
    assert "পরিসর = বৃহত্তম − ক্ষুদ্রতম = 8 − 2 = 6" in text
    assert validate_lesson(lesson) is lesson


def test_statistics_engine_calculates_even_median():
    lesson = statistics_lesson("ডেটা 1, 2, 3, 4")
    assert lesson is not None
    assert any("মধ্যক = সাজানো উপাত্তের মাঝের মান = 2.5" in step["text"] for step in lesson["steps"])


def test_statistics_engine_returns_none_without_dataset():
    assert statistics_lesson("পরিসংখ্যানের পরিচিতি") is None
