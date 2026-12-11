from src.engines.registry import SUBJECTS
from src.frontend import builder_panel
from src.frontend.components import render_feedback
from src.frontend.theme import GLOBAL_CSS


def test_builder_subjects_and_presets_share_the_engine_registry():
    assert set(builder_panel._SUBJECTS) == set(SUBJECTS)
    assert set(builder_panel._PRESETS) == set(SUBJECTS)
    assert all(builder_panel._PRESETS[key] for key in SUBJECTS)


def test_theme_has_one_outer_style_wrapper_contract():
    assert "<style>" not in GLOBAL_CSS
    assert "background: var(--mindloom-surface)" in GLOBAL_CSS


def test_feedback_uses_requested_streamlit_renderer(monkeypatch):
    captured = []
    monkeypatch.setattr("src.frontend.components.st.warning", lambda message: captured.append(message))
    render_feedback("Please retry", "warning")
    assert captured == ["Please retry"]


def test_theme_stacks_builder_and_player_on_mobile():
    assert "@media (max-width: 768px)" in GLOBAL_CSS
    assert '[data-testid="stHorizontalBlock"]' in GLOBAL_CSS
    assert '[data-testid="column"]' in GLOBAL_CSS
    assert "height: min(78vh, 760px)" in GLOBAL_CSS
