from src.engines.biology import biology_lesson
from src.engines.statistics import statistics_lesson
from src.engines.geography import geography_lesson
from src.core.contracts import validate_lesson
from src.engines.history import history_lesson
from src.engines.economics import economics_lesson
from src.engines.ict import ict_lesson
from src.engines.language import language_lesson



def _assert_valid(lesson):
    assert lesson is not None
    validate_lesson(lesson)
    assert len(lesson["steps"]) >= 3


def test_biology_cell_lesson():
    lesson = biology_lesson("কোষের গঠন", "beginner")
    _assert_valid(lesson)
    joined = " ".join(step["text"] for step in lesson["steps"])
    assert "নিউক্লিয়াস" in joined
    assert "মাইটোকন্ড্রিয়া" in joined


def test_biology_photosynthesis_lesson():
    lesson = biology_lesson("সালোকসংশ্লেষণ")
    _assert_valid(lesson)
    assert "সালোকসংশ্লেষণ" in lesson["title"]


def test_biology_unknown_topic_is_not_misclassified():
    assert biology_lesson("অজানা বিষয়") is None


def test_statistics_mean_median_mode_range():
    lesson = statistics_lesson("উপাত্ত: 2, 3, 3, 7, 10")
    _assert_valid(lesson)
    joined = " ".join(step["text"] for step in lesson["steps"])
    assert "5" in joined
    assert "3" in joined
    assert "8" in joined


def test_statistics_accepts_bengali_digits():
    lesson = statistics_lesson("উপাত্ত: ২, ৩, ৩, ৭")
    _assert_valid(lesson)
    assert "গড়" in " ".join(step["say"] for step in lesson["steps"])


def test_statistics_no_numbers_returns_none():
    assert statistics_lesson("কেন্দ্রীয় প্রবণতা") is None


def test_geography_climate_lesson():
    lesson = geography_lesson("বাংলাদেশের জলবায়ু")
    _assert_valid(lesson)
    joined = " ".join(step["text"] for step in lesson["steps"])
    assert "মৌসুমি বায়ু" in joined


def test_geography_map_lesson():
    lesson = geography_lesson("মানচিত্রের স্কেল ও অক্ষাংশ")
    _assert_valid(lesson)
    assert "মানচিত্র" in lesson["title"]


def test_geography_unknown_topic_returns_none():
    assert geography_lesson("অজানা বিষয়") is None


def test_history_liberation_war_lesson():
    lesson = history_lesson("১৯৭১ সালের মুক্তিযুদ্ধ")
    _assert_valid(lesson)
    assert "১৬ ডিসেম্বর" in " ".join(step["text"] for step in lesson["steps"])


def test_economics_demand_supply_lesson():
    lesson = economics_lesson("চাহিদা ও যোগান")
    _assert_valid(lesson)
    assert "ভারসাম্য" in " ".join(step["text"] for step in lesson["steps"])


def test_ict_computer_basics_lesson():
    lesson = ict_lesson("কম্পিউটারের মৌলিক অংশ")
    _assert_valid(lesson)
    assert "CPU" in " ".join(step["text"] for step in lesson["steps"])


def test_english_grammar_lesson():
    lesson = language_lesson("english", "Parts of speech")
    _assert_valid(lesson)
    assert "Noun" in " ".join(step["text"] for step in lesson["steps"])


def test_bangla_grammar_lesson():
    lesson = language_lesson("bangla", "বাংলা ব্যাকরণ: পদ")
    _assert_valid(lesson)
    assert "বিশেষ্য" in " ".join(step["text"] for step in lesson["steps"])


def test_voice_language_detection_and_language_specific_text_preparation(tmp_path):
    from src.engines.voice_engine import VoiceEngine

    voice = VoiceEngine(cache_dir=tmp_path)
    assert voice.detect_language("আজ আমরা আলো নিয়ে পড়ব") == "bengali"
    assert voice.detect_language("Today we study light.") == "english"
    assert voice.prepare_text("V = 12", "english") == "V = 12"
    assert "সমান" in voice.prepare_text("V = 12", "bengali")
