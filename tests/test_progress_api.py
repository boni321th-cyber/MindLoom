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

    @patch("api.index._create_learning_session", return_value={"id": "session-bio"})
    @patch("api.index._verified_student", return_value={"id": "student-a", "token": "verified"})
    def test_all_registered_subjects_can_create_progress_sessions(self, verified, create_session):
        subjects = ["mathematics", "physics", "chemistry", "biology", "geography", "ict",
                    "statistics", "economics", "bangla", "english", "electronics", "astronomy", "music"]
        for subject in subjects:
            with self.subTest(subject=subject):
                response = self.client.post("/api/progress/sessions",
                    headers={"Authorization": "Bearer valid-token"},
                    json={"subject": subject, "topic_key": "intro", "topic_title": "Introduction"})
                self.assertEqual(response.status_code, 200)

    def test_unavailable_subject_is_rejected(self):
        response = self.client.post(
            "/api/progress/sessions",
            headers={"Authorization": "Bearer valid-token"},
            json={
                "subject": "history", "topic_key": "ancient-history",
                "topic_title": "Cells",
            },
        )
        self.assertEqual(response.status_code, 422)

    @patch("api.index._db_request")
    def test_student_position_uses_same_grade_aggregate_and_minimum_evidence(self, db):
        from api.index import _load_student_position
        peers = [{"user_id": f"student-{i}"} for i in range(10)]
        mastery = []
        scores = [80, 50, 55, 60, 65, 70, 75, 85, 90, 95]
        for i, score in enumerate(scores):
            for skill in ("skill-a", "skill-b", "skill-c"):
                mastery.append({
                    "student_id": f"student-{i}", "skill_key": skill,
                    "attempts_total": 4, "mastery_score": score,
                })
        db.side_effect = [
            [{"user_id": "student-0", "grade_level": "10", "display_name": "Student"}],
            [
                {"skill_key": "skill-a", "attempts_total": 4, "mastery_score": 80},
                {"skill_key": "skill-b", "attempts_total": 4, "mastery_score": 80},
                {"skill_key": "skill-c", "attempts_total": 4, "mastery_score": 80},
            ],
            peers,
            mastery,
        ]
        result = _load_student_position("student-0")
        self.assertTrue(result["position"]["available"])
        self.assertEqual(result["position"]["rank"], 4)
        self.assertEqual(result["position"]["cohort_size"], 10)
        self.assertEqual(result["position"]["percentile"], 70.0)
        self.assertNotIn("students", result["position"])
        self.assertNotIn("peers", result["position"])

    @patch("api.index._db_request")
    def test_student_position_hides_rank_when_cohort_is_too_small(self, db):
        from api.index import _load_student_position
        db.side_effect = [
            [{"user_id": "student-1", "grade_level": "9"}],
            [
                {"skill_key": "a", "attempts_total": 4, "mastery_score": 80},
                {"skill_key": "b", "attempts_total": 4, "mastery_score": 80},
                {"skill_key": "c", "attempts_total": 4, "mastery_score": 80},
            ],
            [{"user_id": "student-1"}],
            [
                {"student_id": "student-1", "skill_key": "a", "attempts_total": 4, "mastery_score": 80},
                {"student_id": "student-1", "skill_key": "b", "attempts_total": 4, "mastery_score": 80},
                {"student_id": "student-1", "skill_key": "c", "attempts_total": 4, "mastery_score": 80},
            ],
        ]
        result = _load_student_position("student-1")
        self.assertFalse(result["position"]["available"])
        self.assertEqual(result["position"]["reason"], "cohort_too_small")


if __name__ == "__main__":
    unittest.main()
