def test_streamlit_app_starts_without_voice_network(monkeypatch):
    from streamlit.testing.v1 import AppTest
    from src.engines.voice_engine import VoiceEngine

    monkeypatch.setattr(VoiceEngine, "generate_voice", lambda *args, **kwargs: None)
    app = AppTest.from_file("app.py", default_timeout=30).run()
    assert not app.exception
