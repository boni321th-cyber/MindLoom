import unittest
from fastapi.testclient import TestClient
from api.index import app


class AssessmentAccessTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_generate_requires_authentication(self):
        response = self.client.post(
            "/api/assessment/generate",
            json={"session_id": "00000000-0000-0000-0000-000000000001"},
        )
        self.assertEqual(response.status_code, 401)

    def test_submit_requires_authentication(self):
        response = self.client.post(
            "/api/assessment/submit",
            json={
                "question_id": "00000000-0000-0000-0000-000000000001",
                "selected_option": "A",
            },
        )
        self.assertEqual(response.status_code, 401)

    def test_submit_rejects_invalid_option_shape(self):
        response = self.client.post(
            "/api/assessment/submit",
            json={
                "question_id": "00000000-0000-0000-0000-000000000001",
                "selected_option": "correct",
            },
            headers={"Authorization": "Bearer invalid"},
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
