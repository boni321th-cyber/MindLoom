import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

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

    def test_empty_question_is_rejected(self):
        response = self.client.post("/api/lesson", json={"question": "   "})
        self.assertEqual(response.status_code, 422)

    def test_question_length_is_bounded(self):
        response = self.client.post("/api/lesson", json={"question": "x" * 6001})
        self.assertEqual(response.status_code, 422)

    def test_ai_health_reports_missing_server_key(self):
        ai = SimpleNamespace(api_key="", client=None, models=["openai/gpt-oss-120b"])
        with patch("api.index._ai", return_value=ai):
            response = self.client.get("/api/health/ai")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "not_configured")
        self.assertFalse(response.json()["key_present"])

    def test_ai_health_checks_groq_model_access(self):
        models = Mock()
        models.list.return_value = SimpleNamespace(data=[
            SimpleNamespace(id="openai/gpt-oss-120b"),
        ])
        ai = SimpleNamespace(
            api_key="configured-but-never-returned",
            client=SimpleNamespace(models=models),
            models=["openai/gpt-oss-120b", "openai/gpt-oss-20b"],
        )
        with patch("api.index._ai", return_value=ai):
            response = self.client.get("/api/health/ai")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "connected")
        self.assertEqual(response.json()["available_configured_models"], ["openai/gpt-oss-120b"])
        self.assertNotIn("configured-but-never-returned", response.text)

    def test_ai_health_classifies_invalid_groq_key(self):
        models = Mock()
        provider_error = Exception("unauthorized")
        provider_error.status_code = 401
        models.list.side_effect = provider_error
        ai = SimpleNamespace(
            api_key="invalid-but-never-returned",
            client=SimpleNamespace(models=models),
            models=["openai/gpt-oss-120b"],
        )
        with patch("api.index._ai", return_value=ai):
            response = self.client.get("/api/health/ai")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "authentication_failed")
        self.assertEqual(response.json()["provider_status_code"], 401)
        self.assertNotIn("invalid-but-never-returned", response.text)


if __name__ == "__main__":
    unittest.main()
