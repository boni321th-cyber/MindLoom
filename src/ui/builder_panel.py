import streamlit as st

from src.engines.equation_lesson import equation_lesson
from src.engines.quadratic_lesson import quadratic_lesson
from src.engines.graph_topic import graph_topic_lesson
from src.engines.physics_lesson import physics_lesson
from src.engines.chem_lesson import chem_lesson
from src.engines.concepts import concept_lesson
from src.engines.diagram_lesson import diagram_lesson


def render_builder_panel(managers):

    subject = st.selectbox(
        "বিষয়",
        [
            "math",
            "physics",
            "chemistry",
            "science",
            "history",
            "bangla",
            "english"
        ],
        format_func=lambda s: {
            "math": "গণিত (Math)",
            "physics": "পদার্থবিজ্ঞান (Physics)",
            "chemistry": "রসায়ন (Chemistry)",
            "science": "বিজ্ঞান (Science)",
            "history": "ইতিহাস (History)",
            "bangla": "বাংলা (Bengali)",
            "english": "ইংরেজি (English)"
        }.get(s, s)
    )

    preset_topics = {
        "math": "y = x² - 3x + 2",
        "physics": "20 m/s বেগে 30° কোণে ছোড়া বল",
        "chemistry": "H2 + O2 -> H2O",
        "science": "সালোকসংশ্লেষণ",
        "history": "১৯৭১ সালের মুক্তিযুদ্ধ",
        "bangla": "আমার সোনার বাংলা",
        "english": "Action and Reaction"
    }

    topic = st.text_input(
        "বিষয়বস্তু লিখুন",
        value=preset_topics.get(
            subject,
            "y = x² - 3x + 2"
        )
    )

    level = st.selectbox(
        "শিক্ষার্থীর স্তর",
        ["beginner", "intermediate", "advanced"],
        format_func=lambda k: {
            "beginner": "একেবারে নতুন",
            "intermediate": "মাঝারি",
            "advanced": "উন্নত"
        }[k]
    )

    if st.button(
        "✨ নতুন পাঠ তৈরি করুন",
        type="primary",
        use_container_width=True
    ):

        if not managers["rate_limiter"].can_request("user"):
            st.warning(
                "অপেক্ষা করুন, অনেক রিকোয়েস্ট করা হয়েছে।"
            )

        else:
            with st.spinner("পাঠ প্রস্তুত হচ্ছে..."):

                new_lesson = (
                    (
                        equation_lesson(topic, level)
                        or quadratic_lesson(topic, level)
                        or graph_topic_lesson(topic, level)
                    )
                    if subject == "math"
                    else (
                        physics_lesson(topic, level)
                        if subject == "physics"
                        else (
                            chem_lesson(topic, level)
                            if subject == "chemistry"
                            else (
                                (
                                    concept_lesson(topic, level)
                                    or diagram_lesson(
                                        topic,
                                        level,
                                        managers["ai"]
                                    )
                                )
                                if subject == "science"
                                else None
                            )
                        )
                    )
                ) or managers["ai"].generate_lesson(
                    subject,
                    topic,
                    "Bengali",
                    level
                )

                st.session_state.lesson = new_lesson
                st.session_state.step_idx = 0

                st.rerun()
