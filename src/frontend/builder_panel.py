"""Streamlit lesson-builder UI; delegates generation to backend services."""

import logging
import uuid

import streamlit as st

from src.backend.services.lesson_orchestrator import generate_lesson
from src.engines.registry import SUBJECTS
from src.frontend.components import render_feedback, render_panel_heading, render_source_caption

logger = logging.getLogger(__name__)

_SUBJECTS = {key: value["label"] for key, value in SUBJECTS.items()}
_PRESETS = {key: value["default_topic"] for key, value in SUBJECTS.items()}


def _session_key():
    if "mindloom_session_id" not in st.session_state:
        st.session_state.mindloom_session_id = uuid.uuid4().hex
    return st.session_state.mindloom_session_id


def render_builder_panel(managers):
    render_panel_heading(
        "নতুন পাঠ তৈরি করুন",
        "বিষয় ও স্তর নির্বাচন করে ধাপে ধাপে পাঠ তৈরি করুন।",
    )
    if st.session_state.get("lesson_source"):
        render_source_caption(st.session_state.lesson_source)

    subject = st.selectbox(
        "বিষয়",
        list(_SUBJECTS),
        format_func=lambda key: _SUBJECTS[key],
    )
    topic = st.text_input("বিষয়বস্তু লিখুন", value=_PRESETS.get(subject, ""))
    level = st.selectbox(
        "শিক্ষার্থীর স্তর",
        ["beginner", "intermediate", "advanced"],
        format_func=lambda key: {
            "beginner": "একেবারে নতুন",
            "intermediate": "মাঝারি",
            "advanced": "উন্নত",
        }[key],
    )

    if not st.button("✨ নতুন পাঠ তৈরি করুন", type="primary", use_container_width=True):
        return

    if not topic.strip():
        render_feedback("একটি বিষয়বস্তু লিখুন।", "warning")
        return

    limiter = managers.get("rate_limiter")
    if limiter and not limiter.can_request(_session_key()):
        render_feedback("অল্পক্ষণ অপেক্ষা করে আবার চেষ্টা করুন।", "warning")
        return

    try:
        with st.spinner("পাঠ প্রস্তুত হচ্ছে..."):
            lesson, source = generate_lesson(managers, subject, topic, level)
        st.session_state.lesson = lesson
        st.session_state.step_idx = 0
        st.session_state.lesson_source = source
        st.rerun()
    except (ValueError, RuntimeError) as exc:
        render_feedback(str(exc), "warning")
    except Exception:
        logger.exception("Lesson generation failed for subject=%s", subject)
        render_feedback("পাঠ তৈরি করা যায়নি। কিছুক্ষণ পরে আবার চেষ্টা করুন।", "error")
