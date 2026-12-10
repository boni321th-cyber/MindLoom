"""Small reusable Streamlit presentation components."""

import streamlit as st


def render_panel_heading(title: str, description: str = "") -> None:
    """Render a consistent heading for a frontend panel."""
    st.markdown(f"### {title}")
    if description:
        st.caption(description)


def render_feedback(message: str, level: str = "info") -> None:
    """Render user-facing feedback without exposing internal exceptions."""
    renderers = {
        "info": st.info,
        "success": st.success,
        "warning": st.warning,
        "error": st.error,
    }
    renderers.get(level, st.info)(message)


def render_source_caption(source: str) -> None:
    """Explain where the current lesson came from."""
    labels = {
        "rule": "নিয়মভিত্তিক বিষয়-ইঞ্জিন",
        "cache": "সংরক্ষিত পাঠ",
        "ai": "AI-তৈরি পাঠ",
    }
    st.caption("পাঠের উৎস: " + labels.get(source, "যাচাই করা যায়নি"))
