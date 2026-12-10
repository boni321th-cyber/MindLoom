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
