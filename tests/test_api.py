from fastapi.testclient import TestClient

from api.index import app
from src.engines.registry import SUBJECTS

client = TestClient(app)


def test_health_and_subject_catalogue():
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["ok"] is True

    response = client.get("/api/subjects")
    assert response.status_code == 200
    ids = {item["id"] for item in response.json()["subjects"]}
    assert ids == set(SUBJECTS)
    assert "diagram" not in ids


def test_all_registered_engines_pass_api_smoke_test():
    response = client.get("/api/engines/test")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == len(SUBJECTS)
    assert payload["failed"] == 0
    assert payload["passed"] == len(SUBJECTS)


def test_shared_diagrams_are_exposed_separately():
    response = client.get("/api/diagrams")
    assert response.status_code == 200
    payload = response.json()
    assert payload["capability"] == "shared"
    assert {"photosynthesis", "watercycle"} <= set(payload["diagrams"])


def test_math_preview_accepts_level_and_returns_complex_roots():
    response = client.post(
        "/api/lesson/preview",
        json={"subject": "math", "topic": "x^2-6x+30 solve it", "level": "beginner"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["accepted"] is True
    steps = payload["lesson"]["steps"]
    assert any("D = 36 − 120 = −84" in step["text"] for step in steps)
    assert any("বাস্তব সমাধান নেই" in step["text"] for step in steps)
    assert any("√(21)" in step["text"] or "√21" in step["text"] for step in steps)



def test_english_request_reports_actual_fallback_language(monkeypatch):
    monkeypatch.setattr("api.index._ai_managers", lambda: None)
    response = client.post(
        "/api/lesson/preview",
        json={"subject": "math", "topic": "2x+1=3", "language": "English"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["language"] == "English"
    assert payload["content_language"] == "Bengali"
    assert payload["language_fallback"] is True


def test_lesson_engine_exceptions_return_safe_service_error(monkeypatch):
    def broken_engine(*args, **kwargs):
        raise RuntimeError("internal details must not leak")

    monkeypatch.setattr("src.engines.runner.run_subject_engine", broken_engine)
    response = client.post(
        "/api/lesson/preview",
        json={"subject": "math", "topic": "2x+1=3"},
    )
    assert response.status_code == 503
    assert "internal details" not in response.text


def test_tutor_daily_budget_is_enforced_before_provider_call(monkeypatch):
    class Budget:
        def consume(self):
            return False

    class RateLimit:
        def can_request(self, user):
            return True

    class AI:
        client = object()
        models = []

    monkeypatch.setattr(
        "api.index._ai_managers",
        lambda: {"ai": AI(), "rate_limiter": RateLimit(), "ai_budget": Budget()},
    )
    response = client.post(
        "/api/tutor/ask",
        json={"subject": "math", "topic": "algebra", "question": "Why?"},
    )
    assert response.status_code == 429
    assert "Daily AI request budget" in response.json()["detail"]


def test_lesson_response_exposes_language_contract_fields():
    response = client.post(
        "/api/lesson/preview",
        json={"subject": "math", "topic": "2x+1=3", "language": "Bengali"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["language"] == "Bengali"
    assert payload["content_language"] == "Bengali"
    assert payload["language_fallback"] is False

def test_unknown_subject_is_rejected():
    response = client.post(
        "/api/lesson/preview",
        json={"subject": "diagram", "topic": "photosynthesis"},
    )
    assert response.status_code == 404


def test_invalid_learning_level_is_rejected():
    response = client.post(
        "/api/lesson/preview",
        json={"subject": "math", "topic": "2x+1=3", "level": "expert"},
    )
    assert response.status_code == 422

def test_homepage_contains_stepwise_graph_and_practice_controls():
    response = client.get("/")
    assert response.status_code == 200
    assert "lesson-toolbar" in response.text
    assert "renderGraph" in response.text
    assert "graph-explorer" in response.text
    assert "practice-check" in response.text


def test_homepage_exposes_voice_playback_and_auto_read_controls():
    response = client.get("/")
    assert response.status_code == 200
    assert "speakCurrentStep" in response.text
    assert "speechSynthesis" in response.text
    assert "প্রতি ধাপে পড়ে শোনাও" in response.text
    assert "কণ্ঠ বন্ধ" in response.text

 
def test_homepage_exposes_speech_to_text_question_input():
    response = client.get("/")
    assert response.status_code == 200
    assert "SpeechRecognitionAPI" in response.text
    assert "webkitSpeechRecognition" in response.text
    assert "কণ্ঠে প্রশ্ন বলুন" in response.text
    assert "questionRecognition.lang='bn-BD'" in response.text


def test_lesson_voice_uses_current_step_and_can_auto_advance():
    response = client.get("/")
    assert response.status_code == 200
    assert "let currentStep=null" in response.text
    assert "currentStep.say" in response.text
    assert "শোনা শেষ হলে পরের ধাপ" in response.text
    assert "autoAdvanceInput.checked&&index<steps.length-1" in response.text

 
def test_progress_dom_helper_is_defined_before_initial_render():
    response = client.get("/")
    assert response.status_code == 200
    script = response.text
    assert script.index("const make=(tag,cls,txt)=>") < script.index("renderProgress();")


def test_homepage_exposes_student_progress_and_revision_reminders():
    response = client.get("/")
    assert response.status_code == 200
    assert "mindloom.learning.progress.v1" in response.text
    assert "completeCurrentLesson" in response.text
    assert "nextReviewAt" in response.text
    assert "Notification.requestPermission" in response.text
    assert "পাঠ সম্পন্ন" in response.text

 
def test_progress_supports_spaced_revision_rescheduling():
    response = client.get("/")
    assert response.status_code == 200
    assert "Revision complete" in response.text
    assert "const days=[1,3,7,14,30]" in response.text

 
def test_pdf_extract_rejects_non_pdf_and_empty_uploads():
    unsupported = client.post(
        "/api/documents/extract",
        content=b"not a pdf",
        headers={"content-type": "text/plain"},
    )
    assert unsupported.status_code == 415

    empty = client.post(
        "/api/documents/extract",
        content=b"",
        headers={"content-type": "application/pdf"},
    )
    assert empty.status_code == 400


def test_pdf_extract_enforces_upload_size_limit():
    response = client.post(
        "/api/documents/extract",
        content=b"x" * (8 * 1024 * 1024 + 1),
        headers={"content-type": "application/pdf"},
    )
    assert response.status_code == 413


def test_homepage_exposes_pdf_learning_import():
    response = client.get("/")
    assert response.status_code == 200
    assert "/api/documents/extract" in response.text
    assert 'accept="application/pdf,.pdf"' in response.text
    assert "server-এ সংরক্ষণ করা হবে না" in response.text

 
def test_shared_visuals_expose_animation_and_graph_simulation():
    response = client.get("/")
    assert response.status_code == 200
    assert "Diagram animation" in response.text
    assert "diagram-node" in response.text
    assert "graph simulation" in response.text
    assert "setInterval" in response.text

 
def test_tutor_rejects_unknown_subject():
    response = client.post(
        "/api/tutor/ask",
        json={"subject": "diagram", "topic": "photosynthesis", "question": "কেন?"},
    )
    assert response.status_code == 404


def test_tutor_reports_missing_ai_configuration(monkeypatch):
    monkeypatch.setattr("api.index._ai_managers", lambda: None)
    response = client.post(
        "/api/tutor/ask",
        json={"subject": "math", "topic": "সমীকরণ", "question": "এই ধাপটি কেন?"},
    )
    assert response.status_code == 503
    assert "GROQ_API_KEY" in response.json()["detail"]


def test_lesson_view_exposes_context_aware_tutor():
    response = client.get("/")
    assert response.status_code == 200
    assert "/api/tutor/ask" in response.text
    assert "steps.slice(0,index+1)" in response.text
    assert "AI Tutor" in response.text

 
def test_voice_controls_support_bengali_and_english():
    response = client.get("/")
    assert response.status_code == 200
    assert 'id="language"' in response.text
    assert "en-US" in response.text
    assert "bn-BD" in response.text
    assert "targetLanguage=d.content_language==='English'?'en':'bn'" in response.text
    assert "English translation is unavailable right now" in response.text

 
def test_voice_transcription_rejects_unsupported_audio_and_empty_recordings():
    unsupported = client.post(
        "/api/voice/transcribe",
        content=b"audio",
        headers={"content-type": "application/octet-stream"},
    )
    assert unsupported.status_code == 415

    empty = client.post(
        "/api/voice/transcribe",
        content=b"",
        headers={"content-type": "audio/webm"},
    )
    assert empty.status_code == 400


def test_voice_transcription_requires_configured_provider(monkeypatch):
    monkeypatch.setattr("api.index._ai_managers", lambda: None)
    response = client.post(
        "/api/voice/transcribe",
        content=b"sample audio",
        headers={"content-type": "audio/webm", "x-voice-language": "Bengali"},
    )
    assert response.status_code == 503
    assert "GROQ_API_KEY" in response.json()["detail"]


def test_firefox_voice_fallback_requires_explicit_audio_consent():
    response = client.get("/")
    assert response.status_code == 200
    assert "MediaRecorder" in response.text
    assert "voice-consent" in response.text
    assert "Groq-এ পাঠিয়ে text হবে" in response.text
    assert "/api/voice/transcribe" in response.text


def test_pyproject_includes_ai_and_pdf_runtime_dependencies():
    from pathlib import Path

    pyproject = Path("pyproject.toml").read_text(encoding="utf-8")
    assert "groq>=0.4.2" in pyproject
    assert "pypdf>=5.0" in pyproject


def test_shared_ai_guard_failure_returns_safe_503(monkeypatch):
    class BrokenRateLimit:
        def can_request(self, user):
            raise RuntimeError("redis credentials or host must not leak")
    class Budget:
        def consume(self):
            return True
    class AI:
        client = object()
        models = []
    monkeypatch.setattr(
        "api.index._ai_managers",
        lambda: {"ai": AI(), "rate_limiter": BrokenRateLimit(), "ai_budget": Budget()},
    )
    response = client.post(
        "/api/tutor/ask",
        json={"subject": "math", "topic": "algebra", "question": "Why?"},
    )
    assert response.status_code == 503
    assert "redis credentials" not in response.text
    assert "protection service" in response.json()["detail"]


def test_english_translation_success_sets_actual_content_language(monkeypatch):
    class RateLimit:
        def can_request(self, user):
            return True
    class Budget:
        def consume(self):
            return True
    class AI:
        client = object()
        models = ["test-model"]
    managers = {"ai": AI(), "rate_limiter": RateLimit(), "ai_budget": Budget()}
    monkeypatch.setattr("api.index._ai_managers", lambda: managers)
    called = []
    def translate(lesson, ai):
        called.append(True)
        return lesson
    monkeypatch.setattr("api.index._translate_lesson_payload", translate)
    response = client.post(
        "/api/lesson/preview",
        json={"subject": "math", "topic": "2x+1=3", "language": "English"},
    )
    assert response.status_code == 200
    assert called
    assert response.json()["content_language"] == "English"
    assert response.json()["language_fallback"] is False


def test_english_translation_failure_keeps_bengali_fallback_contract(monkeypatch):
    class RateLimit:
        def can_request(self, user):
            return True
    class Budget:
        def consume(self):
            return True
    class AI:
        client = object()
        models = ["test-model"]
    managers = {"ai": AI(), "rate_limiter": RateLimit(), "ai_budget": Budget()}
    monkeypatch.setattr("api.index._ai_managers", lambda: managers)
    def fail_translation(lesson, ai):
        raise ValueError("provider error must not leak")
    monkeypatch.setattr("api.index._translate_lesson_payload", fail_translation)
    response = client.post(
        "/api/lesson/preview",
        json={"subject": "math", "topic": "2x+1=3", "language": "English"},
    )
    assert response.status_code == 200
    assert response.json()["content_language"] == "Bengali"
    assert response.json()["language_fallback"] is True
    assert "provider error" not in response.text
