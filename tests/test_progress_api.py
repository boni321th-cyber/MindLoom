import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.index import app


class ProgressApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_progress_endpoints_require_bearer_token(self):
        self.assertEqual(self.client.get("/api/progress/roadmap").status_code, 401)
        self.assertEqual(
            self.client.post("/api/progress/sessions", json={
                "subject": "mathematics", "topic_key": "linear-equations",
                "topic_title": "Linear equations"
            }).status_code,
            401,
        )

    @patch("api.index._create_learning_session", return_value={"id": "session-1"})
    @patch("api.index._verified_student", return_value={"id": "student-a", "token": "verified"})
    def test_session_owner_comes_from_verified_identity(self, verified, create_session):
        response = self.client.post(
            "/api/progress/sessions",
            headers={"Authorization": "Bearer valid-token"},
            json={
                "subject": "mathematics",
                "topic_key": "linear-equations",
                "topic_title": "Linear equations",
                "student_id": "student-b",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(create_session.call_args.args[1], "student-a")

    @patch("api.index._record_assessment", return_value={
        "attempts_total": 4, "correct_total": 2, "mastery_score": 50.0, "needs_review": True
    })
    @patch("api.index._verified_student", return_value={"id": "student-a", "token": "verified"})
    def test_attempt_response_returns_mastery_summary(self, verified, record):
        response = self.client.post(
            "/api/progress/attempts",
            headers={"Authorization": "Bearer valid-token"},
            json={
                "subject": "physics", "topic_key": "motion",
                "skill_key": "speed-calculation", "is_correct": False,
                "error_code": "calculation",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["progress"]["mastery_score"], 50.0)
        self.assertEqual(record.call_args.args[1], "student-a")


    @patch("api.index._db_request", return_value=[{"id": "session-1", "status": "completed"}])
    @patch("api.index._verified_student", return_value={"id": "student-a", "token": "verified"})
    def test_session_completion_is_scoped_to_verified_student(self, verified, db_request):
        response = self.client.post(
            "/api/progress/sessions/session-1/complete",
            headers={"Authorization": "Bearer valid-token"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(db_request.call_args.kwargs["params"]["student_id"], "eq.student-a")

    def test_unavailable_subject_is_rejected(self):
        response = self.client.post(
            "/api/progress/sessions",
            headers={"Authorization": "Bearer valid-token"},
            json={
                "subject": "biology", "topic_key": "cells",
                "topic_title": "Cells",
            },
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
