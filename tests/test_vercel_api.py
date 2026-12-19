import os
import unittest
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


    def test_auth_config_exposes_only_publishable_key_from_server_env(self):
        with patch.dict(
            os.environ,
            {
                "SUPABASE_URL": "https://mindloom-test.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_public_test",
                "SUPABASE_SECRET_KEY": "sb_secret_never_expose",
            },
            clear=True,
        ):
            response = self.client.get("/api/auth/config")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "configured": True,
                "url": "https://mindloom-test.supabase.co",
                "publishable_key": "sb_publishable_public_test",
            },
        )
        self.assertNotIn("sb_secret_never_expose", response.text)
        self.assertEqual(response.headers.get("cache-control"), "no-store")

    def test_auth_config_reports_unconfigured_without_revealing_secrets(self):
        with patch.dict(os.environ, {}, clear=True):
            response = self.client.get("/api/auth/config")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"configured": False})

    def test_empty_question_is_rejected(self):
        response = self.client.post("/api/lesson", json={"question": "   "})
        self.assertEqual(response.status_code, 422)

    def test_question_length_is_bounded(self):
        response = self.client.post("/api/lesson", json={"question": "x" * 6001})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
