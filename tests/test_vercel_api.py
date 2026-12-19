import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.index import app


class VercelApiSmokeTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_endpoint_is_public_and_reports_configuration(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["service"], "mindloom-api")

    def test_ai_health_reports_missing_server_key(self):
        ai = SimpleNamespace(api_key="", client=None, models=["model-a"])
        with patch("api.index._ai", return_value=ai):
            response = self.client.get("/api/health/ai")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "not_configured")
        self.assertFalse(response.json()["key_present"])

    def test_ai_health_verifies_groq_model_access(self):
        models = SimpleNamespace(list=lambda: SimpleNamespace(
            data=[SimpleNamespace(id="model-a")]
        ))
        ai = SimpleNamespace(
            api_key="test-key",
            client=SimpleNamespace(models=models),
            models=["model-a", "model-b"],
        )
        with patch("api.index._ai", return_value=ai):
            response = self.client.get("/api/health/ai")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "connected")
        self.assertEqual(response.json()["available_configured_models"], ["model-a"])
        self.assertNotIn("test-key", response.text)

    def test_ai_health_reports_invalid_groq_credentials(self):
        error = RuntimeError("unauthorized")
        error.status_code = 401
        def fail():
            raise error
        ai = SimpleNamespace(
            api_key="test-key",
            client=SimpleNamespace(models=SimpleNamespace(list=fail)),
            models=["model-a"],
        )
        with patch("api.index._ai", return_value=ai):
            response = self.client.get("/api/health/ai")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "authentication_failed")
        self.assertNotIn("test-key", response.text)

    def test_empty_question_is_rejected(self):
        response = self.client.post("/api/lesson", json={"question": "   "})
        self.assertEqual(response.status_code, 422)

    def test_question_length_is_bounded(self):
        response = self.client.post("/api/lesson", json={"question": "x" * 6001})
        self.assertEqual(response.status_code, 422)

    def test_guest_lesson_is_allowed_without_auth_and_does_not_save_progress(self):
        lesson = {"ok": True, "lesson": {"steps": [{"text": "A"}, {"text": "B"}, {"text": "C"}]}}
        with patch("api.index._create_lesson", return_value=lesson) as generate, \
             patch("api.index._verified_student") as verify, \
             patch("api.index._db_request") as database:
            response = self.client.post("/api/lesson", json={"question": "Explain a simple idea"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), lesson)
        generate.assert_called_once()
        verify.assert_not_called()
        database.assert_not_called()

    def test_supplied_invalid_bearer_token_is_not_downgraded_to_guest(self):
        from fastapi import HTTPException
        lesson = {"ok": True}
        with patch("api.index._verified_student", side_effect=HTTPException(status_code=401, detail="Invalid access token.")) as verify, \
             patch("api.index._create_lesson", return_value=lesson) as generate:
            response = self.client.post(
                "/api/lesson",
                json={"question": "Explain a simple idea"},
                headers={"Authorization": "Bearer invalid-token"},
            )
        self.assertEqual(response.status_code, 401)
        generate.assert_not_called()
        verify.assert_called_once()

    def test_valid_bearer_token_is_verified_before_lesson_generation(self):
        lesson = {"ok": True}
        student = {"id": "student-123", "token": "valid-token"}
        with patch("api.index._verified_student", return_value=student) as verify, \
             patch("api.index._create_lesson", return_value=lesson) as generate:
            response = self.client.post(
                "/api/lesson",
                json={"question": "Explain a simple idea"},
                headers={"Authorization": "Bearer valid-token"},
            )
        self.assertEqual(response.status_code, 200)
        verify.assert_called_once()
        generate.assert_called_once()


if __name__ == "__main__":
    unittest.main()
