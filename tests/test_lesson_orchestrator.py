from src.backend.services.lesson_orchestrator import generate_lesson


class MemoryCache:
    def __init__(self):
        self.values = {}
    def get(self, key):
        return self.values.get(key)
    def set(self, key, value, ttl_seconds=86400):
        self.values[key] = value


class NeverAI:
    def generate_lesson(self, *args, **kwargs):
        raise AssertionError("AI must not be called for deterministic supported topics")


class FakeAI:
    def __init__(self):
        self.calls = []
    def generate_lesson(self, subject, topic, voice_lang, level):
        self.calls.append((subject, topic, voice_lang, level))
        return {"title": "Generated", "steps": [{"say": "Explain", "text": "Lesson body"}], "_model": "test-model"}


def test_biology_uses_subject_engine_without_ai():
    lesson, source = generate_lesson({"ai": NeverAI()}, "biology", "কোষের গঠন")
    assert source == "rule"
    assert "কোষ" in lesson["title"]


def test_ai_lesson_is_cached():
    cache = MemoryCache()
    ai = FakeAI()
    managers = {"cache": cache, "ai": ai}
    first, first_source = generate_lesson(managers, "geography", "বিশ্বের জনসংখ্যা স্থানান্তরের কারণসমূহ")
    second, second_source = generate_lesson(managers, "geography", "বিশ্বের জনসংখ্যা স্থানান্তরের কারণসমূহ")
    assert first_source == "ai"
    assert second_source == "cache"
    assert len(ai.calls) == 1
    assert first == second


def test_ai_is_used_for_unmatched_registered_subject():
    ai = FakeAI()
    lesson, source = generate_lesson({"ai": ai}, "geography", "বিশ্বের জনসংখ্যা স্থানান্তরের কারণসমূহ")
    assert source == "ai"
    assert lesson["title"] == "Generated"
    assert ai.calls[0][0] == "geography"


def test_empty_topic_is_rejected():
    import pytest
    with pytest.raises(ValueError):
        generate_lesson({}, "biology", "  ")


def test_unavailable_ai_is_reported():
    import pytest
    with pytest.raises(RuntimeError, match="AI service"):
        generate_lesson({}, "statistics", "অজানা উপাত্ত")

def test_registered_deterministic_subjects_route_to_their_engines():
    cases = [
        ("math", "2x + 3 = 7"),
        ("physics", "20 m/s বেগে 30° কোণে ছোড়া বল"),
        ("chemistry", "Fe + O2 -> Fe2O3"),
        ("biology", "কোষের গঠন"),
        ("statistics", "2, 4, 4, 8"),
        ("geography", "মানচিত্রের স্কেল"),
        ("history", "১৯৭১ সালের মুক্তিযুদ্ধ"),
        ("economics", "চাহিদা ও যোগান"),
        ("computer", "কম্পিউটারের মৌলিক অংশ"),
        ("english", "Parts of speech"),
        ("bangla", "বাংলা ব্যাকরণ: পদ"),
        ("science", "সালোকসংশ্লেষণ"),
        ("astronomy", "সৌরজগৎ ও গ্রহ"),
        ("electronics", "ওহমের সূত্র: V=12V, R=4Ω"),
        ("music", "স্বর, তাল ও ছন্দ: ৮০ BPM 4/4"),
    ]
    for subject, topic in cases:
        lesson, source = generate_lesson({"ai": NeverAI()}, subject, topic)
        assert source == "rule", subject
        assert lesson["steps"], subject

def test_deterministic_lesson_is_cached():
    cache = MemoryCache()
    managers = {"cache": cache, "ai": NeverAI()}
    first, first_source = generate_lesson(managers, "statistics", "2, 3, 3, 7")
    second, second_source = generate_lesson(managers, "statistics", "2, 3, 3, 7")
    assert first_source == "rule"
    assert second_source == "cache"
    assert first == second
