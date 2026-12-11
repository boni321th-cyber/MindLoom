"""Consistent light theme for the Streamlit workspace."""

import streamlit as st


GLOBAL_CSS = """
:root {
    color-scheme: light;
    --mindloom-text: #111827;
    --mindloom-muted: #64748b;
    --mindloom-border: #e5e7eb;
    --mindloom-surface: #ffffff;
    --mindloom-accent: #2563eb;
}

html, body, .stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"],
[data-testid="stSidebar"],
[data-testid="stSidebarContent"] {
    background: var(--mindloom-surface) !important;
    color: var(--mindloom-text) !important;
}

.stApp p, .stApp span, .stApp label,
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp li, [data-testid="stMarkdownContainer"] {
    color: var(--mindloom-text);
}

[data-testid="stHeader"], #MainMenu, footer {
    display: none !important;
}

.block-container,
[data-testid="stMainBlockContainer"] {
    max-width: 100% !important;
    padding-top: 0.75rem !important;
    padding-bottom: 1rem !important;
}

[data-testid="stVerticalBlock"] {
    gap: 0.65rem;
}

.stApp input, .stApp textarea,
.stApp [data-baseweb="select"] > div {
    background: #ffffff !important;
    color: var(--mindloom-text) !important;
    border-color: var(--mindloom-border) !important;
}

[data-testid="stButton"] button {
    color: var(--mindloom-text) !important;
    background: #f8fafc !important;
    border: 1px solid var(--mindloom-border) !important;
    border-radius: 0.55rem !important;
}

[data-testid="stButton"] button[kind="primary"] {
    color: #ffffff !important;
    background: var(--mindloom-accent) !important;
    border-color: var(--mindloom-accent) !important;
}

.st-key-builder_toggle button {
    width: 44px !important;
    min-width: 44px !important;
    height: 44px !important;
    padding: 0 !important;
    border-radius: 8px !important;
}

iframe {
    width: 100% !important;
    border: 0 !important;
    display: block !important;
}

.say-box {
    background: #f8fafc;
    border-left: 4px solid var(--mindloom-accent);
    padding: 14px 18px;
    border-radius: 6px;
    font-size: 1.05rem;
    line-height: 1.6;
    margin: 14px 0;
    color: var(--mindloom-text);
}

@media (max-width: 768px) {
    [data-testid="stHorizontalBlock"] {
        flex-direction: column !important;
        gap: 0.75rem !important;
    }

    [data-testid="column"] {
        width: 100% !important;
        min-width: 0 !important;
        flex: 1 1 100% !important;
    }

    .block-container,
    [data-testid="stMainBlockContainer"] {
        padding-left: 0.75rem !important;
        padding-right: 0.75rem !important;
    }

    iframe {
        height: min(78vh, 760px) !important;
        min-height: 520px !important;
    }
}
"""


def apply_theme():
    st.markdown(f"<style>{GLOBAL_CSS}</style>", unsafe_allow_html=True)
