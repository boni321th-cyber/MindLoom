import unittest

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


if __name__ == "__main__":
    unittest.main()
