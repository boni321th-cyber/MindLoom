import unittest
from unittest.mock import patch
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

    def test_user_editable_metadata_never_grants_admin_access(self):
        with patch(
            "api.index._authenticated_user",
            return_value=({"id": "student-1", "user_metadata": {"role": "admin"}}, "token"),
        ):
            response = self.client.get(
                "/api/admin/overview", headers={"Authorization": "Bearer token"}
            )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
