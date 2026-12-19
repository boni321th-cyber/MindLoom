import unittest
from types import SimpleNamespace
from unittest.mock import patch
from fastapi.testclient import TestClient

from api.index import app


class StudentAccessBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_lesson_generation_allows_guest_without_student_identity(self):
        expected = {"ok": True, "lesson": {"steps": []}}
        with patch("api.index._ai", return_value=SimpleNamespace(client=object())):
            with patch(
                "api.index._create_lesson", return_value=expected
            ) as create_lesson:
                response = self.client.post(
                    "/api/lesson", json={"question": "Explain a concept"}
                )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["ok"], expected["ok"])
        self.assertEqual(body["lesson"], expected["lesson"])
        self.assertEqual(body["usage"]["plan"], "guest")
        self.assertEqual(body["usage"]["lessons"]["limit"], 2)
        create_lesson.assert_called_once()
        self.assertEqual(create_lesson.call_args.args[1:], (None, None))

    def test_lesson_generation_rejects_non_bearer_authorization(self):
        with patch("api.index._create_lesson") as create_lesson:
            response = self.client.post(
                "/api/lesson", json={"question": "Explain a concept"},
                headers={"Authorization": "Basic not-a-student-token"},
            )
        self.assertEqual(response.status_code, 401)
        create_lesson.assert_not_called()

    def test_lesson_generation_passes_verified_student_to_handler(self):
        student = {"id": "student-123", "email": "student@example.test"}
        expected = {"ok": True, "lesson": {"steps": []}}
        allowance = {"plan": "free", "action": "lessons", "allowed": True,
                     "used_today": 1, "daily_limit": 5, "used_this_month": 1,
                     "monthly_limit": 50}
        with patch("api.index._ai", return_value=SimpleNamespace(client=object())):
            with patch("api.index._authenticated_user", return_value=(student, "verified-jwt")):
                with patch("api.index._free_tier_quota", return_value=allowance):
                    with patch("api.index._create_lesson", return_value=expected) as create_lesson:
                        response = self.client.post(
                        "/api/lesson", json={"question": "Explain a concept"},
                            headers={"Authorization": "bEaReR verified-jwt"},
                        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["ok"], expected["ok"])
        self.assertEqual(response.json()["usage"], allowance)
        args = create_lesson.call_args.args
        self.assertEqual(args[1], "verified-jwt")
        self.assertEqual(args[2], student)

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
