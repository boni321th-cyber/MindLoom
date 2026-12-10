"""Fast, dependency-light contract tests for deterministic subject engines."""
from src.engines.biology import biology_lesson
from src.engines.statistics import statistics_lesson
from src.engines.geography import geography_lesson
from src.engines.economics import economics_lesson
from src.engines.ict import ict_lesson
from src.engines.language import language_lesson
from src.engines.history import history_lesson
from src.engines.astronomy import astronomy_lesson
from src.engines.music import music_lesson


def _valid(lesson):
    assert lesson and isinstance(lesson, dict)
    assert lesson.get("title")
    assert isinstance(lesson.get("steps"), list) and lesson["steps"]
    assert all(isinstance(step, dict) and "say" in step and "text" in step for step in lesson["steps"])


def test_biology_engine():
    _valid(biology_lesson("কোষের গঠন"))

def test_statistics_engine():
    _valid(statistics_lesson("2, 4, 4, 6"))

def test_geography_engine():
    _valid(geography_lesson("জলবায়ু পরিবর্তন"))

def test_economics_engine():
    _valid(economics_lesson("চাহিদা ও যোগান"))

def test_ict_engine():
    _valid(ict_lesson("কম্পিউটারের মৌলিক অংশ"))

def test_english_engine():
    _valid(language_lesson("english", "parts of speech"))

def test_bangla_engine():
    _valid(language_lesson("bangla", "বাংলা ব্যাকরণ"))

def test_history_engine():
    _valid(history_lesson("১৯৭১ সালের মুক্তিযুদ্ধ"))

def test_astronomy_engine():
    _valid(astronomy_lesson("সৌরজগৎ ও গ্রহ"))

def test_music_engine():
    _valid(music_lesson("স্বর, তাল ও ছন্দ"))


def test_diagrams_are_capability_not_subject():
    from src.engines.registry import SUBJECTS
    from src.engines.diagrams import DIAGRAMS
    assert "diagram" not in SUBJECTS
    assert "photosynthesis" in DIAGRAMS
