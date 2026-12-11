import streamlit as st

from src.lesson_service import get_lesson, MESSAGES


def render_builder_panel(managers):

    subjects = [
        "math",
        "physics",
        "chemistry",
        "biology",
        "geography",
        "ict",
        "economics",
        "statistics",
        "science",
        "history",
        "bangla",
        "english",
    ]

    labels = {
        "math": "গণিত (Math)",
        "physics": "পদার্থবিজ্ঞান (Physics)",
        "chemistry": "রসায়ন (Chemistry)",
        "biology": "জীববিজ্ঞান (Biology)",
        "geography": "ভূগোল (Geography)",
        "ict": "তথ্য ও যোগাযোগ প্রযুক্তি (ICT)",
        "economics": "অর্থনীতি (Economics)",
        "statistics": "পরিসংখ্যান (Statistics)",
        "science": "সাধারণ বিজ্ঞান (General Science)",
        "history": "ইতিহাস (History)",
        "bangla": "বাংলা (Bengali)",
        "english": "ইংরেজি (English)",
    }

    subject = st.selectbox(
        "বিষয়",
        subjects,
        format_func=lambda value: labels.get(value, value),
    )

    preset_topics = {
        "math": "y = x² - 3x + 2",
        "physics": "20 m/s বেগে 30° কোণে ছোড়া বল",
        "chemistry": "H2 + O2 -> H2O",
        "biology": "কোষের গঠন ও অঙ্গাণুর কাজ",
        "geography": "বাংলাদেশের নদী ও ব-দ্বীপ",
        "ict": "দ্বিমিক সংখ্যা পদ্ধতি ও রূপান্তর",
        "economics": "চাহিদা ও যোগানের সম্পর্ক",
        "statistics": "গাণিতিক গড় (Arithmetic Mean)",
        "science": "সালোকসংশ্লেষণ",
        "history": "১৯৭১ সালের মুক্তিযুদ্ধ",
        "bangla": "আমার সোনার বাংলা",
        "english": "Action and Reaction",
    }

    topic = st.text_input(
        "বিষয়বস্তু লিখুন",
        value=preset_topics[subject],
        key="lesson_topic",
    )

    level = st.selectbox(
        "শিক্ষার্থীর স্তর",
        ["beginner", "intermediate", "advanced"],
        format_func=lambda value: {
            "beginner": "একেবারে নতুন",
            "intermediate": "মাঝারি",
            "advanced": "উন্নত",
        }[value],
    )

    if st.button(
        "✨ নতুন পাঠ তৈরি করুন",
        type="primary",
        use_container_width=True,
    ):
        if not topic.strip():
            st.warning("আগে পাঠের বিষয় লিখো।")
            return

        if not managers["rate_limiter"].can_request("user"):
            st.warning("অপেক্ষা করো, অনেক রিকোয়েস্ট করা হয়েছে।")
            return

        with st.spinner("পাঠ প্রস্তুত হচ্ছে..."):
            lesson, status = get_lesson(
                managers,
                subject,
                topic.strip(),
                level,
            )

        if lesson is None:
            st.warning(MESSAGES.get(
                status,
                "এই মুহূর্তে পাঠ তৈরি করা যাচ্ছে না। পরে আবার চেষ্টা করো।",
            ))
            return

        st.session_state.lesson = lesson
        st.session_state.step_idx = 0
        st.rerun()
