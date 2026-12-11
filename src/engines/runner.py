"""Stable, dependency-lazy dispatcher used by the API and engine smoke tests."""
from __future__ import annotations

from typing import Any


def run_subject_engine(subject: str, topic: str, level: str = "beginner") -> dict[str, Any] | None:
    """Run one registered subject engine and return its lesson payload.

    Imports stay inside the dispatch branches so an optional engine dependency
    cannot prevent the rest of the platform from starting.
    """
    subject = (subject or "").strip().lower()
    topic = (topic or "").strip()
    if not topic:
        return None

    if subject == "math":
        from src.engines.graph_topic import graph_topic_lesson
        from src.engines.equation_lesson import equation_lesson
        from src.engines.graph_lesson import graph_lesson_steps

        lesson = graph_topic_lesson(topic, level) or equation_lesson(topic, level)
        if lesson is None:
            steps = graph_lesson_steps(topic)
            lesson = {"title": topic, "steps": steps, "_model": "GraphLesson"} if steps else None
        return lesson
    if subject == "physics":
        from src.engines.physics_lesson import physics_lesson
        return physics_lesson(topic, level)
    if subject == "chemistry":
        from src.engines.chem_lesson import chem_lesson
        return chem_lesson(topic, level)

    modules = {
        "biology": ("src.engines.biology", "biology_lesson"),
        "statistics": ("src.engines.statistics", "statistics_lesson"),
        "geography": ("src.engines.geography", "geography_lesson"),
        "history": ("src.engines.history", "history_lesson"),
        "economics": ("src.engines.economics", "economics_lesson"),
        "computer": ("src.engines.ict", "ict_lesson"),
        "astronomy": ("src.engines.astronomy", "astronomy_lesson"),
        "music": ("src.engines.music", "music_lesson"),
        "electronics": ("src.engines.electronics", "electronics_lesson"),
        "science": ("src.engines.concepts", "concept_lesson"),
    }
    if subject in {"english", "bangla"}:
        from src.engines.language import language_lesson
        return language_lesson(subject, topic, level)
    target = modules.get(subject)
    if not target:
        return None
    from importlib import import_module
    module = import_module(target[0])
    return getattr(module, target[1])(topic, level)


def get_shared_diagram(topic: str) -> dict[str, Any] | None:
    """Resolve a reusable diagram capability independently of subject identity."""
    from src.engines.diagrams import DIAGRAMS

    normalized = (topic or "").strip().lower()
    aliases = {
        "photosynthesis": ("photosynthesis", "সালোকসংশ্লেষণ", "সালোক সংশ্লেষণ"),
        "watercycle": ("watercycle", "water cycle", "জলচক্র"),
    }
    for key, terms in aliases.items():
        if any(term in normalized for term in terms):
            return DIAGRAMS[key]
    return None
