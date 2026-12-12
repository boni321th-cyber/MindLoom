import copy
import re
import threading
import time
import uuid

import streamlit as st

from src.ai_engine import load_reference
from src.engines.equation_lesson import equation_lesson
from src.engines.quadratic_lesson import quadratic_lesson
from src.engines.graph_topic import graph_topic_lesson
from src.engines.physics_lesson import physics_lesson
from src.engines.chem_lesson import chem_lesson
from src.engines.concepts import concept_lesson
from src.engines.diagram_lesson import diagram_lesson
from src.engines.statistics_lesson import statistics_lesson
from src.engines.ict_lesson import binary_conversion_lesson, binary_arithmetic_lesson, logic_gate_lesson
from src.engines.economics_lesson import economics_lesson
from src.engines.lesson_contract import LessonContractError, validate_lesson

CACHE_VERSION = "v1"
DAILY_AI_BUDGET = 300
COOLDOWN_SECONDS = 60
LANG = "Bengali"
AI_TTL = 7 * 24 * 3600

MESSAGES = {
    "unavailable": "এই মুহূর্তে এই পাঠটি তৈরি করা যাচ্ছে না। কয়েক মিনিট পরে আবার চেষ্টা করো।",
    "budget": "আজকের জন্য নতুন পাঠ তৈরির সীমা শেষ হয়েছে। কাল আবার চেষ্টা করো।",
    "no_notes": "এই বিষয়ের জন্য শিক্ষকের যাচাই করা নোট এখনো যোগ করা হয়নি। যাচাই করা নোট যোগ না করা পর্যন্ত তথ্যভিত্তিক পাঠ তৈরি করা হবে না।",
    "invalid_lesson": "তৈরি হওয়া পাঠটি যাচাইয়ের নিয়ম পূরণ করেনি। বিষয়টি আবার লিখে চেষ্টা করো।",
}

_lock = threading.Lock()
_budget = {"day": None, "used": 0}
_failed = {}


class _Unavailable(Exception):
    pass


class _OverBudget(Exception):
    pass


def session_id():
    if "sid" not in st.session_state:
        st.session_state.sid = uuid.uuid4().hex
    return st.session_state.sid


def _take_budget():
    today = time.strftime("%Y-%m-%d", time.gmtime())
    with _lock:
        if _budget["day"] != today:
            _budget["day"], _budget["used"] = today, 0
        if _budget["used"] >= DAILY_AI_BUDGET:
            return False
        _budget["used"] += 1
        return True


def _rule_based(subject, topic, level):
    if subject == "math":
        return (
            equation_lesson(topic, level)
            or quadratic_lesson(topic, level)
            or graph_topic_lesson(topic, level)
        )
    if subject == "physics":
        return physics_lesson(topic, level)
    if subject == "chemistry":
        return chem_lesson(topic, level)
    if subject == "science":
        return concept_lesson(topic, level)
    if subject == "statistics":
        return statistics_lesson(topic, level)
    if subject == "ict":
        return (binary_conversion_lesson(topic, level)
                or binary_arithmetic_lesson(topic, level)
                or logic_gate_lesson(topic, level))
    if subject == "economics":
        return economics_lesson(topic, level)
    return None


def _generate(ai, subject, topic, level):
    lesson = None
    if subject == "science":
        lesson = diagram_lesson(topic, level, ai)
    if not lesson:
        lesson = ai.generate_lesson(subject, topic, LANG, level)
    if not lesson or lesson.get("_model") == "fallback":
        raise _Unavailable()
    return lesson


def _validated_lesson(lesson, topic, level, status):
    try:
        return validate_lesson(lesson, topic=topic, level=level, language=LANG), status
    except LessonContractError:
        return None, "invalid_lesson"


def get_lesson(managers, subject, topic, level):
    """Return (lesson, status); status keys are defined in MESSAGES plus rule/cache/ai."""
    subject = str(subject or "").strip().lower()
    topic = str(topic or "").strip()
    if not topic:
        return None, "unavailable"

    # Biology, geography and history contain facts that need a teacher-checked source.
    # Do not let the generic offline fallback invent or imply verified curriculum coverage.
    if subject in {"biology", "geography", "history"} and not load_reference(subject, topic):
        return None, "no_notes"

    try:
        lesson = _rule_based(subject, topic, level)
    except Exception:
        lesson = None
    if lesson:
        return _validated_lesson(lesson, topic, level, "rule")

    norm = re.sub(r"\s+", " ", topic.lower())
    key = f"{CACHE_VERSION}:{subject}:{level}:{LANG}:{norm}"
    cache = managers["cache"]

    hit = cache.get(key)
    if hit is not None:
        return _validated_lesson(copy.deepcopy(hit), topic, level, "cache")

    def cooling():
        return time.time() - _failed.get(key, 0) < COOLDOWN_SECONDS

    if cooling():
        return None, "unavailable"

    def factory():
        if cooling():
            raise _Unavailable()
        if not _take_budget():
            raise _OverBudget()
        try:
            return _generate(managers["ai"], subject, topic, level)
        except Exception:
            _failed[key] = time.time()
            raise

    try:
        lesson = cache.get_or_create(key, factory, ttl_seconds=AI_TTL)
        return _validated_lesson(copy.deepcopy(lesson), topic, level, "ai")
    except _OverBudget:
        return None, "budget"
    except Exception:
        return None, "unavailable"
