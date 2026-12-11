import copy
import re
import threading
import time
import uuid

import streamlit as st

from src.engines.equation_lesson import equation_lesson
from src.engines.quadratic_lesson import quadratic_lesson
from src.engines.graph_topic import graph_topic_lesson
from src.engines.physics_lesson import physics_lesson
from src.engines.chem_lesson import chem_lesson
from src.engines.concepts import concept_lesson
from src.engines.diagram_lesson import diagram_lesson
from src.engines.subject_lesson import ict_lesson, economics_lesson, statistics_lesson
from src.ai_engine import load_reference, _NOTES_REQUIRED

CACHE_VERSION = "v2"        # প্রম্পট বা মডেল বদলালে v2 করে দিন
DAILY_AI_BUDGET = 300       # দিনে সর্বোচ্চ নতুন AI পাঠ (সব ছাত্র মিলে)
COOLDOWN_SECONDS = 60       # ব্যর্থ টপিকে আবার চেষ্টার আগে বিরতি
LANG = "Bengali"
AI_TTL = 7 * 24 * 3600

MESSAGES = {
    "unavailable": "এই মুহূর্তে এই পাঠটি তৈরি করা যাচ্ছে না। কয়েক মিনিট পরে আবার চেষ্টা করো।",
    "budget": "আজকের জন্য নতুন পাঠ তৈরির সীমা শেষ হয়েছে। কাল আবার চেষ্টা করো।",
    "no_notes": "এই বিষয়ের যাচাই করা শিক্ষকের নোট এখনো যোগ করা হয়নি। নোট যোগ না হওয়া পর্যন্ত তথ্যভিত্তিক পাঠ তৈরি করা হবে না।",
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
        return (equation_lesson(topic, level)
                or quadratic_lesson(topic, level)
                or graph_topic_lesson(topic, level))
    if subject == "physics":
        return physics_lesson(topic, level)
    if subject == "chemistry":
        return chem_lesson(topic, level)
    if subject == "science":
        return concept_lesson(topic, level)
    if subject == "ict":
        return ict_lesson(topic, level)
    if subject == "economics":
        return economics_lesson(topic, level)
    if subject == "statistics":
        return statistics_lesson(topic, level)
    return None


def _generate(ai, subject, topic, level, reference=None):
    lesson = None
    if subject == "science":
        lesson = diagram_lesson(topic, level, ai)
    if not lesson:
        lesson = ai.generate_lesson(subject, topic, LANG, level, reference=reference)
    if not lesson or lesson.get("_model") == "fallback":
        raise _Unavailable()
    return lesson


def get_lesson(managers, subject, topic, level):
    """returns (lesson, status). lesson None হলে status দিয়ে MESSAGES থেকে বার্তা দেখান।"""
    try:
        lesson = _rule_based(subject, topic, level)
    except Exception:
        lesson = None
    if lesson:
        return lesson, "rule"

    # Require teacher-reviewed source notes for subjects whose facts need verification.
    reference = None
    if subject in _NOTES_REQUIRED:
        reference = load_reference(subject, topic)
        if not reference:
            return None, "no_notes"

    norm = re.sub(r"\s+", " ", str(topic or "").strip().lower())
    key = f"{CACHE_VERSION}:{subject}:{level}:{LANG}:{norm}"
    cache = managers["cache"]

    hit = cache.get(key)
    if hit is not None:
        return copy.deepcopy(hit), "cache"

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
            return _generate(managers["ai"], subject, topic, level, reference=reference)
        except Exception:
            _failed[key] = time.time()
            raise

    try:
        lesson = cache.get_or_create(key, factory, ttl_seconds=AI_TTL)
        return copy.deepcopy(lesson), "ai"
    except _OverBudget:
        return None, "budget"
    except Exception:
        return None, "unavailable"
