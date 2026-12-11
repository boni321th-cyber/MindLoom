"""Framework-independent lesson orchestration with lazy engines and cache."""

import copy
import hashlib

from src.core.contracts import validate_lesson
from src.core.errors import EngineUnavailableError

CACHE_VERSION = "lesson-v2"
CACHE_TTL_SECONDS = 7 * 24 * 60 * 60


def _rule_lesson(subject, topic, level, managers):
    if subject == "math":
        from src.engines.equation_lesson import equation_lesson
        from src.engines.quadratic_lesson import quadratic_lesson
        from src.engines.graph_topic import graph_topic_lesson
        return equation_lesson(topic, level) or quadratic_lesson(topic, level) or graph_topic_lesson(topic, level)
    if subject == "physics":
        from src.engines.physics_lesson import physics_lesson
        return physics_lesson(topic, level)
    if subject == "chemistry":
        from src.engines.chem_lesson import chem_lesson
        return chem_lesson(topic, level)
    if subject == "biology":
        from src.engines.biology import biology_lesson
        return biology_lesson(topic, level)
    if subject == "statistics":
        from src.engines.statistics import statistics_lesson
        return statistics_lesson(topic, level)
    if subject == "geography":
        from src.engines.geography import geography_lesson
        return geography_lesson(topic, level)
    if subject == "history":
        from src.engines.history import history_lesson
        return history_lesson(topic, level)
    if subject == "economics":
        from src.engines.economics import economics_lesson
        return economics_lesson(topic, level)
    if subject in {"computer", "ict"}:
        from src.engines.ict import ict_lesson
        return ict_lesson(topic, level)
    if subject in {"english", "bangla"}:
        from src.engines.language import language_lesson
        return language_lesson(subject, topic, level)
    if subject == "science":
        from src.engines.concepts import concept_lesson
        lesson = concept_lesson(topic, level)
        if not lesson:
            from src.engines.diagram_lesson import diagram_lesson
            lesson = diagram_lesson(topic, level, managers.get("ai"))
        return lesson
    if subject == "astronomy":
        from src.engines.astronomy import astronomy_lesson
        return astronomy_lesson(topic, level)
    if subject == "electronics":
        from src.engines.electronics import electronics_lesson
        return electronics_lesson(topic, level)
    if subject == "music":
        from src.engines.music import music_lesson
        return music_lesson(topic, level)
    return None


def generate_lesson(managers, subject: str, topic: str, level: str = "beginner"):
    """Return (validated lesson, source). Source is rule, cache or ai."""
    subject = (subject or "").strip().lower()
    topic = (topic or "").strip()
    level = level if level in {"beginner", "intermediate", "advanced"} else "beginner"
    if not subject or not topic:
        raise ValueError("বিষয় ও বিষয়বস্তু দুটোই দিতে হবে।")

    cache = managers.get("cache")
    cache_key = hashlib.sha256(
        f"{CACHE_VERSION}:{subject}:{level}:Bengali:{' '.join(topic.lower().split())}".encode("utf-8")
    ).hexdigest()
    if cache:
        try:
            cached = cache.get(cache_key)
        except Exception:
            cached = None
        if cached is not None:
            return validate_lesson(copy.deepcopy(cached)), "cache"

    rule_lesson = _rule_lesson(subject, topic, level, managers)
    if rule_lesson:
        validated = validate_lesson(rule_lesson)
        if cache:
            try:
                cache.set(cache_key, validated, ttl_seconds=CACHE_TTL_SECONDS)
            except Exception:
                pass
        return validated, "rule"

    ai = managers.get("ai")
    if ai is None:
        raise EngineUnavailableError("AI service is not configured")
    try:
        lesson = ai.generate_lesson(subject, topic, "Bengali", level)
    except Exception as exc:
        raise EngineUnavailableError("AI provider request failed; try again later.") from exc
    if not lesson or lesson.get("_model") == "fallback":
        raise EngineUnavailableError("এই বিষয়ের উপযুক্ত পাঠ তৈরি করা যায়নি।")
    lesson = validate_lesson(lesson)
    if cache:
        cache.set(cache_key, lesson, ttl_seconds=CACHE_TTL_SECONDS)
    return lesson, "ai"
