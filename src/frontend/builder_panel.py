"""Streamlit lesson-builder UI; delegates all generation to backend services."""

import logging
import uuid
import streamlit as st

from src.backend.services.lesson_orchestrator import generate_lesson

logger = logging.getLogger(__name__)

_SUBJECTS = {
    "math": "গণিত (Math)",
    "physics": "পদার্থবিজ্ঞান (Physics)",
    "chemistry": "রসায়ন (Chemistry)",
    "biology": "জীববিজ্ঞান (Biology)",
    "science": "বিজ্ঞান (Science)",
    "statistics": "পরিসংখ্যান (Statistics)",
    "geography": "ভূগোল ও পরিবেশ (Geography)",
    "history": "ইতিহাস (History)",
    "bangla": "বাংলা (Bengali)",
    "english": "ইংরেজি (English)",
    "economics": "অর্থনীতি (Economics)",
    "computer": "কম্পিউটার ও ICT",
}

_PRESETS = {
    "math": "y = x² - 3x + 2",
    "physics": "20 m/s বেগে 30° কোণে ছোড়া বল",
    "chemistry": "H2 + O2 -> H2O",
    "biology": "কোষের গঠন",
    "science": "সালোকসংশ্লেষণ",
    "statistics": "গড়, মধ্যক ও প্রচুরক",
    "geography": "জলবায়ু পরিবর্তন",
    "history": "১৯৭১ সালের মুক্তিযুদ্ধ",
    "bangla": "বাংলা ব্যাকরণ",
    "english": "Parts of speech",
    "economics": "চাহিদা ও যোগান",
    "computer": "কম্পিউটারের মৌলিক অংশ",
}


def _session_key():
    if "mindloom_session_id" not in st.session_state:
        st.session_state.mindloom_session_id = uuid.uuid4().hex
    return st.session_state.mindloom_session_id


def render_builder_panel(managers):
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

    if st.button("✨ নতুন পাঠ তৈরি করুন", type="primary", use_container_width=True):
        limiter = managers.get("rate_limiter")
        if limiter and not limiter.can_request(_session_key()):
            st.warning("অল্পক্ষণ অপেক্ষা করে আবার চেষ্টা করুন।")
            return

        if not topic.strip():
            st.warning("একটি বিষয়বস্তু লিখুন।")
            return

        try:
            with st.spinner("পাঠ প্রস্তুত হচ্ছে..."):
                lesson, source = generate_lesson(managers, subject, topic, level)
            st.session_state.lesson = lesson
            st.session_state.step_idx = 0
            st.session_state.lesson_source = source
            st.rerun()
        except (ValueError, RuntimeError) as exc:
            st.warning(str(exc))
        except Exception:
            logger.exception("Lesson generation failed for subject=%s", subject)
            st.error("পাঠ তৈরি করা যায়নি। কিছুক্ষণ পরে আবার চেষ্টা করুন।")
