import streamlit as st

from src.lesson_service import get_lesson, MESSAGES


SUBJECTS = {
    "math": ("গণিত (Math)", "y = x² - 3x + 2"),
    "physics": ("পদার্থবিজ্ঞান (Physics)", "20 m/s বেগে 30° কোণে ছোড়া বল"),
    "chemistry": ("রসায়ন (Chemistry)", "H2 + O2 -> H2O"),
    "biology": ("জীববিজ্ঞান (Biology)", "কোষের গঠন ও কাজ"),
    "science": ("সাধারণ বিজ্ঞান (Science)", "সালোকসংশ্লেষণ"),
    "history": ("ইতিহাস (History)", "১৯৭১ সালের মুক্তিযুদ্ধ"),
    "geography": ("ভূগোল (Geography)", "বাংলাদেশের জলবায়ু"),
    "bangla": ("বাংলা (Bangla)", "আমার সোনার বাংলা"),
    "english": ("ইংরেজি (English)", "Tense and its uses"),
    "ict": ("তথ্য ও যোগাযোগ প্রযুক্তি (ICT)", "Number system"),
    "economics": ("অর্থনীতি (Economics)", "চাহিদা ও যোগান"),
    "statistics": ("পরিসংখ্যান (Statistics)", "গাণিতিক গড়"),
}


def render_builder_panel(managers):
    st.markdown("### 📚 নতুন পাঠ")

    subject = st.selectbox(
        "বিষয়",
        list(SUBJECTS),
        format_func=lambda key: SUBJECTS[key][0],
        key="lesson_subject",
    )

    topic = st.text_input(
        "বিষয়বস্তু লিখুন",
        value=SUBJECTS[subject][1],
        key="lesson_topic",
        help="অধ্যায়, ধারণা, সূত্র বা নির্দিষ্ট প্রশ্ন লিখতে পারো।",
    )

    level = st.selectbox(
        "শিক্ষার্থীর স্তর",
        ["beginner", "intermediate", "advanced"],
        format_func=lambda key: {
            "beginner": "একেবারে নতুন",
            "intermediate": "মাঝারি",
            "advanced": "উন্নত",
        }[key],
        key="lesson_level",
    )

    if st.button("✨ নতুন পাঠ তৈরি করুন", type="primary", width="stretch"):
        if not topic.strip():
            st.warning("আগে একটি বিষয়বস্তু লিখো।")
            return

        with st.spinner("পাঠ প্রস্তুত হচ্ছে..."):
            lesson, status = get_lesson(managers, subject, topic, level)

        if lesson:
            st.session_state.lesson = lesson
            st.session_state.step_idx = 0
            st.session_state.pop("player_key", None)
            st.rerun()
        else:
            st.warning(MESSAGES.get(status, MESSAGES["unavailable"]))
