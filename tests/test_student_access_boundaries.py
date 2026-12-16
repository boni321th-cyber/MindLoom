import unittest
from fastapi.testclient import TestClient

from api.index import app


class StudentAccessBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_progress_requires_a_bearer_session(self):
        response = self.client.get("/api/progress")
        self.assertEqual(response.status_code, 401)

    def test_admin_overview_requires_a_bearer_session(self):
        response = self.client.get("/api/admin/overview")
        self.assertEqual(response.status_code, 401)

    def test_session_completion_requires_a_bearer_session(self):
        response = self.client.patch(
            "/api/sessions/00000000-0000-0000-0000-000000000001/complete"
        )
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
