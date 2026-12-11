from src.engines.lesson_player import LessonPlayer


def test_player_exposes_core_navigation_and_learning_controls():
    html = LessonPlayer.generate_html(
        [{"say": "Step one", "text": "Lesson content", "answers": ["4"]}],
        "Test lesson",
    )
    for control_id in ("prev", "toggle", "next", "huh", "spd", "vol", "hold", "fs", "check"):
        assert f'id="{control_id}"' in html
    assert "player.addEventListener('ended'" in html
    assert "player.play()" in html
    assert "player.pause()" in html
    assert "spd.onchange" in html
    assert "document.getElementById('check').onclick" in html


def test_player_contains_graph_diagram_and_mobile_layout_support():
    html = LessonPlayer.generate_html(
        [{"say": "Graph", "text": "Graph lesson"}],
        "Responsive lesson",
        {"photosynthesis": {"title": "Photosynthesis"}},
    )
    assert "addGraphBlock" in html
    assert "showScene" in html
    assert "@media(max-width:640px)" in html
    assert "photosynthesis" in html


def test_player_payload_is_json_encoded_and_script_closing_is_escaped():
    html = LessonPlayer.generate_html(
        [{"say": "Safe", "text": "</script><script>alert(1)</script>"}],
        "Safe metadata",
    )
    assert "<\\/script>" in html
    assert "__STEPS_JSON__" not in html
    assert "__META_JSON__" not in html
